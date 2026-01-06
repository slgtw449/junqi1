import time
from config.constants import (
    BOARD_ROWS, BOARD_COLS, CHESS_LEVELS, 
    PLAYER_RED, PLAYER_BLUE, HQ_POSITIONS_RED, HQ_POSITIONS_BLUE
)

BASE_VALUES = {
    "司令": 600, "军长": 300, "师长": 150, "旅长": 80, "团长": 40,
    "营长": 20,  "连长": 10,  "排长": 5,   "工兵": 80, 
    "炸弹": 350, "地雷": 100, "军旗": 10000
}

class VirtualPiece:
    __slots__ = ['type', 'player', 'row', 'col', 'level', 'is_alive']
    def __init__(self, p):
        self.type = p.chess_type; self.player = p.player
        self.row = p.row; self.col = p.col
        self.level = CHESS_LEVELS.get(self.type, 0)
        self.is_alive = True
    def update_pos(self, r, c): self.row = r; self.col = c

class SmartAIPlayer:
    def __init__(self, color, depth=2):
        self.color = color
        self.search_depth = depth
        self.railway_set = self._get_railway_set()
        # 缓存行营集合，加速查找
        self.camps_set = set(self._get_camps())

    def get_move(self, real_board):
        board_map, my_pieces, enemy_pieces = self._create_virtual_env(real_board)
        moves = self._generate_moves(board_map, my_pieces)
        if not moves: return None
        
        moves.sort(key=lambda m: self._move_priority(board_map, m), reverse=True)
        
        best_move = None
        best_score = -float('inf')
        alpha = -float('inf'); beta = float('inf')

        for move in moves:
            undo_info = self._make_virtual_move(board_map, move)
            
            # 如果是无效移动导致返回None（防御性编程），跳过
            if undo_info is None: continue

            score = self._minimax(board_map, enemy_pieces, my_pieces, self.search_depth-1, alpha, beta, False)
            
            self._undo_virtual_move(board_map, move, undo_info)
            
            if score > best_score:
                best_score = score
                best_move = move
            alpha = max(alpha, score)
            
        return best_move

    def _minimax(self, board, my_pieces, enemy_pieces, depth, alpha, beta, is_maximizing):
        winner = self._check_virtual_win(board)
        if winner: return 99999 if winner == self.color else -99999
        
        if depth == 0:
            return self._evaluate(board, my_pieces if is_maximizing else enemy_pieces, 
                                  enemy_pieces if is_maximizing else my_pieces)

        moves = self._generate_moves(board, my_pieces)
        moves.sort(key=lambda m: self._move_priority(board, m), reverse=True)
        
        if not moves: return -50000

        if is_maximizing:
            max_eval = -float('inf')
            for move in moves:
                undo_info = self._make_virtual_move(board, move)
                if undo_info is None: continue # Skip invalid

                eval_val = self._minimax(board, my_pieces, enemy_pieces, depth-1, alpha, beta, False)
                self._undo_virtual_move(board, move, undo_info)
                
                max_eval = max(max_eval, eval_val)
                alpha = max(alpha, eval_val)
                if beta <= alpha: break
            return max_eval
        else:
            min_eval = float('inf')
            for move in moves:
                undo_info = self._make_virtual_move(board, move)
                if undo_info is None: continue # Skip invalid

                eval_val = self._minimax(board, enemy_pieces, my_pieces, depth-1, alpha, beta, True)
                self._undo_virtual_move(board, move, undo_info)
                
                min_eval = min(min_eval, eval_val)
                beta = min(beta, eval_val)
                if beta <= alpha: break
            return min_eval

    def _evaluate(self, board_map, my_pieces, enemy_pieces):
        score = 0
        enemy_bomb = any(p.is_alive and p.type=="炸弹" for p in enemy_pieces)
        my_hq = HQ_POSITIONS_BLUE if self.color == PLAYER_BLUE else HQ_POSITIONS_RED

        for p in my_pieces:
            if not p.is_alive: continue
            val = BASE_VALUES.get(p.type, 0)
            if p.type == "司令" and not enemy_bomb: val += 300
            if (p.row, p.col) in self.camps_set: val += 20
            score += val
            
        for p in enemy_pieces:
            if not p.is_alive: continue
            score -= BASE_VALUES.get(p.type, 0)
            for hq in my_hq:
                if abs(p.row - hq[0]) + abs(p.col - hq[1]) <= 1: score -= 500
        return score

    def _generate_moves(self, board_map, pieces):
        moves = []
        for p in pieces:
            if not p.is_alive or p.type in ["军旗", "地雷"]: continue
            # 相邻
            for dr, dc in [(0,1),(0,-1),(1,0),(-1,0)]:
                nr, nc = p.row+dr, p.col+dc
                if self._fast_is_valid(board_map, p, nr, nc): moves.append((p.row, p.col, nr, nc))
            # 铁路
            if (p.row, p.col) in self.railway_set:
                moves.extend(self._get_railway_moves(board_map, p))
        return moves

    def _get_railway_moves(self, board_map, p):
        moves = []
        # 横
        if p.row in [1, 5, 6, 10]:
            for step in [-1, 1]:
                c = p.col + step
                while 0<=c<BOARD_COLS:
                    t = board_map.get((p.row, c))
                    if t:
                        if t.player != p.player: moves.append((p.row, p.col, p.row, c))
                        break
                    moves.append((p.row, p.col, p.row, c))
                    c += step
        # 纵
        if p.col in [0, 4] or (p.col==2 and 1<=p.row<=10):
            for step in [-1, 1]:
                r = p.row + step
                while 0<=r<BOARD_ROWS:
                    if (r, p.col) not in self.railway_set: break
                    t = board_map.get((r, p.col))
                    if t:
                        if t.player != p.player: moves.append((p.row, p.col, r, p.col))
                        break
                    moves.append((p.row, p.col, r, p.col))
                    r += step
        return moves

    # ==================== 修复点：增加行营校验 ====================
    def _fast_is_valid(self, board_map, p, tr, tc):
        if not (0<=tr<BOARD_ROWS and 0<=tc<BOARD_COLS): return False
        
        # 缓存的 set 查找更快
        is_dest_camp = (tr, tc) in self.camps_set
        is_src_camp = (p.row, p.col) in self.camps_set
        
        t = board_map.get((tr, tc))
        
        # 1. 如果目标有棋子
        if t:
            # 不能吃队友
            if t.player == p.player: return False
            # 关键修复：如果目标在行营里，绝对不能攻击 (无论敌我，因为队友判定在上面已经拦住了，这里针对敌人)
            if is_dest_camp: return False
        
        dr, dc = abs(tr-p.row), abs(tc-p.col)
        
        # 进出行营或在行营间移动：允许斜走 (切比雪夫距离<=1)
        if is_src_camp or is_dest_camp: 
            return dr<=1 and dc<=1
            
        # 普通道路：曼哈顿距离==1
        if dr+dc == 1:
            # 跨河逻辑
            if (p.row==5 and tr==6) or (p.row==6 and tr==5):
                return p.col not in [1, 3]
            return True
            
        return False

    def _make_virtual_move(self, board, move):
        fr, fc, tr, tc = move
        atk = board[fr, fc]
        dfd = board.get((tr, tc))
        
        if not dfd:
            del board[fr, fc]
            board[tr, tc] = atk
            atk.update_pos(tr, tc)
            return (0, None)
        else:
            res = self._resolve(atk, dfd)
            if res == 1:
                captured = dfd
                captured.is_alive = False
                del board[fr, fc]
                board[tr, tc] = atk
                atk.update_pos(tr, tc)
                return (1, captured)
            elif res == 0:
                captured = (atk, dfd)
                atk.is_alive = False
                dfd.is_alive = False
                del board[fr, fc]
                del board[tr, tc]
                return (2, captured)
            elif res == -1:
                captured = atk
                atk.is_alive = False
                del board[fr, fc]
                return (3, captured)
            
            # 防御性代码：如果 res 是 2 (行营保护) 或其他未知值，说明生成了非法走法
            # 返回 None 并在上层跳过，防止 crash
            return None

    def _undo_virtual_move(self, board, move, undo_info):
        # 这里的 undo_info 一定不是 None，因为上层过滤了
        code, captured = undo_info
        fr, fc, tr, tc = move
        
        if code == 0:
            p = board[tr, tc]; del board[tr, tc]; board[fr, fc] = p; p.update_pos(fr, fc)
        elif code == 1:
            attacker, defender = board[tr, tc], captured
            del board[tr, tc]; board[fr, fc] = attacker; attacker.update_pos(fr, fc)
            board[tr, tc] = defender; defender.is_alive = True
        elif code == 2:
            atk, dfd = captured; atk.is_alive = True; dfd.is_alive = True
            board[fr, fc] = atk; board[tr, tc] = dfd; atk.update_pos(fr, fc)
        elif code == 3:
            attacker = captured; attacker.is_alive = True
            board[fr, fc] = attacker; attacker.update_pos(fr, fc)

    def _resolve(self, a, b):
        if (b.row, b.col) in self.camps_set: return 2
        if b.type == "军旗": return 1
        if a.type == "炸弹" or b.type == "炸弹": return 0
        if b.type == "地雷": return 1 if a.type == "工兵" else -1
        return 1 if a.level > b.level else (0 if a.level == b.level else -1)

    def _move_priority(self, board, move):
        t = board.get((move[2], move[3]))
        if t:
            s = BASE_VALUES.get(t.type, 0) * 10
            atk = board.get((move[0], move[1]))
            if atk.type == "炸弹" and t.level >= 8: s += 5000
            if atk.type == "工兵" and t.type == "地雷": s += 2000
            return s
        return 0

    def _create_virtual_env(self, real):
        b, m, e = {}, [], []
        for r in range(BOARD_ROWS):
            for c in range(BOARD_COLS):
                p = real.get_chessman(r, c)
                if p and p.is_alive:
                    v = VirtualPiece(p); b[(r, c)] = v
                    if p.player == self.color: m.append(v)
                    else: e.append(v)
        return b, m, e

    def _check_virtual_win(self, b):
        r, l = False, False
        for p in b.values():
            if p.type == "军旗":
                if p.player == PLAYER_RED: r = True
                else: l = True
        if not r: return PLAYER_BLUE
        if not l: return PLAYER_RED
        return None

    def _get_railway_set(self):
        s = set()
        for r in [1, 5, 6, 10]:
            for c in range(5): s.add((r, c))
        for c in [0, 4]:
            for r in range(1, 11): s.add((r, c))
        s.add((5, 2)); s.add((6, 2))
        return s
        
    def _get_camps(self): return [(2,1),(2,3),(3,2),(4,1),(4,3),(7,1),(7,3),(8,2),(9,1),(9,3)]