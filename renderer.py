from __future__ import annotations
import math
import sys
from turtle import Screen, Turtle
import turtle
from typing import TYPE_CHECKING
import queue as q
import threading
import functools
import time
from airport import Airport
from utils import distance


if TYPE_CHECKING:
    import main

queue = q.Queue()


# runs function on main thread
def mainThread(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        global queue
        if threading.current_thread() is not threading.main_thread():
            return queue.put((func, args, kwargs))  # add to queue
        return func(*args, **kwargs)

    return wrapper


class Renderer:
    game: "main.Game"
    t: Turtle
    running = True
    path = []

    def __init__(self, game):
        self.t = Turtle()
        self.game = game

    def start(self):
        self.tick()
        self.onResize()
        self.t.screen.getcanvas().bind("<Configure>", self.onResize)
        self.t.screen.mainloop()

    def tick(self):
        self.t.screen.ontimer(self.tick, 50)  # schedule in 50 ms

        if not queue.empty():
            item = queue.get(block=False)
            item[0](*item[1], **item[2])  # run

    def onResize(self, _=None):
        self.calculateScale()
        self.render()

    @mainThread
    def stop(self):
        turtle.Screen().bye()

    def calculateScale(self):
        worldWidth = 100
        worldHeight = 100
        screen = self.t.screen

        # actual window size in pixels
        windowWidth = screen.window_width()
        windowHeight = screen.window_height()

        windowAspect = windowWidth / windowHeight
        worldAspect = worldWidth / worldHeight

        if windowAspect > worldAspect:
            # window is wider -> extend X range
            extra = (worldHeight * windowAspect - worldWidth) / 2
            xmin = -extra
            xmax = worldWidth + extra
            ymin = 0
            ymax = worldHeight
        else:
            # window is taller -> extend Y range
            extra = (worldWidth / windowAspect - worldHeight) / 2
            xmin = 0
            xmax = worldWidth
            ymin = -extra
            ymax = worldHeight + extra

        screen.setworldcoordinates(xmin, ymin, xmax, ymax)

    @mainThread
    def render(self, focus=None):
        print("called with", focus, file=sys.stderr)
        self.t.clear()
        self.t.screen.tracer(0)

        # draw airports
        for airport in self.game.airports:
            self.drawAirport(airport, focus)

        if len(self.path) > 0:
            self.t.goto(self.path[0])
            self.t.pencolor("green")
            self.t.pendown()

        # draw trail
        for point in self.path:
            self.t.goto(point)
        self.t.setheading(self.game.player.angle)
        self.t.penup()
        self.t.screen.update()

    @mainThread
    def drawAirport(self, airport: Airport, focus):
        self.t.penup()
        angle = airport.angle
        angle %= 180
        self.t.setpos(airport.x, airport.y)
        self.t.setheading(angle)
        self.t.pencolor(self.airportColor(airport, focus))
        # 1 unit == 1km
        RUNWAY_WIDTH = 1
        RUNWAY_LENGTH = 4 if airport.kind == "hub" else 3

        # draw runway:
        self.t.left(90)
        self.t.forward(RUNWAY_WIDTH / 2)
        self.t.down()
        self.t.left(90)
        self.t.forward(RUNWAY_LENGTH / 2)
        self.t.left(90)
        self.t.forward(RUNWAY_WIDTH)
        self.t.left(90)
        self.t.forward(RUNWAY_LENGTH)
        self.t.left(90)
        self.t.forward(RUNWAY_WIDTH)
        self.t.left(90)
        self.t.forward(RUNWAY_LENGTH / 2)
        self.t.penup()

        bboxHeight = abs(math.sin(math.radians(angle)) * RUNWAY_LENGTH) + abs(
            math.cos(math.radians(angle)) * RUNWAY_WIDTH
        )
        self.t.setpos(airport.x, airport.y + (bboxHeight / 2))
        self.t.write(airport.name, font=("Arial", 8, "normal"), align="center")

    def airportColor(self, airport: Airport, focus: int | None):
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

    @mainThread
    def animatePlayer(self, airport, event: threading.Event | None = None):
        self.t.pencolor("green")
        self.t.pendown()

        runwayPos = (airport.x, airport.y)
        runwayHeading = math.radians(airport.angle)
        runwayVector = self.toVector(runwayHeading)

        approachPoint1 = self.subtract(runwayPos, self.scale(runwayVector, 25))
        approachPoint2 = self.subtract(runwayPos, self.scale(runwayVector, 7))

        self.path.append(self.t.pos())

        # takeoff animation
        for i in range(20):
            self.t.forward(i * 0.05)
            self.t.screen.update()
            time.sleep(0.01)

        phase = 1

        self.path.append(self.t.pos())

        while True:
            currentPos = self.t.pos()
            currentHeading = self.t.heading()

            if phase == 1:
                target = approachPoint1
            elif phase == 2:
                target = approachPoint2
            else:
                target = runwayPos

            if distance(currentPos, target) < 10:
                phase += 1
                if not self.game.running:
                    return # crash plane

            # direction to target
            targetVector = self.subtract(target, currentPos)
            targetAngle = self.toAngle(targetVector)

            # shortest turn
            turn = (targetAngle - currentHeading + 180) % 360 - 180
            turn = max(-15, min(15, turn))

            self.t.left(turn)
            self.t.forward(1)

            if abs(turn) > 1:
                self.path.append(self.t.pos())

            # landing check
            if phase >= 3 and distance(currentPos, runwayPos) < 1:
                break

            self.t.screen.update()
            time.sleep(0.01)

        self.path.append(self.t.pos())
        self.t.penup()

        if event:
            event.set()
        
        self.render()

    @staticmethod
    def toVector(angle):
        return (math.cos(angle), math.sin(angle))

    @staticmethod
    def add(a, b):
        return (a[0] + b[0], a[1] + b[1])

    @staticmethod
    def subtract(a, b):
        return (a[0] - b[0], a[1] - b[1])

    @staticmethod
    def scale(v, n):
        return (v[0] * n, v[1] * n)

    @staticmethod
    def toAngle(v):
        return math.degrees(math.atan2(v[1], v[0]))
