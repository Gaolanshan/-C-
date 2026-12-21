# -*- coding: utf-8 -*-
"""
黄金矿工 · 简易版
------------------------------------------------------------------
纯 Python 标准库实现（tkinter + math + random），不需要安装任何第三方库。

玩法：
    · 钩子在顶部左右来回摆动，按【空格】或【↓】把钩子放下去
    · 钩子碰到矿石就自动收回，东西越重收回越慢
    · 60 秒内分数达到 400 即算通关，按【R】可以重开一局
"""

import math           # 算角度、正弦、两点距离
import random         # 随机撒矿石
import tkinter as tk  # 标准库自带的图形界面库

# ==================== 一、全局参数（调难度改这里） ====================
W, H = 900, 620                       # 画布宽、高（像素）
ORIGIN = (W // 2, 120)                # 钩子的悬挂点：画布上方正中
ROPE_MIN = 60                         # 绳子最短长度（收回到位）
ROPE_MAX = 470                        # 绳子最长长度（放到头就自动收回）
SWING_MAX = 72                        # 摆动幅度：左右各最多偏 72 度
SWING_STEP = 0.035                    # 摆动速度（每帧的角度增量系数）
OUT_STEP = 9                          # 放钩速度（像素/帧）
BACK_STEP = 9                         # 空手收回速度（像素/帧）
HOOK_R = 12                           # 钩子的碰撞半径
TIME_LIMIT = 60                       # 一局总时长（秒）
TARGET_SCORE = 400                    # 通关目标分

# 矿石配置表：名字 -> (半径, 分值, 重量, 颜色)
# 重量越大收回越慢；钻石又小又轻又值钱
KINDS = {
    "钻石":   (13, 200, 0.8, "#7FE7FF"),
    "小金块": (16,  30, 1.0, "#FFE082"),
    "中金块": (24,  60, 1.8, "#FFC107"),
    "大金块": (34, 100, 3.0, "#F0A500"),
    "石头":   (26,  15, 3.5, "#9E9E9E"),
}

# 场上要生成哪些矿石（列表里写几次就生成几个）
SPAWN_PLAN = ["大金块"] * 3 + ["中金块"] * 5 + ["小金块"] * 8 + ["石头"] * 5 + ["钻石"] * 2


# ==================== 二、随机生成矿石 ====================
def make_items():
    """在画布下半部分随机撒矿石，保证互不重叠、且都在钩子够得着的范围内"""
    items = []
    plan = SPAWN_PLAN[:]        # 复制一份，避免打乱原表
    random.shuffle(plan)        # 随机打乱生成顺序

    for name in plan:
        r, score, weight, color = KINDS[name]
        for _ in range(300):                                  # 每个矿石最多试 300 个位置
            x = random.randint(50, W - 50)
            y = random.randint(270, H - 70)
            dist = math.hypot(x - ORIGIN[0], y - ORIGIN[1])   # 到悬挂点的距离
            if dist < 300 or dist > 440:                      # 太近挡钩子，太远够不到
                continue
            if any(math.hypot(x - it["x"], y - it["y"]) < r + it["r"] + 14 for it in items):
                continue                                      # 和已有矿石重叠了
            items.append({"x": x, "y": y, "r": r, "score": score,
                          "weight": weight, "color": color, "name": name})
            break                                             # 找到合法位置就跳出重试
    return items


# ==================== 三、游戏主体 ====================
class GoldMiner:
    def __init__(self, root):
        self.root = root
        root.title("黄金矿工 · 简易版")
        root.resizable(False, False)

        # ---- 画布：所有图形都画在它上面 ----
        self.canvas = tk.Canvas(root, width=W, height=H, bg="#20303C", highlightthickness=0)
        self.canvas.pack()
        self.canvas.focus_set()                                   # 让画布能接收键盘
        self.canvas.bind("<space>", self.drop_hook)               # 空格：放钩子
        self.canvas.bind("<Down>", self.drop_hook)                # ↓：放钩子
        self.canvas.bind("<KeyPress-r>", self.restart)            # R：重开
        root.bind("<KeyPress-r>", self.restart)

        # ---- 游戏状态 ----
        self.items = make_items()        # 场上所有矿石
        self.score = 0                   # 当前分数
        self.time_left = TIME_LIMIT      # 剩余秒数
        self.angle = 0.0                 # 钩子角度（0 = 正下方，正数向右偏）
        self.swing_t = 0.0               # 摆动相位，用来算正弦摆动
        self.rope = ROPE_MIN             # 当前绳长
        self.state = "swing"             # swing 摆动 / out 伸出 / back 收回
        self.caught = None               # 已抓到的矿石（None 表示空手）
        self.over = False                # 是否已结束

        self.root.after(1000, self.tick_time)   # 启动倒计时
        self.loop()                             # 启动主循环

    # ---------- 3.1 操作 ----------
    def drop_hook(self, event=None):
        """按下放钩键：只有钩子处于摆动状态时才能放出去"""
        if not self.over and self.state == "swing":
            self.state = "out"

    def restart(self, event=None):
        """按 R 重开一局（只在结束后生效）"""
        if not self.over:
            return
        self.items = make_items()
        self.score = 0
        self.time_left = TIME_LIMIT
        self.angle = 0.0
        self.swing_t = 0.0
        self.rope = ROPE_MIN
        self.state = "swing"
        self.caught = None
        self.over = False
        self.root.after(1000, self.tick_time)

    # ---------- 3.2 工具函数 ----------
    def hook_tip(self):
        """根据当前角度和绳长，算出钩子尖端的坐标"""
        rad = math.radians(self.angle)
        return (ORIGIN[0] + math.sin(rad) * self.rope,
                ORIGIN[1] + math.cos(rad) * self.rope)

    def finish(self):
        """时间到，结束本局"""
        self.over = True

    # ---------- 3.3 逻辑更新 ----------
    def tick_time(self):
        """每秒扣一次时间"""
        if self.over:
            return
        self.time_left -= 1
        if self.time_left <= 0:
            self.time_left = 0
            self.finish()
        else:
            self.root.after(1000, self.tick_time)

    def update(self):
        """每帧更新一次游戏逻辑"""
        if self.state == "swing":
            # 用正弦函数做左右摆动：角度在 ±SWING_MAX 之间平滑往返
            self.swing_t += SWING_STEP
            self.angle = SWING_MAX * math.sin(self.swing_t)

        elif self.state == "out":
            self.rope += OUT_STEP                     # 钩子持续往外伸
            tx, ty = self.hook_tip()
            for it in self.items:                     # 检查是否碰到矿石
                if math.hypot(tx - it["x"], ty - it["y"]) < it["r"] + HOOK_R:
                    self.caught = it
                    self.items.remove(it)
                    self.state = "back"               # 抓到东西 → 开始收回
                    break
            if self.state == "out" and self.rope >= ROPE_MAX:
                self.state = "back"                   # 伸到头也没抓到 → 空手收回

        elif self.state == "back":
            # 收回速度 = 基础速度 / 重量（越重越慢）
            weight = self.caught["weight"] if self.caught else 1.0
            self.rope -= BACK_STEP / weight
            if self.rope <= ROPE_MIN:                 # 收回到位
                self.rope = ROPE_MIN
                if self.caught:                       # 有战利品就加分
                    self.score += self.caught["score"]
                    self.caught = None
                self.state = "swing"                  # 恢复摆动，准备下一次

    # ---------- 3.4 画面绘制 ----------
    def draw(self):
        c = self.canvas
        c.delete("all")                                            # 每帧清屏重绘（画面简单，够用）

        # ① 背景：上半部分是矿场地面，下半部分是土层
        c.create_rectangle(0, 0, W, 250, fill="#1B2A35", outline="")
        c.create_rectangle(0, 250, W, H, fill="#5A4028", outline="")
        c.create_line(0, 250, W, 250, fill="#7A5A35", width=4)

        # ② 地上的矿石
        for it in self.items:
            c.create_oval(it["x"] - it["r"], it["y"] - it["r"],
                          it["x"] + it["r"], it["y"] + it["r"],
                          fill=it["color"], outline="#2B2B2B", width=2)

        # ③ 悬挂点上的矿车 + 滑轮（用几个几何图形拼出来）
        ox, oy = ORIGIN
        c.create_rectangle(ox - 55, oy - 72, ox + 55, oy - 22,
                           fill="#3E6B8C", outline="#8FD0FF", width=2)
        c.create_oval(ox - 12, oy - 18, ox + 12, oy + 6,
                      fill="#F2C46B", outline="#2B2B2B")

        # ④ 绳子 + 钩子（钩身 + 两个钩爪）
        tx, ty = self.hook_tip()
        c.create_line(ox, oy, tx, ty, fill="#E8D9B5", width=3)
        c.create_oval(tx - 7, ty - 7, tx + 7, ty + 7, fill="#D9D9D9", outline="#2B2B2B")
        rad = math.radians(self.angle)
        for side in (-1, 1):
            px = tx + math.sin(rad + side * 0.6) * 16
            py = ty + math.cos(rad + side * 0.6) * 16
            c.create_line(tx, ty, px, py, fill="#D9D9D9", width=3)

        # ⑤ 抓到的矿石跟着钩子一起画
        if self.caught:
            it = self.caught
            c.create_oval(tx - it["r"], ty - it["r"], tx + it["r"], ty + it["r"],
                          fill=it["color"], outline="#2B2B2B", width=2)

        # ⑥ 状态栏：左上角分数，右上角倒计时
        c.create_text(20, 22, anchor="w", fill="#FFFFFF", font=("微软雅黑", 18, "bold"),
                      text="分数：%d / %d" % (self.score, TARGET_SCORE))
        c.create_text(W - 20, 22, anchor="e", fill="#FFD54F", font=("微软雅黑", 18, "bold"),
                      text="剩余时间：%ds" % self.time_left)

        # ⑦ 结算面板
        if self.over:
            win = self.score >= TARGET_SCORE
            c.create_rectangle(W / 2 - 240, H / 2 - 95, W / 2 + 240, H / 2 + 95,
                               fill="#000000", outline="#FFD54F", width=3)
            c.create_text(W / 2, H / 2 - 45, fill="#FFD54F", font=("微软雅黑", 26, "bold"),
                          text="通关成功！" if win else "时间到，再接再厉！")
            c.create_text(W / 2, H / 2 + 8, fill="#FFFFFF", font=("微软雅黑", 16),
                          text="最终得分：%d" % self.score)
            c.create_text(W / 2, H / 2 + 52, fill="#AAAAAA", font=("微软雅黑", 12),
                          text="按 R 重新开始")

    # ---------- 3.5 主循环 ----------
    def loop(self):
        """约 60 帧/秒：更新逻辑 → 重绘 → 排下一帧"""
        if not self.over:
            self.update()
        self.draw()
        self.root.after(16, self.loop)


# ==================== 四、程序入口 ====================
if __name__ == "__main__":
    root = tk.Tk()          # 创建主窗口
    GoldMiner(root)         # 实例化游戏
    root.mainloop()         # 进入事件循环（窗口保持显示）