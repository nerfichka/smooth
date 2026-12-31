"""Windows desktop smoke test. Run explicitly with a path to this fork's smooth.exe."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent


def check(exe, home):
    env = dict(os.environ, SMOOTH_TEST="1", SMOOTH_HOME=str(home))
    version = subprocess.check_output([exe, "--version"], env=env, timeout=10)
    if not version.startswith(b"Smooth Islands "):
        raise ValueError(f"Expected Smooth Islands, got {version!r}")
    (home / "config.toml").write_text(
        "[general]\nupdates = false\n[bar]\nleft = ['plugin:first', 'plugin:second', 'plugin:demo:counter']\n")
    marker = 'import os\nwith open("runs.txt", "a") as f:\n    print(os.getpid(), file=f)\n'
    plugins = home / "plugins"
    for name in ("first", "second", "disabled"):
        folder = plugins / name
        folder.mkdir(parents=True)
        (folder / "main.py").write_bytes(marker.encode() + (HERE / "starter.py").read_bytes())
        (folder / "smooth_plugin.py").write_bytes((HERE / "smooth_plugin.py").read_bytes())
        (folder / "plugin.toml").write_text('command = ["python.exe", "-B", "-S", "main.py"]\n')
    group = plugins / "demo" / "main.py"
    group.parent.mkdir()
    (group.parent / "smooth_plugin.py").write_bytes((HERE / "smooth_plugin.py").read_bytes())
    (group.parent / "plugin.toml").write_text(
        'command = ["python.exe", "-B", "-S", "main.py"]\n[[islands]]\nid = "counter"\nname = "Counter"\n')
    group.write_text(marker + '''from smooth_plugin import Group, Island
app = Group()
@app.island("Counter")
def counter(click):
    return Island("OK")
app.run()
''')

    def runs(name):
        path = plugins / name / "runs.txt"
        return path.read_text().splitlines() if path.exists() else []

    panel = subprocess.Popen([exe, "--try"], env=env)

    def expect(counts):
        until = time.monotonic() + 12
        while True:
            actual = [len(runs(name)) for name in ("first", "second", "demo", "disabled")]
            if panel.poll() is not None or time.monotonic() > until:
                raise RuntimeError(f"Exit: {panel.returncode}; expected {counts}, got {actual}")
            if actual == counts:
                return
            time.sleep(0.1)

    try:
        expect([1, 1, 1, 0])
        first = plugins / "first" / "main.py"
        first.write_bytes(first.read_bytes() + b"\n# saved\n")
        expect([2, 1, 1, 0])
        temp = group.with_suffix(".tmp")
        temp.write_bytes(group.read_bytes() + b"\n# replaced\n")
        temp.replace(group)
        expect([2, 1, 2, 0])
        (plugins / "second" / "other.txt").write_bytes(b"ignore")
        (plugins / "disabled" / "main.py").write_bytes(marker.encode())
        time.sleep(1)
        expect([2, 1, 2, 0])
        for name in ("first", "second", "demo"):
            errors = (plugins / name / "errors.txt").read_bytes()
            if errors or len(set(runs(name))) != len(runs(name)):
                raise RuntimeError(f"{name}: {errors!r}, runs {runs(name)}")
        print("Desktop active; process IDs:", {name: runs(name) for name in ("first", "second", "demo", "disabled")})
    finally:
        if panel.poll() is None:
            try:
                subprocess.run([exe, "--quit"], env=env, timeout=15, check=True)
                panel.wait(timeout=5)
            finally:
                if panel.poll() is None:
                    panel.kill()
                    panel.wait(timeout=5)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="smooth-islands-") as profile:
        check(Path(sys.argv[1]).resolve(), Path(profile))
