from random import randint
from string import Formatter
import sys
import utils

# TUI == terminal user interface


BACKGROUND = "\x1b[0;44m"
FIELD = "\x1b[0;47;1m"
RESET = "\x1b[0m"
ERASE = "\x1b[2K"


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
        return ERASE + BACKGROUND + self.format(self.string, **data) + "\n" + RESET

    def getFields(self, line) -> list[tuple[tuple[int, int], int, str, str]]:
        fields = []
        acc = 0
        for literalText, fieldName, formatSpec, conversion in self.parse(self.string):
            acc += len(literalText)
            if formatSpec and formatSpec.startswith("input"):
                _, mode, maxLen = formatSpec.split(":")
                fields.append(((line, acc), int(maxLen), mode, fieldName))
                acc += int(maxLen)
            else:
                i = int(formatSpec) if formatSpec and formatSpec.isdecimal() else 0
                acc += i
            # print('text:',literalText, 'name:',fieldName, 'format:', formatSpec)
        # # ((pos), len, type, name)
        # return [((line, 6), 20, "text", "name")]
        return fields


class TUI:
    lines: list[Line]
    fields: list[tuple[tuple[int, int], int, str, str]] = []
    data: dict = {}

    currentFieldIndex: int
    currentField: str
    inFieldPos: int
    fieldPos: tuple[int, int]  # (line, char)
    maxFieldLen: int
    fieldType: str

    def __init__(self, lines: list[str], data: dict):
        self.lines = [Line(line) for line in lines]
        for i, line in enumerate(self.lines):
            self.fields.extend(line.getFields(i))
        self.data = data
        self.focusField(0)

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

    def focusField(self, index):
        if index < 0 or index >= len(self.fields):
            return
        dat = self.fields[index]
        self.currentFieldIndex = index
        self.fieldPos = dat[0]
        self.maxFieldLen = dat[1]
        self.fieldType = dat[2]
        self.currentField = dat[3]
        self.inFieldPos = len(self.data[self.currentField])

    def putCursor(self):
        # restore cursor
        sys.stdout.write("\x1b8\x1b[u")
        # move down
        sys.stdout.write(f"\x1b[{self.fieldPos[0] - 1}B")
        # move left
        sys.stdout.write(f"\x1b[{self.fieldPos[1] + self.inFieldPos}C")
        sys.stdout.flush()

    def handleInput(self, char):
        if char == utils.Key.UP:
            self.focusField(self.currentFieldIndex - 1)
        elif char == utils.Key.DOWN:
            self.focusField(self.currentFieldIndex + 1)
        else:
            self.textInput(char)

    def filterChar(self, char: str) -> bool:
        if self.fieldType == "text":
            return len(char) != 1 or not char.isprintable()
        elif self.fieldType == "number":
            return not char.isdecimal() and not (self.inFieldPos == 0 and char == "-")
        return True

    def textInput(self, char):
        string = self.data[self.currentField]

        if char == utils.Key.LEFT:
            self.inFieldPos -= 1
        elif char == utils.Key.RIGHT:
            self.inFieldPos += 1
        elif char == utils.Key.BACKSPACE and self.inFieldPos != 0:
            string = string[: self.inFieldPos - 1] + string[self.inFieldPos :]
            self.inFieldPos -= 1
        elif char == utils.Key.DELETE:
            string = string[: self.inFieldPos] + string[self.inFieldPos + 1 :]

        elif self.filterChar(char):
            return
        else:
            if len(string) >= self.maxFieldLen:
                return
            string = string[: self.inFieldPos] + char + string[self.inFieldPos :]
            self.inFieldPos += 1

        self.data[self.currentField] = string
        self.inFieldPos = max(self.inFieldPos, 0)
        self.inFieldPos = min(self.inFieldPos, len(string))
        self.inFieldPos = min(self.inFieldPos, self.maxFieldLen)

    def render(self):
        buffer = ""
        for line in self.lines:
            buffer += line.run(self.data)

        sys.stdout.write(buffer)
        sys.stdout.flush()


TUI(
    [
        "Name: {name:input:text:20}, value: {name}",
        "Name: {test:input:number:20}, value: {name}",
        "Pomocy! {number}",
        "last char {char}, random: {random}",
    ],
    {"name": "", "number": 2137, "test": "127"},
).display()
