import random


class Airport:
    x: int
    y: int
    angle: int
    name: str

    def __init__(self, mapSize):
        self.x = random.randint(0, mapSize)
        self.y = random.randint(0, mapSize)
        self.angle = random.randint(0, 360)
        self.name = "Lotnisko costam"


class Plane:
    x: int
    y: int
    angle: int

    def __init__(self, x: int, y: int, angle: int):
        self.x = x
        self.y = y
        self.angle = angle


class Game:
    num: int
    mapSize: int

    player: Plane

    airports: list[Airport] = []

    def __init__(self, num: int, mapSize: int):
        self.num = num
        self.mapSize = mapSize
        self.player = Plane(0, 0, 0)
        self.generate()

    def generate(self):
        for i in range(self.num):
            self.airports.append(Airport(self.mapSize))


def main():
    game = Game(100, 100)


if __name__ == "__main__":
    main()
