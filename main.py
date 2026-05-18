import math
import random

AIRPORT_SIZE = 2


def distance(a: tuple[int, int], b: tuple[float, float]):
    dx = a[0] - b[0]
    dy = a[1] - b[1]
    return math.sqrt(dx * dx + dy * dy)


class Airport:
    x: int
    y: int
    angle: int
    name: str
    index: int
    game: "Game"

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
            self.name = f"Lotnisko costam {self.index}"
            self.game.airports.append(self)
            break


class Plane:
    x: int
    y: int
    angle: int
    game: "Game"
    airport: int

    def __init__(self, x: int, y: int, angle: int, game, airport):
        self.x = x
        self.y = y
        self.angle = angle
        self.game = game
        self.airport = airport

    def prompt(self):
        print(f"jesteś na lotnisku {self.airport}")
        print("gdzie chcesz lecieć?")
        # sort by distance
        airports = sorted(
            self.game.airports, key=lambda a: distance((a.x, a.y), (self.x, self.y))
        )
        for i, a in enumerate(airports):
            print(f"{i}: {a.name} ({int(distance((a.x, a.y), (self.x, self.y)))} km)")
        newAirport = int(input(">>> "))
        self.airport = airports[newAirport].index
        self.x = self.game.airports[self.airport].x
        self.y = self.game.airports[self.airport].y
        self.angle = self.game.airports[self.airport].angle


class Game:
    num: int
    mapSize: int

    player: Plane
    airports: list[Airport] = []

    def __init__(self, num: int, mapSize: int):
        self.num = num
        self.mapSize = mapSize
        self.player = Plane(0, 0, 0, self, 0)
        self.generate()

    def generate(self):
        for i in range(self.num):
            Airport(self)


def main():
    game = Game(100, 100)
    while True:
        game.player.prompt()


if __name__ == "__main__":
    main()
