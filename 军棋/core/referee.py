# core/referee.py
from config.rules import is_valid_move, resolve_battle, check_win

class Referee:
    def execute_move(self, board, fr, fc, tr, tc):
        if not is_valid_move(board, fr, fc, tr, tc):
            print(f"Invalid Move: {fr},{fc} -> {tr},{tc}")
            return False

        attacker = board.get_chessman(fr, fc)
        defender = board.get_chessman(tr, tc)

        if not defender:
            board.move_chessman(fr, fc, tr, tc)
            return True

        # 战斗
        res = resolve_battle(attacker, defender, board)
        print(f"Battle: {attacker.chess_type} vs {defender.chess_type} -> {res}")
        
        if res == 1: # 攻胜
            board.kill_chessman(tr, tc)
            board.move_chessman(fr, fc, tr, tc)
        elif res == 0: # 同归
            board.kill_chessman(tr, tc)
            board.kill_chessman(fr, fc)
        elif res == -1: # 攻败
            board.kill_chessman(fr, fc)
            
        return True

    def check_win(self, board, player):
        return check_win(board, player)