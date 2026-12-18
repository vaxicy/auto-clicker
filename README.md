# Auto Clicker

[中文](README.zh-CN.md) | [English](README.md)

A tiny borderless always-on-top Windows helper with two modes: auto-click a screen region, or **hold down an assigned key** (e.g. hold Space to keep chopping potatoes in a game). Drag its title bar to move it. No third-party packages needed.

## Features

- **Mouse-click mode**: drag to draw a selection box anywhere, then click its center at a set interval. `✕ Clear region` discards and reselects.
- Set a click limit; `0` means unlimited. Interval: 500 ms by default, 50 ms minimum.
- **Stop on mouse move**: on by default in click mode. Move the cursor more than 10 px from the click point and it stops and resets at once; the status bar says why. Uncheck to disable.
- **Assignable hotkeys**: both the Start/Pause key and the Stop key can be rebound (default F8/F9). Click `⌨ Start key` / `⌨ Stop key`, press any key, and the buttons plus hint text update instantly — so if F8 conflicts with WeChat you can move it. Start key, Stop key and hold key are mutually exclusive; Esc is reserved.
- **Hold-key mode**: game-style key binding — click `⌨ Assign key`, the button turns into `Press any key…`, press the key you want and it binds instantly. Start, and that key is **held down continuously** until you stop. Mouse movement has no effect on it.
- **Safe release**: stopping, pausing, closing the window or exiting the program all release the key, so it never gets stuck in the game.
- **Status dot**: green = running/holding, red = paused/stopped.
- **Collapse to a slim bar**: click `▼` on the title bar to shrink to just Start / Stop; read the title dot for status. Click `▲` to expand.
- **Responsive layout**: switching modes keeps control order fixed, and the window height auto-fits its content with no empty space.
- **Settings persist**: assigned hotkeys, mode, count, interval and the stop-on-mouse-move checkbox are restored on next launch. Stored in `.auto-clicker/settings.json` under your user folder, never in the repo.
- Buttons and global hotkeys control start, pause and stop.

## Quick start

### Mouse-click mode

1. Run `自动点击器.pyw` on Windows with Python 3 installed. If double-clicking does nothing, run `pythonw 自动点击器.pyw` in a terminal.
2. Keep `Mouse click` selected, click `① 框选区域` (Select region), then drag to draw a box. Boxes under 10×10 px are ignored. Picked wrong? Click `✕ Clear region`.
3. Set the count and interval. `0` keeps clicking; minimum interval 50 ms.
4. Leave `Stop on mouse move` checked if you want the mouse to stop it.
5. Click `▶ 开始 (F8)` or press `F8` to begin.
6. Move the cursor 10 px away to auto-stop — or press `F9`, click `■ Stop`, or press `F8` to pause.

### Hold-key mode (e.g. hold Space in a game)

1. Select `Hold key`.
2. Click `⌨ Assign key`; it changes to `Press any key…`. Press your key (e.g. Space) — it binds and shows `Key: Space`.
3. Click `▶ 开始 (F8)` and the key is held down continuously.
4. Press `F9` or click `■ Stop` to release it instantly. Moving the mouse does not stop it.

If the panel blocks your view, click `▼` to collapse it; drag the title bar to move, click `✕` to quit.

## Hotkeys

Default keys below; both Start/Pause and Stop are rebindable in the panel (labels update after rebinding).

| Key | Action |
| --- | --- |
| `F8` (rebindable) | Start / pause (pause releases the held key; resume presses it again) |
| `F9` (rebindable) | Stop and reset (releases the held key) |
| `Esc` | Cancel the current selection (fixed, cannot be rebound) |

## Files

| File | Purpose |
| --- | --- |
| `自动点击器.pyw` | Main program, double-click to run |

## Requirements

- Windows (uses `user32.dll`: `mouse_event`, `SetCursorPos`, `keybd_event`, `GetAsyncKeyState`)
- Python 3 (standard library only: `ctypes`, `threading`, `time`, `atexit`, `tkinter`)

## Notes

- Click position uses absolute screen coordinates. Avoid changing display resolution or scaling after selecting the region.
- Stop-on-mouse-move is only active in mouse-click mode while running; hold-key mode ignores the mouse entirely.
- The check is against the click center: the program moves the cursor back to center on every click, so only a manual move over 10 px counts.
- Toggling the checkbox takes effect immediately; changing mode always stops and releases the key first.
- If the program is force-killed via Task Manager, the KEYUP may not fire and the key could stay stuck in the extreme case; normal closes all release it.
- Online games may treat simulated keypresses as cheating; single-player games are generally fine. Use at your own risk.
- Everything runs locally. No network access, no data collection.
