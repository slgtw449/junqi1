import tkinter as tk
import math
from tkinter import messagebox
from config.constants import PLAYER_RED, PLAYER_BLUE

# ==================== 样式配置 ====================
# 界面配色
COLOR_BG = "#F5F5F5"            # 窗口背景
COLOR_BOARD_BG = "#DEB887"      # 棋盘木纹
COLOR_BOARD_BORDER = "#8B4513"  # 棋盘边框
COLOR_SIDEBAR_BG = "#E0E0E0"    # 侧边栏背景
COLOR_SELECT = "#00E676"        # 选中框

# 线条与地形配色
COLOR_LINE = "#5D4037"          # 普通路径
COLOR_RAILWAY_BG = "#3E2723"    # 铁路底色
COLOR_RAILWAY_DASH = "#BCAAA4"  # 铁路枕木
COLOR_TEXT_BG = "#8D6E63"       # 地形文字色

# 棋子配色 (3D风格)
COLOR_RED_MAIN = "#C62828"
COLOR_RED_LIGHT = "#EF5350"
COLOR_RED_DARK = "#B71C1C"

COLOR_BLUE_MAIN = "#1565C0"
COLOR_BLUE_LIGHT = "#42A5F5"
COLOR_BLUE_DARK = "#0D47A1"

# 尺寸配置
CELL_WIDTH = 90
CELL_HEIGHT = 58
RIVER_GAP = 60
SIDEBAR_WIDTH = 220
NODE_W = 46       # 兵站节点宽
NODE_H = 28       # 兵站节点高
CAMP_RADIUS = 21  # 行营半径

BOARD_COLS = 5
BOARD_ROWS = 12

# 字体配置
FONT_LABEL = ("Microsoft YaHei", 9)
FONT_RIVER = ("KaiTi", 24, "bold")
FONT_PIECE = ("SimHei", 13, "bold")

# 游戏状态
STATE_SETUP = "setup"
STATE_PLAY = "play"

class GameGUI:
    def __init__(self, board, referee, ai_player=None):
        self.board = board
        self.referee = referee
        self.ai_player = ai_player
        
        self.game_state = STATE_SETUP
        self.current_player = "red"
        
        # 【修复点】初始化游戏结束状态，防止 AttributeError
        self.game_over = False
        
        # 布阵阶段：当前正在配置哪一方 (默认为红)
        self.setup_player = PLAYER_RED 
        
        self.selected_board_pos = None
        self.selected_sidebar_type = None

        self.root = tk.Tk()
        self.root.title("军棋 - 上帝模式 (全明牌)")
        self.root.resizable(False, False)
        
        self.board_w = BOARD_COLS * CELL_WIDTH
        self.board_h = BOARD_ROWS * CELL_HEIGHT + RIVER_GAP
        self.canvas_w = self.board_w + SIDEBAR_WIDTH
        self.canvas_h = self.board_h
        
        self._center_window()

        # --- 顶部按钮栏 ---
        self.toolbar = tk.Frame(self.root, bg="#ECEFF1", pady=5)
        self.toolbar.pack(fill="x", side=tk.TOP)
        
        # 左侧：切换配置方
        tk.Label(self.toolbar, text="当前配置:", bg="#ECEFF1").pack(side=tk.LEFT, padx=5)
        self.btn_set_red = tk.Button(self.toolbar, text="🔴 配置红方", command=lambda: self._switch_setup(PLAYER_RED), bg="#FFCDD2", relief="sunken")
        self.btn_set_red.pack(side=tk.LEFT, padx=2)
        self.btn_set_blue = tk.Button(self.toolbar, text="🔵 配置蓝方", command=lambda: self._switch_setup(PLAYER_BLUE), bg="#BBDEFB", relief="raised")
        self.btn_set_blue.pack(side=tk.LEFT, padx=2)

        # 中间：自动化按钮
        tk.Frame(self.toolbar, width=30, bg="#ECEFF1").pack(side=tk.LEFT) # Spacer
        self.btn_auto = tk.Button(self.toolbar, text="🎲 随机填满", command=self._auto_fill, bg="#FFCC80")
        self.btn_auto.pack(side=tk.LEFT, padx=5)
        self.btn_clear = tk.Button(self.toolbar, text="🗑️ 清空当前", command=self._clear_current, bg="#FFAB91")
        self.btn_clear.pack(side=tk.LEFT, padx=5)

        # 右侧：开始
        self.btn_start = tk.Button(self.toolbar, text="⚔️ 开始战斗", command=self._start_battle, bg="#81C784", font=("bold", 10))
        self.btn_start.pack(side=tk.RIGHT, padx=20)

        # 主画布
        self.canvas = tk.Canvas(self.root, width=self.canvas_w, height=self.canvas_h, bg=COLOR_BG, highlightthickness=0)
        self.canvas.pack()

        self.status_var = tk.StringVar(value="布阵阶段：请配置双方阵型")
        self.status_bar = tk.Label(self.root, textvariable=self.status_var, bg="#37474F", fg="white", pady=5)
        self.status_bar.pack(fill="x", side=tk.BOTTOM)

        self.canvas.bind("<Button-1>", self._on_click)
        self.redraw()

    def run(self):
        self.root.mainloop()

    # ==================== 逻辑控制 ====================
    
    def _switch_setup(self, player):
        """切换正在配置的玩家"""
        if self.game_state != STATE_SETUP: return
        self.setup_player = player
        
        # 按钮样式联动
        if player == PLAYER_RED:
            self.btn_set_red.config(relief="sunken", bg="#E57373") # 深红高亮
            self.btn_set_blue.config(relief="raised", bg="#BBDEFB")
            self.status_var.set("正在配置【红方】(下方区域)")
        else:
            self.btn_set_red.config(relief="raised", bg="#FFCDD2")
            self.btn_set_blue.config(relief="sunken", bg="#64B5F6") # 深蓝高亮
            self.status_var.set("正在配置【蓝方】(上方区域)")
            
        # 清除选中状态
        self.selected_board_pos = None
        self.selected_sidebar_type = None
        self.redraw()

    def _auto_fill(self):
        if self.game_state == STATE_SETUP:
            self.board.auto_fill(self.setup_player)
            self.redraw()

    def _clear_current(self):
        if self.game_state == STATE_SETUP:
            self.board.clear_pieces(self.setup_player)
            self.selected_sidebar_type = None
            self.redraw()

    def _start_battle(self):
        if self.game_state != STATE_SETUP: return
        
        # 1. 校验双方
        err_red = self.board.validate_setup(PLAYER_RED)
        if err_red:
            messagebox.showerror("红方布阵错误", err_red)
            return
        
        err_blue = self.board.validate_setup(PLAYER_BLUE)
        if err_blue:
            messagebox.showerror("蓝方布阵错误", err_blue)
            return

        # 2. 开始
        self.game_state = STATE_PLAY
        self.current_player = "red"
        self.game_over = False # 确保开始时重置
        self.selected_board_pos = None
        self.selected_sidebar_type = None
        
        # 禁用布阵UI
        for btn in [self.btn_set_red, self.btn_set_blue, self.btn_auto, self.btn_clear]:
            btn.config(state="disabled")
        self.btn_start.config(text="战斗进行中...", state="disabled", bg="#B0BEC5")
        
        self.status_var.set("战斗开始！红方先行")
        self.redraw()

    # ==================== 点击交互 ====================
    
    def _on_click(self, event):
        x, y = event.x, event.y
        if x < self.board_w:
            self._handle_board_click(x, y)
        else:
            self._handle_sidebar_click(x, y)

    def _handle_sidebar_click(self, x, y):
        if self.game_state != STATE_SETUP: return
        
        # 获取当前配置方的库存
        inventory = self.board.get_inventory(self.setup_player)
        types = ["司令", "军长", "师长", "旅长", "团长", "营长", "连长", "排长", "工兵", "地雷", "炸弹", "军旗"]
        
        start_y = 60
        item_h = 40
        
        for i, t in enumerate(types):
            item_y = start_y + i * item_h
            if item_y - 15 < y < item_y + 15:
                count = inventory.get(t, 0)
                if count > 0:
                    self.selected_sidebar_type = t
                    self.selected_board_pos = None
                    p_name = "红方" if self.setup_player == PLAYER_RED else "蓝方"
                    self.status_var.set(f"已拿取 {p_name} [{t}]")
                    self.redraw()
                    return

    def _handle_board_click(self, x, y):
        row, col = self._get_row_col_from_xy(x, y)
        if row is None: return
        chess = self.board.get_chessman(row, col)

        # -------------------- 布阵阶段 --------------------
        if self.game_state == STATE_SETUP:
            # 1. 区域限制检查
            is_red_zone = (row >= 6)
            is_target_red = (self.setup_player == PLAYER_RED)
            
            if is_target_red and not is_red_zone:
                self.status_var.set("红方只能布置在下半区(6-11行)")
                return
            if not is_target_red and is_red_zone:
                self.status_var.set("蓝方只能布置在上半区(0-5行)")
                return

            # A. 放置新棋子
            if self.selected_sidebar_type:
                if not chess:
                    if (row, col) in self.board.camps:
                        self.status_var.set("行营不能布子")
                    else:
                        self.board.add_chessman(row, col, self.selected_sidebar_type, self.setup_player)
                        # 检查库存
                        if self.board.get_inventory(self.setup_player)[self.selected_sidebar_type] <= 0:
                            self.selected_sidebar_type = None
                        self.redraw()
                else:
                    self.status_var.set("此处已有棋子")
                return
            
            # B. 操作盘面棋子
            if chess:
                # 只能操作当前配置方的棋子
                if chess.player != self.setup_player:
                    self.status_var.set("不能操作对方棋子")
                    return
                
                # 回收
                if self.selected_board_pos == (row, col):
                    self.board.remove_chessman(row, col)
                    self.selected_board_pos = None
                    self.redraw()
                    return
                
                # 选中
                self.selected_board_pos = (row, col)
                self.redraw()
                return

            # C. 移动盘面棋子
            if not chess and self.selected_board_pos:
                if (row, col) in self.board.camps:
                    self.status_var.set("行营不能布子")
                    return
                
                sr, sc = self.selected_board_pos
                p = self.board.remove_chessman(sr, sc)
                self.board.add_chessman(row, col, p.chess_type, self.setup_player)
                self.selected_board_pos = None
                self.redraw()
                return

        # -------------------- 对战阶段 --------------------
        elif self.game_state == STATE_PLAY:
            if self.current_player != "red": return

            if not self.selected_board_pos:
                if chess and chess.player == "red":
                    self.selected_board_pos = (row, col)
                    self.redraw()
                return

            start_r, start_c = self.selected_board_pos
            if (start_r, start_c) == (row, col):
                self.selected_board_pos = None; self.redraw(); return
            
            if chess and chess.player == "red":
                self.selected_board_pos = (row, col); self.redraw(); return

            if self.referee.execute_move(self.board, start_r, start_c, row, col):
                self.selected_board_pos = None
                self.redraw()
                if self.referee.check_win(self.board, "red"): self._game_over("red"); return
                
                self.current_player = "blue"
                self.status_var.set("AI 思考中...")
                self.root.update()
                self.root.after(100, self._ai_turn)

    # ==================== AI与结束 ====================
    def _ai_turn(self):
        # 【修复验证】现在这里能访问到 self.game_over 了
        if self.game_over: return
        
        move = self.ai_player.get_move(self.board)
        if move:
            self.referee.execute_move(self.board, *move)
            self.redraw()
            if self.referee.check_win(self.board, "blue"): self._game_over("blue")
        else:
            self._game_over("red")
        
        self.current_player = "red"
        self.status_var.set("红方回合")

    def _game_over(self, winner):
        self.game_over = True
        msg = "红方胜利" if winner == "red" else "蓝方胜利"
        messagebox.showinfo("结束", msg)

    # ==================== 核心绘图引擎 ====================
    
    def redraw(self):
        self.canvas.delete("all")
        self._draw_board_area()
        self._draw_sidebar()

    def _draw_board_area(self):
        # 1. 棋盘底色与边框
        pad = 8
        self.canvas.create_rectangle(0, 0, self.board_w, self.canvas_h, fill=COLOR_BOARD_BG, outline="")
        self.canvas.create_rectangle(pad, pad, self.board_w-pad, self.canvas_h-pad, outline=COLOR_BOARD_BORDER, width=4)

        # 2. 绘制路线
        self._draw_routes()

        # 3. 绘制地点 (行营、大本营)
        self._draw_locations()

        # 4. 绘制棋子
        for r in range(BOARD_ROWS):
            for c in range(BOARD_COLS):
                chess = self.board.get_chessman(r, c)
                if chess and chess.is_alive:
                    self._draw_piece(r, c, chess)
        
        # 5. 选中框 (瞄准镜样式)
        if self.selected_board_pos:
            r, c = self.selected_board_pos
            x, y = self._get_canvas_xy(r, c)
            w, h = CELL_WIDTH * 0.85, CELL_HEIGHT * 0.65
            x1, y1 = x - w/2 - 4, y - h/2 - 4
            w_box, h_box = w + 8, h + 8
            L, LW = 15, 3
            COL = COLOR_SELECT
            
            # 左上
            self.canvas.create_line(x1, y1, x1+L, y1, fill=COL, width=LW)
            self.canvas.create_line(x1, y1, x1, y1+L, fill=COL, width=LW)
            # 右上
            self.canvas.create_line(x1+w_box, y1, x1+w_box-L, y1, fill=COL, width=LW)
            self.canvas.create_line(x1+w_box, y1, x1+w_box, y1+L, fill=COL, width=LW)
            # 左下
            self.canvas.create_line(x1, y1+h_box, x1+L, y1+h_box, fill=COL, width=LW)
            self.canvas.create_line(x1, y1+h_box, x1, y1+h_box-L, fill=COL, width=LW)
            # 右下
            self.canvas.create_line(x1+w_box, y1+h_box, x1+w_box-L, y1+h_box, fill=COL, width=LW)
            self.canvas.create_line(x1+w_box, y1+h_box, x1+w_box, y1+h_box-L, fill=COL, width=LW)

    def _draw_routes(self):
        # 纵向
        for c in range(BOARD_COLS):
            for r in range(BOARD_ROWS - 1):
                if r == 5: continue
                is_rail = (c in [0, 2, 4]) and ((1 <= r < 5) or (6 <= r < 10))
                self._draw_smart_line(r, c, r+1, c, is_rail)
        # 横向
        for r in range(BOARD_ROWS):
            for c in range(BOARD_COLS - 1):
                is_rail = r in [1, 5, 6, 10]
                self._draw_smart_line(r, c, r, c+1, is_rail)
        # 行营
        camps = [(2,1), (2,3), (3,2), (4,1), (4,3), (7,1), (7,3), (8,2), (9,1), (9,3)]
        for r, c in camps:
            for dr, dc in [(-1,-1), (-1,1), (1,-1), (1,1)]:
                self._draw_smart_line(r, c, r+dr, c+dc)
        # 跨河 (仅0,2,4)
        for c in [0, 2, 4]:
            self._draw_smart_line(5, c, 6, c, is_railway=True)

    def _draw_smart_line(self, r1, c1, r2, c2, is_railway=False):
        cx1, cy1 = self._get_canvas_xy(r1, c1)
        cx2, cy2 = self._get_canvas_xy(r2, c2)
        dx, dy = cx2 - cx1, cy2 - cy1
        dist = math.sqrt(dx*dx + dy*dy)
        if dist == 0: return
        ux, uy = dx/dist, dy/dist
        
        def get_gap(r, c):
            if (r, c) in [(2,1), (2,3), (3,2), (4,1), (4,3), (7,1), (7,3), (8,2), (9,1), (9,3)]: 
                return CAMP_RADIUS + 2
            return (NODE_W/2 + 2) if abs(ux) > abs(uy) else (NODE_H/2 + 2)

        gap1, gap2 = get_gap(r1, c1), get_gap(r2, c2)
        sx, sy = cx1 + ux * gap1, cy1 + uy * gap1
        ex, ey = cx2 - ux * gap2, cy2 - uy * gap2
        
        if is_railway:
            self.canvas.create_line(sx, sy, ex, ey, fill=COLOR_RAILWAY_BG, width=6, capstyle="round")
            self.canvas.create_line(sx, sy, ex, ey, fill=COLOR_RAILWAY_DASH, width=3, dash=(5, 5))
        else:
            self.canvas.create_line(sx, sy, ex, ey, fill=COLOR_LINE, width=2)

    def _draw_locations(self):
        camps = [(2,1), (2,3), (3,2), (4,1), (4,3), (7,1), (7,3), (8,2), (9,1), (9,3)]
        hqs = [(0,1), (0,3), (11,1), (11,3)]
        
        for r in range(BOARD_ROWS):
            for c in range(BOARD_COLS):
                cx, cy = self._get_canvas_xy(r, c)
                x1, y1, x2, y2 = self._get_visual_bbox(r, c)
                
                if (r,c) in camps:
                    self.canvas.create_oval(cx-CAMP_RADIUS, cy-CAMP_RADIUS, cx+CAMP_RADIUS, cy+CAMP_RADIUS, outline=COLOR_LINE, width=2, fill=COLOR_BOARD_BG)
                    self.canvas.create_text(cx, cy, text="行营", fill="#795548", font=FONT_LABEL)
                elif (r,c) in hqs:
                    bx1, by1, bx2, by2 = cx - NODE_W/2 - 5, cy - NODE_H/2, cx + NODE_W/2 + 5, cy + NODE_H/2
                    points = [cx, by1, bx2, by1+12, bx2, by2, bx1, by2, bx1, by1+12]
                    self.canvas.create_polygon(points, outline=COLOR_LINE, fill="#FFE0B2", width=2)
                    self.canvas.create_text(cx, cy+5, text="大本营", fill=COLOR_LINE, font=FONT_LABEL)
                elif r in [5, 6] and c == 2:
                     if r == 5:
                        rcy = cy + CELL_HEIGHT/2 + RIVER_GAP/2
                        self.canvas.create_text(cx-120, rcy, text="前    线", fill="#5D4037", font=FONT_RIVER)
                        self.canvas.create_text(cx+120, rcy, text="前    线", fill="#5D4037", font=FONT_RIVER)
                     self._draw_rect_node(x1, y1, x2, y2, cx, cy)
                else:
                    self._draw_rect_node(x1, y1, x2, y2, cx, cy)

    def _draw_rect_node(self, x1, y1, x2, y2, cx, cy):
        self.canvas.create_rectangle(x1, y1, x2, y2, outline=COLOR_LINE, width=1, fill=COLOR_BOARD_BG)
        self.canvas.create_text(cx, cy, text="兵站", fill="#A1887F", font=FONT_LABEL)

    def _draw_piece(self, r, c, chess):
        """绘制3D棋子 (全明牌，不隐藏蓝方)"""
        cx, cy = self._get_canvas_xy(r, c)
        w, h = CELL_WIDTH * 0.82, CELL_HEIGHT * 0.62
        x, y = cx - w/2, cy - h/2
        
        # 配色
        if chess.player == "red":
            c_main, c_light, c_dark, t_col = COLOR_RED_MAIN, COLOR_RED_LIGHT, COLOR_RED_DARK, "#FFEB3B"
        else:
            c_main, c_light, c_dark, t_col = COLOR_BLUE_MAIN, COLOR_BLUE_LIGHT, COLOR_BLUE_DARK, "#FFFFFF"
        
        label = chess.chess_type

        # 实体绘制
        self.canvas.create_rectangle(x+3, y+3, x+w+3, y+h+3, fill="#000000", outline="", stipple="gray50") # 阴影
        self.canvas.create_rectangle(x, y, x+w, y+h, fill=c_main, outline=c_dark, width=1)
        self.canvas.create_line(x+1, y+1, x+w-1, y+1, fill=c_light, width=2)
        self.canvas.create_line(x+1, y+1, x+1, y+h-1, fill=c_light, width=2)
        self.canvas.create_line(x+1, y+h-1, x+w, y+h-1, fill=c_dark, width=2)
        self.canvas.create_line(x+w-1, y+1, x+w-1, y+h, fill=c_dark, width=2)

        self.canvas.create_text(cx+1, cy+1, text=label, fill=c_dark, font=FONT_PIECE)
        self.canvas.create_text(cx, cy, text=label, fill=t_col, font=FONT_PIECE)

    def _draw_sidebar(self):
        # 侧边栏背景
        self.canvas.create_rectangle(self.board_w, 0, self.canvas_w, self.canvas_h, fill=COLOR_SIDEBAR_BG, outline="")
        
        # 标题栏颜色
        title_bg = "#EF5350" if self.setup_player == PLAYER_RED else "#42A5F5"
        self.canvas.create_rectangle(self.board_w, 0, self.canvas_w, 40, fill=title_bg, outline="")
        title_text = "红方兵营" if self.setup_player == PLAYER_RED else "蓝方兵营"
        self.canvas.create_text(self.board_w + SIDEBAR_WIDTH/2, 20, text=title_text, font=("bold", 12), fill="white")

        if self.game_state == STATE_PLAY:
            self.canvas.create_text(self.board_w + SIDEBAR_WIDTH/2, 100, text="战斗进行中", font=("bold", 14), fill="#999")
            return

        inventory = self.board.get_inventory(self.setup_player)
        types = ["司令", "军长", "师长", "旅长", "团长", "营长", "连长", "排长", "工兵", "地雷", "炸弹", "军旗"]
        
        start_y = 60
        item_h = 40
        x_left = self.board_w + 30
        x_text = self.board_w + 100
        
        for i, t in enumerate(types):
            y = start_y + i * item_h
            count = inventory.get(t, 0)
            
            # 颜色随配置方变化
            if self.setup_player == PLAYER_RED:
                color = COLOR_RED_MAIN if count > 0 else "#E0E0E0"
            else:
                color = COLOR_BLUE_MAIN if count > 0 else "#E0E0E0"
                
            outline = "#333" if count > 0 else "#CCC"
            
            self.canvas.create_rectangle(x_left, y-10, x_left+40, y+10, fill=color, outline=outline)
            self.canvas.create_text(x_left+20, y, text=t, fill="white" if count > 0 else "#999", font=("SimHei", 10))
            
            self.canvas.create_text(x_text, y, text=f"x {count}", font=("Arial", 11), fill="black" if count > 0 else "#999")
            
            if self.selected_sidebar_type == t:
                self.canvas.create_rectangle(x_left-5, y-15, x_text+40, y+15, outline=COLOR_SELECT, width=2)

    # --- 坐标辅助 ---
    def _center_window(self):
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        w = self.canvas_w + 20; h = self.canvas_h + 100
        self.root.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")
    def _get_canvas_xy(self, row, col):
        x = col * CELL_WIDTH + CELL_WIDTH / 2
        y = (row * CELL_HEIGHT + CELL_HEIGHT / 2) if row <= 5 else (row * CELL_HEIGHT + CELL_HEIGHT / 2 + RIVER_GAP)
        return x, y
    def _get_visual_bbox(self, row, col):
        cx, cy = self._get_canvas_xy(row, col)
        return cx - NODE_W/2, cy - NODE_H/2, cx + NODE_W/2, cy + NODE_H/2
    def _get_row_col_from_xy(self, x, y):
        col = int(x // CELL_WIDTH)
        river_start = 6 * CELL_HEIGHT
        if river_start < y < river_start + RIVER_GAP: return None, None
        row = int(y // CELL_HEIGHT) if y < river_start else int((y - RIVER_GAP) // CELL_HEIGHT)
        return (row, col) if 0 <= row < BOARD_ROWS and 0 <= col < BOARD_COLS else (None, None)