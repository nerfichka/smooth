# Python islands

[Get the Windows app](https://github.com/nerfichka/smooth/releases/latest) · [First run](../README.md#getting-started) · [Русский](../python/README.md)

Install Python 3.11+ on PATH. In **Settings → Islands**, click **Create a Python island** and select a position for **Python 1**. Use the **Open** button beside `main.py` to edit it again.

**Script editor → Choose** lets you select an editor's `.exe`. **Reset** restores automatic detection: VS Code, VS Code Insiders, VSCodium, Cursor, Notepad++, then Windows Notepad. This affects both buttons and leaves Windows file associations unchanged.

## Replace the starter with a panel

```python
from smooth_plugin import Island, serve

glasses = 0

def view(click):
    global glasses
    if click == "add":
        glasses = min(8, glasses + 1)
    elif click == "reset":
        glasses = 0
    item = Island(f"{glasses}/8", icon="💧", compact=str(glasses), ring=glasses / 8)
    item.row("Drink a glass", "Goal: 8", id="add", chart=[glasses / 8])
    item.row("Reset", id="reset")
    return item

serve(view)
```

Save `main.py` as UTF-8. Click the island to open its panel, then **Drink a glass**. With no rows, clicking the island sends `""`. `None` means the initial draw or an automatic update. An `id` means a row click. Each call returns the entire new view.

- `Island(text, icon="", compact="", ring=None)` — text up to 40 characters, upright label up to 8, optional progress from 0 to 1.
- `item.row(title, sub="", id="", url="", chart=())` — up to 50 rows. Use an `id` or an HTTP(S) URL. A single value draws a bar, several draw a graph (last 120 values, 0–1).
- `serve(view)` waits for events. `snapshot(view)` responds and exits; add `refresh_seconds = 300` to `plugin.toml` for five-minute refreshes or `0` for display and clicks only.
- Saving an enabled `main.py` restarts that folder, resetting its in-memory state. Use **Reload plugins → Refresh** for other files or to rescan manifests. This restarts all enabled plugins.

## Share one process

Download the [source archive](https://github.com/nerfichka/smooth/archive/refs/heads/islands.zip), extract it and open PowerShell in the folder containing `Cargo.toml`. The installer **runs the selected script** to read its declarations. Review it first.

```powershell
python -B -S new_island.py demo
python -B -S new_island.py monitor monitor.py
```

Refresh plugins and position each member separately. Edit the **installed** `main.py` under `%LOCALAPPDATA%\Smooth Islands\plugins\demo`. Add functions above `app.run()`:

```python
@app.island("Day", every=60)
def day(click):
    return Island(strftime("%a %d"))
```

`every` is an integer in seconds, 0–86400. Zero means display and clicks. The function name is the stable ID. Use up to 16 short lowercase ASCII function names. Run `python -B -S new_island.py demo --update` after adding or renaming functions or changing intervals, then refresh. Body edits only need a save.

Rerunning without flags leaves existing folders alone. `--update` regenerates the members, keeping the top-level settings and launch command. `--update-sdk` replaces the helper too; `--force` replaces the script with the selected example. Replaced files get a `.bak` copy. Use the same Python environment as the plugin for generation. The installer stages only the script and helper for installs and replacements.

## Troubleshooting

Check `errors.txt` for a stream or group, and send logs to stderr. The starter uses `python.exe -B -S main.py`; remove `-S` in `plugin.toml` if you need packages from `site-packages`. For a virtual environment use `command = ['C:\path\venv\Scripts\python.exe', '-B', 'main.py']`. Select **Refresh**. Plugins are ordinary programs with your permissions.

[Full protocol](PROTOCOL.md) · [Working examples](../python) · [Performance measurements](PLUGIN-COST.md)
