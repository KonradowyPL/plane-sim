from dataclasses import dataclass



@dataclass(slots=True)
class Airport:
    x: int
    y: int
    angle: int
    name: str
    index: int
    kind:str
    # index -> number
    passengers: dict[int, int]
