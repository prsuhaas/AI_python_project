# main.py - run this file to start the project
# python main.py = map window, python main.py --cli = text only

import sys

from algorithms import ALGORITHMS
from conditions import RoutingProblem, make_scenario
from csp_hospital import find_best_hospital
from map_data import GRAPH, HOSPITALS


def run_cli():
    # small demo without the window: heart attack at Mahabalipuram, peak hour, heavy rain
    scenario = make_scenario(GRAPH, 1, "PEAK", "HEAVY_RAIN", "RANDOM", "RANDOM", True, "BALANCED")
    out = find_best_hospital(scenario, "Mahabalipuram", "Heart attack", "A*")
    if out["best"] is None:
        print("No valid hospital found.")
        return
    name, result = out["best"]
    print("Best hospital :", name)
    print("Route         :", " -> ".join(result.path))
    print("Time %.1f min, distance %.1f km, risk %.1f" % (result.time_min, result.dist_km, result.risk))
    print()
    print("%-15s %8s %10s %8s" % ("Algorithm", "Cost", "Expanded", "ms"))
    goal = HOSPITALS[name]["area"]
    for algo_name in ALGORITHMS:
        r = ALGORITHMS[algo_name](RoutingProblem(GRAPH, scenario, "Mahabalipuram", goal))
        print("%-15s %8.1f %10d %8.2f" % (algo_name, r.cost, r.expanded, r.runtime_ms))


if __name__ == "__main__":
    if "--cli" in sys.argv:
        run_cli()
    else:
        try:
            import tkinter
        except ImportError:
            print("tkinter is not installed, so the window cannot open.")
            print("Windows/Mac: reinstall Python from python.org (tick 'tcl/tk').")
            print("Linux: sudo apt install python3-tk")
            print("Showing the text demo instead:\n")
            run_cli()
            sys.exit()
        from gui import run
        run()
