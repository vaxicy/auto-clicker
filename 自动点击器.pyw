# -*- coding: utf-8 -*-
"""
自动点击器 —— 桌面悬浮工具条（对话游戏用）
- 无边框：自绘标题栏，可拖拽移动，带折叠 ▼/▲ 和关闭 ✕
- 区域框选：点「框选区域」→ 鼠标变十字 → 拖拽画框 → 自动记录
- 点击位置：区域中心；次数 0 = 无限；间隔默认 500ms
- 控制：开始/暂停 按钮 + F8；停止 按钮 + F9；ESC 取消框选
- 动鼠标自动停止：勾选后，鼠标被挪离点击中心超过 10px 就自动停（默认开）
- 取消选框：一键清空已选区域
- 折叠：收成只剩开始/停止的精简条，不挡游戏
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

MOUSE_MOVE_THRESHOLD = 10          # 鼠标离开点击中心多少像素算「用户动手了」

GEOM_FULL = "280x302"
GEOM_BAR = "176x70"


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


def key_pressed(vk):
    return (user32.GetAsyncKeyState(vk) & 0x8000) != 0


def get_cursor_pos():
    pt = POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y


def do_click(x, y):
    user32.SetCursorPos(int(x), int(y))
    user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
    user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)


class AutoClicker:
    def __init__(self, root):
        self.root = root
        root.title("自动点击器")
        root.geometry(GEOM_FULL)
        root.overrideredirect(True)            # 无系统标题栏
        root.attributes("-topmost", True)
        root.resizable(False, False)

        self.region = None          # (x1, y1, x2, y2)
        self.running = False
        self.count = 0
        self.lock = threading.Lock()
        self.stop_hotkey = False
        self.stop_reason = ""       # "mouse" 表示因鼠标移动自动停止
        self.mouse_watch = tk.BooleanVar(value=True)   # 动鼠标自动停止，默认开
        self.folded = False
        self._drag_x = self._drag_y = 0

        # ---- 自绘标题栏（拖拽 / 折叠 / 关闭）----
        self.title_bar = tk.Frame(root, bg="#f0f0f0", height=26)
        self.title_bar.pack(fill="x")
        self.title_bar.pack_propagate(False)
        self.lbl_title = tk.Label(self.title_bar, text="自动点击器", bg="#f0f0f0",
                                  font=("Microsoft YaHei", 9, "bold"))
        self.lbl_title.pack(side="left", padx=(8, 2))
        # 状态圆点：绿=运行中，红=暂停/停止（含鼠标触发）
        self.dot = tk.Canvas(self.title_bar, width=10, height=10, bg="#f0f0f0",
                             highlightthickness=0)
        self.dot.pack(side="left", padx=(0, 2))
        self.dot_id = self.dot.create_oval(1, 1, 9, 9, fill="#e33", outline="")
        self.btn_fold = tk.Button(self.title_bar, text="▼", command=self.toggle_fold,
                                  width=2, font=("Microsoft YaHei", 8), bd=0)
        self.btn_fold.pack(side="right", anchor="n", padx=2, pady=(1, 0))
        self.btn_close = tk.Button(self.title_bar, text="✕", command=root.destroy,
                                   width=2, font=("Microsoft YaHei", 8), bd=0, fg="#c30")
        self.btn_close.pack(side="right", anchor="n", padx=(2, 4), pady=(1, 0))
        for w in (self.title_bar, self.lbl_title):
            w.bind("<ButtonPress-1>", self.drag_start)
            w.bind("<B1-Motion>", self.drag_move)

        # ---- 完整面板 ----
        self.full_frame = tk.Frame(root)
        self.full_frame.pack()

        rf = tk.Frame(self.full_frame)
        rf.pack(pady=(8, 0))
        self.btn_pick = tk.Button(rf, text="① 框选区域", command=self.pick_region, width=11)
        self.btn_pick.grid(row=0, column=0, padx=(0, 3))
        self.btn_clear = tk.Button(rf, text="✕ 取消选框", command=self.clear_region, width=11)
        self.btn_clear.grid(row=0, column=1, padx=(3, 0))
        self.lbl_region = tk.Label(self.full_frame, text="区域：未设置", fg="#888",
                                   font=("Microsoft YaHei", 9))
        self.lbl_region.pack(pady=(2, 6))

        tk.Checkbutton(self.full_frame, text="动鼠标自动停止", variable=self.mouse_watch,
                       font=("Microsoft YaHei", 9), anchor="w").pack(fill="x", padx=48)

        frm = tk.Frame(self.full_frame)
        frm.pack()
        tk.Label(frm, text="次数(0=无限)").grid(row=0, column=0, sticky="e", padx=(0, 4))
        self.e_limit = tk.Entry(frm, width=8)
        self.e_limit.insert(0, "0")
        self.e_limit.grid(row=0, column=1)

        tk.Label(frm, text="间隔(ms)").grid(row=1, column=0, sticky="e", padx=(0, 4), pady=6)
        self.e_delay = tk.Entry(frm, width=8)
        self.e_delay.insert(0, "500")
        self.e_delay.grid(row=1, column=1, pady=6)

        bf = tk.Frame(self.full_frame)
        bf.pack(pady=(8, 4))
        self.btn_toggle = tk.Button(bf, text="▶ 开始 (F8)", command=self.toggle, width=12)
        self.btn_toggle.grid(row=0, column=0, padx=3)
        self.btn_stop = tk.Button(bf, text="■ 停止 (F9)", command=self.stop, width=12)
        self.btn_stop.grid(row=0, column=1, padx=3)

        self.lbl_status = tk.Label(self.full_frame, text="待机 · 已点 0", fg="#333",
                                   font=("Microsoft YaHei", 10))
        self.lbl_status.pack(pady=(4, 2))
        tk.Label(self.full_frame, text="F8 开始/暂停 · F9 停止 · 移动鼠标自动停", fg="#aaa",
                 font=("Microsoft YaHei", 8)).pack()

        # ---- 精简条（折叠后显示：只有开始/停止，状态看标题栏圆点）----
        self.bar_frame = tk.Frame(root)
        sbf = tk.Frame(self.bar_frame)
        sbf.pack(pady=(6, 4))
        self.btn_toggle_bar = tk.Button(sbf, text="▶ 开始", command=self.toggle, width=8)
        self.btn_toggle_bar.grid(row=0, column=0, padx=3)
        self.btn_stop_bar = tk.Button(sbf, text="■ 停止", command=self.stop, width=8)
        self.btn_stop_bar.grid(row=0, column=1, padx=3)
        self.bar_frame.pack_forget()   # 默认展开

        # 监听全局热键（F8/F9）
        threading.Thread(target=self.hotkey_loop, daemon=True).start()
        self.tick_status()

    # ---------- 拖拽 ----------
    def drag_start(self, event):
        self._drag_x, self._drag_y = event.x, event.y

    def drag_move(self, event):
        x = self.root.winfo_x() + event.x - self._drag_x
        y = self.root.winfo_y() + event.y - self._drag_y
        self.root.geometry("+%d+%d" % (x, y))

    # ---------- 折叠 ----------
    def toggle_fold(self):
        self.folded = not self.folded
        if self.folded:
            self.full_frame.pack_forget()
            self.bar_frame.pack()
            self.btn_fold.config(text="▲")
            self.lbl_title.config(text="点击器")
            self.root.geometry(GEOM_BAR)
        else:
            self.bar_frame.pack_forget()
            self.full_frame.pack()
            self.btn_fold.config(text="▼")
            self.lbl_title.config(text="自动点击器")
            self.root.geometry(GEOM_FULL)

    def sync_toggle_text(self, text):
        """完整面板和精简条的开始按钮共用一套状态，精简条去掉 (F8) 后缀。"""
        self.btn_toggle.config(text=text)
        self.btn_toggle_bar.config(text=text.replace(" (F8)", ""))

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

    def clear_region(self):
        self.stop()
        self.region = None
        self.lbl_region.config(text="区域：未设置（已取消）", fg="#888")

    # ---------- 控制 ----------
    def toggle(self):
        if self.running:
            self.running = False
            self.sync_toggle_text("▶ 继续 (F8)")
        else:
            if not self.region:
                messagebox.showwarning("未设置区域", "请先展开面板点「① 框选区域」画一个框。")
                return
            self.stop_reason = ""
            self.running = True
            self.sync_toggle_text("⏸ 暂停 (F8)")
            threading.Thread(target=self.click_loop, daemon=True).start()

    def stop(self, reason=""):
        self.running = False
        self.stop_reason = reason
        with self.lock:
            self.count = 0
        self.sync_toggle_text("▶ 开始 (F8)")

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
                    self.root.after(0, lambda: self.sync_toggle_text("▶ 开始 (F8)"))
                    break
                self.count += 1

            x1, y1, x2, y2 = self.region
            cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
            do_click(cx, cy)

            # 在间隔里分段睡眠，顺便盯着鼠标有没有被挪离点击中心
            waited = 0.0
            step = 0.02
            while waited < delay / 1000.0 and self.running:
                time.sleep(step)
                waited += step
                if not self.mouse_watch.get():
                    continue
                mx, my = get_cursor_pos()
                if abs(mx - cx) > MOUSE_MOVE_THRESHOLD or abs(my - cy) > MOUSE_MOVE_THRESHOLD:
                    self.root.after(0, lambda: self.stop("mouse"))
                    return

    def tick_status(self):
        with self.lock:
            c = self.count
        try:
            limit = int(self.e_limit.get() or 0)
        except ValueError:
            limit = 0
        total = str(limit) if limit > 0 else "∞"
        if self.running:
            state, color = "运行中", "#080"
        elif self.stop_reason == "mouse":
            state, color = "已停止（检测到鼠标移动）", "#c30"
        else:
            state, color = "暂停/待机", "#333"
        self.lbl_status.config(text="%s · 已点 %d / %s" % (state, c, total), fg=color)

        # 标题栏圆点：运行绿、暂停/停止红（含鼠标触发的停止）
        dot_color = "#2b2" if self.running else "#e33"
        self.dot.itemconfig(self.dot_id, fill=dot_color)
        self.root.after(200, self.tick_status)


if __name__ == "__main__":
    root = tk.Tk()
    app = AutoClicker(root)
    root.mainloop()
    app.stop_hotkey = True
