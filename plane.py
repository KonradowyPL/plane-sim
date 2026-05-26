from __future__ import annotations
from typing import TYPE_CHECKING
import math
import random
from airport import Airport
from utils import distance

import tui
from airport import Airport
from utils import (
    reward,
    distance,
    FUEL_PER_KM,
    FIX_PRICE,
    TABLE_HEADER,
)


if TYPE_CHECKING:
    from main import Game


class Plane:
    x: int
    y: int
    angle: int
    game: "Game"
    airport: Airport
    fuel: float
    money: float
    passengers: dict[int, list[int]]

    def __init__(
        self,
        x: int,
        y: int,
        angle: int,
        fuel: int,
        max_fuel: int,
        money: int,
        hull: int,
        capacity: int,
        airport: Airport,
        game: "Game",
    ) -> None:
        self.x = x
        self.y = y
        self.angle = angle
        self.game = game

        self.max_fuel = max_fuel
        self.fuel = min(fuel, self.max_fuel)
        self.money = money

        self.hull_precision = hull
        self.passenger_count = 0
        self.max_passengers = capacity
        self.passengers = {}

        self.totalPassengers = 0

        self.move_events = {
            "fuel": 0,
            "money": 0,
            "dropoff": 0,
            "take": 0,
            "start": airport,
        }
        self._has_btn = False

    def run_step(self) -> None:
        data = self.display_tui()
        if data["dest"] is None:
            return

        self.land(int(data["dest"]))
        self.game.random_event()

        if self.game.running:
            self.summarise_move()

        self.game.renderer.animate_player(self.airport)

    def land(self, airport_index: int) -> None:
        destination = self.game.airports[airport_index]
        dist = distance((destination.x, destination.y), (self.x, self.y))
        fuel_cost = dist * FUEL_PER_KM

        self.move_events["fuel_use"] = min(fuel_cost, self.fuel)
        self.move_events["distance"] = dist

        self.fuel -= fuel_cost
        self.hull_precision -= random.randint(1, self.game.wind * 10)

        if self.fuel < 0:
            self.stop("Przegrałeś: Zabrakło ci paliwa")
            return

        if self.hull_precision <= 0:
            self.stop("Przegrałeś: Samolot ci się rozbił")
            return

        self.x = destination.x
        self.y = destination.y
        self.angle = destination.angle
        self.airport = destination

        if destination.index in self.passengers:
            num, money = self.passengers.pop(destination.index)
            self.passenger_count -= num
            self.money += money
            self.move_events["dropoff"] += num
            self.totalPassengers += num
            self.move_events["money"] += money

        if self.totalPassengers >= self.game.passenger_goal:
            self.stop(f"Wygrałeś: przewiozłeś {self.game.passenger_goal} pasażerów!")
            self.game.won = True

    def summarise_move(self) -> None:
        events = self.move_events
        output = [
            "+{spacer:=}+",
            f"║ RUCH #{self.game.move_num}{{spacer}}║",
        ]

        if events["take"] > 0:
            output.append(f"║ > Zabrano {events['take']} pasażerów{{spacer}}║")

        if events["fuel"] > 0:
            output.append(
                f"║ > Kupiono {events['fuel']} L paliwa za "
                f"{(events['fuel'] * events['start'].fuel_price):.0f} PLN{{spacer}}║"
            )

        if events.get("event"):
            output.append(f"║ > Losowe wydarzenie: {events['event']}{{spacer}}║")

        output.append(f"║ > Wyleciano z lotniska {events['start'].name}{{spacer}}║")
        output.append(
            f"║ > Doleciano na lotnisko {self.airport.name}, używając "
            f"{events['fuel_use']:.0f} L paliwa{{spacer}}║"
        )

        if events["dropoff"] > 0:
            output.append(
                f"║ > Wysadzono {events['dropoff']} pasażerów i zarobiono "
                f"{events['money']} PLN {{spacer}}║"
            )

        self.move_events = {
            "fuel": 0,
            "money": 0,
            "dropoff": 0,
            "take": 0,
            "start": self.airport,
        }

        self.game.previous_moves.extend(output)

    def stop(self, reason: str) -> None:
        self.game.running = False
        score = int(self.passenger_count / self.game.move_num)
        self.game.previous_moves.extend(
            [
                "+{spacer:=}+",
                f"║ RUCH #{self.game.move_num}{{spacer}}║",
                f"║ {reason}{{spacer}}║",
                f"║ Wynik: {score}{{spacer}}║",
                "+{spacer:=}+",
                "║{action:submit: Wyjdź }{spacer}║",
                "+{spacer:=}+",
            ]
        )

    def button_callback(self, c: tui.TUI, action: str, data) -> None:
        if action.startswith("take"):
            _, ap = action.split("_")
            airport_index = int(ap)

            passengers = self.airport.passengers.get(airport_index)
            if passengers is None:
                return

            if self.passenger_count + passengers > self.max_passengers:
                return

            other = self.game.airports[airport_index]
            money = reward(passengers, distance((self.x, self.y), (other.x, other.y)))

            self.passengers.setdefault(airport_index, [0, 0])
            self.passengers[airport_index][0] += passengers
            self.passengers[airport_index][1] += money

            self.passenger_count += passengers
            self.airport.passengers.pop(airport_index, None)
            self.move_events["take"] += passengers

            c.update(self.generate_tui())

            if c.data["dest"] is None:
                c.data["dest"] = str(airport_index)
            c._trigger_edit_callback("dest")
            return

        if action == "selAirport":
            data["dest"] = self.display_airport_list(data["dest"])
            c.render(force=True)
            if data["dest"] is not None:
                c._trigger_edit_callback("dest")
            return

        if action == "fuel_buy":
            liters = int(data["fuel_l"])
            if liters <= 0:
                return

            price = liters * self.airport.fuel_price
            if price > self.money:
                return

            self.money -= price
            self.fuel += liters
            data["fuel_l"] = "0"
            data["fuel_cost"] = "0"
            self.move_events["fuel"] += liters

            c._trigger_edit_callback("")
            return

        if action == "fix" and self.money >= data["fixPrice"]:
            self.money -= data["fixPrice"]
            self.hull_precision = 100
            data["fixPrice"] = 0
            c._trigger_edit_callback("")
            c.render(force=True)

    def edit_callback(self, c: tui.TUI, action: str, data) -> None:
        data["fuelPrec"] = math.ceil(self.fuel / self.max_fuel * 100)
        data["fuelBar"] = ("█" * math.ceil(self.fuel / self.max_fuel * 20)).ljust(
            20, "_"
        )
        data["hullBar"] = ("█" * math.ceil(self.hull_precision / 100 * 20)).ljust(
            20, "_"
        )
        data["passengerBar"] = (
            "█" * math.ceil(self.passenger_count / self.max_passengers * 20)
        ).ljust(20, "_")
        data["fixPrice"] = (100 - self.hull_precision) * FIX_PRICE

        if action == "fuel_l" and data["fuel_l"].isdecimal():
            data["fuel_cost"] = str(int(int(data["fuel_l"]) * self.airport.fuel_price))

        if action == "fuel_cost" and data["fuel_cost"].isdecimal():
            data["fuel_l"] = str(int(int(data["fuel_cost"]) / self.airport.fuel_price))

        if action.startswith("dest"):
            line = c.hash["dest"]
            dest = int(data["dest"])
            line.update(
                "#dest ║                   "
                + self.display_airport(
                    dest,
                    self.passengers.get(dest, [0])[0],
                    self.passengers.get(dest, [0, 0])[1],
                )
                + "║"
            )

            if not self._has_btn:
                line = c.hash["btn"]
                line.update(
                    "║{action:selAirport: Zobacz Wszystkie lotniska }          "
                    "{action:submit: WYLOT }{spacer}║"
                )
                self._has_btn = True
                c.update()

    def focus_callback(self, c: tui.TUI, previous: str) -> None:
        current_name = c.current_field_info.name

        if current_name.startswith("dest:"):
            hover = current_name.split(":", 1)[1]
            self.game.renderer.render(int(hover))
        elif current_name.startswith("take_"):
            hover = current_name.split("_", 1)[1]
            self.game.renderer.render(int(hover))
        elif (previous or "").startswith("dest:") or (previous or "").startswith(
            "take_"
        ):
            self.game.renderer.render(None)

        def clamp_int(value: str, minimum: int, maximum: int) -> int:
            if not value.isdecimal():
                return minimum
            return max(minimum, min(int(value), maximum))

        field_limits = {
            "fuel_cost": min(
                self.money,
                int(self.max_fuel - self.fuel) * self.airport.fuel_price,
            ),
            "fuel_l": min(
                int(self.max_fuel - self.fuel),
                int(self.money / self.airport.fuel_price),
            ),
        }

        if previous not in field_limits:
            return

        new_value = clamp_int(c.data[previous], 0, int(field_limits[previous]))
        if c.data[previous] != str(new_value):
            c.data[previous] = str(new_value)
            c._trigger_edit_callback(previous)

    def display_tui(self):
        self._has_btn = False
        return tui.TUI(
            self.generate_tui(),
            {
                "dest": None,
                "player": self,
                "fuel_l": "0",
                "fuel_cost": "0",
            },
            button_callback=self.button_callback,
            edit_callback=self.edit_callback,
            focus_callback=self.focus_callback,
        ).display()

    def generate_tui(self):
        passenger_airports = sorted(
            (
                airport
                for airport in self.game.airports
                if airport.index in self.airport.passengers
            ),
            key=lambda airport: reward(
                self.airport.passengers[airport.index],
                distance((airport.x, airport.y), (self.x, self.y)),
            ),
            reverse=True,
        )

        lines = [
            *self.game.previous_moves,
            "+{spacer:=}+",
            "║ Ruch #{player.game.move_num:<3}{spacer}{player.game.mission_name:>27} - Lotnisko {player.airport.name:20}{spacer}║",
            "+{spacer:=}+",
            "║{spacer}║",
            "║ PALIWO{spacer}PIENIĄDZE ║",
            "║ --------------------{spacer}-------------------- ║",
            "║ Zbiornik: {player.fuel:04.0f} L / {player.max_fuel:04} L [{fuelBar:20}] {fuelPrec:3}% {spacer} {player.money:5.0f} PLN ║",
            "║ Kup paliwo: {fuel_l:input:number:5} L  -  {fuel_cost:input:number:5} PLN ({player.airport.fuel_price:1.02f} PLN / L) {action:fuel_buy:KUP} {spacer}║",
            "║{spacer}║",
            "║ KADŁUB SAMOLOTU {spacer} PASAŻEROWIE ║",
            "║ Stan: {player.hull_precision:3}%  [{hullBar:20}] {action:fix:NAPRAW} - {fixPrice:3} PLN {spacer}[{passengerBar:20}] {player.passenger_count:3} / {player.max_passengers:3} ║",
            "║{spacer}║",
            "+{spacer:=}+",
            "║{spacer}OCZEKUJĄCY PASAŻEROWIE:{spacer}║",
        ]

        if passenger_airports:
            lines.extend(
                [
                    TABLE_HEADER,
                    "+{spacer:-}+",
                    *[
                        f"║ {{action:take_{airport.index}:Zabież na pokład}}"
                        f"{self.display_airport(airport)}║"
                        for airport in passenger_airports
                    ],
                    "║{spacer}║",
                ]
            )
        else:
            lines.append(
                "║{spacer}(brak oczekujących pasażerów na tym lotnisku){spacer}║"
            )

        if self.passengers:
            lines.extend(
                [
                    "+{spacer:=}+",
                    "║{spacer}║",
                    "║{spacer}PASAŻEROWIE NA POKŁADZIE:{spacer}║",
                    TABLE_HEADER,
                    "+{spacer:-}+",
                    *[
                        f"║ {{dest:radio:{airport}}}               "
                        f"{self.display_airport(airport, data[0], data[1])}║"
                        for airport, data in self.passengers.items()
                    ],
                    "║{spacer}║",
                ]
            )

        lines.extend(
            [
                "+{spacer:=}+",
                "║{spacer}  AKTUALNY CEL LOTU: {spacer}║",
                "#dest ║{spacer}Brak wybranego lotniska{spacer}║",
                "║{spacer}║",
                "#btn ║{action:selAirport: Zobacz Wszystkie lotniska }{spacer}║",
                "+{spacer:=}+",
            ]
        )

        return lines

    def display_airport(self, airport: Airport | int, passengers=None, rew=None) -> str:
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

    def display_airport_list(self, dest=None):
        airports = sorted(
            (
                airport
                for airport in self.game.airports
                if airport.index != self.airport.index
            ),
            key=lambda airport: distance((airport.x, airport.y), (self.x, self.y)),
        )

        data = tui.TUI(
            [
                "Wszystkie lotniska:",
                TABLE_HEADER,
                *[
                    f"║ {{dest:radio:{airport.index}}}               "
                    f"{self.display_airport(airport, self.passengers.get(airport.index, [0])[0], self.passengers.get(airport.index, [0, 0])[1])}║"
                    for airport in airports
                ],
                "{action:submit:Potwierdź}",
            ],
            {"dest": dest},
        ).display()
        return data["dest"]
