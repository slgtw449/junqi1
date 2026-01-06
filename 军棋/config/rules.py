# config/rules.py
from config.constants import BOARD_ROWS, BOARD_COLS, CHESS_LEVELS, RAILWAY_POSITIONS, CAMP_POSITIONS, HQ_POSITIONS_RED, HQ_POSITIONS_BLUE

def is_valid_move(board, from_row, from_col, to_row, to_col):
    """裁判使用的规则校验"""
    # 1. 边界与判空
    if not (0 <= from_row < BOARD_ROWS and 0 <= from_col < BOARD_COLS): return False
    if not (0 <= to_row < BOARD_ROWS and 0 <= to_col < BOARD_COLS): return False
    
    chess = board.get_chessman(from_row, from_col)
    if not chess or not chess.is_alive: return False
    
    target = board.get_chessman(to_row, to_col)
    if target and target.player == chess.player: return False # 不能吃自己人

    # 2. 不可移动棋子
    if chess.chess_type in ["军旗", "地雷"]: return False
    
    # 3. 行营保护 (如果目标在行营，且不是空位，则不能攻击？不对，行营是保护区，有子则不能进)
    # 规则：如果目标在行营且有子，无论敌我，都不能进（行营内棋子无敌，除非是空位进去）
    # 但通常规则是：行营内的子不能被吃。
    if target and (to_row, to_col) in CAMP_POSITIONS:
        return False

    # 4. 移动逻辑
    dx = abs(from_row - to_row)
    dy = abs(from_col - to_col)
    
    # 跨河特殊限制
    is_crossing_river = (from_row == 5 and to_row == 6) or (from_row == 6 and to_row == 5)
    if is_crossing_river and from_col in [1, 3]: return False

    # A. 基础移动 (九宫格/行营)
    is_camp_move = ((from_row, from_col) in CAMP_POSITIONS) or ((to_row, to_col) in CAMP_POSITIONS)
    if is_camp_move:
        if dx <= 1 and dy <= 1 and (dx + dy) > 0: return True
        return False # 进出行营只能走一步

    # B. 非铁路 (只能走直角一步)
    if not ((from_row, from_col) in RAILWAY_POSITIONS and (to_row, to_col) in RAILWAY_POSITIONS):
        return (dx + dy) == 1

    # C. 铁路移动
    if chess.chess_type == "工兵":
        return _bfs_railway_path(board, from_row, from_col, to_row, to_col)
    else:
        # 非工兵：直线
        if from_row != to_row and from_col != to_col: return False
        return _is_straight_line_clear(board, from_row, from_col, to_row, to_col)

def _is_straight_line_clear(board, r1, c1, r2, c2):
    if r1 == r2: # 横向
        step = 1 if c2 > c1 else -1
        for c in range(c1 + step, c2, step):
            if board.get_chessman(r1, c): return False
    else: # 纵向
        step = 1 if r2 > r1 else -1
        for r in range(r1 + step, r2, step):
            if board.get_chessman(r, c1): return False
    return True

def _bfs_railway_path(board, start_r, start_c, end_r, end_c):
    queue = [(start_r, start_c)]
    visited = set([(start_r, start_c)])
    while queue:
        r, c = queue.pop(0)
        if r == end_r and c == end_c: return True
        for dr, dc in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
            nr, nc = r + dr, c + dc
            if (nr, nc) in RAILWAY_POSITIONS:
                # 碰到棋子且不是终点，则不能通过
                if board.get_chessman(nr, nc):
                    if nr == end_r and nc == end_c: return True
                    continue
                if (nr, nc) not in visited:
                    visited.add((nr, nc))
                    queue.append((nr, nc))
    return False

def resolve_battle(attacker, defender, board):
    """1:攻胜, 0:同归, -1:攻败"""
    atk_type, def_type = attacker.chess_type, defender.chess_type
    
    if def_type == "军旗": return 1
    if atk_type == "炸弹" or def_type == "炸弹": return 0
    if def_type == "地雷":
        return 1 if atk_type == "工兵" else -1

    atk_level = CHESS_LEVELS.get(atk_type, 0)
    def_level = CHESS_LEVELS.get(def_type, 0)
    
    if atk_level > def_level: return 1
    elif atk_level == def_level: return 0
    else: return -1

def check_win(board, player_color):
    """判断是否获胜"""
    # 简单判定：对方军旗没了
    enemy_color = "blue" if player_color == "red" else "red"
    has_flag = False
    enemy_pieces = board.blue_chess if enemy_color == "blue" else board.red_chess
    
    for p in enemy_pieces:
        if p.chess_type == "军旗" and p.is_alive:
            has_flag = True
            break
            
    if not has_flag: return player_color
    return None