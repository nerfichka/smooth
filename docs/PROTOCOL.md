# Plugin protocol

Based on [@Alby7503's #341](https://github.com/fursonek/smooth/pull/341). For Python, start with the [helper](FORK.md).

Smooth Islands looks in `%LOCALAPPDATA%\Smooth Islands\plugins` or `%SMOOTH_HOME%\plugins`. A folder name uses 1–64 ASCII letters, digits, `-` or `_`. The UTF-8 `plugin.toml` is limited to 64 KiB. Example for a standalone program:

```toml
name = "Downloads"
about = "Files waiting in Downloads"
command = ["powershell.exe", "-NoProfile", "-File", "main.ps1"]
```

The program starts with this folder as its working directory. Put `main.ps1` beside the manifest:

```powershell
while ($true) {
    $n = @(Get-ChildItem "$HOME\Downloads").Count
    '{"icon":"\uE896","text":"' + $n + ' files"}'
    Start-Sleep 60
}
```

The command runs as the current user. Review plugins before enabling them. The Windows job ends member processes on disable or exit; it does not provide a security sandbox.

## Stream (default)

Write and flush one line of UTF-8 JSON per update, below 256 KiB including the newline. The host reads up to ten lines per second. Each update replaces the entire previous view:

```json
{"icon":"★","text":"3/10","compact":"3","ring":0.3,"panel":[{"title":"Add one","sub":"Goal: 10","id":"plus","chart":[0.1,0.2,0.3]}]}
```

All fields are optional. `icon` accepts emoji or Segoe Fluent Icons glyphs (12 characters). `text` has room for 40 characters and `compact` for 8 on an upright bar. `ring` takes a fraction from 0 to 1.

Up to 50 panel rows, each with `title` and `sub` (160 characters each). A `chart` shows the last 120 numbers from 0 to 1, oldest first. One point draws a bar. Use an HTTP(S) `url` to open a page or an `id` of up to 512 UTF-8 bytes to receive `{"click":"plus"}` on stdin. A click on an island with no rows sends `{"click":""}`. With `visibility = true` in the manifest, the stream receives `{"visible":true}` or `{"visible":false}` after layout and on changes.

## Snapshot

Set `refresh_seconds = 300` for five minutes between successful runs, or `0` for first display and clicks only. Positive values must be 30–86400. The host sends `{}` or a click, closes stdin and expects a single view and successful exit within 15 seconds. The last view remains visible. Hidden islands defer timed refreshes. Clicks during an active request are ignored.

## Shared process

```toml
command = ["python.exe", "-B", "-S", "main.py"]

[[islands]]
id = "cpu"
name = "CPU"
every = 1

[[islands]]
id = "ram"
name = "Memory"
every = 2
```

Declare 1–16 members, each with a unique `id` matching `[a-z0-9_]{1,32}`, a `name` and optional `every` in seconds (0–86400). Zero means display and clicks only. `refresh_seconds` and visibility events are for standalone plugins.

1. Smooth batches due, visible members: `{"update":["cpu","ram"]}`.
2. The program returns `{"seq":1,"updates":{"cpu":{"text":"15%"},"ram":{"text":"67%"}}}`. Increment `seq` to distinguish identical replies after a member is re-enabled.
3. A click sends `{"island":"cpu","click":"pause"}`. Answer with only the members that need updating. Only enabled members of that group are accepted.

The process starts when its first member is enabled, and stops when its last is disabled. Slow handlers block the group. Keep unrelated work in separate processes.

## Reload and errors

Streams and groups send stderr to `errors.txt`, truncated at each launch. Snapshots discard stderr. **Start again** retries a failed process. Enabled commands with a `main.py` argument restart on script save. **Settings → Islands → Reload plugins → Refresh** rescans manifests and restarts all enabled plugins. Use stable folder names and IDs: placements are remembered even when a folder is temporarily missing.
