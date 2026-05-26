import math
import random
import sys
import os

import tui
from airport import Airport
from renderer import Renderer
from plane import Plane
from utils import (
    distance,
    SATELLITE_SIZE,
    HUB_SIZE,
)


class Game:
    def __init__(self, params) -> None:
        self.num = int(params["airport_count"])
        self.map_size = int(params["map_size"])

        self.mission_name = f"Samolot {params['airplane_name']}"
        self.previous_moves: list[str] = []
        self.move_num = 1
        self.running = True
        self.won = False
        self.wind = 1
        self.airports: list[Airport] = []
        self.passenger_goal = int(params["win_passengers"])

        self.generate_world(self.num, self.map_size)

        x = int(params["start_x"])
        y = int(params["start_y"])
        ap = self.nearest_airport(x, y)

        self.player = Plane(
            x,
            y,
            int(params["start_angle"]),
            int(params["start_fuel"]),
            int(params["max_fuel"]),
            int(params["start_money"]),
            int(params["start_hull"]),
            int(params["max_passengers"]),
            self.airports[ap],
            self,
        )
        self.renderer = Renderer(self)
        self.renderer.path.append((x, y))

        self.player.land(ap)

    def main_loop(self) -> None:
        try:
            self.renderer.render()
            self.renderer.animate_player(self.player.airport)
            while self.running:
                    self.player.run_step()
                    self.move_num += 1
            tui.TUI(self.previous_moves, {}).display()
            self.renderer.stop()
            os.execv(sys.executable, [sys.executable] + sys.argv)
        except KeyboardInterrupt:
            sys.stdout.write("\x1b[?1049l\x1b8\x1b[u\x1b[0J")
            sys.stdout.flush()
            os._exit(0)
            

    def random_event(self) -> None:
        roll = random.randint(0, 15)
        if roll == 0:
            self.player.move_events["event"] = (
                "Większy wiatr: większa szansa na nieudane lądowanie, kadłub szybciej się zużywa!"
            )
            self.wind += random.randint(2, 4)
            return

        if roll == 1:
            self.player.move_events["event"] = (
                "Kryzys paliwowy: ktoś napadł na rafinerię, paliwo jest droższe!"
            )
            for airport in self.airports:
                airport.fuel_price *= 1.2
            return

        if roll == 2:
            self.player.move_events["event"] = (
                "Pandemia: wiele mniejszych kierunków zostało zamkniętych!"
            )
            for airport in self.airports:
                for other_index, num in list(airport.passengers.items()):
                    new_num = int(num * random.uniform(0.5, 0.7)) - random.randint(
                        0, 20
                    )
                    if new_num < 0:
                        del airport.passengers[other_index]
                    else:
                        airport.passengers[other_index] = new_num

    def generate_world(self, num: int, map_size: int) -> None:
        def is_valid(x: int, y: int, size: int = SATELLITE_SIZE) -> bool:
            for airport in self.airports:
                min_size = max(
                    size, HUB_SIZE if airport.kind == "hub" else SATELLITE_SIZE
                )
                if distance((x, y), (airport.x, airport.y)) < min_size:
                    return False
            return True

        def spawn(kind: str) -> None:
            for _ in range(25):
                x = random.randint(5, map_size - 5)
                y = random.randint(5, map_size - 5)

                required_size = HUB_SIZE * 2 if kind == "hub" else SATELLITE_SIZE
                if not is_valid(x, y, required_size):
                    continue

                angle = random.randint(0, 360)
                fuel_price = (
                    random.uniform(4, 5) if kind == "hub" else random.uniform(4.5, 6)
                )
                self.airports.append(
                    Airport(x, y, angle, len(self.airports), kind, fuel_price, {})
                )
                return

            raise RuntimeError(f"Nie udało się wygenerować lotniska typu {kind!r}")

        def nearest_hub(x: int, y: int) -> int:
            nearest_dist = math.inf
            nearest_idx = 0
            for airport in self.airports:
                if airport.kind != "hub":
                    continue
                dst = distance((airport.x, airport.y), (x, y))
                if dst < nearest_dist:
                    nearest_dist = dst
                    nearest_idx = airport.index
            return nearest_idx

        def airports_within(x: int, y: int, limit: float) -> list[int]:
            return [
                airport.index
                for airport in self.airports
                if distance((airport.x, airport.y), (x, y)) < limit
            ]

        def link(a_index: int, b_index: int, min_people: int, max_people: int) -> None:
            if a_index == b_index:
                return
            people = random.randint(min_people, max_people)
            self.airports[a_index].passengers[b_index] = people
            self.airports[b_index].passengers[a_index] = people

        hub_num = max(1, num // 10)

        for _ in range(hub_num):
            spawn("hub")

        for _ in range(num - hub_num):
            spawn("satelite")

        for hub_index in range(hub_num):
            other = random.randrange(hub_num)
            if other != hub_index:
                link(hub_index, other, 100, 150)

        for airport_index in range(hub_num, len(self.airports)):
            hub = nearest_hub(
                self.airports[airport_index].x, self.airports[airport_index].y
            )
            if hub != airport_index:
                link(airport_index, hub, 50, 120)

        for airport_index in range(hub_num, len(self.airports)):
            for _ in range(random.randint(2, 4)):
                hub = random.randrange(hub_num)
                if hub != airport_index:
                    link(airport_index, hub, 40, 60)

        for airport_index in range(hub_num, len(self.airports)):
            nearby_airports = airports_within(
                self.airports[airport_index].x,
                self.airports[airport_index].y,
                30,
            )
            if not nearby_airports:
                continue

            for other_index in random.choices(nearby_airports, k=4):
                if other_index != airport_index:
                    link(airport_index, other_index, 20, 50)

    def nearest_airport(self, x: int, y: int) -> int:
        nearest_dist = math.inf
        nearest_idx = 0
        for airport in self.airports:
            dst = distance((airport.x, airport.y), (x, y))
            if dst < nearest_dist:
                nearest_dist = dst
                nearest_idx = airport.index
        return nearest_idx
