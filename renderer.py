from __future__ import annotations
from turtle import Turtle
import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    print("zupa")
    import main


class Renderer:
    game: "main.Game"
    t: Turtle

    def __init__(self, game):
        self.t = Turtle()
        self.game = game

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

    def render(self):
        self.t.clear()
        self.t.screen.tracer(0)

        self.t.screen.update()
        self.calculateScale()


        for airport in self.game.airports:
            self.airport(airport.x, airport.y, 45)

        self.t.goto(self.game.player.x,self.game.player.y)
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
