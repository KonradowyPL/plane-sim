import math
import random
import sys
import threading
from renderer import Renderer
import tui
from airport import Airport
import time

SATELITE_SIZE = 5
HUB_SIZE = 10
FIX_PRICE = 5
BASE_FUEL_PRICE = 5
FUEL_PER_KM = 2

BANNER = "║                   {spacer}DESTYNACJA          {spacer}       PASAŻERÓW{spacer}        ZAPŁATA {spacer}ODLEGŁOŚĆ{spacer}║"


def distance(a: tuple[int, int], b: tuple[float, float]):
    dx = a[0] - b[0]
    dy = a[1] - b[1]
    return math.sqrt(dx * dx + dy * dy)


def reward(people, distance):
    return int((distance + people * 0.6) * BASE_FUEL_PRICE * FUEL_PER_KM * 0.6)


class Plane:
    x: int
    y: int
    angle: int
    game: "Game"
    airport: Airport
    fuel: float
    money: float
    # airport index -> people, money
    passengers: dict[int, list[int]]
    _hasBtn = False

    def __init__(self, x: int, y: int, angle: int, fuel: float, game, airport: Airport):
        self.x = x
        self.y = y
        self.angle = angle
        self.fuel = 300 * FUEL_PER_KM
        self.maxFuel = 300 * FUEL_PER_KM
        self.game = game
        self.airport = airport
        self.passengers = {}
        self.money = 0
        self.hullPrec = 67
        self.passengerCount = 0
        self.maxPassengers = 150
        self.moveEvents = {
            "fuel": 0,
            "money": 0,
            "dropoff": 0,
            "take": 0,
            "start": self.airport,
        }

    def buttonCallback(self, c: tui.TUI, action: str, data):
        if action.startswith("take"):
            _, ap = action.split("_")
            ap = int(ap)
            # take passengers
            passengers = self.airport.passengers[ap]
            if self.passengerCount + passengers > self.maxPassengers:
                return
            other = self.game.airports[ap]
            money = reward(passengers, distance((self.x, self.y), (other.x, other.y)))
            if not self.passengers.get(ap):
                self.passengers[ap] = [0, 0]
            self.passengers[ap][0] += passengers
            self.passengers[ap][1] += money
            self.passengerCount += passengers
            self.airport.passengers.pop(ap)
            self.moveEvents["take"] += passengers

            c.update(self.generateTUI())
        elif action == "selAirport":
            data["dest"] = self.displayAirportList(data["dest"])
            c.render(force=True)
            if data["dest"] is not None:
                c._triggerEditCallback("dest")

        elif action == "fuel_buy":
            liters = int(data["fuel_l"])
            price = liters * self.airport.fuelPrice
            self.money -= price
            self.fuel += liters
            data["fuel_l"] = data["fuel_cost"] = "0"
            c._triggerEditCallback("")
            self.moveEvents["fuel"] += liters

        elif action == "fix" and self.money >= data["fixPrice"]:
            self.money -= data["fixPrice"]
            self.hullPrec = 100
            data["fixPrice"] = 0
            c._triggerEditCallback("")
            c.render(force=True)

    def land(self, apIndex):
        self.airport = self.game.airports[apIndex]
        fuelCost = (
            distance(
                (self.airport.x, self.airport.y),
                (self.x, self.y),
            )
            * FUEL_PER_KM
        )
        self.moveEvents["fuel_use"] = min(fuelCost, self.fuel)
        self.moveEvents["distance"] = distance(
            (self.airport.x, self.airport.y),
            (self.x, self.y),
        )

        self.fuel -= fuelCost
        self.hullPrec -= random.randint(1, self.game.wind * 4)
        if self.fuel < 0:
            return self.stop("Przegrałeś: Zabrakło ci paliwa")

        if self.hullPrec <= 0:
            return self.stop("Przegrałeś: Samolot ci się rozbił")

        # update variables
        self.x = self.airport.x
        self.y = self.airport.y
        self.angle = self.airport.angle

        # dropoff passengers
        if self.airport.index in self.passengers:
            num, money = self.passengers.pop(self.airport.index)
            self.passengerCount -= num
            self.money += money
            self.moveEvents["dropoff"] += num
            self.moveEvents["money"] += money

    def runStep(self):
        # ask user for destination
        data = self.displayTUI()
        if data["dest"] is None:
            return

        # fuel cost
        newAirport = int(data["dest"])

        self.land(newAirport)
        self.game.randomEvent()
        if self.game.running:
            self.summariseMove()
        self.game.renderer.animatePlayer(self.airport)

    def summariseMove(self):
        data = self.moveEvents
        string = [
            "+{spacer:=}+",
            f"║ RUCH #{self.game.moveNum}{{spacer}}║",
        ]
        if (data["take"]) > 0:
            string.append(f"║ > Zabrano {(data['take'])} pasażerów{{spacer}}║")

        if data["fuel"] > 0:
            string.append(
                f"║ > Kupiono {data['fuel']} L paliwa za {(data['fuel'] * data['start'].fuelPrice):.0f} PLN{{spacer}}║"
            )

        if data.get("event"):
            string.append(f"║ > Losowe wydażenie: {data['event']}{{spacer}}║")

        string.append(
            f"║ > Wyleciano z lotniska {data['start'].name}{{spacer}}║",
        )

        string.append(
            f"║ > Doleciano na lotnisko {self.airport.name}, używając {data['fuel_use']:.0f} L paliwa{{spacer}}║",
        )

        if data["dropoff"] > 0:
            string.append(
                f"║ > Wysadzono {(data['dropoff'])} pasażerów i zarobiono {data['money']} PLN {{spacer}}║"
            )

        self.moveEvents = {
            "fuel": 0,
            "money": 0,
            "dropoff": 0,
            "take": 0,
            "start": self.airport,
        }

        self.game.previousMoves.extend(string)

    def editCallback(self, c: tui.TUI, action: str, data):
        data["fuelPrec"] = math.ceil(self.fuel / self.maxFuel * 100)
        data["fuelBar"] = ("█" * math.ceil(self.fuel / self.maxFuel * 20)).ljust(
            20, "_"
        )
        data["hullBar"] = ("█" * math.ceil(self.hullPrec / 100 * 20)).ljust(20, "_")
        data["passengerBar"] = (
            "█" * math.ceil(self.passengerCount / self.maxPassengers * 20)
        ).ljust(20, "_")
        data["fixPrice"] = (100 - self.hullPrec) * FIX_PRICE
        if action == "fuel_l" and data["fuel_l"].isdecimal():
            data["fuel_cost"] = str(int(int(data["fuel_l"]) * self.airport.fuelPrice))
        if action == "fuel_cost" and data["fuel_cost"].isdecimal():
            data["fuel_l"] = str(int(int(data["fuel_cost"]) / self.airport.fuelPrice))
        if action.startswith("dest"):
            line = c.hash["dest"]
            dest = int(data["dest"])
            line.update(
                "#dest ║                   "
                + self.displayAirport(
                    dest,
                    self.passengers.get(dest, [0])[0],
                    self.passengers.get(dest, [0, 0])[1],
                )
                + "║"
            )
            if not self._hasBtn:
                line = c.hash["btn"]
                line.update(
                    "║{action:selAirport: Zobacz Wszystkie lotniska }          {action:submit: WYLOT }{spacer}║"
                )
                self._hasBtn = True
                c.update()

    def focusCallback(self, c: tui.TUI, previous: str):
        # highlight airport
        if c.currentFieldInfo.name.startswith("dest:"):
            hover = c.currentFieldInfo.name.split(":", 1)[1]
            self.game.renderer.render(int(hover))
        elif c.currentFieldInfo.name.startswith("take_"):
            hover = c.currentFieldInfo.name.split("_", 1)[1]
            self.game.renderer.render(int(hover))
        elif (previous or "").startswith("dest:") or (previous or "").startswith(
            "take_"
        ):
            self.game.renderer.render(None)

        # ensure fuel_cost and focus_l are within bounds and are ints
        def clampInt(value: str, minimum: int, maximum: int) -> int:
            if not value.isdecimal():
                return minimum
            return int(max(minimum, min(int(value), maximum)))

        fieldLimits = {
            "fuel_cost": min(
                self.money,
                int(self.maxFuel - self.fuel) * self.airport.fuelPrice,
            ),
            "fuel_l": min(
                int(self.maxFuel - self.fuel),
                int(self.money / self.airport.fuelPrice),
            ),
        }

        if previous not in fieldLimits:
            return

        newValue = clampInt(c.data[previous], 0, fieldLimits[previous])

        if c.data[previous] != str(newValue):
            c.data[previous] = str(newValue)
            c._triggerEditCallback(previous)

    def displayTUI(self):
        self._hasBtn = False
        return tui.TUI(
            self.generateTUI(),
            {
                "dest": None,
                "player": self,
                "fuel_l": "0",
                "fuel_cost": "0",
            },
            buttonCallback=self.buttonCallback,
            editCallback=self.editCallback,
            focusCallback=self.focusCallback,
        ).display()

    def generateTUI(self):
        f = filter(lambda ap: (ap.index in self.airport.passengers), self.game.airports)
        passengerAirports = sorted(
            f,
            key=lambda a: reward(
                self.airport.passengers[a.index],
                distance((a.x, a.y), (self.x, self.y)),
            ),
            reverse=True,
        )
        return [
            *self.game.previousMoves,
            "+{spacer:=}+",
            "║ Ruch #{player.game.moveNum:<3}{spacer}{player.game.missionName:>27} - Lotnisko {player.airport.name:20}{spacer}║",
            "+{spacer:=}+",
            "║{spacer}║",
            "║ PALIWO{spacer}PIENIĄDZE ║",
            "║ --------------------{spacer}-------------------- ║",
            "║ Zbiornik: {player.fuel:04.0f} L / {player.maxFuel:04} L [{fuelBar:20}] {fuelPrec:3}% {spacer} {player.money:5.0f} PLN ║",
            "║ Kup paliwo: {fuel_l:input:number:5} L  -  {fuel_cost:input:number:5} PLN ({player.airport.fuelPrice:1.02f} PLN / L) {action:fuel_buy:KUP} {spacer}║",
            "║{spacer}║",
            "║ KADŁUB SAMOLOTU {spacer} PASAŻEROWIE ║",
            "║ Stan: {player.hullPrec:3}%  [{hullBar:20}] {action:fix:NAPRAW} - {fixPrice:3} PLN {spacer}"
            "[{passengerBar:20}] {player.passengerCount:3} / {player.maxPassengers:3} ║",
            "║{spacer}║",
            "+{spacer:=}+",
            "║{spacer}OCZEKUJĄCY PASAŻEROWIE:{spacer}║",
            *(
                [
                    BANNER,
                    "+{spacer:-}+",
                    *[
                        f"║ {{action:take_{airport.index}:Zabież na pokład}}{self.displayAirport(airport)}║"
                        for airport in passengerAirports
                    ],
                    "║{spacer}║",
                ]
                if len(passengerAirports) > 0
                else ["║{spacer}(brak oczekujących pasażerów na tym lotnisku){spacer}║"]
            ),
            *(
                [
                    "+{spacer:=}+",
                    "║{spacer}║",
                    "║{spacer}PASAŻEROWIE NA POKŁADZIE:{spacer}║",
                    BANNER,
                    "+{spacer:-}+",
                    *[
                        f"║ {{dest:radio:{airport}}}               {self.displayAirport(airport,  data[0], data[1])}║"
                        for (airport, data) in self.passengers.items()
                    ],
                    "║{spacer}║",
                ]
                if len(self.passengers) > 0
                else []
            ),
            "+{spacer:=}+",
            "║{spacer}  AKTUALNY CEL LOTU: {spacer}║",
            "#dest ║{spacer}Brak wybranego lotniska{spacer}║",
            "║{spacer}║",
            "#btn ║{action:selAirport: Zobacz Wszystkie lotniska }{spacer}║",
            "+{spacer:=}+",
        ]

    def displayAirport(self, airport: Airport | int, passengers=None, rew=None) -> str:
        if isinstance(airport, int):
            airport = self.game.airports[airport]

        dst = distance((self.x, self.y), (airport.x, airport.y))

        if passengers is None:
            passengers = self.airport.passengers[airport.index]
        if rew is None:
            rew = reward(passengers, dst)

        return (
            f"{{spacer}}{{spacer}}{airport.name:20}{{spacer}}{{spacer}}"
            + (
                f"{passengers:12} os.{{spacer}}{{spacer}}{rew:12} PLN"
                if rew > 0
                else "{spacer}{spacer}BRAK PASAŻERÓW DLA TEGO KIERUNKU"
            )
            + f"{{spacer}}{{spacer}}{dst:6.0f} km{{spacer}}{{spacer}}"
        )

    def displayAirportList(self, dest=None):
        airports = sorted(
            self.game.airports, key=lambda a: distance((a.x, a.y), (self.x, self.y))
        )
        data = tui.TUI(
            [
                "Wszyskie lotniska:",
                BANNER,
                *[
                    f"║ {{dest:radio:{airport.index}}}               {self.displayAirport(airport,self.passengers.get(airport.index, [0])[0],self.passengers.get(airport.index, [0, 0])[1],)}║"
                    for airport in airports[1:]
                ],
                "{action:submit:Potwiedź}",
            ],
            {"dest": dest},
        ).display()
        return data["dest"]

    def stop(self, reason: str):
        self.game.running = False

        string = [
            "+{spacer:=}+",
            f"║ RUCH #{self.game.moveNum}{{spacer}}║",
            f"║ {reason}{{spacer}}║",
            "+{spacer:=}+",
            "║{action:submit: Wyjdź }{spacer}║",
            "+{spacer:=}+",
        ]
        self.game.previousMoves.extend(string)


class Game:
    num: int
    mapSize: int

    player: Plane
    renderer: Renderer
    airports: list[Airport] = []
    missionName = "zupa pomidorowa"
    previousMoves = []
    moveNum = 1
    running = True

    wind = 1

    def __init__(self, num: int, mapSize: int):
        self.num = num
        self.mapSize = mapSize
        self.generate(num, mapSize)
        self.player = Plane(
            self.airports[0].x,
            self.airports[0].y,
            self.airports[0].angle,
            100,
            self,
            self.airports[0],
        )
        self.renderer = Renderer(self)
        self.renderer.path.append((self.airports[0].x, self.airports[0].y))

    def mainLoop(self):
        try:
            sys.stdout.write("\x1b[?1049h\x1b[H\x1b[2J")
            while self.running:
                self.player.runStep()
                self.moveNum += 1
            tui.TUI(self.previousMoves, {}).display()
        except KeyboardInterrupt:
            self.renderer.stop()
            sys.stdout.write("\x1b[?1049l\x1b8\x1b[u\x1b[0J")

    def randomEvent(self):
        if random.randint(0, 10) == 0:
            self.player.moveEvents["event"] = (
                "Większy wiatr: większa szansa na nie udane lądowanie, kadłub się szybciej zużywa!"
            )
            self.wind += random.randint(2, 4)
        elif random.randint(0, 15) == 0:
            self.player.moveEvents["event"] = (
                "Kryzys paliwowy: Ktoś napadł na rafinerię paliwa, przez to jest ono droższe!"
            )
            for ap in self.airports:
                ap.fuelPrice *= 1.2
        elif random.randint(0, 15) == 0:
            self.player.moveEvents["event"] = (
                "Pandemia: wiele mniejszych kierunków zostało zamkniętych!"
            )
            for ap in self.airports:
                for other, num in list(ap.passengers.items()):
                    newNum = int(num * random.uniform(0.5, 0.7)) - random.randint(0, 20)

                    if newNum < 0:
                        del ap.passengers[other]
                    else:
                        ap.passengers[other] = newNum

    def generate(self, num: int, mapSize: int):
        def isValid(x, y, size=SATELITE_SIZE) -> bool:
            for airport in self.airports:
                s = max(size, HUB_SIZE if airport.kind == "hub" else SATELITE_SIZE)
                if distance((x, y), (airport.x, airport.y)) < s:
                    return False
            return True

        def spawn(kind):
            for _ in range(5):
                x = random.randint(5, mapSize - 5)
                y = random.randint(5, mapSize - 5)
                if not isValid(x, y, HUB_SIZE * 2 if kind == "hub" else SATELITE_SIZE):
                    continue

                angle = random.randint(0, 360)
                fuelPrice = (
                    random.uniform(4, 5) if kind == "hub" else random.uniform(4.5, 6)
                )

                self.airports.append(
                    Airport(x, y, angle, len(self.airports), kind, fuelPrice, {})
                )
                break

        def nearestHub(x, y):
            nearestDist = math.inf
            nearestIdx = 0
            for ap in self.airports:
                if ap.kind != "hub":
                    continue
                dst = distance((ap.x, ap.y), (x, y))
                if dst < nearestDist:
                    nearestDist = dst
                    nearestIdx = ap.index

            return nearestIdx

        def apWithin(x, y, limit):
            aps = []
            for ap in self.airports:
                dst = distance((ap.x, ap.y), (x, y))
                if dst < limit:
                    aps.append(ap.index)
            return aps

        # 1: spawn hub airports:
        hubNum = num // 10
        for i in range(hubNum):
            spawn("hub")

        # 2: spawn satelite airports:
        for i in range(num - hubNum):
            spawn("satelite")

        # 3: generate routes hub <-> hub
        for i in range(hubNum):
            other = random.randint(0, hubNum)
            if other == i:
                continue

            self.airports[i].passengers[other] = random.randint(100, 150)
            self.airports[other].passengers[i] = random.randint(100, 150)

        # 4: generate routes satelite <-> nearest hub
        for i in range(hubNum, len(self.airports)):
            hub = nearestHub(self.airports[i].x, self.airports[i].y)
            if hub == i:
                continue

            self.airports[i].passengers[hub] = random.randint(50, 120)
            self.airports[hub].passengers[i] = random.randint(50, 120)

        # 4: generate routes satelite <-> random hub
        for i in range(hubNum, len(self.airports)):
            for j in range(random.randint(2, 4)):
                hub = random.randint(0, hubNum)
                if hub == i:
                    continue

                self.airports[i].passengers[hub] = random.randint(40, 60)
                self.airports[hub].passengers[i] = random.randint(40, 60)

        # 5: generate routes satelite <-> nearby satelite
        for i in range(hubNum, len(self.airports)):
            aps = apWithin(self.airports[i].x, self.airports[i].y, 30)
            for ap in random.choices(aps, k=4):
                if ap == i:
                    continue

                self.airports[i].passengers[ap] = random.randint(20, 50)
                self.airports[ap].passengers[i] = random.randint(20, 50)


def main():
    game = Game(100, 100)
    threading.Thread(target=game.mainLoop).start()
    game.renderer.start()


if __name__ == "__main__":
    main()
