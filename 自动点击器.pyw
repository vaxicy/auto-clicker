# -*- coding: utf-8 -*-
"""
自动点击器 —— 桌面悬浮小窗（对话游戏用）
- 区域框选：点「框选区域」→ 鼠标变十字 → 拖拽画框 → 自动记录
- 点击位置：区域中心
- 次数：0 = 无限
- 间隔：默认 500ms
- 控制：开始/暂停 按钮 + F8；停止 按钮 + F9；ESC 取消框选
- 点击用 Windows API 直接发，不依赖任何第三方库
"""
import ctypes
import threading
import time
import tkinter as tk
from tkinter import messagebox

user32 = ctypes.windll.user32
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004

VK_F8 = 0x77
VK_F9 = 0x78
VK_ESC = 0x1B


def key_pressed(vk):
    return (user32.GetAsyncKeyState(vk) & 0x8000) != 0


def do_click(x, y):
    user32.SetCursorPos(int(x), int(y))
    user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
    user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)


class AutoClicker:
    def __init__(self, root):
        self.root = root
        root.title("自动点击器")
        root.geometry("270x250")
        root.attributes("-topmost", True)
        root.resizable(False, False)

        self.region = None          # (x1, y1, x2, y2)
        self.running = False
        self.count = 0
        self.lock = threading.Lock()
        self.stop_hotkey = False

        # ---- UI ----
        tk.Label(root, text="自动点击器", font=("Microsoft YaHei", 11, "bold")).pack(pady=(10, 6))

        self.btn_pick = tk.Button(root, text="① 框选区域", command=self.pick_region, width=22)
        self.btn_pick.pack()
        self.lbl_region = tk.Label(root, text="区域：未设置", fg="#888", font=("Microsoft YaHei", 9))
        self.lbl_region.pack(pady=(2, 8))

        frm = tk.Frame(root)
        frm.pack()
        tk.Label(frm, text="次数(0=无限)").grid(row=0, column=0, sticky="e", padx=(0, 4))
        self.e_limit = tk.Entry(frm, width=8)
        self.e_limit.insert(0, "0")
        self.e_limit.grid(row=0, column=1)

        tk.Label(frm, text="间隔(ms)").grid(row=1, column=0, sticky="e", padx=(0, 4), pady=6)
        self.e_delay = tk.Entry(frm, width=8)
        self.e_delay.insert(0, "500")
        self.e_delay.grid(row=1, column=1, pady=6)

        bf = tk.Frame(root)
        bf.pack(pady=(10, 4))
        self.btn_toggle = tk.Button(bf, text="▶ 开始 (F8)", command=self.toggle, width=12)
        self.btn_toggle.grid(row=0, column=0, padx=3)
        self.btn_stop = tk.Button(bf, text="■ 停止 (F9)", command=self.stop, width=12)
        self.btn_stop.grid(row=0, column=1, padx=3)

        self.lbl_status = tk.Label(root, text="待机 · 已点 0", fg="#333", font=("Microsoft YaHei", 10))
        self.lbl_status.pack(pady=(8, 2))
        tk.Label(root, text="F8 开始/暂停 · F9 停止 · ESC 取消框选", fg="#aaa",
                 font=("Microsoft YaHei", 8)).pack()

        # 监听全局热键（F8/F9）
        threading.Thread(target=self.hotkey_loop, daemon=True).start()
        self.tick_status()

    # ---------- 热键 ----------
    def hotkey_loop(self):
        f8_latch = f9_latch = False
        while not self.stop_hotkey:
            f8 = key_pressed(VK_F8)
            if f8 and not f8_latch:
                self.root.after(0, self.toggle)
            f8_latch = f8

            f9 = key_pressed(VK_F9)
            if f9 and not f9_latch:
                self.root.after(0, self.stop)
            f9_latch = f9
            time.sleep(0.05)

    # ---------- 框选 ----------
    def pick_region(self):
        self.stop()
        self.root.withdraw()
        ov = tk.Toplevel()
        ov.attributes("-fullscreen", True, "-alpha", 0.30, "-topmost", True)
        ov.configure(bg="black")
        cv = tk.Canvas(ov, highlightthickness=0, cursor="crosshair")
        cv.pack(fill="both", expand=True)
        state = {"x0": 0, "y0": 0, "rect": None}

        def down(e):
            state["x0"], state["y0"] = e.x, e.y
            state["rect"] = cv.create_rectangle(e.x, e.y, e.x, e.y, outline="red", width=2)

        def move(e):
            if state["rect"]:
                cv.coords(state["rect"], state["x0"], state["y0"], e.x, e.y)

        def up(e):
            x1, x2 = sorted((state["x0"], e.x))
            y1, y2 = sorted((state["y0"], e.y))
            ov.destroy()
            self.root.deiconify()
            if x2 - x1 > 10 and y2 - y1 > 10:
                self.region = (x1, y1, x2, y2)
                self.lbl_region.config(text="区域：(%d,%d)-(%d,%d)" % (x1, y1, x2, y2), fg="#080")
            else:
                self.lbl_region.config(text="区域：未设置（框太小）", fg="#888")

        def cancel(_=None):
            ov.destroy()
            self.root.deiconify()

        ov.bind("<Button-1>", down)
        ov.bind("<B1-Motion>", move)
        ov.bind("<ButtonRelease-1>", up)
        ov.bind("<Escape>", cancel)
        ov.focus_set()

    # ---------- 控制 ----------
    def toggle(self):
        if self.running:
            self.running = False
            self.btn_toggle.config(text="▶ 继续 (F8)")
        else:
            if not self.region:
                messagebox.showwarning("未设置区域", "请先点「① 框选区域」画一个框。")
                return
            self.running = True
            self.btn_toggle.config(text="⏸ 暂停 (F8)")
            threading.Thread(target=self.click_loop, daemon=True).start()

    def stop(self):
        self.running = False
        with self.lock:
            self.count = 0
        self.btn_toggle.config(text="▶ 开始 (F8)")

    def click_loop(self):
        while self.running:
            try:
                limit = int(self.e_limit.get() or 0)
                delay = max(50, int(self.e_delay.get() or 500))
            except ValueError:
                limit, delay = 0, 500

            with self.lock:
                if limit > 0 and self.count >= limit:
                    self.running = False
                    self.root.after(0, lambda: self.btn_toggle.config(text="▶ 开始 (F8)"))
                    break
                self.count += 1

            x1, y1, x2, y2 = self.region
            do_click((x1 + x2) // 2, (y1 + y2) // 2)
            time.sleep(delay / 1000.0)

    def tick_status(self):
        with self.lock:
            c = self.count
        try:
            limit = int(self.e_limit.get() or 0)
        except ValueError:
            limit = 0
        total = str(limit) if limit > 0 else "∞"
        state = "运行中" if self.running else "暂停/待机"
        self.lbl_status.config(text="%s · 已点 %d / %s" % (state, c, total))
        self.root.after(200, self.tick_status)


if __name__ == "__main__":
    root = tk.Tk()
    app = AutoClicker(root)
    root.mainloop()
    app.stop_hotkey = True
