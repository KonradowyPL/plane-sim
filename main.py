from game import Game
from menu import Menu

import threading
import sys
import turtle


def main() -> None:
    try:
        sys.stdout.write("\x1b[?1049h\x1b[H\x1b[2J")
        while True:
            params = Menu().display()
            game = Game(params)
            threading.Thread(target=game.main_loop, daemon=True).start()
            game.renderer.start()
            # turtle.Screen().bye()

    except KeyboardInterrupt:
        sys.stdout.write("\x1b[?1049l\x1b8\x1b[u\x1b[0J")
        turtle.Screen().bye()

if __name__ == "__main__":
    main()
