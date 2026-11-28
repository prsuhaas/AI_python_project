# benchmark.py - runs all algorithms on random trips and prints the average results
import random

from algorithms import ALGORITHMS
from conditions import RoutingProblem, make_scenario
from map_data import GRAPH, HOSPITALS

# (time of day, weather)
SCENARIOS = {
    "Night, normal weather": ("NIGHT", "NORMAL"),
    "Off-peak, light rain": ("OFFPEAK", "RAIN"),
    "Peak hour, normal": ("PEAK", "NORMAL"),
    "Peak hour, heavy rain": ("PEAK", "HEAVY_RAIN"),
}
TRIPS = 50

random.seed(7)
areas = list(GRAPH.nodes)
hospital_areas = []
for h in HOSPITALS:
    if HOSPITALS[h]["er"]:
        hospital_areas.append(HOSPITALS[h]["area"])

rows = []
number = 0
for name in SCENARIOS:
    hour, weather = SCENARIOS[name]
    for trip in range(TRIPS):
        sc = make_scenario(GRAPH, number * 100 + trip, hour, weather, "RANDOM", "RANDOM", True, "BALANCED")
        start = random.choice(areas)
        goal = random.choice(hospital_areas)
        if start == goal:
            continue
        results = {}
        for algo in ALGORITHMS:
            results[algo] = ALGORITHMS[algo](RoutingProblem(GRAPH, sc, start, goal))
        if not results["UCS"].found:
            continue                      # roads closed, no route
        best = results["UCS"].cost        # ucs gives the cheapest cost
        for algo in ALGORITHMS:
            r = results[algo]
            rows.append((algo, r.cost, r.time_min, r.expanded, r.runtime_ms, best))
    number += 1

print("%-15s %8s %8s %10s %9s %9s" % ("Algorithm", "Cost", "Time", "Expanded", "ms", "Optimal%"))
for algo in ALGORITHMS:
    mine = [r for r in rows if r[0] == algo]
    n = len(mine)
    cost = sum(r[1] for r in mine) / n
    time = sum(r[2] for r in mine) / n
    expanded = sum(r[3] for r in mine) / n
    ms = sum(r[4] for r in mine) / n
    optimal = 100 * len([r for r in mine if abs(r[1] - r[5]) < 0.000001]) / n
    print("%-15s %8.1f %8.1f %10.0f %9.2f %8.0f%%" % (algo, cost, time, expanded, ms, optimal))
print("trips tested:", len([r for r in rows if r[0] == "UCS"]))
