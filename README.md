# Symulator Samolotu

Autor: Konrad Chrząszczak

## Uruchamianie

```bash
git clone https://github.com/konradowypl/plane-sim.git
cd plane-sim
python main.py
```

Projekt nie wymaga instalowania żadnych dodatkowych bibliotek.

---

## Start gry

W menu startowym można wybrać wszystkie parametry symulacji.
Po naciśnięciu przycisku „Start” samolot automatycznie wystartuje i poleci na najbliższe lotnisko.

---

## Gameplay

Celem gry jest przewiezienie określonej liczby pasażerów.

Aby to zrobić, należy:

1. zabrać wybranych pasażerów na pokład,
2. wybrać lotnisko docelowe,
3. wystartować.

Samolot automatycznie doleci do wybranego lotniska.

---

## Zarządzanie samolotem

O samolot trzeba regularnie dbać. Należy pamiętać o:

- naprawianiu kadłuba,
- tankowaniu paliwa.

Warto zwrócić uwagę, że różne lotniska oferują paliwo w różnych cenach.

Po zabraniu pasażerów na pokład opuszczą oni samolot automatycznie po dotarciu do swojego lotniska docelowego.

---

## Interfejs mapy

Okno `turtle` wyświetla listę lotnisk oraz podświetla aktywne lokalizacje:

- **czerwone** — aktualnie zaznaczone lotnisko,
- **zielone** — lotnisko, na którym znajduje się gracz,
- **pomarańczowe** — lotniska, do których chcą polecieć pasażerowie oczekujący na aktualnym lotnisku,
- **niebieskie** — lotniska docelowe pasażerów znajdujących się na pokładzie samolotu.

---

## Wydarzenia losowe

W trakcie gry mogą wystąpić losowe wydarzenia:

- **Silny wiatr** — zwiększa szansę na nieudane lądowanie oraz szybsze zużywanie się kadłuba,
- **Kryzys paliwowy** — paliwo staje się droższe,
- **Pandemia** — część mniejszych lotnisk zostaje zamknięta.

---

## Sterowanie i interfejs

Sterowanie jest bardzo proste:

- **strzałki** — przesuwanie kursora,
- gdy zaznaczony jest przycisk lub pole wyboru, naciśnięcie dowolnego klawisza aktywuje je,
- gdy wybrane jest pole tekstowe, można normalnie pisać na klawiaturze,
- myszka nie jest obsługiwana.

PS: regulamin nie był jasny - nie wiedziałem czy można użyć `curses`, ponieważ nie jest domyślnie zainstalowana na windowsie
