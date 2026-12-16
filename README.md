# Auto Clicker

[中文](README.zh-CN.md) | [English](README.md)

A tiny always-on-top Windows helper that clicks the center of a screen region for you. Select an area with the mouse, set the count and interval, then start it with a button or hotkey. No third-party packages needed.

## Features

- Drag to draw a selection box anywhere on screen.
- Clicks the center of the selected region.
- Set a click limit; `0` means unlimited.
- Adjustable interval: 500 ms by default, 50 ms minimum.
- Start, pause and stop from the window or with global hotkeys.
- Live status shows the current state and click count.
- Built only with Python standard library and Windows API.

## Quick start

1. Run `自动点击器.pyw` on Windows with Python 3 installed. If double-clicking does nothing, run `pythonw 自动点击器.pyw` in a terminal.
2. Click `① 框选区域` (Select region), then drag on the screen to draw a box. Boxes smaller than 10×10 pixels are ignored.
3. Set the count and interval. `0` keeps clicking until you stop it; the interval must be at least 50 ms.
4. Click `▶ 开始 (F8)` (Start) or press `F8` to begin.
5. Press `F8` to pause. Press `F9` or click `■ 停止 (F9)` to stop and reset the counter.

The window stays on top, so you can keep using other apps while it runs.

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
- Everything runs locally. No network access, no data collection.
