from random import randint
from string import Formatter
import sys
import utils
import copy

# TUI == terminal user interface


# BACKGROUND = "\x1b[0;44m"
BACKGROUND = "\x1b[0m"
FIELD = "\x1b[0;47;1m"
RESET = "\x1b[0m"
ERASE = "\x1b[2K"


class Line(Formatter):
    string: str
    depencencies: set[str]
    prevData: dict

    def __init__(self, string):
        self.string = string
        self.depencencies = self.getDependencies()
        self.prevData = {}

    def get_value(self, key, args, kwargs):
        if key == "action":
            return key
        return super().get_value(key, args, kwargs)

    def format_field(self, value, format_spec):
        text = str(value)
        if format_spec.startswith("input"):
            _, mode, maxLen = format_spec.split(":")
            suffix = max(0, int(maxLen) - len(text))
            return FIELD + text[: int(maxLen)] + " " * suffix + BACKGROUND
        if format_spec.startswith("radio"):
            _, name = format_spec.split(":")
            if value == name:
                return "(" + FIELD + "*" + BACKGROUND + ")"
            else:
                return "(" + FIELD + " " + BACKGROUND + ")"
        if format_spec == "checkbox":
            if value:
                return "[" + FIELD + "*" + BACKGROUND + "]"
            else:
                return "[" + FIELD + " " + BACKGROUND + "]"
        if value == "action":
            _, name = format_spec.split(":")
            return "<" + FIELD + name + BACKGROUND + ">"

        return super().format_field(value, format_spec)

    def display(self, data, force: bool = False):
        # check for changes
        changes = force
        if not force:
            for field in self.depencencies:
                if ":" in field:
                    # radio support
                    key, val = field.split(":", 1)
                    if self.prevData.get(key) != data.get(key) and (
                        self.prevData.get(key) == val or data.get(key) == val
                    ):
                        changes = True
                        break
                elif self.prevData.get(field) != data.get(field):
                    changes = True
                    break
        self.prevData = copy.copy(data)
        if changes:
            return self.render(data)
        else:
            return "\n"

    def render(self, data):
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
            if formatSpec and formatSpec.startswith("radio"):
                fields.append(
                    (
                        (line, acc + 1),
                        -1,
                        "radio",
                        str(fieldName) + ":" + formatSpec.split(":", 1)[-1],
                    )
                )
                acc += 3
            if formatSpec == "checkbox":
                fields.append(((line, acc + 1), -1, "checkbox", fieldName))
                acc += 3
            if fieldName == "action" and formatSpec:
                fields.append(
                    (
                        (line, acc + 1),
                        -1,
                        "button",
                        formatSpec.split(":", 1)[0],
                    )
                )
                acc += 2 + len(fieldName or "")
            else:
                i = int(formatSpec) if formatSpec and formatSpec.isdecimal() else 0
                acc += i
        return fields

    def getDependencies(self) -> set[str]:
        dependencies = set()
        for literalText, fieldName, formatSpec, conversion in self.parse(self.string):
            if formatSpec and formatSpec.startswith("radio"):
                dependencies.add(str(fieldName) + ":" + formatSpec.split(":", 1)[-1])
            elif fieldName:
                dependencies.add(fieldName)

        return dependencies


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

    def __init__(self, lines: list[str], data: dict, buttonCallb=None, editCallb=None):
        self.lines = [Line(line) for line in lines]
        for i, line in enumerate(self.lines):
            self.fields.extend(line.getFields(i))

        self.data = data
        self.data["action"] = None
        self.focusField(0)
        self.buttonCallback = buttonCallb
        self.editCallb = editCallb

    def display(self):
        # store cursor pos:
        sys.stdout.write("\x1b7\x1b[u")
        sys.stdout.write("\x1b[0J")
        self.data.update({"char": "-", "random": randint(0, 100)})
        self.render(force=True)
        self.putCursor()

        while self.data["action"] != "submit":
            # restore cursor
            sys.stdout.write("\x1b8\x1b[u")
            char = utils.getChar()
            self.handleInput(char)
            self.data.update({"char": str(self.fieldPos), "random": randint(0, 100)})
            self.render()
            self.putCursor()

        # cleanup
        # restore cursor
        sys.stdout.write("\x1b8\x1b[u")
        # clear til end of screen
        sys.stdout.write("\x1b[0J")

        return self.data

    def focusField(self, index):
        if index < 0 or index >= len(self.fields):
            return
        dat = self.fields[index]
        self.currentFieldIndex = index
        self.fieldPos = dat[0]
        self.maxFieldLen = dat[1]
        self.fieldType = dat[2]
        self.currentField = dat[3]
        self.inFieldPos = (
            len(self.data[self.currentField])
            if self.fieldType in ("text", "number")
            else 0
        )

    def putCursor(self):
        # restore cursor
        sys.stdout.write("\x1b8\x1b[u")
        # move down
        if self.fieldPos[0] > 0:
            sys.stdout.write(f"\x1b[{self.fieldPos[0]}B")
        # move left
        sys.stdout.write(f"\x1b[{self.fieldPos[1] + self.inFieldPos}C")

        sys.stdout.flush()

    def handleInput(self, char):
        if char == utils.Key.UP:
            self.focusField(self.currentFieldIndex - 1)
        elif char == utils.Key.DOWN or (len(char) == 1 and ord(char) == 13):
            self.focusField(self.currentFieldIndex + 1)
        elif self.fieldType in ("text", "number"):
            self.textInput(char)
        elif self.fieldType in ("radio", "checkbox"):
            self.selectionInput(char)
        elif self.fieldType == "button":
            self.buttonHandler(char)

    def filterChar(self, char: str) -> bool:
        if self.fieldType == "text":
            return len(char) != 1 or not char.isprintable()
        elif self.fieldType == "number":
            return not char.isdecimal() and not (self.inFieldPos == 0 and char == "-")
        return True

    def buttonHandler(self, char):
        self.data["action"] = self.currentField

        if self.buttonCallback and self.currentField != "submit":
            self.buttonCallback(self, self.currentField, self.data)

    def selectionInput(self, char):
        if self.fieldType == "radio":
            key, val = self.currentField.split(":")
            self.data[key] = val

        if self.fieldType == "checkbox":
            self.data[self.currentField] = not self.data[self.currentField]

        if self.editCallb:
            self.editCallb(self, self.currentField)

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

        # prevent illegal numbers
        if self.fieldType == "number" and len(string) > 0:
            self.data[self.currentField] = string[0] + string[1:].replace("-", "")

        if self.editCallb:
            self.editCallb(self, self.currentField)

    def render(self, force=False):
        buffer = ""
        for line in self.lines:
            buffer += line.display(self.data, force)

        sys.stdout.write(buffer)
        sys.stdout.flush()


def buttonCallb(_, __, data):
    data["number"] += 1


def editCallb(c, name):
    if name == "test":
        c.data["mult"] = 2 * c.data["test"]


res = TUI(
    [
        "Name: {name:input:text:20}, value: {name}",
        "Name: {test:input:number:20}, value: {mult}",
        "Name: {name:input:text:20}, value: {name}",
        "{sel:radio:1} Opcja 1",
        "{sel:radio:2} Opcja 2",
        "{sel:radio:3} Opcja 3, cośtam: {sel}",
        "{sel:radio:4} Opcja 4",
        "{sel:radio:5} Opcja 5",
        "Pomocy! {number}",
        "last char {char}, random: {random}",
        "{c1:checkbox} Opcja 1 {c1}",
        "{c2:checkbox} Opcja 2 {c2}",
        "{c3:checkbox} Opcja 3 {c3}",
        "{action:ctx:Button Text}",
        "{action:submit:Zatwierdź}",
    ],
    {
        "name": "",
        "number": 2137,
        "test": "127",
        "sel": None,
        "c1": False,
        "c2": False,
        "c3": False,
        "mult": 0,
    },
    buttonCallb=buttonCallb,
    editCallb=editCallb,
).display()
print(res)
