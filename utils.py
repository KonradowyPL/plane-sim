import os
import sys
import math

colors = {
    "RESET": "\x1b[0m",
    # foreground
    "BLACK": "\x1b[30m",
    "RED": "\x1b[31m",
    "GREEN": "\x1b[32m",
    "YELLOW": "\x1b[33m",
    "BLUE": "\x1b[34m",
    "MAGENTA": "\x1b[35m",
    "CYAN": "\x1b[36m",
    "WHITE": "\x1b[37m",
    # background
    "BG_BLACK": "\x1b[40m",
    "BG_RED": "\x1b[41m",
    "BG_GREEN": "\x1b[42m",
    "BG_YELLOW": "\x1b[43m",
    "BG_BLUE": "\x1b[44m",
    "BG_MAGENTA": "\x1b[45m",
    "BG_CYAN": "\x1b[46m",
    "BG_WHITE": "\x1b[47m",
    "BG_RESET": "\x1b[49m",
}


def distance(a: tuple[int | float, int | float], b: tuple[float, float]):
    dx = a[0] - b[0]
    dy = a[1] - b[1]
    return math.sqrt(dx * dx + dy * dy)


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


def getCursorPos() -> tuple[int, int]:
    if os.name == "nt":
        import msvcrt

    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)

    try:
        tty.setraw(fd)

        sys.stdout.write("\x1b[6n")
        sys.stdout.flush()

        response = ""

        while True:
            ch = sys.stdin.read(1)
            response += ch

            if ch == "R":
                break

    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

    # response format:
    # ESC [ rows ; cols R
    try:
        _, pos = response.split("[")
        row, col = pos[:-1].split(";")

        return int(row), int(col)

    except Exception as e:
        raise RuntimeError(
            f"Failed to parse cursor position response: {response!r}"
        ) from e
