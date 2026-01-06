# core/chessman.py
from dataclasses import dataclass

@dataclass
class Chessman:
    player: str
    chess_type: str
    row: int
    col: int
    is_alive: bool = True
    
    def move_to(self, r, c):
        self.row = r
        self.col = c