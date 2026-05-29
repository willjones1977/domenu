# Horses vs. the Automobile

**Question:** Are there more or fewer horses in the world since the invention
of the automobile (Karl Benz's patent, 1886)?

**Short answer:** It depends on *where* you look.

- **United States / industrialized West — far fewer.** The US horse & mule
  population peaked at roughly **26.5 million around 1915** and collapsed to
  about **3 million by 1960** (~90% drop) as cars and, crucially, tractors
  replaced horses for transport and farm work. It has since recovered modestly
  to ~7–9 million, now almost entirely for sport and recreation.
- **Worldwide — roughly the same.** The global total has hovered around
  **55–65 million** for the last century and sits near **56–60 million today**.
  Horses' *role* changed (from work/transport to sport/leisure) more than their
  total number, and they remain important across much of Asia, Africa, Latin
  America and Eastern Europe.

So the famous "horses disappeared" story is mostly a **US/Western** story. The
global horse population did not crash.

![Horse population over time](horse_population.png)

## Reproduce the graph

```bash
pip install matplotlib
python3 horse_population_graph.py   # writes horse_population.png
```

## Data (approximate, millions)

| Year | US (horses & mules) | World (total) |
|------|---------------------|---------------|
| 1900 | 21.5                |               |
| 1915 | 26.5 (peak)         |               |
| 1920 | 25                  | ~90           |
| 1940 | 14                  |               |
| 1960 | 3                   | ~62           |
| 2000 | 9                   | ~58           |
| 2024 | ~7                  | ~60           |

Figures are rounded approximations from the sources below; exact values vary by
year, source, and whether mules are included.

## Sources

- [Horses in the United States — Wikipedia](https://en.wikipedia.org/wiki/Horses_in_the_United_States)
- [Horse and Mule Population Statistics — Yale Energy History](https://energyhistory.yale.edu/horse-and-mule-population-statistics/)
- [Horse and Mule Population In The USA: 1900–1960 — Cowboyway](http://www.cowboyway.com/What/HorsePopulation.htm)
- [How Many Horses Are There In The World — World Animal Foundation](https://worldanimalfoundation.org/advocate/how-many-horses-are-there/)
- [Horses — FAO Livestock Systems](https://www.fao.org/livestock-systems/global-distributions/horses/en/)
- [Horses — FAOSTAT via UNdata](https://data.un.org/Data.aspx?d=FAO&f=itemCode:1096)
