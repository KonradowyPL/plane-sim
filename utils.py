import os
import sys


class Key:
    UP = "UP"
    DOWN = "DOWN"
    LEFT = "LEFT"
    RIGHT = "RIGHT"
    ESC = "ESC"
    CTRL_C = "CTRL_C"
    BACKSPACE = "BACKSPACE"
    DELETE = "DELETE"


if os.name == "nt":
    import msvcrt

    def getch() -> str:
        ch = msvcrt.getch()

        if ch == b"\x03":
            raise KeyboardInterrupt

        # Backspace
        if ch == b"\x08":
            return Key.BACKSPACE

        # Extended keys
        if ch in (b"\x00", b"\xe0"):
            ch2 = msvcrt.getch()

            return {
                b"H": Key.UP,
                b"P": Key.DOWN,
                b"K": Key.LEFT,
                b"M": Key.RIGHT,
                b"S": Key.DELETE,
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

            if ch == "\x03":
                raise KeyboardInterrupt

            # Backspace (common variants)
            if ch in ("\x08", "\x7f"):
                return Key.BACKSPACE

            if ch == "\x1b":
                seq = sys.stdin.read(2)

                # Arrow keys
                if seq in ("[A", "[B", "[C", "[D"):
                    return {
                        "[A": Key.UP,
                        "[B": Key.DOWN,
                        "[C": Key.RIGHT,
                        "[D": Key.LEFT,
                    }[seq]

                # Possibly DELETE: ESC [ 3 ~
                if seq == "[3":
                    if sys.stdin.read(1) == "~":
                        return Key.DELETE

                return Key.ESC

            return ch

        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


def getChar() -> str:
    return getch()
