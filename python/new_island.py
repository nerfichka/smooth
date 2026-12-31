"""Install a trusted Group script or update its generated [[islands]] section.

Generation runs Python code as your Windows user. Existing installations are
left alone unless --update, --update-sdk or --force is specified.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib

HERE = Path(__file__).resolve().parent
SECTION = re.compile(r"(?m)^[ \t]*\[\[\s*islands\s*\]\]")


def parse_group(text):
    if len(text.encode()) > 65536:
        raise ValueError("plugin.toml exceeds 64 KiB")
    data = tomllib.loads(text)
    cmd = data.get("command")
    if not isinstance(cmd, list) or not cmd or not all(isinstance(s, str) for s in cmd) or not cmd[0]:
        raise ValueError("Expected a command array")
    members = data.get("islands")
    if not isinstance(members, list) or not 1 <= len(members) <= 16 or "refresh_seconds" in data or data.get("visibility", False) is not False:
        raise ValueError("Expected a Group with 1–16 [[islands]] entries")
    seen = set()
    for member in members:
        if not isinstance(member, dict) or set(member) - {"name", "id", "every"}:
            raise ValueError("Unsupported island fields; edit plugin.toml manually")
        key, name, every = (member.get(k) for k in ("id", "name", "every"))
        if not isinstance(key, str) or not re.fullmatch("[a-z0-9_]{1,32}", key) or key in seen:
            raise ValueError("Invalid or duplicate island id")
        if not isinstance(name, str) or not name.strip() or len(name) > 40 or type(every) is not int or not 0 <= every <= 86400:
            raise ValueError(f"Invalid name or interval for {key}")
        seen.add(key)
    return data


def generate(folder, base, previous):
    old = parse_group(previous) if previous is not None else None
    cmd = [sys.executable, "-B"]
    if not old or "-S" in old["command"]:
        cmd.append("-S")
    result = subprocess.run(cmd + ["main.py", "--manifest"], cwd=folder,
                            env=dict(os.environ, SMOOTH_HOME=str(base)), input=b"",
                            capture_output=True, timeout=20)
    if result.returncode:
        raise ValueError(result.stderr.decode(errors="replace") or "main.py failed")
    text = result.stdout.decode()
    try:
        generated = parse_group(text)
        if set(generated) != {"command", "islands"} or not (section := SECTION.search(text)):
            raise ValueError("Unexpected manifest output")
    except ValueError as error:
        raise ValueError(f"Invalid --manifest output. Send debug prints to stderr. {error}") from error
    if old:
        start = SECTION.search(previous)
        if not start:
            raise ValueError("Cannot locate generated [[islands]] section")
        header = previous[:start.start()]
        if tomllib.loads(header) != {k: v for k, v in old.items() if k != "islands"}:
            raise ValueError("Move custom settings above [[islands]] first")
    else:
        header = "command = " + json.dumps(cmd + ["main.py"], ensure_ascii=False) + "\n\n"
    updated = header + text[section.start():]
    parsed = parse_group(updated)
    if parsed["islands"] != generated["islands"] or parsed["command"] != (old["command"] if old else cmd + ["main.py"]):
        raise ValueError("Unexpected command or island list")
    return updated.encode()


def install(base, args):
    dest = base / "plugins" / args.folder
    target, sdk, manifest = (dest / p for p in ("main.py", "smooth_plugin.py", "plugin.toml"))
    if dest.exists() and not (args.update or args.force or args.update_sdk):
        print("Folder already exists; nothing changed. Use --update for a trusted Group.")
        return dest
    if dest.exists() and not target.is_file() and not args.force:
        raise ValueError("Missing main.py; use a new folder")
    previous = manifest.read_text(encoding="utf-8") if manifest.exists() else None
    fresh = not target.exists() or args.force
    copy_sdk = not sdk.exists() or args.update_sdk
    dest.parent.mkdir(parents=True, exist_ok=True)
    # Build and validate before replacing any installed files. Use the active
    # folder for manifest-only updates so local imports continue to work.
    with TemporaryDirectory(dir=dest.parent, prefix=".install-") as tmp:
        stage = Path(tmp)
        if fresh or copy_sdk:
            (stage / target.name).write_bytes(((HERE / args.script) if fresh else target).read_bytes())
            (stage / sdk.name).write_bytes(((HERE / sdk.name) if copy_sdk else sdk).read_bytes())
        data = generate(stage if fresh or copy_sdk else dest, base, previous)
        (stage / manifest.name).write_bytes(data)
        dest.mkdir(exist_ok=True)
        for path, replace in ((sdk, copy_sdk), (manifest, True), (target, fresh)):
            if replace:
                if path.exists():
                    backup = stage / (path.name + ".bak")
                    backup.write_bytes(path.read_bytes())
                    backup.replace(dest / backup.name)
                (stage / path.name).replace(path)
    return dest


def main():
    if not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder")
    parser.add_argument("script", nargs="?", default="main.py", help="Group script in python/ (default: main.py)")
    parser.add_argument("--update", action="store_true", help="regenerate members from the installed main.py")
    parser.add_argument("--update-sdk", action="store_true", help="also replace the installed helper")
    parser.add_argument("--force", action="store_true", help="replace installed main.py with the selected example")
    args = parser.parse_args()
    if not re.fullmatch("[a-zA-Z0-9_-]{1,64}", args.folder) or re.fullmatch(r"(?i:con|prn|aux|nul|com\d|lpt\d)", args.folder):
        parser.error("Use 1–64 ASCII letters, digits, - or _ and avoid Windows device names")
    if not re.fullmatch(r"[a-zA-Z_]\w*\.py", args.script, re.ASCII):
        parser.error("Select a Python filename such as monitor.py in python/")
    home = os.environ.get("SMOOTH_HOME")
    base = Path(home) if home else Path(os.environ["LOCALAPPDATA"]) / "Smooth Islands"
    try:
        dest = install(base.resolve(), args)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        parser.error(str(error))
    print(f"Plugin folder: {dest}")
    print("Settings -> Islands -> Reload plugins. Choose a position to enable each trusted island.")


if __name__ == "__main__":
    main()
