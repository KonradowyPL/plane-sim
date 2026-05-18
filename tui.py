from string import Formatter

# TUI == terminal user interface


BACKGROUND = "\x1b[44m"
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
            return text[: int(maxLen)] + " " * suffix

        return super().format_field(value, format_spec)

    def run(self, data):
        return BACKGROUND + self.format(self.string, **data) + "\n" + RESET


formatter = Line("Name: {name:input:text:20}, value: {number}")


print(formatter.run({"name": "zupa", "number": 2}), end="")
