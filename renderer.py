from __future__ import annotations

import functools
import math
import queue
import threading
import time
import turtle
from typing import TYPE_CHECKING, Callable
import os
import sys

from airport import Airport
from utils import distance
from turtle import Screen, Turtle

if TYPE_CHECKING:
    import main


MAIN_THREAD_QUEUE: (
    "queue.Queue[tuple[Callable[..., object], tuple[object, ...], dict[str, object]]]"
) = queue.Queue()


def main_thread(func):
    """run the wrapped function immediately on the main thread, or queue it otherwise."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        if threading.current_thread() is not threading.main_thread():
            MAIN_THREAD_QUEUE.put((func, args, kwargs))
            return None
        return func(*args, **kwargs)

    return wrapper


class Renderer:
    game: "main.Game"

    def __init__(self, game: "main.Game") -> None:
        self.game = game
        self.turtle = Turtle()
        self.path: list[tuple[float, float]] = []

    def start(self) -> None:
        self.tick()
        self.on_resize()
        self.turtle.screen.getcanvas().bind("<Configure>", self.on_resize)
        self.turtle.screen.getcanvas().winfo_toplevel().protocol("WM_DELETE_WINDOW", self.on_close)
        self.turtle.screen.mainloop()

    def tick(self) -> None:
        self.turtle.screen.ontimer(self.tick, 50)

        try:
            func, args, kwargs = MAIN_THREAD_QUEUE.get_nowait()
        except queue.Empty:
            return

        func(*args, **kwargs)

    def on_resize(self, _event=None) -> None:
        self.calculate_scale()
        self.render()
    
    def on_close(self, _event=None) -> None:
        sys.stdout.write("\x1b[?1049l\x1b8\x1b[u\x1b[0J")
        sys.stdout.flush()
        os._exit(0)

    @main_thread
    def stop(self) -> None:
        Screen().bye()

    def calculate_scale(self) -> None:
        screen = self.turtle.screen
        width = screen.window_width()
        height = screen.window_height()

        if height <= 0:
            return

        aspect = width / height
        size = self.game.map_size

        if aspect > 1:
            extraX = size * (aspect - 1) / 2
            coords = (-extraX, 0, size + extraX, size)
        else:
            extraY = size * (1 / aspect - 1) / 2
            coords = (0, -extraY, size, size + extraY)

        screen.setworldcoordinates(*coords)

    @main_thread
    def render(self, focus: int | None = None) -> None:
        self.turtle.clear()
        self.turtle.screen.tracer(0)

        for airport in self.game.airports:
            self.draw_airport(airport, focus)

        if self.path:
            self.turtle.penup()
            self.turtle.goto(self.path[0])
            self.turtle.pencolor("green")
            self.turtle.pendown()

            for point in self.path:
                self.turtle.goto(point)

        self.turtle.setheading(self.game.player.angle)
        self.turtle.penup()
        self.turtle.screen.update()

    @main_thread
    def draw_airport(self, airport: Airport, focus: int | None) -> None:
        self.turtle.penup()
        airport_angle = airport.angle % 180
        self.turtle.setpos(airport.x, airport.y)
        self.turtle.setheading(airport_angle)
        self.turtle.pencolor(self.get_airport_color(airport, focus))

        runway_width = 1
        runway_length = 4 if airport.kind == "hub" else 3

        self.turtle.left(90)
        self.turtle.forward(runway_width / 2)
        self.turtle.down()
        self.turtle.left(90)
        self.turtle.forward(runway_length / 2)
        self.turtle.left(90)
        self.turtle.forward(runway_width)
        self.turtle.left(90)
        self.turtle.forward(runway_length)
        self.turtle.left(90)
        self.turtle.forward(runway_width)
        self.turtle.left(90)
        self.turtle.forward(runway_length / 2)
        self.turtle.penup()

        bbox_height = abs(math.sin(math.radians(airport_angle)) * runway_length) + abs(
            math.cos(math.radians(airport_angle)) * runway_width
        )
        self.turtle.setpos(airport.x, airport.y + bbox_height / 2)
        self.turtle.write(airport.name, font=("Arial", 8, "normal"), align="center")

    def get_airport_color(self, airport: Airport, focus: int | None) -> str:
        if airport.index == focus:
            return "#D7263D"  # focused target
        if airport == self.game.player.airport:
            return "#1F9D55"  # current location
        if airport.index in self.game.player.passengers:
            return "#2563EB"  # onboard destination
        if airport.index in self.game.player.airport.passengers:
            return "#D97706"  # waiting passengers
        if airport.kind == "hub":
            return "#5F6B7A"  # hub
        return "#9AA0A6"

    @main_thread
    def animate_player(
        self, airport: Airport, event: threading.Event | None = None
    ) -> None:
        self.turtle.pencolor("green")
        self.turtle.pendown()

        runway_pos = (airport.x, airport.y)
        runway_heading = math.radians(airport.angle)
        runway_vector = self._to_vector(runway_heading)

        approach_point_1 = self._subtract(runway_pos, self._scale(runway_vector, 25))
        approach_point_2 = self._subtract(runway_pos, self._scale(runway_vector, 7))

        self.path.append(self.turtle.pos())

        for i in range(20):
            self.turtle.forward(i * 0.05)
            self.turtle.screen.update()
            time.sleep(0.01)

        phase = 1
        self.path.append(self.turtle.pos())

        while True:
            current_pos = self.turtle.pos()
            current_heading = self.turtle.heading()

            if phase == 1:
                target = approach_point_1
            elif phase == 2:
                target = approach_point_2
            else:
                target = runway_pos

            if distance(current_pos, target) < 10:
                phase += 1
                if not self.game.running and not self.game.won:
                    return

            target_vector = self._subtract(target, current_pos)
            target_angle = self._to_angle(target_vector)

            turn = (target_angle - current_heading + 180) % 360 - 180
            turn = max(-15, min(15, turn))

            self.turtle.left(turn)
            self.turtle.forward(1)

            if abs(turn) > 1:
                self.path.append(self.turtle.pos())

            if phase >= 3 and distance(current_pos, runway_pos) < 1:
                break

            self.turtle.screen.update()
            time.sleep(0.01)

        self.path.append(self.turtle.pos())
        self.turtle.penup()

        if event is not None:
            event.set()

        self.render()

    @staticmethod
    def _to_vector(angle: float) -> tuple[float, float]:
        return math.cos(angle), math.sin(angle)

    @staticmethod
    def _add(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
        return a[0] + b[0], a[1] + b[1]

    @staticmethod
    def _subtract(
        a: tuple[float, float], b: tuple[float, float]
    ) -> tuple[float, float]:
        return a[0] - b[0], a[1] - b[1]

    @staticmethod
    def _scale(vector: tuple[float, float], factor: float) -> tuple[float, float]:
        return vector[0] * factor, vector[1] * factor

    @staticmethod
    def _to_angle(vector: tuple[float, float]) -> float:
        return math.degrees(math.atan2(vector[1], vector[0]))
