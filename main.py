import math
import random
import sys
import threading
from renderer import Renderer
import tui
from utils import Key

AIRPORT_SIZE = 20
FIX_PRICE = 5


def distance(a: tuple[int, int], b: tuple[float, float]):
    dx = a[0] - b[0]
    dy = a[1] - b[1]
    return math.sqrt(dx * dx + dy * dy)


def reward(people, distance):
    return int(distance * 0.9 + people * 0.1)


class Airport:
    x: int
    y: int
    angle: int
    name: str
    index: int
    game: "Game"
    # index -> number
    passengers: dict[int, int]

    def __init__(self, game: "Game"):
        self.game = game

        for _ in range(10):
            x = random.randint(0, game.mapSize)
            y = random.randint(0, game.mapSize)
            # check for collisions with other airports

            succes = True
            for other in game.airports:
                dst = distance((other.x, other.y), (x, y))
                if dst < AIRPORT_SIZE:
                    succes = False
                    break

            if not succes:
                continue

            self.x = x
            self.y = y
            self.angle = random.randint(0, 360)
            self.index = len(game.airports)
            self.passengers = {}
            self.name = f"Lotnisko costam {self.index}"
            self.game.airports.append(self)
            break


class Plane:
    x: int
    y: int
    angle: int
    game: "Game"
    airport: int
    fuel: float
    money: float
    # airport index -> people, money
    passengers: dict[int, list[int]]

    def __init__(self, x: int, y: int, angle: int, fuel: float, game, airport):
        self.x = x
        self.y = y
        self.angle = angle
        self.fuel = fuel
        self.maxFuel = 150
        self.game = game
        self.airport = airport
        self.passengers = {}
        self.money = 100
        self.hullPrec = 67
        self.fuelPrice = 5.2  # fuel price in PLN per L

    def buttonCallback(self, c: tui.TUI, action: str, data):
        if action.startswith("take"):
            _, ap = action.split("_")
            ap = int(ap)
            # take passengers
            passengers = self.game.airports[self.airport].passengers.pop(ap)
            other = self.game.airports[ap]
            money = reward(passengers, distance((self.x, self.y), (other.x, other.y)))
            if not self.passengers.get(ap):
                self.passengers[ap] = [0, 0]
            self.passengers[ap][0] += passengers
            self.passengers[ap][1] += money

            data["action"] = "close"
        elif action == "selAirport":
            data["dest"] = self.displayAirportList(data["dest"])
            data["action"] = "close"

        elif action == "fuel_buy":
            liters = int(data["fuel_l"])
            price = liters * self.fuelPrice
            self.money -= price
            self.fuel += liters
            data["fuel_l"] = data["fuel_cost"] = "0"
            c._triggerEditCallback("")

    def runStep(self):
        # ask user for destination
        data = {}
        while data.get("action") != "submit" or not data.get("dest"):
            data = self.displayTUI(data)

        # fuel cost
        newAirport = int(data["dest"])
        self.airport = newAirport
        fuelCost = distance(
            (self.game.airports[newAirport].x, self.game.airports[newAirport].y),
            (self.x, self.y),
        )
        self.fuel -= fuelCost
        if self.fuel < 0:
            print("zabrakło ci paliwa :(")
            exit(0)

        # update variables
        self.x = self.game.airports[self.airport].x
        self.y = self.game.airports[self.airport].y
        self.angle = self.game.airports[self.airport].angle

        # dropoff passengers
        if self.airport in self.passengers:
            num, money = self.passengers.pop(self.airport)
            self.money += money

    def editCallback(self, c: tui.TUI, action: str, data):
        data["fuelPrec"] = int(self.fuel / self.maxFuel * 100)
        data["fuelBar"] = "█" * int(self.fuel / self.maxFuel * 20)
        data["hullBar"] = "█" * int(self.hullPrec / 100 * 20)
        data["fixPrice"] = (100 - self.hullPrec) * FIX_PRICE
        if action == "fuel_l" and data["fuel_l"].isdecimal():
            data["fuel_cost"] = str(int(int(data["fuel_l"]) * self.fuelPrice))
        if action == "fuel_cost" and data["fuel_cost"].isdecimal():
            data["fuel_l"] = str(int(int(data["fuel_cost"]) / self.fuelPrice))

    def focusCallback(self, c: tui.TUI, previous: str):
        # force fuel_cost & fuel_l to be valid numbers:
        if previous == "fuel_cost":
            fuel_cost = (
                int(c.data["fuel_cost"]) if c.data["fuel_cost"].isdecimal() else 0
            )
            fuel_cost = max(0, fuel_cost)
            fuel_cost = min(fuel_cost, self.money)
            fuel_cost = min(fuel_cost, int(self.maxFuel - self.fuel) * self.fuelPrice)
            if c.data["fuel_cost"] != str(fuel_cost):
                c.data["fuel_cost"] = str(fuel_cost)
                c._triggerEditCallback("fuel_cost")

        if previous == "fuel_l":
            fuel_l = int(c.data["fuel_l"]) if c.data["fuel_l"].isdecimal() else 0
            fuel_l = max(0, fuel_l)
            fuel_l = min(fuel_l, self.maxFuel - self.fuel)
            fuel_l = min(fuel_l, int(self.money / self.fuelPrice))
            if c.data["fuel_l"] != str(fuel_l):
                c.data["fuel_l"] = str(fuel_l)
                c._triggerEditCallback("fuel_l")

    def displayTUI(self, data={}):
        current = self.game.airports[self.airport]
        f = filter(lambda ap: (ap.index in current.passengers), self.game.airports)
        airports = sorted(f, key=lambda a: distance((a.x, a.y), (self.x, self.y)))

        # choosedExternal = data.get("dest") in self.passengers.keys()
        choosedExternal = "dest" in data

        dat = [
            "+{spacer:=}+",
            "║{spacer}super misja - lotnisko zaq1@WSX{spacer}║",
            "+{spacer:=}+",
            "║{spacer}║",
            "║ PALIWO{spacer}PIENIĄDZE ║",
            "║ --------------------{spacer}-------------------- ║",
            "║ Zbiornik: {player.fuel:04} L / {player.maxFuel:04} L [{fuelBar:20}] {fuelPrec:3}% {spacer} {player.money:5.0f} PLN ║",
            "║ Kup paliwo: {fuel_l:input:number:5} L  -  {fuel_cost:input:number:5} PLN ({player.fuelPrice:1.02f} PLN / L) {action:fuel_buy:KUP} {spacer}║",
            "║{spacer}║",
            "║ KADŁUB SAMOLOTU {spacer}║",
            "║ Stan: {player.hullPrec:3}%  [{hullBar:20}] {action:fix:NAPRAW} - {fixPrice:3} PLN {spacer}║",
            "║{spacer}║",
            "+{spacer:=}+",
            "║{spacer}OCZEKUJĄCY PASAŻEROWIE:{spacer}║",
            "║                   {spacer}DESTYNACJA          {spacer}PASAŻERÓW{spacer}ZAPŁATA {spacer}ODLEGŁOŚĆ{spacer}║",
            "+{spacer:-}+",
            "║ {action:take_1:Zabież na pokład}{spacer}Wershau             {spacer}  69 os. {spacer}2137 PLN{spacer}   100 km{spacer}║",
            "║ {action:take_1:Zabież na pokład}{spacer}Wershau             {spacer}  69 os. {spacer}2137 PLN{spacer}   100 km{spacer}║",
            "║ {action:take_1:Zabież na pokład}{spacer}Wershau             {spacer}  69 os. {spacer}2137 PLN{spacer}   100 km{spacer}║",
            "║ {action:take_1:Zabież na pokład}{spacer}Wershau             {spacer}  69 os. {spacer}2137 PLN{spacer}   100 km{spacer}║",
            "║ {action:take_1:Zabież na pokład}{spacer}Wershau             {spacer}  69 os. {spacer}2137 PLN{spacer}   100 km{spacer}║",
            "║ {action:take_1:Zabież na pokład}{spacer}Wershau             {spacer}  69 os. {spacer}2137 PLN{spacer}   100 km{spacer}║",
            "║{spacer}║",
            "+{spacer:=}+",
            "║{spacer}║",
            "║{spacer}PASAŻEROWIE NA POKŁADZIE:{spacer}║",
            "║                   {spacer}DESTYNACJA          {spacer}PASAŻERÓW{spacer} ZAPŁATA {spacer}ODLEGŁOŚĆ{spacer}║",
            "+{spacer:-}+",
            "║ {dest:radio:0}               {spacer}Wershau             {spacer}  69 os. {spacer} 2137 PLN{spacer}   100 km{spacer}║",
            "║ {dest:radio:1}               {spacer}Wershau             {spacer}  69 os. {spacer} 2137 PLN{spacer}   100 km{spacer}║",
            "║ {dest:radio:2}               {spacer}Wershau             {spacer}  69 os. {spacer} 2137 PLN{spacer}   100 km{spacer}║",
            "║ {dest:radio:3}               {spacer}Wershau             {spacer}  69 os. {spacer} 2137 PLN{spacer}   100 km{spacer}║",
            "║ {dest:radio:4}               {spacer}Wershau             {spacer}  69 os. {spacer} 2137 PLN{spacer}   100 km{spacer}║",
            "║ {dest:radio:5}               {spacer}Wershau             {spacer}  69 os. {spacer} 2137 PLN{spacer}   100 km{spacer}║",
            "║{spacer}║",
            "+{spacer:=}+",
            "║{spacer} AKTUALNY CEL LOTU {spacer}║",
            "║                   {spacer}Wershau             {spacer}  69 os. {spacer} 2137 PLN{spacer}   100 km{spacer}║",
            "║{spacer}║",
            "║{action:selAirport: Zobacz Wszystkie lotniska }          {action:submit: WYLOT }{spacer}║",
            "+{spacer:=}+",
        ]

        screen = tui.TUI(
            dat,
            {
                "dest": None,
                "player": self,
                "fuel_l": "0",
                "fuel_cost": "0",
                **data,
            },
            buttonCallback=self.buttonCallback,
            editCallback=self.editCallback,
            focusCallback=self.focusCallback,
        )
        screen._triggerEditCallback("")

        return screen.display()

    def displayAirportList(self, dest=None):
        # switch to alternate screen buffer, clear screen, move cursor to home
        sys.stdout.write("\x1b[?1049h\x1b[H\x1b[2J")

        airports = sorted(
            self.game.airports, key=lambda a: distance((a.x, a.y), (self.x, self.y))
        )
        data = tui.TUI(
            [
                "Wszyskie lotniska:",
                *[
                    f"{{dest:radio:{airport.index}}} {airport.name} ({int(distance((airport.x, airport.y), (self.x, self.y)))} km)"
                    for airport in airports
                ],
                "{action:submit:Potwiedź}",
            ],
            {"dest": dest},
        ).display()
        # switch to primarry buffer
        sys.stdout.write("\x1b[?1049l")
        return data["dest"]


class Game:
    num: int
    mapSize: int

    player: Plane
    renderer: Renderer
    airports: list[Airport] = []

    def __init__(self, num: int, mapSize: int):
        self.num = num
        self.mapSize = mapSize
        self.generate()
        self.player = Plane(
            self.airports[0].x, self.airports[0].y, self.airports[0].angle, 100, self, 0
        )
        # self.renderer = Renderer(self)

    def mainLoop(self):
        try:
            while True:
                self.player.runStep()
                self.renderer.render()
        except KeyboardInterrupt:
            # self.renderer.stop()
            sys.stdout.write("\x1b[?1049l\x1b8\x1b[u\x1b[0J")

    def generate(self):
        # spawn airports
        for i in range(self.num):
            Airport(self)
        # create routes
        for i in range(len(self.airports)):
            ap = self.airports[i]
            for _ in range(3):
                goal = random.randint(0, len(self.airports))
                if goal == ap.index:
                    continue
                ap.passengers[goal] = random.randint(10, 100)


def main():
    game = Game(10, 100)
    threading.Thread(target=game.mainLoop).start()
    # game.renderer.start()


if __name__ == "__main__":
    main()
