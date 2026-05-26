import tui


class Menu:
    def __init__(self):
        self.data = {
            "airplane_name": "",
            "map_size": "100",
            "airport_count": "30",
            "start_fuel": "600",
            "max_fuel": "600",
            "start_money": "0",
            "start_hull": "100",
            "win_passengers": "1000",
            "max_passengers": "150",
            "start_x": "50",
            "start_y": "50",
            "start_angle": "0",
        }

    def generate_tui(self):
        return [
            "+{spacer:=}+",
            "║ KONFIGURACJA GRY {spacer}║",
            "+{spacer:=}+",
            "║ Nazwa samolotu: {airplane_name:input:text:20} {spacer}║",
            "║ Rozmiar mapy: {map_size:input:number:5} {spacer}║",
            "║ Liczba lotnisk: {airport_count:input:number:5} {spacer}║",
            "║ Pojemność samolotu: {max_passengers:input:number:10} {spacer}║",
            "║{spacer}║",
            "║ POZYCJA STARTOWA {spacer}║",
            "║ Start X: {start_x:input:number:5} {spacer}║",
            "║ Start Y: {start_y:input:number:5} {spacer}║",
            "║ Kąt startowy: {start_angle:input:number:5} {spacer}║",
            "║{spacer}║",
            "║ STARTOWE PARAMETRY {spacer}║",
            "║ Paliwo startowe: {start_fuel:input:number:10} L {spacer}║",
            "║ Maksymalne paliwo: {max_fuel:input:number:10} L {spacer}║",
            "║ Pieniądze startowe: {start_money:input:number:10} PLN {spacer}║",
            "║ Stan kadłuba: {start_hull:input:number:5} % {spacer}║",
            "║ Cel przewiesienia pasażerów (wygrana): {win_passengers:input:number:10} {spacer}║",
            "║{spacer}║",
            "║{action:submit: START GRY }{spacer}║",
            "+{spacer:=}+",
        ]

    def display(self):
        tuiInstance = tui.TUI(
            self.generate_tui(),
            self.data,
            focus_callback=self.focus_callback,
        )
        return tuiInstance.display()

    def focus_callback(self, c, prev):
        data = c.data

        def clamp_int(v, minV, maxV):
            if not str(v).isdecimal():
                return minV
            return max(minV, min(int(v), maxV))

        data["map_size"] = str(clamp_int(data["map_size"], 20, 150))
        data["airport_count"] = str(clamp_int(data["airport_count"], 10, 100))
        data["max_passengers"] = str(clamp_int(data["max_passengers"], 50, 200))

        data["start_fuel"] = str(clamp_int(data["start_fuel"], 1, 10000))
        data["max_fuel"] = str(clamp_int(data["max_fuel"], 1, 10000))

        data["start_money"] = str(clamp_int(data["start_money"], 0, 10000))
        data["start_hull"] = str(clamp_int(data["start_hull"], 1, 100))

        data["win_passengers"] = str(clamp_int(data["win_passengers"], 1, 100000))

        if data["map_size"]:
            map_size = int(data["map_size"])
            data["start_x"] = str(clamp_int(data["start_x"], 0, map_size - 1))

            data["start_y"] = str(clamp_int(data["start_y"], 0, map_size - 1))

            # angle 0-359
            data["start_angle"] = str(clamp_int(data["start_angle"], 0, 359))

        # validate fuel
        if (
            data["start_fuel"]
            and data["max_fuel"]
            and int(data["start_fuel"]) > int(data["max_fuel"])
        ):
            data["start_fuel"] = data["max_fuel"]
