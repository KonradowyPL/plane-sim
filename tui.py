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

    def __init__(self, lines: list[str], data: dict):
        self.lines = [Line(line) for line in lines]
        self.data = data

    def display(self):
        # store cursor pos:
        sys.stdout.write("\x1b7\x1b[u")
        self.data.update({"char": "-", "random": randint(0, 100)})

        self.render()

        while True:
            # restore cursor
            sys.stdout.write("\x1b8\x1b[u")
            char = utils.getChar()
            self.data.update({"char": char, "random": randint(0, 100)})
            self.render()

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
    {"name": "zupa", "number": 2137},
).display()
