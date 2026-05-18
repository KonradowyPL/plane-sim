from random import randint
from string import Formatter
import sys
import utils

# TUI == terminal user interface


BACKGROUND = "\x1b[0;44m"
FIELD = "\x1b[0;47;1m"
RESET = "\x1b[0m"


class Line(Formatter):
    string: str

    def __init__(self, string):
        self.string = string

    def format_field(self, value, format_spec):
        text = str(value)
        if format_spec.startswith("input"):
            _, mode, maxLen = format_spec.split(":")
            suffix = max(0, int(maxLen) - len(text))
            return FIELD + text[: int(maxLen)] + " " * suffix + BACKGROUND

        return super().format_field(value, format_spec)

    def run(self, data):
        return BACKGROUND + self.format(self.string, **data) + "\n" + RESET


class TUI:
    lines: list[Line]
    data: dict = {}

    currentField = "name"
    inFieldPos = 0
    fieldPos = (0, 6)  # (line, char)
    maxFieldLen = 20

    def __init__(self, lines: list[str], data: dict):
        self.lines = [Line(line) for line in lines]
        self.data = data

    def display(self):
        # store cursor pos:
        sys.stdout.write("\x1b7\x1b[u")
        self.data.update({"char": "-", "random": randint(0, 100)})
        self.render()
        self.putCursor()

        while True:
            # restore cursor
            sys.stdout.write("\x1b8\x1b[u")
            char = utils.getChar()
            self.data.update({"char": char, "random": randint(0, 100)})
            self.handleInput(char)
            self.render()
            self.putCursor()

    def putCursor(self):
        # restore cursor
        sys.stdout.write("\x1b8\x1b[u")
        # move down
        sys.stdout.write(f"\x1b[{self.fieldPos[0] - 1}B")
        # move left
        sys.stdout.write(f"\x1b[{self.fieldPos[1] + self.inFieldPos}C")
        sys.stdout.flush()

    def handleInput(self, char):
        if char == utils.Key.LEFT:
            self.inFieldPos -= 1
            self.inFieldPos = max(self.inFieldPos, 0)
        elif char == utils.Key.RIGHT:
            self.inFieldPos += 1
            self.inFieldPos = min(
                self.inFieldPos,
                min(self.maxFieldLen - 1, len(self.data[self.currentField])),
            )
        elif char == utils.Key.BACKSPACE:
            if self.inFieldPos == 0:
                return
            string = self.data[self.currentField]
            string = string[: self.inFieldPos - 1] + string[self.inFieldPos :]
            self.data[self.currentField] = string

            self.inFieldPos -= 1
            self.inFieldPos = min(
                self.inFieldPos,
                min(self.maxFieldLen - 1, len(self.data[self.currentField])),
            )

        elif char == utils.Key.DELETE:
            string = self.data[self.currentField]
            string = string[: self.inFieldPos] + string[self.inFieldPos + 1 :]
            self.data[self.currentField] = string
        # don't allow non printable characters
        elif len(char) != 1 or not char.isprintable():
            return
        else:
            string = self.data[self.currentField]
            if len(string) >= self.maxFieldLen:
                return
            string = string[: self.inFieldPos] + char + string[self.inFieldPos :]
            self.data[self.currentField] = string
            self.inFieldPos += 1
            self.inFieldPos = min(self.inFieldPos, self.maxFieldLen - 1)

    def render(self):
        buffer = ""
        for line in self.lines:
            buffer += line.run(self.data)

        sys.stdout.write(buffer)
        sys.stdout.flush()


# formatter = Line("Name: {name:input:text:20}, value: {name}")


# print(formatter.run({"name": "zupa", "number": 2}), end="")


TUI(
    [
        "Name: {name:input:text:20}, value: {name}",
        "Pomocy! {number}",
        "last char {char}, random: {random}",
    ],
    {"name": "", "number": 2137},
).display()
