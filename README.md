# Auto Clicker

[中文](README.zh-CN.md) | [English](README.md)

A tiny borderless always-on-top Windows helper that clicks the center of a screen region for you. Drag its title bar to move it anywhere. Select an area with the mouse, set the count and interval, then start it with a button or hotkey. Can't reach the stop button in time? Just move the mouse and it stops itself. No third-party packages needed.

## Features

- Drag to draw a selection box anywhere on screen; hit `✕ Clear region` to discard and reselect.
- Clicks the center of the selected region.
- Set a click limit; `0` means unlimited.
- Adjustable interval: 500 ms by default, 50 ms minimum.
- **Stop on mouse move**: on by default. While running, move the cursor more than 10 px away from the click point and it stops and resets at once; the status bar says why. Uncheck it to disable.
- **Borderless floating window**: no system title bar; drag the grey bar at the top to move it, click `✕` to quit, always on top.
- **Status dot**: a small dot next to the title — green means it is clicking, red means paused/stopped (including a mouse-triggered stop).
- **Collapse to a slim bar**: click `▼` on the title bar to shrink the panel to a thin strip with just Start / Stop; read the title dot for status. Click `▲` to expand back.
- Start, pause and stop from the window or with global hotkeys.
- Both the full panel and the slim bar show live state and click count; their buttons stay in sync.
- Built only with Python standard library and Windows API.

## Quick start

1. Run `自动点击器.pyw` on Windows with Python 3 installed. If double-clicking does nothing, run `pythonw 自动点击器.pyw` in a terminal.
2. Click `① 框选区域` (Select region), then drag on the screen to draw a box. Boxes smaller than 10×10 pixels are ignored. Picked wrong? Click `✕ Clear region` to start over.
3. Set the count and interval. `0` keeps clicking until you stop it; the interval must be at least 50 ms.
4. Leave `Stop on mouse move` checked if you want the mouse to stop it; uncheck it to require a manual stop.
5. Click `▶ 开始 (F8)` (Start) or press `F8` to begin.
6. To stop, move the cursor more than 10 px away from the click point — or press `F9`, click `■ 停止 (F9)`, or press `F8` to pause.
7. If the panel blocks your view, click `▼` on the title bar to collapse it into a slim bar with just Start / Stop; the title dot shows whether it is running. Click `▲` to expand when you need to change settings.
8. Drag the top bar to move the window anywhere; click `✕` to quit.

The window stays on top, so you can keep using other apps while it runs. Stop-on-mouse-move is only active while running; moving the mouse while paused or idle does nothing. In collapsed mode, selecting a region prompts you to expand first.

## Hotkeys

| Key | Action |
| --- | --- |
| `F8` | Start / pause |
| `F9` | Stop and reset the counter |
| `Esc` | Cancel the current selection |

## Files

| File | Purpose |
| --- | --- |
| `自动点击器.pyw` | Main program, double-click to run |

## Requirements

- Windows (uses `user32.dll` `mouse_event` / `SetCursorPos`)
- Python 3 (standard library only: `ctypes`, `threading`, `time`, `tkinter`)

## Notes

- Click position uses absolute screen coordinates. Avoid changing display resolution or scaling after selecting the region.
- Hotkeys are global while the tool is running.
- Stop-on-mouse-move measures against the click center: the program moves the cursor back to the center on every click, so only a manual move of more than 10 px counts — the normal clicking loop never triggers it.
- Toggling the checkbox takes effect immediately, even mid-run.
- Everything runs locally. No network access, no data collection.
