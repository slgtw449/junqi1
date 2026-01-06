# config/constants.py

# ==================== 游戏阶段 ====================
STAGE_SETUP = "setup"       # 布阵阶段
STAGE_PLAYING = "playing"   # 对战阶段

# ==================== 玩家/阵营 ====================
PLAYER_RED = "red"    # 玩家/下方
PLAYER_BLUE = "blue"  # AI/上方

# ==================== 棋盘尺寸 ====================
BOARD_ROWS = 12  # 0-5: 上方(蓝), 6-11: 下方(红)
BOARD_COLS = 5
CELL_SIZE = 60
WINDOW_WIDTH = BOARD_COLS * CELL_SIZE
WINDOW_HEIGHT = BOARD_ROWS * CELL_SIZE

# ==================== 棋子定义 ====================
CHESS_LEVELS = {
    "司令": 9, "军长": 8, "师长": 7, "旅长": 6, "团长": 5,
    "营长": 4, "连长": 3, "排长": 2, "工兵": 1,
    "炸弹": 99, "地雷": 88, "军旗": 0
}
CHESS_TYPES = {v: k for k, v in CHESS_LEVELS.items()}

# 初始棋子数量
INITIAL_PIECES_COUNT = {
    "司令": 1, "军长": 1, "军旗": 1,
    "师长": 2, "旅长": 2, "团长": 2, "营长": 2, "炸弹": 2,
    "连长": 3, "排长": 3, "工兵": 3, "地雷": 3
}

# ==================== 关键坐标 ====================
CAMP_POSITIONS = [
    (2, 1), (2, 3), (3, 2), (4, 1), (4, 3),  # 上方
    (7, 1), (7, 3), (8, 2), (9, 1), (9, 3)   # 下方
]

HQ_POSITIONS_BLUE = [(0, 1), (0, 3)]
HQ_POSITIONS_RED = [(11, 1), (11, 3)]

def get_railway_positions():
    pos = set()
    # 横向
    for r in [1, 5, 6, 10]:
        for c in range(5): pos.add((r, c))
    # 纵向
    for c in [0, 4]:
        for r in range(1, 11): pos.add((r, c))
    # 中间连接
    pos.add((5, 2)); pos.add((6, 2))
    return pos

RAILWAY_POSITIONS = get_railway_positions()