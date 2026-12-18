# Auto Clicker

[中文](README.zh-CN.md) | [English](README.md)

A tiny borderless always-on-top Windows helper with two modes: auto-click a screen region, or **hold down an assigned key** (e.g. hold Space to keep chopping potatoes in a game). Drag its title bar to move it. No third-party packages needed.

## Features

- **Mouse-click mode**: drag to draw a selection box, click its center at a set interval. `✕ Clear region` resets it.
- Count `0` means unlimited; interval 500 ms by default, 50 ms minimum.
- **Auto-stop**: click mode has `Stop on mouse move` (cursor 10 px away). Hold mode offers **both** `Stop on any key` and `Stop on mouse move` checkboxes — enable either, both, or neither; each state is remembered independently.
- **Hold-key mode**: click `⌨ Assign key` → `Press any key…` → press a key to bind. Start and it stays held. Check `Stop on any key` to stop on any other key press (held key and hotkey excluded to avoid self-triggering), and/or `Stop on mouse move` to stop when the cursor moves; with neither checked, only the button/hotkey stops it. Keys are sent via SendInput with a real scan code, so games that read scan codes work.
- **Repeat press (for bagging)**: extra checkbox in hold mode. When on, every `repeat interval` ms it sends `key up → 60 ms release → key down`, producing a clear press edge — for actions that only fire on the press moment (e.g. press E to bag potatoes). Off means pure hold (e.g. hold Space to chop).
- **Single toggle hotkey**: Start and Stop are merged into one key (default `F8`) — press once to start, again to stop. Click `⌨ Assign hotkey` to rebind it (handy if F8 conflicts with WeChat). The hotkey and hold key are mutually exclusive; Esc is reserved.
- **Safe release**: stopping, pausing, closing the window or exiting the program all release the key.
- **Status dot**: green = running/holding, red = paused/stopped.
- **Collapse to a slim bar**: `▼` on the title bar shrinks to Start / Stop only; `▲` expands.
- **Settings persist**: hotkey, hold key, mode, count, interval and checkbox are restored on next launch from `.auto-clicker/settings.json` in your user folder (never in the repo).

## Quick start

### Mouse-click mode

1. Run `自动点击器.pyw` on Windows with Python 3 (or `pythonw 自动点击器.pyw` in a terminal).
2. Keep `Mouse click` selected, click `① 框选区域`, drag to draw a box (under 10×10 px ignored).
3. Set count and interval; `0` is unlimited.
4. Leave `Stop on mouse move` checked if you want the mouse to stop it.
5. Press the hotkey (default `F8`) or click `▶ Start` to begin; press it again or click `■ Stop` to stop.

### Hold-key mode (e.g. hold Space in a game)

1. Select `Hold key`.
2. Click `⌨ Assign key`, press your key (e.g. Space) — it shows `Key: Space`.
3. Press the hotkey (default `F8`) or click `▶ Start`; the key is held down.
4. Press the hotkey again or click `■ Stop` to release. Mouse movement does not stop it.
5. For press-edge actions like pressing E to bag potatoes, check `Repeat press (for bagging)` and tune the interval (default 300 ms). Consider unchecking `Stop on any key` so an unrelated key press in-game does not stop it.

Click `▼` on the title bar to collapse, drag the title bar to move, `✕` to quit.

## Hotkeys

Default keys below; the toggle hotkey is rebindable in the panel (hint text updates after rebinding).

| Key | Action |
| --- | --- |
| `F8` (rebindable) | Toggle: press once to start, again to stop |
| `Esc` | Cancel the current selection (fixed, cannot be rebound) |

## Files

| File | Purpose |
| --- | --- |
| `自动点击器.pyw` | Main program, double-click to run |

## Requirements

- Windows (`user32.dll`: `mouse_event`, `SetCursorPos`, `keybd_event`, `MapVirtualKeyW`, `GetAsyncKeyState`)
- Python 3 (standard library only: `ctypes`, `threading`, `time`, `atexit`, `json`, `os`, `tkinter`)

## Notes

- Click position uses absolute screen coordinates; avoid changing resolution or scaling after selecting.
- Stop-on-mouse-move only works in click mode while running; hold-key mode ignores the mouse entirely.
- Held keys use a real scan code and periodic re-press; if a particular game still ignores it (e.g. anti-cheat requiring real hardware input), that is a game-side limitation.
- If the program is force-killed in Task Manager, KEYUP may not fire and the key could stay stuck; normal closes all release it.
- Online games may treat simulated keypresses as cheating; single-player games are generally fine. Use at your own risk.
- Everything runs locally. No network access, no data collection.
