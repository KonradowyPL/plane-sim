import random


class Airport:
    x: int
    y: int
    angle: int
    name: str
    game: "Game"

    def __init__(self, mapSize, game):
        self.x = random.randint(0, mapSize)
        self.y = random.randint(0, mapSize)
        self.angle = random.randint(0, 360)
        self.name = "Lotnisko costam"
        self.game = game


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
        newAirport = int(input(">>> "))
        self.airport = newAirport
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
            self.airports.append(Airport(self.mapSize, self))


def main():
    game = Game(100, 100)
    while True:
        game.player.prompt()


if __name__ == "__main__":
    main()
