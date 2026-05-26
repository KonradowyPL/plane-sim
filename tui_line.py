import copy
import shutil
from dataclasses import dataclass
from string import Formatter
from typing import Any


TEXT_FIELD = "\x1b[0;100;1m"
FIELD = "\x1b[0;1;34m"
FIELD_SELECTED = "\x1b[0;96;1m"
RESET = "\x1b[0m"
ERASE = "\x1b[2K"
BOLD = "\x1b[0;1m"


@dataclass(slots=True)
class FieldInfo:
    position: tuple[int, int]
    width: int
    kind: str
    name: str


class Line(Formatter):
    """
    INTERNAL USE ONLY
    check TUI class for usage
    """

    def __init__(self, template: str):
        super().__init__()

        self.template = ""
        self.hash: str | None = None
        self.dependencies: set[str] = set()
        self.previous_data: dict[str, Any] = {}

        self.width = 0
        self.spacer_count = 0
        self.dirty = True

        self.update(template)

    def update(self, template: str) -> None:
        if template.startswith("#"):
            line_hash, template = template.split(" ", 1)
            self.hash = line_hash[1:]
        else:
            self.hash = None

        if template == self.template:
            return

        self.template = template
        self.dependencies = self._collect_dependencies()
        self.previous_data = {}
        self.get_fields(-1)
        self.dirty = True

    def display(self, data: dict[str, Any], force: bool = False) -> str:
        changed = force or self.dirty or self._has_changes(data)

        self.previous_data = copy.copy(data)
        self.dirty = False

        if not changed:
            return ""

        return self.render(data)

    def render(self, data: dict[str, Any]) -> str:
        rendered = self._format(self.template, **data)
        return f"{ERASE}{RESET}{rendered}{RESET}"

    def get_value(self, key: str, args, kwargs):  # pyright: ignore
        if key == "action":
            return key

        current = kwargs

        for part in key.split("."):
            if isinstance(current, dict) and part in current:
                current = current[part]
            elif isinstance(current, list) and part.isdecimal():
                index = int(part)
                if index < len(current):
                    current = current[index]
                else:
                    return None
            else:
                return None

        return current

    def format_field(self, value, format_spec: str, field_name: str = ""):
        text = str(value)

        if format_spec.startswith("input:"):
            return self._format_input(text, format_spec)

        if format_spec.startswith("radio:"):
            return self._format_radio(value, format_spec, field_name)

        if format_spec == "checkbox":
            return self._format_checkbox(
                bool(value),
                self.previous_data["focus"] == field_name,
            )

        if value == "action":
            return self._format_button(
                format_spec,
                self.previous_data["focus"] == format_spec.split(":", 1)[0],
            )

        return super().format_field(value, format_spec)

    def get_fields(self, line_index: int) -> list[FieldInfo]:
        fields: list[FieldInfo] = []
        cursor = 0
        spacer_count = 0

        for literal_text, field_name, format_spec, _ in self.parse(self.template):
            cursor += len(literal_text)

            if field_name == "spacer":
                spacer_count += 1
                continue

            if not field_name or not format_spec:
                continue

            if format_spec.startswith("input:"):
                _, field_type, max_length = format_spec.split(":")
                width = int(max_length)

                fields.append(
                    FieldInfo(
                        position=(line_index, cursor),
                        width=width,
                        kind=field_type,
                        name=field_name,
                    )
                )
                cursor += width
                continue

            if format_spec.startswith("radio:"):
                option = format_spec.split(":", 1)[1]

                fields.append(
                    FieldInfo(
                        position=(line_index, cursor + 1),
                        width=-1,
                        kind="radio",
                        name=f"{field_name}:{option}",
                    )
                )
                cursor += 3
                continue

            if format_spec == "checkbox":
                fields.append(
                    FieldInfo(
                        position=(line_index, cursor + 1),
                        width=-1,
                        kind="checkbox",
                        name=field_name,
                    )
                )
                cursor += 3
                continue

            if field_name == "action":
                action_name, label = format_spec.split(":", 1)

                fields.append(
                    FieldInfo(
                        position=(line_index, cursor + 1),
                        width=-1,
                        kind="button",
                        name=action_name,
                    )
                )
                cursor += 2 + len(label)
                continue

            cursor += len(self.format_field(0, format_spec))

        self.width = cursor
        self.spacer_count = spacer_count

        return fields

    def _format(self, format_string: str, *args, **kwargs) -> str:
        result = ""

        terminal_width = shutil.get_terminal_size()[0]
        extra_width = max(terminal_width - self.width, 0)

        base_spacer_width = (
            extra_width // self.spacer_count if self.spacer_count > 0 else 0
        )
        extra_spaces = extra_width % self.spacer_count if self.spacer_count > 0 else 0

        spacer_index = 0

        for literal_text, field_name, format_spec, conversion in self.parse(
            format_string
        ):
            if literal_text:
                result += literal_text

            if field_name == "spacer":
                spacer_width = base_spacer_width

                if spacer_index < extra_spaces:
                    spacer_width += 1

                spacer_index += 1
                result += (format_spec or " ") * spacer_width
                continue

            if field_name is None or format_spec is None:
                continue

            obj, _ = self.get_field(field_name, args, kwargs)
            obj = self.convert_field(obj, conversion)

            result += self.format_field(obj, format_spec, field_name)

        return result

    def _format_input(self, text: str, format_spec: str) -> str:
        _, _, max_length = format_spec.split(":")

        width = int(max_length)
        padded = text[:width].ljust(width)

        return f"{TEXT_FIELD}{padded}{RESET}"

    def _format_radio(self, value, format_spec: str, field_name: str) -> str:
        option = format_spec.split(":", 1)[1]

        selected = value == option
        focused = self.previous_data["focus"] == f"{field_name}:{option}"

        marker = "x" if selected else " "
        color = FIELD_SELECTED if selected or focused else FIELD

        return f"{color}({marker}){BOLD if focused else RESET}"

    def _format_checkbox(self, checked: bool, focused: bool) -> str:
        marker = "*" if checked else " "
        color = FIELD_SELECTED if checked or focused else FIELD

        return f"{color}[{marker}]{RESET}"

    def _format_button(self, format_spec: str, focused: bool) -> str:
        _, label = format_spec.split(":", 1)

        color = FIELD_SELECTED if focused else FIELD

        return f"{FIELD}<{color}{label}{FIELD}>{BOLD if focused else RESET}"

    def _has_changes(self, data: dict[str, Any]) -> bool:
        for dependency in self.dependencies:
            if ":" in dependency:
                key, value = dependency.split(":", 1)

                previous = self.get_value(key, [], self.previous_data)
                current = self.get_value(key, [], data)

                if previous != current and (previous == value or current == value):
                    return True

                continue

            if self.get_value(dependency, [], self.previous_data) != self.get_value(
                dependency,
                [],
                data,
            ):
                return True

        return False

    def _collect_dependencies(self) -> set[str]:
        dependencies: set[str] = set()

        for _, field_name, format_spec, _ in self.parse(self.template):
            if not field_name:
                continue

            if format_spec and format_spec.startswith("radio:"):
                option = format_spec.split(":", 1)[1]

                dependencies.add(f"{field_name}:{option}")
                dependencies.add(f"focus:{field_name}:{option}")
                continue

            if field_name == "action" and format_spec:
                action_name = format_spec.split(":", 1)[0]
                dependencies.add(f"focus:{action_name}")
                continue

            dependencies.add(field_name)
            dependencies.add(f"focus:{field_name}")

        return dependencies
