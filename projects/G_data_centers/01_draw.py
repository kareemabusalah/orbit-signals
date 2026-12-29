"""HG1: which buildings are checked, and what Epoch AI says about each roof on that day. No image is opened here.
Read by hand from Epoch AI, "Frontier Data Centers" (CC BY 4.0, https://epoch.ai/data/ai-data-centers), table of 29 December 2026.
Left out: half, partly, almost, mostly and estimated roofs, and every site with a case in HG2 or HG3."""
import csv
import random

ON = """AWS New Albany: 1 2 3 @2026-03-12 | Amazon Madison Mega Site: 1 2 3 4 5 @2025-06-23, 6 7 @2026-06-04
Amazon Ridgeland: 3 @2025-10-04, 5 @2026-05-15 | Anthropic-Amazon New Carlisle: 11 @2025-05-10, 16 @2025-09-26, 17 18 @2026-06-03
Google Arcola: 1 @2025-09-08 | Google Bristow: 2 @2025-04-29 | Google Cedar Rapids: 2 @2026-04-16, 3 @2026-08-31
Google Columbus: 5 @2026-08-05 | Google Council Bluffs (East): 3 @2024-11-19 | Google Fort Wayne: 1 @2024-09-13
Google Kansas City East: 1 @2024-10-01 | Google Lincoln: 2 @2026-05-12 | Google Midlothian: 1 @2024-10-01
Google New Albany: 2 @2024-04-20, 3 @2024-09-13 | Google Omaha: 1 @2024-04-08, 2 @2024-11-19 | Google Red Oak: 1 @2025-08-25
Meta Cheyenne: 1 @2026-03-22 | Meta Gallatin: 1 @2026-02-09 | Meta Hyperion: 1 2 @2026-04-19, 6 @2026-09-19
Meta Jeffersonville: 1 2 @2026-03-06 | Meta Los Lunas: 2 @2026-07-28 | Meta Sarpy: 1 @2026-05-04
Meta Prometheus: 5 @2025-06-01, 4 6 @2025-07-01, 18 @2025-10-14, 16 17 19 20 @2026-01-18
Microsoft Fairwater Atlanta: 4 @2026-02-13 | Microsoft Fairwater Wisconsin: 2 @2026-10-23
OpenAI Stargate Abilene: 1 4 @2025-09-26, 5 6 7 8 @2026-07-28 | OpenAI Stargate Shackelford: 1 2 3 4 5 @2026-09-04
QTS Cedar Rapids: 1 @2025-10-27, 2 3 @2026-04-16, 4 5 6 @2026-10-23 | QTS Eagle Mountain: 1 @2026-05-02"""
NOT_YET = """AWS New Albany: 5 6 7 8 9 @2022-06-01 | Anthropic-Amazon New Carlisle: 19 20 @2026-06-03
Crusoe Abilene Expansion: 1 2 @2025-11-02 | Goodnight: 3 4 @2025-12-23 | Google Arcola: 1 @2024-10-01
Google Cedar Rapids: 2 3 @2025-10-27 | Google Columbus: 1 2 @2021-10-01, 3 @2024-04-01 | Google Fort Wayne: 2 @2025-06-10
Google Kansas City East: 1 @2024-03-01, 2 @2024-10-01, 3 @2025-07-01, 4 @2025-11-01 | Google Lincoln: 2 @2025-10-23
Google Midlothian: 1 @2023-11-28 | Google Papillion: 1 @2020-03-04, 4 5 @2025-11-03 | Google Pryor (North): 1 @2019-08-01
Google Storey County: 3 @2025-09-28, 4 @2026-04-13 | Meta Gallatin: 1 @2023-09-11 | Meta Huntsville: 1 @2021-12-13
Meta Prometheus: 1 2 @2022-04-14, 16 17 18 19 20 @2025-06-01 | Meta Sarpy: 1 @2024-08-01
Microsoft Fairwater Atlanta: 1 2 @2023-04-09 | Microsoft Fairwater Wisconsin: 1 @2023-07-14, 2 3 @2025-09-26
Microsoft Goodyear: 1 @2021-06-21, 5 6 @2026-04-27 | Microsoft Project Osmium: 2 @2021-01-01
OpenAI Stargate Abilene: 1 2 @2024-05-31 | OpenAI Stargate Michigan: 1 2 3 @2026-01-20
OpenAI Stargate Shackelford: 1 @2026-01-18, 2 3 @2026-04-14, 6 7 @2026-09-04 | OpenAI Stargate Wisconsin: 1 2 @2026-02-14, 3 @2026-07-24
QTS Cedar Rapids: 1 2 3 @2024-12-01, 4 5 @2025-10-27, 7 @2026-04-16 | Vantage TX1: 1 2 @2023-12-15"""
SEED = 20261229


def rows(text, truth):
    for site in text.replace("\n", " | ").split(" | "):
        name, rest = site.split(": ")
        for part in rest.split(", "):
            numbers, day = part.split("@")
            for b in numbers.split():
                yield name, int(b), day, truth


def order(all_rows):
    """Random order; the third and later buildings of a site go to the end of the queue as unused."""
    r = sorted(all_rows)
    random.Random(SEED).shuffle(r)
    return r


if __name__ == "__main__":
    out = []
    for text, truth in ((ON, "on"), (NOT_YET, "not_yet")):
        r = order(rows(text, truth))
        assert len({x[:2] for x in r}) == len(r)
        out += [(truth, i, *x[:3]) for i, x in enumerate(r, 1)]
        print(truth, len(r), "buildings at", len({x[0] for x in r}), "sites;", sum(min(2, sum(y[0] == s for y in r)) for s in {x[0] for x in r}), "usable with two per site")
    with open("projects/G_data_centers/outputs/hg1_queue.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("truth order site building date".split())
        w.writerows(out)
