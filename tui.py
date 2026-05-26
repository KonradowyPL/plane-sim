# TUI == Terminal User Interface
from __future__ import annotations

import shutil
import sys
from typing import Any

import utils
from tui_line import Line, FieldInfo


class TUI:
    """
    Terminal User Interface framework.

    {variable:10} - plain value
    {variable:input:text:20} - where 20 is maximum len
    {variable:input:number:20} - where 20 is maximum len
    {variable:radio:name} - radio button
    {variable:checkbox} - checkbox button
    {action:actionName:Button Text} - creates button. actionName is the value reported in button callbacks
    {action:submit:Submit} - at least one action:submit is required per form
    {spacer}, {spacer:=} - ensures that line width will be same as terminal width

    line hash: #header Welcome!
    accesible later with hash['header']

    Parameters
    ----------
    lines: List of template lines.
    data: dict[str -> any]. Although any is allowed, field placeholders have to be string
    button_callback: Called when a button is pressed.
    edit_callback: Called after any field changes.
    focus_callback: Called when focus changes.
    """

    def __init__(
        self,
        lines: list[str],
        data: dict[str, Any],
        button_callback=None,
        edit_callback=None,
        focus_callback=None,
    ):
        self.data = {
            **data,
            "action": None,
            "focus": None,
            **utils.colors,
        }

        self.lines: list[Line] = []
        self.fields: list[FieldInfo] = []
        self.hash: dict[str, Line] = {}

        self.current_field_index = 0
        self.current_field_info: FieldInfo

        self.in_field_position = 0

        self.scroll_index = 0
        self.previous_scroll_index = 0

        self.size = (0, 0)

        self.button_callback = button_callback
        self.edit_callback = edit_callback
        self.focus_callback = focus_callback

        self.update(lines)
        self.focus_field(0)

    def update(self, lines: list[str] | None = None) -> None:
        if lines is not None:
            for index, line in enumerate(lines[: len(self.lines)]):
                self.lines[index].update(line)

            for line in lines[len(self.lines) :]:
                self.lines.append(Line(line))

            for line in self.lines[len(lines) :]:
                line.update("")

        self.fields = [
            field
            for line_index, line in enumerate(self.lines)
            for field in line.get_fields(line_index)
        ]

        self.hash = {line.hash: line for line in self.lines if line.hash is not None}

        self.current_field_index = min(
            self.current_field_index,
            max(len(self.fields) - 1, 0),
        )

        self.focus_field(self.current_field_index)
        self._trigger_edit_callback("")

    def display(self) -> dict[str, Any]:
        sys.stdout.write("\x1b[H\x1b[2J")

        self.focus_field(0)
        self.scroll(force=True)
        self.render(force=True)
        self.put_cursor()

        while self.data["action"] not in ("submit", "close"):
            char = utils.getChar()

            self.handle_input(char)
            self.scroll()
            self.render()
            self.put_cursor()

        sys.stdout.write("\x1b[H\x1b[2J")
        sys.stdout.flush()

        return self.data

    def focus_field(self, index: int, char: str | None = None):
        if not self.fields:
            return True

        if index < 2 and self.current_field_index == 0 and char:
            if char == utils.Key.UP:
                self.scroll_index -= 1
                return True

            if (
                char == utils.Key.DOWN
                and self.scroll_index < self.current_field_info.position[0] - 20
            ):
                self.scroll_index += 1
                return True

        if not (0 <= index < len(self.fields)):
            return True

        previous_focus = self.data["focus"]

        self.current_field_index = index
        self.current_field_info = self.fields[index]

        self.data["focus"] = self.current_field_info.name

        if self.current_field_info.kind in ("text", "number"):
            current = self.data.get(self.current_field_info.name, "")
            self.in_field_position = len(current)
        else:
            self.in_field_position = 0

        if self.focus_callback is not None:
            self.focus_callback(self, previous_focus)

    def put_cursor(self) -> None:
        if self.current_field_info is None:
            return

        line, column = self.current_field_info.position
        visible_position = line - self.scroll_index

        sys.stdout.write("\x1b[H")

        if visible_position > 0:
            sys.stdout.write(f"\x1b[{visible_position}B")

        sys.stdout.write(f"\x1b[{column + self.in_field_position}C")
        sys.stdout.flush()

    def handle_input(self, char: str) -> None:
        if char == utils.Key.UP:
            self._change_input(-1, char)
            return

        if char == utils.Key.DOWN:
            self._change_input(1, char)
            return

        if char == utils.Key.LEFT and self.in_field_position <= 0:
            self.focus_field(self.current_field_index - 1)
            return

        if char == utils.Key.RIGHT and (
            self.in_field_position < 0
            or self.current_field_info.width <= 0
            or self.in_field_position == len(self.data[self.current_field_info.name])
        ):
            self.focus_field(self.current_field_index + 1)
            return

        field_type = self.current_field_info.kind

        self.scroll(force=True)

        if field_type in ("text", "number"):
            self.handle_text_input(char)
            return

        if not char.isprintable():
            return

        if field_type in ("radio", "checkbox"):
            self.handle_selection_input()
            return

        if field_type == "button":
            self.handle_button()

    def handle_button(self) -> None:
        action = self.current_field_info.name

        self.data["action"] = action

        if self.button_callback and action != "submit":
            self.button_callback(self, action, self.data)

    def handle_selection_input(self) -> None:
        field = self.current_field_info

        if field.kind == "radio":
            key, value = field.name.split(":", 1)
            self.data[key] = value

        elif field.kind == "checkbox":
            self.data[field.name] = not self.data[field.name]

        self._trigger_edit_callback(field.name)

    def handle_text_input(self, char: str) -> None:
        field = self.current_field_info
        key = field.name

        text = self.data[key]

        if char == utils.Key.LEFT:
            self.in_field_position -= 1

        elif char == utils.Key.RIGHT:
            self.in_field_position += 1

        elif char == utils.Key.BACKSPACE:
            if self.in_field_position > 0:
                text = (
                    text[: self.in_field_position - 1] + text[self.in_field_position :]
                )
                self.in_field_position -= 1

        elif char == utils.Key.DELETE:
            text = text[: self.in_field_position] + text[self.in_field_position + 1 :]

        elif self.is_invalid_char(char):
            return

        else:
            if len(text) >= field.width:
                return

            text = (
                text[: self.in_field_position] + char + text[self.in_field_position :]
            )
            self.in_field_position += 1

        if field.kind == "number" and text:
            text = text[0] + text[1:].replace("-", "")

        self.data[key] = text

        self.in_field_position = max(0, self.in_field_position)
        self.in_field_position = min(self.in_field_position, len(text))
        self.in_field_position = min(self.in_field_position, field.width)

        self._trigger_edit_callback(key)

    def is_invalid_char(self, char: str) -> bool:
        field_type = self.current_field_info.kind

        if field_type == "text":
            return len(char) != 1 or not char.isprintable()

        if field_type == "number":
            return not char.isdecimal() and not (
                self.in_field_position == 0 and char == "-"
            )

        return True

    def scroll(self, force: bool = False) -> None:
        terminal_height = shutil.get_terminal_size().lines
        cursor_index = self.current_field_info.position[0] - self.scroll_index

        margin = 7

        if cursor_index < margin:
            self.scroll_index -= margin - cursor_index

        if cursor_index >= terminal_height - margin and (
            force or self.current_field_index > 0
        ):
            self.scroll_index += cursor_index - (terminal_height - margin - 1)

        self.scroll_index = min(
            self.scroll_index,
            len(self.lines) - terminal_height,
        )

        self.scroll_index = max(self.scroll_index, 0)

    def render(self, force: bool = False) -> None:
        sys.stdout.write("\x1b[H")

        size = shutil.get_terminal_size()

        if self.scroll_index != self.previous_scroll_index or self.size != size:
            force = True
            self.size = size

        render_range = self.lines[self.scroll_index : self.scroll_index + size.lines]

        output = "\n".join(line.display(self.data, force) for line in render_range)

        self.previous_scroll_index = self.scroll_index

        sys.stdout.write(output)
        sys.stdout.flush()

    def _change_input(self, diff: int = 1, char: str | None = None) -> None:
        line = self.current_field_info.position[0]

        while self.current_field_info.position[0] == line:
            if self.focus_field(self.current_field_index + diff, char):
                return

    def _trigger_edit_callback(self, field_name: str) -> None:
        if self.edit_callback:
            self.edit_callback(self, field_name, self.data)
