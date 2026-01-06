# main/main.py
import sys
import os

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from config.constants import PLAYER_BLUE
from core.board import Board
from core.referee import Referee
from core.AIPlayer import SmartAIPlayer
from ui.gui import GameGUI

def main():
    board = Board()
    referee = Referee()
    ai_player = SmartAIPlayer(color=PLAYER_BLUE, depth=2)
    
    gui = GameGUI(board, referee, ai_player)
    gui.run()

if __name__ == "__main__":
    main()