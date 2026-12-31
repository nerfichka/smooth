# Smooth — Custom Islands

A Windows 11 taskbar you can extend with Python. Write a function that returns an icon, text or a panel. Smooth Islands draws it, handles clicks and puts it beside your apps.

**[Download smooth.exe · Windows x64](https://github.com/nerfichka/smooth/releases/latest/download/smooth.exe)** · [Release notes & checksums](https://github.com/nerfichka/smooth/releases/latest) · [Инструкция на русском](docs/FORK.ru.md)

![Five custom islands showing CPU, memory, disk space, a stopwatch and a clock](docs/images/plugins/bar.png)

These five islands come from [one Python file](python/monitor.py). Click the CPU reading to see its history, or use the stopwatch without opening a separate window.

<img src="docs/images/plugins/panel-cpu.png" width="345" alt="CPU panel with history and a pause button"> <img src="docs/images/plugins/panel-counter.png" width="345" alt="Counter with two clickable rows">

## Getting started

1. Exit other taskbar replacements. Download `smooth.exe` and run `.\smooth.exe --try` in PowerShell to keep the Windows taskbar visible. Start normally to replace it. Run the file a second time to open settings.
2. For Python islands, install [Python 3.11+](https://www.python.org/downloads/windows/) with `python.exe` on PATH before starting Smooth Islands. The helper and starter are included in the executable. No Rust or pip required.
3. In **Settings → Islands → Plugins**, select **Create a Python island**. Smooth opens `main.py` in VS Code if installed. Use **Script editor → Choose** to select another editor. Choose **Middle** for **Python 1** and click the star to increase the counter.
4. Replace the file with this example and save. The bar now says **Ready**. Click to toggle it.

```python
from smooth_plugin import Island, serve

busy = False

def view(click):
    global busy
    if click == "":
        busy = not busy
    return Island("Busy" if busy else "Ready", icon="●")

serve(view)
```

**Only enable code you trust.** Plugins run with your Windows account's permissions. Saving an enabled `main.py` restarts its process, including any other islands in the same group. New plugins start off.

## Python API & examples

| Start with | What it does |
| --- | --- |
| [Counter](python/starter.py) | Reacts to clicks with no timer. |
| [Three islands](python/main.py) | A clock, a counter with a panel and a greeting in one process. |
| [System monitor](python/monitor.py) | Reads Windows counters, plots charts and handles pause/reset. |
| [Python guide](docs/FORK.md) · [Справка и задание для ИИ](python/README.md) | Add a panel, schedule updates, use a virtual environment or troubleshoot. |
| [JSON protocol](docs/PROTOCOL.md) | Implement a plugin in PowerShell, C++ or any language with stdin/stdout. |

## Performance

Smooth starts Python only for enabled Python plugins. Choose `serve` for clicks, `snapshot` for infrequent updates, or `Group` for up to 16 related islands. The group scheduler requests visible islands when due.

In two 65-second runs, five active islands used **8.33–8.56 MiB** of private memory in one Python process versus **42.06–42.46 MiB** in five. This measures the child processes after startup, excluding the taskbar and rendering. [Method and results](docs/PLUGIN-COST.md)

## Your desktop

- Run `.\smooth.exe --quit` to exit or `.\smooth.exe --restore` to bring back the Windows taskbar. Installation is optional.
- The fork uses `%LOCALAPPDATA%\Smooth Islands` and checks [its own releases](https://github.com/nerfichka/smooth/releases). You can turn checks off in **Settings → About**. `--try` still saves settings.
- The executable is unsigned. Compare `(Get-FileHash .\smooth.exe -Algorithm SHA256).Hash` with the release checksum before running it.

## Credits & source

An independent fork of [Smooth 0.7.1 by fursonek and contributors](https://github.com/fursonek/smooth/tree/0b93af734ee2cc3ff02f89d10e24eb874bd22107). The original plugin runtime, JSON stream, charts, panels and clicks come from [@Alby7503's PR #341](https://github.com/fursonek/smooth/pull/341). The port and optional protocol extensions are proposed in [#2246](https://github.com/fursonek/smooth/pull/2246). Fork releases, the Python editor workflow and installation tools live on `islands`.

[Build & test](CONTRIBUTING.md) · [Architecture](docs/DESIGN.md) · [GPL-3.0](LICENSE). `motion`, `shapes` and `compose` are available under MIT or Apache 2.0. Weather data: [Open-Meteo](https://open-meteo.com), CC BY 4.0. Windows is a Microsoft trademark.
