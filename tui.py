# TUI == terminal user interface
from __future__ import annotations
from string import Formatter
from dataclasses import dataclass
import sys
import shutil
import utils
import copy


TEXT_FIELD = "\x1b[0;100;1m"
FIELD = "\x1b[0;1;34m"
FIELD_SELECTED = "\x1b[0;96;1m"
RESET = "\x1b[0m"
BACKGROUND = RESET
ERASE = "\x1b[2K"
BOLD = "\x1b[0;1m"


@dataclass(slots=True)
class FieldInfo:
    position: tuple[int, int]
    width: int
    kind: str
    name: str


class Line(Formatter):

    def __init__(self, template: str):
        super().__init__()
        self.template = ""
        self.update(template)

    def get_value(self, key: str, args, kwargs):  # pyright:ignore
        if key == "action":
            return key
        current = kwargs
        for key in key.split("."):
            if isinstance(current, dict) and key in current:
                current = current[key]
            elif (
                isinstance(current, list)
                and key.isdecimal()
                and len(current) > int(key)
            ):
                current = current[int(key)]
            else:
                return None
        return current

    def update(self, template: str):
        if template.startswith("#"):
            hash, template = template.split(" ", 1)
            self.hash = hash[1:]
        else:
            self.hash = None

        if template == self.template:
            return  # no changes

        self.template = template
        self.dependencies = self._collectDependencies()
        self.prevData: dict = {}
        self.getFields(-1)
        self.dirty = True

    def format_field(self, value, format_spec, field_name=""):
        text = str(value)

        if format_spec.startswith("input:"):
            return self._formatInput(text, format_spec)

        if format_spec.startswith("radio:"):
            return self._formatRadio(value, format_spec, field_name)

        if format_spec == "checkbox":
            return self._formatCheckbox(
                bool(value), self.prevData["focus"] == field_name
            )

        if value == "action":
            return self._formatButton(
                format_spec, self.prevData["focus"] == format_spec.split(":", 1)[0]
            )

        return super().format_field(value, format_spec)

    def display(self, data: dict, force: bool = False) -> str:
        changed = force or self.dirty or self._hasChanges(data)
        self.prevData = copy.copy(data)
        self.dirty = False

        if not changed:
            return ""

        return self.render(data)

    def render(self, data: dict) -> str:
        rendered = self._format(self.template, **data)
        return f"{ERASE}{BACKGROUND}{rendered}{RESET}"

    def _format(self, format_string, *args, **kwargs):
        result = ""

        # spacers
        totalSpacerWidth = max(shutil.get_terminal_size()[0] - self.width, 0)
        baseSpacerWidth = totalSpacerWidth // self.spacers if self.spacers > 0 else 0
        extraSpaces = totalSpacerWidth % self.spacers if self.spacers > 0 else 0
        spacerIndex = 0

        for literal_text, field_name, format_spec, conversion in self.parse(
            format_string
        ):
            if literal_text:
                result += literal_text

            if field_name == "spacer":
                spacerCount = baseSpacerWidth

                # distribute remainder across first N spacers
                if spacerIndex < extraSpaces:
                    spacerCount += 1
                spacerIndex += 1
                result += (format_spec or " ") * spacerCount

            elif field_name is not None and format_spec is not None:
                obj, _ = self.get_field(field_name, args, kwargs)
                obj = self.convert_field(obj, conversion)
                result += self.format_field(obj, format_spec, field_name)

        return result

    def getFields(self, line: int) -> list[FieldInfo]:
        fields: list[FieldInfo] = []
        cursor = 0
        spacers = 0

        for literalText, fieldName, formatSpec, _ in self.parse(self.template):
            cursor += len(literalText)

            if fieldName == "spacer":
                spacers += 1
                continue

            if not formatSpec or not fieldName:
                continue

            if formatSpec.startswith("input:"):
                _, mode, maxLen = formatSpec.split(":")
                width = int(maxLen)
                fields.append(FieldInfo((line, cursor), width, mode, fieldName))
                cursor += width
            elif formatSpec.startswith("radio:"):
                option = formatSpec.split(":", 1)[1]
                fields.append(
                    FieldInfo((line, cursor + 1), -1, "radio", f"{fieldName}:{option}")
                )
                cursor += 3
            elif formatSpec == "checkbox":
                fields.append(FieldInfo((line, cursor + 1), -1, "checkbox", fieldName))
                cursor += 3
            elif fieldName == "action":
                fields.append(
                    FieldInfo(
                        (line, cursor + 1), -1, "button", formatSpec.split(":", 1)[0]
                    )
                )
                cursor += 2 + len(formatSpec.split(":", 1)[1])
            # fallback
            else:
                cursor += len(self.format_field(0, formatSpec))

        self.width = cursor
        self.spacers = spacers
        return fields

    def _formatInput(self, text: str, formatSpec: str) -> str:
        _, _, maxLen = formatSpec.split(":")
        width = int(maxLen)
        padded = text[:width].ljust(width)
        return f"{TEXT_FIELD}{padded}{BACKGROUND}"

    def _formatRadio(self, value, formatSpec: str, field_name: str) -> str:
        option = formatSpec.split(":", 1)[1]
        marker = "x" if value == option else " "
        inFocus = self.prevData["focus"] == f"{field_name}:{option}"
        color = FIELD_SELECTED if value == option or inFocus else FIELD
        return f"{color}({marker}){BOLD if inFocus else RESET}"

    def _formatCheckbox(self, checked: bool, inFocus: bool) -> str:
        marker = "*" if checked else " "
        color = FIELD_SELECTED if checked or inFocus else FIELD
        return f"{color}[{marker}]{BACKGROUND}"

    def _formatButton(self, formatSpec: str, inFocus: bool) -> str:
        _, label = formatSpec.split(":", 1)
        color = FIELD_SELECTED if inFocus else FIELD
        return f"{FIELD}<{color}{label}{FIELD}>{BOLD if inFocus else RESET}"

    def _hasChanges(self, data: dict) -> bool:
        for dependency in self.dependencies:
            if ":" in dependency:
                key, value = dependency.split(":", 1)

                prev = self.get_value(key, [], self.prevData)
                curr = self.get_value(key, [], data)

                if prev != curr and (prev == value or curr == value):
                    return True

                continue

            if self.get_value(dependency, [], self.prevData) != self.get_value(
                dependency, [], data
            ):
                return True

        return False

    def _collectDependencies(self) -> set[str]:
        dependencies: set[str] = set()

        for _, fieldName, formatSpec, _ in self.parse(self.template):
            if not fieldName:
                continue

            if formatSpec and formatSpec.startswith("radio:"):
                option = formatSpec.split(":", 1)[1]
                dependencies.add(f"{fieldName}:{option}")
                dependencies.add(f"focus:{fieldName}:{option}")
            elif fieldName == "action" and formatSpec:
                dependencies.add(f"focus:{formatSpec.split(':', 1)[0]}")
            else:
                dependencies.add(fieldName)
                dependencies.add(f"focus:{fieldName}")

        return dependencies


class TUI:
    """
    lines: list of lines in f-string format
    {variable:input:text:20} - where 20 is maximum len
    {variable:input:number:20} - where 20 is maximum len
    {variable:radio:name} - radio button
    {variable:checkbox} - checkbox button
    {action:actionName:Button Text} - creates button actionName is the value reported in button callbacks
    {action:submit:Submit} - at least one action:submit is required per form
    data: dict[str -> any]. Although any is allowed, field placeholders have to be string
    buttonCallback: called when pressing a button
    buttonCallback(self : TUI, action : str, data : dict)
    editCallback: called when any input is changed
    editCallback(self : TUI, fieldName : str, data : dict)
    focusCallback: called when focus changes
    focusCallback(self : TUI)
    """

    def __init__(
        self,
        lines: list[str],
        data: dict,
        buttonCallback=None,
        editCallback=None,
        focusCallback=None,
    ):

        self.data = {
            **data,
            "action": None,
            "focus": None,
            # prepopulate with colors used in formatting
            **utils.colors,
        }
        self.lines = []
        self.currentFieldIndex = 0
        self.inFieldPos = 0
        self.scrollIndex = 0
        self._prevScrollIndex = 0
        self.size = (0, 0)
        self.buttonCallback = buttonCallback
        self.editCallback = editCallback
        self.focusCallback = focusCallback
        self.update(lines)
        self.focusField(0)
        print("ZUPA POMIDOROWA",self.currentFieldInfo, file=sys.stderr)

    def update(self, lines: list[str] | None = None):
        if lines is not None:
            # update existing lines
            for index, line in enumerate(lines[: len(self.lines)]):
                self.lines[index].update(line)

            # append extra lines
            for line in lines[len(self.lines) :]:
                self.lines.append(Line(line))

            # clear remaining old lines
            for line in self.lines[len(lines) :]:
                line.update("")

        self.fields: list[FieldInfo] = [
            field
            for lineIndex, line in enumerate(self.lines)
            for field in line.getFields(lineIndex)
        ]

        self.hash = {line.hash: line for line in self.lines if line.hash is not None}
        self.currentFieldIndex = min(self.currentFieldIndex, len(self.fields))
        self.focusField(self.currentFieldIndex)
        self._triggerEditCallback("")

    def display(self) -> dict:
        sys.stdout.write("\x1b[H\x1b[2J")

        self.focusField(0)
        self.scroll(force=True)
        self.render(force=True)
        self.putCursor()

        while self.data["action"] not in ("submit", "close"):

            char = utils.getChar()

            self.handleInput(char)
            self.scroll()
            self.render()
            self.putCursor()

        sys.stdout.write("\x1b[H\x1b[2J")
        sys.stdout.flush()

        return self.data

    def focusField(self, index: int, char: str | None = None):
        if index < 2 and self.currentFieldIndex == 0 and char:
            if char == utils.Key.UP:
                self.scrollIndex -= 1
                return True
            if char == utils.Key.DOWN and self.scrollIndex < self.currentFieldInfo.position[0] - 20:
                self.scrollIndex += 1
                return True
        if not (0 <= index < len(self.fields)):
            return True

        orig = self.data["focus"]

        self.currentFieldIndex = index
        self.currentFieldInfo = self.fields[index]
        self.data["focus"] = self.currentFieldInfo.name

        if self.currentFieldInfo.kind in ("text", "number"):
            current = self.data.get(self.currentFieldInfo.name, "")
            self.inFieldPos = len(current)
        else:
            self.inFieldPos = 0

        if self.focusCallback is not None:
            self.focusCallback(self, orig)

    def putCursor(self):
        line, column = self.currentFieldInfo.position
        position = line - self.scrollIndex
        sys.stdout.write("\x1b[H")

        if position > 0:
            sys.stdout.write(f"\x1b[{position}B")

        sys.stdout.write(f"\x1b[{column + self.inFieldPos}C")
        sys.stdout.flush()

    def changeInupt(self, diff=1, char: str | None = None):
        h = self.currentFieldInfo.position[0]
        while self.currentFieldInfo.position[0] == h:
            if self.focusField(self.currentFieldIndex + diff, char):
                return

    def handleInput(self, char: str):
        if char == utils.Key.UP:
            self.changeInupt(-1, char)
            return
        elif char == utils.Key.DOWN:
            self.changeInupt(1, char)
            return
        elif char == utils.Key.LEFT and self.inFieldPos <= 0:
            self.focusField(self.currentFieldIndex - 1)
            return

        elif char == utils.Key.RIGHT and (
            self.inFieldPos < 0
            or self.currentFieldInfo.width <= 0
            or self.inFieldPos == len(self.data[self.currentFieldInfo.name])
        ):
            self.focusField(self.currentFieldIndex + 1)
            return

        fieldType = self.currentFieldInfo.kind

        self.scroll(force=True)

        if fieldType in ("text", "number"):
            self.handleTextInput(char)
        elif not char.isprintable():
            return
        elif fieldType in ("radio", "checkbox"):
            self.handleSelectionInput()
        elif fieldType == "button":
            self.handleButton()

    def handleButton(self):
        action = self.currentFieldInfo.name
        self.data["action"] = action

        if self.buttonCallback and action != "submit":
            self.buttonCallback(self, action, self.data)

    def handleSelectionInput(self):
        field = self.currentFieldInfo

        if field.kind == "radio":
            key, value = field.name.split(":", 1)
            self.data[key] = value

        elif field.kind == "checkbox":
            self.data[field.name] = not self.data[field.name]

        self._triggerEditCallback(field.name)

    def handleTextInput(self, char: str):
        field = self.currentFieldInfo
        key = field.name

        text = self.data[key]

        # moving cursor
        if char == utils.Key.LEFT:
            self.inFieldPos -= 1
        elif char == utils.Key.RIGHT:
            self.inFieldPos += 1

        # deletion
        elif char == utils.Key.BACKSPACE:
            if self.inFieldPos > 0:
                text = text[: self.inFieldPos - 1] + text[self.inFieldPos :]
                self.inFieldPos -= 1
        elif char == utils.Key.DELETE:
            text = text[: self.inFieldPos] + text[self.inFieldPos + 1 :]

        elif self.isInvalidChar(char):
            return
        else:
            if len(text) >= field.width:
                return

            text = text[: self.inFieldPos] + char + text[self.inFieldPos :]
            self.inFieldPos += 1

        # prevent from creating invalid numbers
        if field.kind == "number" and text:
            text = text[0] + text[1:].replace("-", "")

        self.data[key] = text

        self.inFieldPos = max(0, self.inFieldPos)
        self.inFieldPos = min(self.inFieldPos, len(text))
        self.inFieldPos = min(self.inFieldPos, field.width)

        self._triggerEditCallback(key)

    def isInvalidChar(self, char: str) -> bool:
        fieldType = self.currentFieldInfo.kind

        if fieldType == "text":
            return len(char) != 1 or not char.isprintable()

        if fieldType == "number":
            # allow typing minus sign as first char
            return not char.isdecimal() and not (self.inFieldPos == 0 and char == "-")

        return True  # else: assume invalid

    def scroll(self, force=False):
        size = shutil.get_terminal_size().lines
        cursorIndex = self.currentFieldInfo.position[0] - self.scrollIndex
        margin = 7

        if cursorIndex < margin:
            self.scrollIndex -= margin - cursorIndex

        if cursorIndex >= size - margin and (force or self.currentFieldIndex > 0):
            self.scrollIndex += cursorIndex - (size - margin - 1)

        self.scrollIndex = min(self.scrollIndex, len(self.lines) - size)
        self.scrollIndex = max(self.scrollIndex, 0)

    def render(self, force: bool = False):
        sys.stdout.write("\x1b[H")

        size = shutil.get_terminal_size()
        # did something change?
        if self.scrollIndex != self._prevScrollIndex or self.size != size:
            # force rendering everything
            force = True
            self.size = size

        renderRange = self.lines[self.scrollIndex : self.scrollIndex + size.lines]
        output = "\n".join(line.display(self.data, force) for line in renderRange)

        self._prevScrollIndex = self.scrollIndex

        sys.stdout.write(output)
        sys.stdout.flush()

    def _triggerEditCallback(self, fieldName: str):
        if self.editCallback:
            self.editCallback(self, fieldName, self.data)
