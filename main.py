from game import Game
import threading


def main() -> None:
    game = Game(100, 100)
    threading.Thread(target=game.main_loop).start()
    game.renderer.start()


if __name__ == "__main__":
    main()
