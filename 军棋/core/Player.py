# core/Player.py
from config.constants import PLAYER_HUMAN, PLAYER_AI

class Player:
    """玩家基类（抽象类）"""
    def __init__(self, player_color, player_type):
        self.player_color = player_color  # 红/蓝方
        self.player_type = player_type    # 人类/AI
        self.chess_pieces = {}            # 玩家的棋子（键：位置，值：棋子类型）

    def get_move(self, board):
        """获取走法（子类必须实现）"""
        raise NotImplementedError("子类必须实现get_move方法")

    def add_chess(self, pos, chess_type):
        """添加棋子到玩家的棋盘中"""
        self.chess_pieces[pos] = chess_type

    def remove_chess(self, pos):
        """移除棋子"""
        if pos in self.chess_pieces:
            del self.chess_pieces[pos]

class HumanPlayer(Player):
    """人类玩家子类"""
    def __init__(self, player_color):
        # 调用父类构造方法，指定类型为“人类”
        super().__init__(player_color, PLAYER_HUMAN)

    def get_move(self, board):
        """获取人类玩家的走法（示例：输入起始/目标位置）"""
        print(f"\n【{self.player_color}方（人类）】请输入走法（格式：起始位置 目标位置，如 a1 b1）：")
        while True:
            move_input = input("> ").strip()
            if len(move_input.split()) != 2:
                print("格式错误！请输入两个位置（如 a1 b1）")
                continue
            start_pos, end_pos = move_input.split()
            # 校验位置合法性（可结合棋盘逻辑补充）
            if self._is_valid_move(start_pos, end_pos, board):
                return start_pos, end_pos
            print("走法不合法！请重新输入")

    def _is_valid_move(self, start_pos, end_pos, board):
        """校验走法是否合法（简化版，需结合棋盘逻辑完善）"""
        # 1. 起始位置有自己的棋子
        if start_pos not in self.chess_pieces:
            print("起始位置没有你的棋子！")
            return False
        # 2. 目标位置不越界、不违反复棋规则（此处仅占位，需补充具体规则）
        return True  # 临时返回True，实际需完善