from __future__ import annotations
from turtle import Screen, Turtle
import turtle
from typing import TYPE_CHECKING
import queue as q
import threading
import functools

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
            self.airport(airport.x, airport.y, airport.angle)

        self.t.goto(self.game.player.x, self.game.player.y)
        self.t.setheading(self.game.player.angle)

        self.t.screen.update()

    def airport(self, x, y, angle):
        self.t.penup()
        angle %= 180
        self.t.setpos(x, y)
        self.t.setheading(angle)

        # 1 unit == 1km
        RUNWAY_WIDTH = 1
        RUNWAY_LENGTH = 3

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
