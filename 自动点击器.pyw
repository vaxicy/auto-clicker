# -*- coding: utf-8 -*-
"""
自动点击器 —— 桌面悬浮工具条（对话游戏用）
- 无边框：自绘标题栏，可拖拽移动，带折叠 ▼/▲ 和关闭 ✕
- 三种模式：
  · 鼠标点击：框选区域，按间隔点中心，动鼠标可自动停
  · 按住按键：游戏式分配任意键（点按钮→按任意键），KEYDOWN 持续按住，停止释放
  · 单次点按：分配任意键，按下→按住 N 毫秒→抬起，按次数/间隔重复（适合按下沿触发的动作）
- 单一开关键：开始/停止合并成一个可分配键（默认 F8），按一下开、再按一下停
- 动鼠标自动停止：只对鼠标点击模式生效
- 配置持久化：按键/模式/次数/间隔存到用户目录 .auto-clicker/settings.json，重开自动恢复
- 按键释放：停止/暂停/关窗/异常退出都发 KEYUP，防止键卡在游戏里
- 点击用 Windows API 直接发，不依赖任何第三方库
"""
import atexit
import ctypes
import json
import os
import threading
import time
import tkinter as tk
from tkinter import messagebox

user32 = ctypes.windll.user32
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
KEYEVENTF_KEYUP = 0x0002

VK_F8 = 0x77
VK_ESC = 0x1B

MOUSE_MOVE_THRESHOLD = 10          # 鼠标离开点击中心多少像素算「用户动手了」
CONTENT_PAD = 14                   # 统一左右内边距
BTN_GAP = 10                       # 双按钮之间的列间距
WIN_W = 320                        # 展开宽度固定，高度按内容自适应
GEOM_BAR = "176x70"

# 配置存用户目录，不进仓库、不污染项目
CONFIG_DIR = os.path.join(os.environ.get('USERPROFILE') or os.path.expanduser('~'),
                          '.auto-clicker')
CONFIG_FILE = os.path.join(CONFIG_DIR, 'settings.json')
DEFAULTS = {
    'mode': 'click',
    'hold_vk': 0x20,        # 空格
    'hotkey': VK_F8,        # 开关键（开始/停止合一）
    'mouse_watch': True,        # 点击模式：动鼠标停止
    'hold_key_watch': False,    # 按住模式：按任意键停止（默认关）
    'hold_mouse_watch': False,  # 按住模式：动鼠标停止（默认关）
    'limit': '0',
    'delay': '500',
    'tap_hold_ms': '120',      # 单次点按：每次按住时长（最低 20ms）
}


def load_config():
    """读配置；任何异常都回退默认值，绝不因为这个阻塞启动。"""
    cfg = dict(DEFAULTS)
    try:
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            saved = json.load(f)
        if not isinstance(saved, dict):
            saved = {}
    except (OSError, ValueError):
        saved = {}
    for k in DEFAULTS:
        if k in saved:
            cfg[k] = saved[k]
    # 迁移旧配置：hotkey_toggle + hotkey_stop -> 单一 hotkey（保留原开始键）
    if 'hotkey' not in saved and 'hotkey_toggle' in saved:
        cfg['hotkey'] = saved['hotkey_toggle']
    # 两键互斥 + ESC 保留：冲突时回退默认
    keys = [cfg.get('hold_vk'), cfg.get('hotkey')]
    if (any(v == VK_ESC for v in keys) or len(set(keys)) != 2
            or not all(isinstance(v, int) and 1 <= v <= 254 for v in keys)):
        cfg['hold_vk'], cfg['hotkey'] = DEFAULTS['hold_vk'], DEFAULTS['hotkey']
    if cfg.get('mode') not in ('click', 'hold', 'tap'):
        cfg['mode'] = DEFAULTS['mode']
    cfg['mouse_watch'] = bool(cfg.get('mouse_watch', True))
    cfg['hold_key_watch'] = bool(cfg.get('hold_key_watch', False))
    cfg['hold_mouse_watch'] = bool(cfg.get('hold_mouse_watch', False))
    cfg['limit'] = str(cfg.get('limit', '0'))
    cfg['delay'] = str(cfg.get('delay', '500'))
    cfg['tap_hold_ms'] = str(cfg.get('tap_hold_ms', '120'))
    return cfg


def save_config(cfg):
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(CONFIG_FILE, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except OSError:
        pass

# 常用键 VK -> 友好名（捕获时显示用，未列出的显示 VK 0xXX）
VK_NAMES = {
    0x20: "空格", 0x0D: "回车", 0x09: "Tab", 0x08: "退格",
    0x10: "Shift", 0x11: "Ctrl", 0x12: "Alt", 0x14: "Caps",
    0x25: "←", 0x26: "↑", 0x27: "→", 0x28: "↓",
    0x2D: "Insert", 0x2E: "Delete", 0x24: "Home", 0x23: "End",
    0x21: "PgUp", 0x22: "PgDn",
}
for _c in range(26):
    VK_NAMES[0x41 + _c] = chr(ord('A') + _c)
for _d in range(10):
    VK_NAMES[0x30 + _d] = str(_d)
for _f in range(1, 13):
    VK_NAMES[0x70 + _f - 1] = "F%d" % _f


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


def key_pressed(vk):
    return (user32.GetAsyncKeyState(vk) & 0x8000) != 0


def vk_name(vk):
    return VK_NAMES.get(vk, "VK 0x%02X" % vk)


def get_cursor_pos():
    pt = POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y


def do_click(x, y):
    user32.SetCursorPos(int(x), int(y))
    user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
    user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)


def key_down(vk):
    # 必须带真实扫描码：很多游戏按扫描码识别按键，scan=0 会被直接忽略
    scan = user32.MapVirtualKeyW(vk, 0) & 0xFF
    user32.keybd_event(vk, scan, 0, 0)


def key_up(vk):
    scan = user32.MapVirtualKeyW(vk, 0) & 0xFF
    user32.keybd_event(vk, scan, KEYEVENTF_KEYUP, 0)


class AutoClicker:
    def __init__(self, root):
        self.root = root
        root.title("自动点击器")
        root.geometry("%dx400" % WIN_W)
        root.overrideredirect(True)            # 无系统标题栏
        root.attributes("-topmost", True)
        root.resizable(False, False)

        self.region = None          # (x1, y1, x2, y2)
        self.running = False
        self.count = 0
        self.lock = threading.Lock()
        self.stop_hotkey = False
        self.stop_reason = ""       # "mouse" 表示因鼠标移动自动停止
        self.folded = False
        self._drag_x = self._drag_y = 0

        cfg = load_config()
        self.mouse_watch = tk.BooleanVar(value=cfg['mouse_watch'])
        self.hold_key_watch = tk.BooleanVar(value=cfg['hold_key_watch'])
        self.hold_mouse_watch = tk.BooleanVar(value=cfg['hold_mouse_watch'])
        self.mode = tk.StringVar(value=cfg['mode'])   # click / hold
        self.hold_vk = cfg['hold_vk']                  # 按住键
        self.hotkey = cfg['hotkey']                    # 开关键（开始/停止）
        self.holding = False
        self.capturing = False
        self.capture_target = None                     # hold / hotkey
        atexit.register(self.release_key)

        # ---- 自绘标题栏（左右边距一致）----
        self.title_bar = tk.Frame(root, bg="#f0f0f0", height=26)
        self.title_bar.pack(fill="x")
        self.title_bar.pack_propagate(False)
        self.lbl_title = tk.Label(self.title_bar, text="自动点击器", bg="#f0f0f0",
                                  font=("Microsoft YaHei", 9, "bold"))
        self.lbl_title.pack(side="left", padx=(8, 2))
        self.dot = tk.Canvas(self.title_bar, width=10, height=10, bg="#f0f0f0",
                             highlightthickness=0)
        self.dot.pack(side="left", padx=(0, 2))
        self.dot_id = self.dot.create_oval(1, 1, 9, 9, fill="#e33", outline="")
        self.btn_fold = tk.Button(self.title_bar, text="▼", command=self.toggle_fold,
                                  width=2, font=("Microsoft YaHei", 8), bd=0)
        self.btn_fold.pack(side="right", anchor="n", padx=(0, 4), pady=(1, 0))
        self.btn_close = tk.Button(self.title_bar, text="✕", command=self.on_close,
                                   width=2, font=("Microsoft YaHei", 8), bd=0, fg="#c30")
        self.btn_close.pack(side="right", anchor="n", padx=(0, 8), pady=(1, 0))
        for w in (self.title_bar, self.lbl_title):
            w.bind("<ButtonPress-1>", self.drag_start)
            w.bind("<B1-Motion>", self.drag_move)

        # ---- 完整面板：grid 固定行序，统一左右基准 CONTENT_PAD ----
        self.full_frame = tk.Frame(root, padx=CONTENT_PAD)
        self.full_frame.pack(fill="x")
        self.full_frame.columnconfigure(0, weight=1)

        # 行 0：模式切换
        mf = tk.Frame(self.full_frame)
        mf.grid(row=0, column=0, sticky="ew", pady=(8, 2))
        tk.Radiobutton(mf, text="鼠标点击", variable=self.mode, value="click",
                       command=self.on_mode_change, font=("Microsoft YaHei", 9)).pack(side="left")
        tk.Radiobutton(mf, text="按住按键", variable=self.mode, value="hold",
                       command=self.on_mode_change, font=("Microsoft YaHei", 9)).pack(side="left")
        tk.Radiobutton(mf, text="单次点按", variable=self.mode, value="tap",
                       command=self.on_mode_change, font=("Microsoft YaHei", 9)).pack(side="left")

        # 行 1：鼠标点击模式控件
        self.click_frame = tk.Frame(self.full_frame)
        self.click_frame.grid(row=1, column=0, sticky="ew")
        self.click_frame.columnconfigure(0, weight=1)
        self.click_frame.columnconfigure(1, weight=1)
        # 双按钮等宽：用 grid 而不是 pack
        rf = tk.Frame(self.click_frame)
        rf.grid(row=0, column=0, columnspan=2, sticky="ew")
        rf.columnconfigure(0, weight=1)
        rf.columnconfigure(1, weight=1)
        self.btn_pick = tk.Button(rf, text="① 框选区域", command=self.pick_region)
        self.btn_pick.grid(row=0, column=0, sticky="ew", padx=(0, BTN_GAP // 2))
        self.btn_clear = tk.Button(rf, text="✕ 取消选框", command=self.clear_region)
        self.btn_clear.grid(row=0, column=1, sticky="ew", padx=(BTN_GAP // 2, 0))
        self.lbl_region = tk.Label(self.click_frame, text="区域：未设置", fg="#888",
                                   font=("Microsoft YaHei", 9))
        self.lbl_region.grid(row=1, column=0, columnspan=2, pady=(2, 4))
        self.chk_mouse = tk.Checkbutton(self.click_frame, text="动鼠标自动停止",
                                        variable=self.mouse_watch, command=self.persist,
                                        font=("Microsoft YaHei", 9), anchor="w")
        self.chk_mouse.grid(row=2, column=0, columnspan=2, sticky="w")
        # 次数/间隔：label 和 entry 都贴左基准，用一个子帧统一左缘
        forms = tk.Frame(self.click_frame)
        forms.grid(row=3, column=0, columnspan=2, sticky="w", pady=(2, 0))
        tk.Label(forms, text="次数(0=无限)").grid(row=0, column=0, sticky="w", padx=(0, 6))
        self.e_limit = tk.Entry(forms, width=8)
        self.e_limit.insert(0, cfg['limit'])
        self.e_limit.bind("<KeyRelease>", lambda e: self.persist())
        self.e_limit.grid(row=0, column=1, sticky="w")
        tk.Label(forms, text="间隔(ms)").grid(row=1, column=0, sticky="w", padx=(0, 6), pady=4)
        self.e_delay = tk.Entry(forms, width=8)
        self.e_delay.insert(0, cfg['delay'])
        self.e_delay.bind("<KeyRelease>", lambda e: self.persist())
        self.e_delay.grid(row=1, column=1, sticky="w", pady=4)

        # 行 1：按住按键模式控件（与 click_frame 同格，互斥显示）
        self.hold_frame = tk.Frame(self.full_frame)
        self.hold_frame.grid(row=1, column=0, sticky="ew")
        self.hold_frame.columnconfigure(1, weight=1)
        hf = tk.Frame(self.hold_frame)
        hf.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        hf.columnconfigure(0, weight=1)
        hf.columnconfigure(1, weight=1)
        self.btn_assign = tk.Button(hf, text="⌨ 分配按键", command=lambda: self.start_capture("hold"))
        self.btn_assign.grid(row=0, column=0, sticky="ew", padx=(0, BTN_GAP // 2))
        self.lbl_key = tk.Label(hf, text="按键：%s" % vk_name(self.hold_vk), fg="#080",
                                font=("Microsoft YaHei", 9), anchor="w")
        self.lbl_key.grid(row=0, column=1, sticky="w", padx=(BTN_GAP // 2, 0))
        self.chk_hold_key = tk.Checkbutton(self.hold_frame, text="按任意键自动停止",
                                           variable=self.hold_key_watch,
                                           command=self.persist,
                                           font=("Microsoft YaHei", 9), anchor="w")
        self.chk_hold_key.grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 0))
        self.chk_hold_mouse = tk.Checkbutton(self.hold_frame, text="动鼠标自动停止",
                                             variable=self.hold_mouse_watch,
                                             command=self.persist,
                                             font=("Microsoft YaHei", 9), anchor="w")
        self.chk_hold_mouse.grid(row=2, column=0, columnspan=2, sticky="w", pady=(2, 0))
        # 行 1：单次点按模式控件
        self.tap_frame = tk.Frame(self.full_frame)
        self.tap_frame.grid(row=1, column=0, sticky="ew")
        tf = tk.Frame(self.tap_frame)
        tf.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        tf.columnconfigure(0, weight=1); tf.columnconfigure(1, weight=1)
        self.btn_assign_tap = tk.Button(tf, text="⌨ 分配按键",
                                        command=lambda: self.start_capture("tap"))
        self.btn_assign_tap.grid(row=0, column=0, sticky="ew", padx=(0, BTN_GAP // 2))
        self.lbl_tap_key = tk.Label(tf, text="按键：%s" % vk_name(self.hold_vk), fg="#080",
                                    font=("Microsoft YaHei", 9), anchor="w")
        self.lbl_tap_key.grid(row=0, column=1, sticky="w", padx=(BTN_GAP // 2, 0))
        tapforms = tk.Frame(self.tap_frame)
        tapforms.grid(row=1, column=0, columnspan=2, sticky="w", pady=(6, 0))
        tk.Label(tapforms, text="次数(0=无限)").grid(row=0, column=0, sticky="w", padx=(0, 6))
        self.e_tap_limit = tk.Entry(tapforms, width=8)
        self.e_tap_limit.insert(0, cfg['limit'])
        self.e_tap_limit.bind("<KeyRelease>", lambda e: self.persist())
        self.e_tap_limit.grid(row=0, column=1, sticky="w")
        tk.Label(tapforms, text="间隔(ms)").grid(row=1, column=0, sticky="w", padx=(0, 6), pady=4)
        self.e_tap_delay = tk.Entry(tapforms, width=8)
        self.e_tap_delay.insert(0, cfg['delay'])
        self.e_tap_delay.bind("<KeyRelease>", lambda e: self.persist())
        self.e_tap_delay.grid(row=1, column=1, sticky="w", pady=4)
        tk.Label(tapforms, text="按住时长(ms)").grid(row=2, column=0, sticky="w", padx=(0, 6))
        self.e_hold_ms = tk.Entry(tapforms, width=8)
        self.e_hold_ms.insert(0, cfg['tap_hold_ms'])
        self.e_hold_ms.bind("<KeyRelease>", lambda e: self.persist())
        self.e_hold_ms.grid(row=2, column=1, sticky="w")
        tk.Label(self.tap_frame, text="每次按下→按住→抬起，最低 20ms",
                 fg="#888", font=("Microsoft YaHei", 8)).grid(
                     row=2, column=0, columnspan=2, sticky="w", pady=(4, 0))

        # 三种模式互斥显示
        for frame, key in ((self.click_frame, 'click'), (self.hold_frame, 'hold'),
                           (self.tap_frame, 'tap')):
            if cfg['mode'] != key:
                frame.grid_remove()

        # 行 5：开关键分配（与「分配按键」同款双列等宽，键名格式统一）
        hkf = tk.Frame(self.full_frame)
        hkf.grid(row=5, column=0, sticky="ew", pady=(8, 0))
        hkf.columnconfigure(0, weight=1)
        hkf.columnconfigure(1, weight=1)
        self.btn_assign_key = tk.Button(hkf, text="⌨ 分配开关键",
                                        command=lambda: self.start_capture("hotkey"))
        self.btn_assign_key.grid(row=0, column=0, sticky="ew", padx=(0, BTN_GAP // 2))
        self.lbl_hotkey = tk.Label(hkf, text="开关键：%s" % vk_name(self.hotkey), fg="#080",
                                   font=("Microsoft YaHei", 9), anchor="w")
        self.lbl_hotkey.grid(row=0, column=1, sticky="w", padx=(BTN_GAP // 2, 0))

        # 行 6：控制按钮（等宽双列）
        bf = tk.Frame(self.full_frame)
        bf.grid(row=6, column=0, sticky="ew", pady=(10, 4))
        bf.columnconfigure(0, weight=1)
        bf.columnconfigure(1, weight=1)
        self.btn_toggle = tk.Button(bf, text="▶ 开始", command=self.toggle)
        self.btn_toggle.grid(row=0, column=0, sticky="ew", padx=(0, BTN_GAP // 2))
        self.btn_stop = tk.Button(bf, text="■ 停止", command=self.stop)
        self.btn_stop.grid(row=0, column=1, sticky="ew", padx=(BTN_GAP // 2, 0))

        # 行 7：状态；行 8：提示
        self.lbl_status = tk.Label(self.full_frame, text="待机 · 已点 0", fg="#333",
                                   font=("Microsoft YaHei", 10))
        self.lbl_status.grid(row=7, column=0, sticky="ew", pady=(4, 2))
        self.lbl_hint = tk.Label(self.full_frame, fg="#aaa", font=("Microsoft YaHei", 8))
        self.lbl_hint.grid(row=8, column=0, sticky="ew", pady=(0, 6))

        # ---- 精简条 ----
        self.bar_frame = tk.Frame(root)
        sbf = tk.Frame(self.bar_frame)
        sbf.pack(pady=(6, 4))
        self.btn_toggle_bar = tk.Button(sbf, text="▶ 开始", command=self.toggle, width=8)
        self.btn_toggle_bar.grid(row=0, column=0, padx=3)
        self.btn_stop_bar = tk.Button(sbf, text="■ 停止", command=self.stop, width=8)
        self.btn_stop_bar.grid(row=0, column=1, padx=3)
        self.bar_frame.pack_forget()

        threading.Thread(target=self.hotkey_loop, daemon=True).start()
        self.refresh_buttons()          # 用恢复的热键名初始化提示文字
        self.tick_status()
        self.root.after(0, self.fit_window)

    # ---------- 配置持久化 ----------
    def current_config(self):
        return {
            'mode': self.mode.get(),
            'hold_vk': self.hold_vk,
            'hotkey': self.hotkey,
            'mouse_watch': self.mouse_watch.get(),
            'hold_key_watch': self.hold_key_watch.get(),
            'hold_mouse_watch': self.hold_mouse_watch.get(),
            'limit': self.e_limit.get() or '0',
            'delay': self.e_delay.get() or '500',
            'tap_hold_ms': self.e_hold_ms.get() or '120',
        }

    def persist(self):
        save_config(self.current_config())

    # ---------- 窗口关闭 ----------
    def on_close(self):
        self.persist()                  # 关窗前把最终状态落盘
        self.stop()
        self.root.destroy()

    # ---------- 响应式高度 ----------
    def fit_window(self):
        if self.folded:
            return
        self.root.update_idletasks()
        h = self.full_frame.winfo_reqheight() + self.title_bar.winfo_reqheight()
        self.root.geometry("%dx%d" % (WIN_W, h))

    # ---------- 模式切换 ----------
    def on_mode_change(self):
        self.stop()
        self.persist()
        for frame, key in ((self.click_frame, 'click'), (self.hold_frame, 'hold'),
                           (self.tap_frame, 'tap')):
            if self.mode.get() == key:
                frame.grid()
            else:
                frame.grid_remove()
        self.root.after(0, self.fit_window)

    # ---------- 游戏式按键捕获（hold / hotkey 两目标互斥）----------
    def start_capture(self, target):
        if self.capturing:
            return
        self.capturing = True
        self.capture_target = target
        btn = {"hold": self.btn_assign, "tap": self.btn_assign_tap,
               "hotkey": self.btn_assign_key}[target]
        btn.config(text="请按任意键…")
        threading.Thread(target=self.capture_loop, daemon=True).start()

    def reserved_vks(self):
        """分配某键时要跳过的键：ESC 保留 + 另一个已占用的键。"""
        used = {VK_ESC, self.hold_vk, self.hotkey}
        if self.capture_target in ("hold", "tap"):
            used.discard(self.hold_vk)
        else:
            used.discard(self.hotkey)
        return used

    def capture_loop(self):
        # 等所有键松开
        while self.capturing:
            if not any(key_pressed(vk) for vk in range(1, 255)):
                break
            time.sleep(0.03)
        last = set()
        while self.capturing:
            skip = self.reserved_vks()
            now = set()
            for vk in range(1, 255):
                if vk in skip:
                    continue
                if key_pressed(vk):
                    now.add(vk)
            fresh = now - last
            last = now
            if fresh:
                vk = min(fresh)
                target = self.capture_target
                if target in ("hold", "tap"):
                    self.hold_vk = vk
                else:
                    self.hotkey = vk
                self.capturing = False
                self.root.after(0, lambda t=target, v=vk: self.on_captured(t, v))
                return
            time.sleep(0.03)

    def on_captured(self, target, vk):
        name = vk_name(vk)
        if target in ("hold", "tap"):
            self.lbl_key.config(text="按键：%s" % name, fg="#080")
            self.btn_assign.config(text="⌨ 分配按键")
            self.lbl_tap_key.config(text="按键：%s" % name)
            self.btn_assign_tap.config(text="⌨ 分配按键")
        else:
            self.lbl_hotkey.config(text="开关键：%s" % name)
            self.btn_assign_key.config(text="⌨ 分配开关键")
        self.refresh_buttons()
        self.persist()
        self.root.after(0, self.fit_window)

    # ---------- 按键释放 ----------
    def release_key(self):
        if self.holding:
            try:
                key_up(self.hold_vk)
            except Exception:
                pass
            self.holding = False

    # ---------- 拖拽 / 折叠 ----------
    def drag_start(self, event):
        self._drag_x, self._drag_y = event.x, event.y

    def drag_move(self, event):
        x = self.root.winfo_x() + event.x - self._drag_x
        y = self.root.winfo_y() + event.y - self._drag_y
        self.root.geometry("+%d+%d" % (x, y))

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
            self.full_frame.pack(fill="x")
            self.btn_fold.config(text="▼")
            self.lbl_title.config(text="自动点击器")
            self.root.after(0, self.fit_window)

    # ---------- 按钮文字（热键名动态）----------
    def refresh_buttons(self):
        if self.running:
            text = "⏸ 暂停"
        elif self.stop_reason == "paused":
            text = "▶ 继续"
        else:
            text = "▶ 开始"
        self.btn_toggle.config(text=text)
        self.btn_toggle_bar.config(text=text)
        self.lbl_hint.config(text="%s 开/停 · 按钮也可控制" % vk_name(self.hotkey))

    # ---------- 热键（单一开关键 + 捕获期间防抖）----------
    def hotkey_loop(self):
        latch = False
        while not self.stop_hotkey:
            if self.capturing:
                latch = True           # 捕获时吞掉热键，避免边分配边触发
                time.sleep(0.05)
                continue
            pressed = key_pressed(self.hotkey)
            if pressed and not latch:
                self.root.after(0, self.toggle)
            latch = pressed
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
            self.release_key()
            self.stop_reason = "paused"
            self.refresh_buttons()
        else:
            if self.mode.get() == "click" and not self.region:
                messagebox.showwarning("未设置区域", "请先展开面板点「① 框选区域」画一个框。")
                return
            if self.mode.get() in ("hold", "tap") and self.capturing:
                return
            self.stop_reason = ""
            self.running = True
            self.refresh_buttons()
            if self.mode.get() == "hold":
                try:
                    self.hold_base = get_cursor_pos()   # 动鼠标停止的判定基准
                    key_down(self.hold_vk)
                    self.holding = True
                except Exception as exc:
                    self.running = False
                    messagebox.showerror("按键失败", "无法按下该键：%s" % exc)
                    return
                threading.Thread(target=self.hold_loop, daemon=True).start()
            elif self.mode.get() == "tap":
                threading.Thread(target=self.tap_loop, daemon=True).start()
            else:
                threading.Thread(target=self.click_loop, daemon=True).start()

    def stop(self, reason=""):
        self.running = False
        self.release_key()
        with self.lock:
            self.count = 0
        if reason in ("mouse", "key"):
            self.stop_reason = reason
        else:
            self.stop_reason = ""
        self.refresh_buttons()

    def tap_loop(self):
        """单次点按：按下 -> 按住 N ms -> 抬起，按次数/间隔重复。"""
        while self.running:
            try:
                limit = int(self.e_tap_limit.get() or 0)
                delay = max(50, int(self.e_tap_delay.get() or 500))
            except ValueError:
                limit, delay = 0, 500
            try:
                hold_ms = max(20, int(self.e_hold_ms.get() or 120))
            except ValueError:
                hold_ms = 20

            with self.lock:
                if limit > 0 and self.count >= limit:
                    self.running = False
                    self.root.after(0, self.refresh_buttons)
                    break
                self.count += 1

            try:
                key_down(self.hold_vk)
                self.holding = True
                time.sleep(hold_ms / 1000.0)
                key_up(self.hold_vk)
                self.holding = False
            except Exception:
                self.holding = False

            # 间隔等待，期间可响应停止；点按键本身不算「按任意键停止」
            waited = 0.0
            step = 0.02
            while waited < delay / 1000.0 and self.running:
                time.sleep(step)
                waited += step
                if self.hold_key_watch.get():
                    skip = {self.hold_vk, self.hotkey, VK_ESC}
                    if any(vk not in skip and key_pressed(vk)
                           for vk in range(1, 255)):
                        self.root.after(0, lambda: self.stop("key"))
                        return

    def hold_loop(self):
        # 每 20ms 检测「按任意键」和「动鼠标」两种停止方式 + 每 250ms 重发 KEYDOWN。
        # 按键检测必须排除按住键本身和开关键：程序自己在发它们的 KEYDOWN，
        # 算进去会刚启动就自触发停止。
        last_repress = time.monotonic()
        seen = set()
        while self.running:
            if self.hold_mouse_watch.get() and getattr(self, 'hold_base', None):
                mx, my = get_cursor_pos()
                bx, by = self.hold_base
                if abs(mx - bx) > MOUSE_MOVE_THRESHOLD or abs(my - by) > MOUSE_MOVE_THRESHOLD:
                    self.root.after(0, lambda: self.stop("mouse"))
                    return
            if self.hold_key_watch.get():
                skip = {self.hold_vk, self.hotkey, VK_ESC}
                pressed = {vk for vk in range(1, 255)
                           if vk not in skip and key_pressed(vk)}
                fresh = pressed - seen
                seen = pressed
                if fresh:
                    self.root.after(0, lambda: self.stop("key"))
                    return
            else:
                seen.clear()
            now = time.monotonic()
            if now - last_repress >= 0.25:
                last_repress = now
                try:
                    key_up(self.hold_vk)
                    key_down(self.hold_vk)
                except Exception:
                    pass
            time.sleep(0.02)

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
                    self.root.after(0, self.refresh_buttons)
                    break
                self.count += 1

            x1, y1, x2, y2 = self.region
            cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
            do_click(cx, cy)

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
        if self.running:
            if self.mode.get() == "hold":
                state = "按住中：%s" % vk_name(self.hold_vk)
            elif self.mode.get() == "tap":
                state = "点按中：%s" % vk_name(self.hold_vk)
            else:
                state = "运行中"
            color = "#080"
        elif self.stop_reason == "mouse":
            state, color = "已停止（检测到鼠标移动）", "#c30"
        elif self.stop_reason == "key":
            state, color = "已停止（检测到按键）", "#c30"
        else:
            state, color = "暂停/待机", "#333"
        self.lbl_status.config(text="%s · 已点 %d" % (state, c), fg=color)
        dot_color = "#2b2" if self.running else "#e33"
        self.dot.itemconfig(self.dot_id, fill=dot_color)
        self.root.after(200, self.tick_status)


if __name__ == "__main__":
    root = tk.Tk()
    app = AutoClicker(root)
    root.mainloop()
    app.stop_hotkey = True
