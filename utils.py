import os
import sys


class Key:
    UP = "UP"
    DOWN = "DOWN"
    LEFT = "LEFT"
    RIGHT = "RIGHT"
    ESC = "ESC"
    CTRL_C = "CTRL_C"


if os.name == "nt":
    import msvcrt

    def getch() -> str:
        ch = msvcrt.getch()

        if ch == b"\x03":  # Ctrl+C
            raise KeyboardInterrupt

        if ch in (b"\x00", b"\xe0"):
            ch2 = msvcrt.getch()

            return {
                b"H": Key.UP,
                b"P": Key.DOWN,
                b"K": Key.LEFT,
                b"M": Key.RIGHT,
            }.get(ch2, "")

        return ch.decode(errors="ignore")

elif os.name == "posix":
    import tty
    import termios

    def getch() -> str:
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)

        try:
            tty.setraw(fd)
            ch = sys.stdin.read(1)

            if ch == "\x03":  # Ctrl+C
                raise KeyboardInterrupt

            if ch == "\x1b":
                seq = sys.stdin.read(2)

                return {
                    "[A": Key.UP,
                    "[B": Key.DOWN,
                    "[C": Key.RIGHT,
                    "[D": Key.LEFT,
                }.get(seq, Key.ESC)

            return ch

        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


def getChar() -> str:
    return getch()
