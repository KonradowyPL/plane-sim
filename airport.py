from dataclasses import dataclass
import random


# popular polish sylabes
syllables = [
    "ba", "be", "bi", "bo", "bu",
    "ca", "ce", "ci", "co", "cu",
    "da", "de", "di", "do", "du",
    "fa", "fe", "fi", "fo", "fu",
    "ga", "ge", "gi", "go", "gu",
    "ka", "ke", "ki", "ko", "ku",
    "la", "le", "li", "lo", "lu",
    "ma", "me", "mi", "mo", "mu",
    "na", "ne", "ni", "no", "nu",
    "pa", "pe", "pi", "po", "pu",
    "ra", "re", "ri", "ro", "ru",
    "sa", "se", "si", "so", "su",
    "ta", "te", "ti", "to", "tu",
    "wa", "we", "wi", "wo", "wu",
    "za", "ze", "zi", "zo", "zu",
    "sz", "cz", "rz", "dz",
    "cha", "che", "chi", "cho", "chu",
    "kra", "kre", "kri", "kro", "kru",
    "pra", "pre", "pri", "pro", "pru",
    "tra", "tre", "tri", "tro", "tru"
]


def generate_word(min_syllables=2, max_syllables=4):
    syllableCount = random.randint(min_syllables, max_syllables)
    word = ""

    for _ in range(syllableCount):
        word += random.choice(syllables)

    return word.capitalize()


@dataclass(slots=True)
class Airport:
    x: int
    y: int
    angle: int
    index: int
    kind: str
    fuel_price: float
    #  airport index -> number
    passengers: dict[int, int]
    name: str = ""

    def __post_init__(self):
        self.name = generate_word()
