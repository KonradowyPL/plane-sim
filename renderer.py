from __future__ import annotations
import math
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
    def render(self):
        self.t.clear()
        self.t.screen.tracer(0)

        for airport in self.game.airports:
            self.drawAirport(airport)

        self.t.goto(self.game.player.x, self.game.player.y)
        self.t.setheading(self.game.player.angle)

        self.t.screen.update()

    @mainThread
    def drawAirport(self, airport: Airport):
        self.t.penup()
        angle = airport.angle
        angle %= 180
        self.t.setpos(airport.x, airport.y)
        self.t.setheading(angle)
        self.t.color("red" if airport.index == 1 else "black")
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
    def scale(a, n):
        return (a[0] * n, a[1] * n)

    @staticmethod
    def toAngle(a):
        return math.degrees(math.atan2(a[1], a[0]))

    @mainThread
    def animatePlayer(self, airport):
        self.t.pencolor("green")
        self.t.pendown()

        runwayPos = (airport.x, airport.y)
        runwayHeading = math.radians(airport.angle)
        runwayVector = self.toVector(runwayHeading)

        approachPoint1 = self.subtract(runwayPos, self.scale(runwayVector, 25))
        approachPoint2 = self.subtract(runwayPos, self.scale(runwayVector, 7))

        # takeoff animation
        for i in range(20):
            self.t.forward(i * 0.05)
            self.t.screen.update()
            time.sleep(0.01)

        phase = 1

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

            # direction to target
            targetVector = self.subtract(target, currentPos)
            targetAngle = self.toAngle(targetVector)

            # shortest turn
            turn = (targetAngle - currentHeading + 180) % 360 - 180
            turn = max(-15, min(15, turn))

            self.t.left(turn)
            self.t.forward(1)

            # landing check
            if phase >= 3 and distance(currentPos, runwayPos) < 1:
                break

            self.t.screen.update()
            time.sleep(0.01)

        self.t.penup()
        