# core/board.py
import random
from collections import Counter
from config.constants import (
    BOARD_ROWS, BOARD_COLS, CAMP_POSITIONS, 
    INITIAL_PIECES_COUNT, HQ_POSITIONS_RED, HQ_POSITIONS_BLUE,
    RAILWAY_POSITIONS, PLAYER_RED, PLAYER_BLUE
)
from core.chessman import Chessman

class Board:
    def __init__(self):
        self.grid = [[None for _ in range(BOARD_COLS)] for _ in range(BOARD_ROWS)]
        self.red_chess = []
        self.blue_chess = []
        self.camps = list(CAMP_POSITIONS)
        
        # 初始：全盘清空，等待双方布阵
        self.reset_game_for_setup()

    def reset_game_for_setup(self):
        """初始化游戏：全盘清空"""
        self.grid = [[None for _ in range(BOARD_COLS)] for _ in range(BOARD_ROWS)]
        self.red_chess = []
        self.blue_chess = []

    # --- 通用布阵操作 ---

    def auto_fill(self, player):
        """一键随机填满指定玩家区域"""
        self.clear_pieces(player)
        pool = self._create_piece_pool(player)
        
        if player == PLAYER_RED:
            self._place_pieces_randomly(pool, 11, 6, HQ_POSITIONS_RED)
        else:
            self._place_pieces_randomly(pool, 0, 5, HQ_POSITIONS_BLUE)

    def clear_pieces(self, player):
        """一键清空指定玩家棋子"""
        target_list = self.red_chess if player == PLAYER_RED else self.blue_chess
        
        # 从网格移除
        # 注意：不能直接遍历 target_list 删除，因为要清空网格引用
        # 我们遍历该玩家所属的半场
        start_r, end_r = (6, 12) if player == PLAYER_RED else (0, 6)
        
        for r in range(start_r, end_r):
            for c in range(BOARD_COLS):
                if self.grid[r][c] and self.grid[r][c].player == player:
                    self.grid[r][c] = None
        
        # 清空列表
        target_list.clear()

    def get_inventory(self, player):
        """获取指定玩家的仓库库存"""
        total = Counter(INITIAL_PIECES_COUNT)
        current = Counter()
        target_list = self.red_chess if player == PLAYER_RED else self.blue_chess
        
        for chess in target_list:
            current[chess.chess_type] += 1
        
        return total - current

    def validate_setup(self, player):
        """校验指定玩家布阵是否合法"""
        target_list = self.red_chess if player == PLAYER_RED else self.blue_chess
        hqs = HQ_POSITIONS_RED if player == PLAYER_RED else HQ_POSITIONS_BLUE
        
        # 1. 数量校验
        if len(target_list) != 25:
            return f"{'红方' if player=='red' else '蓝方'} 棋子未摆满！({len(target_list)}/25)"
        
        # 2. 规则校验
        for chess in target_list:
            r, c = chess.row, chess.col
            
            # 军旗
            if chess.chess_type == "军旗" and (r, c) not in hqs:
                return f"非法布阵({player})：军旗必须在大本营！"
            
            if player == PLAYER_RED:
                # 红方规则 (下方)
                if chess.chess_type == "地雷" and r not in [10, 11]:
                    return "非法布阵(红方)：地雷只能在最后两排(10,11行)！"
                if chess.chess_type == "炸弹" and r == 6:
                    return "非法布阵(红方)：炸弹不能在第一排(6行)！"
            else:
                # 蓝方规则 (上方)
                if chess.chess_type == "地雷" and r not in [0, 1]:
                    return "非法布阵(蓝方)：地雷只能在最后两排(0,1行)！"
                if chess.chess_type == "炸弹" and r == 5:
                    return "非法布阵(蓝方)：炸弹不能在第一排(5行)！"
                    
        return None

    # --- 基础操作 ---
    def add_chessman(self, r, c, chess_type, player):
        """手动放置"""
        if self.grid[r][c] is not None: return False
        
        chess = Chessman(player, chess_type, r, c)
        self.grid[r][c] = chess
        if player == PLAYER_RED: self.red_chess.append(chess)
        else: self.blue_chess.append(chess)
        return True

    def remove_chessman(self, r, c):
        chess = self.grid[r][c]
        if chess:
            self.grid[r][c] = None
            if chess in self.red_chess: self.red_chess.remove(chess)
            if chess in self.blue_chess: self.blue_chess.remove(chess)
        return chess

    # --- 辅助方法 ---
    def _create_piece_pool(self, player):
        pool = []
        for name, count in INITIAL_PIECES_COUNT.items():
            for _ in range(count):
                pool.append(Chessman(player, name, -1, -1))
        random.shuffle(pool)
        return pool

    def _place_pieces_randomly(self, pieces, start_row, end_row, hqs):
        is_top = (start_row < end_row)
        if is_top:
            all_rows = range(0, 6); back_rows = [0, 1]; front_row = 5
        else:
            all_rows = range(6, 12); back_rows = [11, 10]; front_row = 6

        valid_slots = []
        for r in all_rows:
            for c in range(BOARD_COLS):
                if (r, c) not in self.camps: valid_slots.append((r, c))

        def pop_type(t):
            for i, p in enumerate(pieces):
                if p.chess_type == t: return pieces.pop(i)
            return None

        # 1. 军旗
        flag = pop_type("军旗")
        flag_hq = random.choice(hqs)
        self._put(flag, flag_hq); valid_slots.remove(flag_hq)
        other_hq = [h for h in hqs if h != flag_hq][0]
        for i, p in enumerate(pieces):
            if p.chess_type not in ["地雷", "炸弹"]:
                self._put(pieces.pop(i), other_hq); valid_slots.remove(other_hq); break
        
        # 2. 地雷
        mines = [p for p in pieces if p.chess_type == "地雷"]
        for m in mines:
            pieces.remove(m)
            back_slots = [s for s in valid_slots if s[0] in back_rows]
            if not back_slots: back_slots = valid_slots
            slot = random.choice(back_slots); self._put(m, slot); valid_slots.remove(slot)

        # 3. 炸弹
        bombs = [p for p in pieces if p.chess_type == "炸弹"]
        for b in bombs:
            pieces.remove(b)
            safe_slots = [s for s in valid_slots if s[0] != front_row]
            if not safe_slots: safe_slots = valid_slots
            slot = random.choice(safe_slots); self._put(b, slot); valid_slots.remove(slot)

        # 4. 剩余
        random.shuffle(pieces)
        for p in pieces:
            if not valid_slots: break
            slot = valid_slots.pop(); self._put(p, slot)

    def _put(self, chess, pos):
        r, c = pos
        chess.row, chess.col = r, c
        chess.is_alive = True
        self.grid[r][c] = chess
        if chess.player == PLAYER_RED: self.red_chess.append(chess)
        else: self.blue_chess.append(chess)

    # --- 接口适配 ---
    def move_chessman(self, fr, fc, tr, tc):
        chess = self.grid[fr][fc]
        if chess:
            self.grid[fr][fc] = None
            chess.move_to(tr, tc)
            self.grid[tr][tc] = chess
    def kill_chessman(self, r, c): return self.remove_chessman(r, c) 
    def get_chessman(self, r, c):
        if 0 <= r < BOARD_ROWS and 0 <= c < BOARD_COLS: return self.grid[r][c]
        return None
    def is_camp(self, r, c): return (r, c) in self.camps
    def is_railway(self, r, c): return (r, c) in RAILWAY_POSITIONS
    def is_in_hq(self, r, c): return (r, c) in HQ_POSITIONS_RED or (r, c) in HQ_POSITIONS_BLUE