# conditions.py - traffic, weather, potholes, closed roads, hospital beds
# and the routing problem (cost and heuristic)

import random
from map_data import CENTER, HOSPITALS, MAX_SPEED, haversine

# level -> (time multiplier, risk multiplier)
TRAFFIC_LEVELS = {"LOW": (1.0, 0.8), "MODERATE": (1.6, 1.0), "HIGH": (2.6, 1.3)}
WEATHER_LEVELS = {"NORMAL": (1.0, 1.0), "RAIN": (1.3, 1.5), "HEAVY_RAIN": (1.7, 2.2)}
ROAD_LEVELS = {"GOOD": (1.0, 1.0), "POTHOLES": (1.25, 1.8), "DAMAGED": (1.6, 2.8)}

# how much importance we give to road risk (safety) in the total cost
PRIORITY_WEIGHTS = {"FASTEST": 0.0, "BALANCED": 0.6, "SAFEST": 2.0}

HOURS = ["PEAK", "OFFPEAK", "NIGHT"]

# chance of (LOW, MODERATE, HIGH) traffic. True = city core, False = outskirts
TRAFFIC_CHANCE = {
    ("PEAK", True): (0.10, 0.30, 0.60), ("PEAK", False): (0.35, 0.40, 0.25),
    ("OFFPEAK", True): (0.35, 0.45, 0.20), ("OFFPEAK", False): (0.70, 0.25, 0.05),
    ("NIGHT", True): (0.90, 0.09, 0.01), ("NIGHT", False): (0.95, 0.05, 0.00),
}


class Scenario:
    def __init__(self, weather, hour, priority):
        self.weather = weather
        self.hour = hour
        self.priority = priority
        self.traffic = {}   # road -> LOW / MODERATE / HIGH
        self.road = {}      # road -> GOOD / POTHOLES / DAMAGED
        self.closed = set() # roads that are blocked
        self.beds = {}      # hospital -> free beds


def make_scenario(graph, seed, hour, weather, traffic, road, closures, priority):
    rng = random.Random(seed)          # same seed -> same conditions
    sc = Scenario(weather, hour, priority)
    levels = ["LOW", "MODERATE", "HIGH"]

    for key in graph.edges:
        e = graph.edges[key]

        # is this road in the city core? (within 15 km of Chennai Central)
        lat = (graph.nodes[e["u"]][0] + graph.nodes[e["v"]][0]) / 2
        lon = (graph.nodes[e["u"]][1] + graph.nodes[e["v"]][1]) / 2
        core = haversine(CENTER, (lat, lon)) < 15

        # 1. traffic
        if traffic == "RANDOM":
            sc.traffic[key] = rng.choices(levels, weights=TRAFFIC_CHANCE[(hour, core)])[0]
        else:
            sc.traffic[key] = traffic

        # 2. road surface (potholes are more likely after rain)
        if road == "RANDOM":
            p = e["pothole_p"]
            if weather != "NORMAL":
                p = p * 1.4
            r = rng.random()
            if r < p * 0.25:
                sc.road[key] = "DAMAGED"
            elif r < p:
                sc.road[key] = "POTHOLES"
            else:
                sc.road[key] = "GOOD"
        else:
            sc.road[key] = road

        # 3. closed roads (accident / road work / flood)
        if closures:
            if rng.random() < 0.02:
                sc.closed.add(key)
            elif weather == "HEAVY_RAIN" and e["flood"] and rng.random() < 0.45:
                sc.closed.add(key)

    # 4. free beds in each hospital (15% hospitals are full)
    for name in HOSPITALS:
        if rng.random() < 0.15:
            sc.beds[name] = 0
        else:
            sc.beds[name] = rng.randint(1, HOSPITALS[name]["cap"])
    return sc


class RoutingProblem:

    def __init__(self, graph, sc, start, goal):
        self.graph = graph
        self.sc = sc
        self.start = start
        self.goal = goal
        self.w = PRIORITY_WEIGHTS[sc.priority]
        self.metrics = {}   # road -> (time, risk, distance, cost)

        weather_t, weather_r = WEATHER_LEVELS[sc.weather]
        for key in graph.edges:
            e = graph.edges[key]
            traffic_t, traffic_r = TRAFFIC_LEVELS[sc.traffic[key]]
            road_t, road_r = ROAD_LEVELS[sc.road[key]]

            flood = 1.0                      # flood-prone roads are worse in rain
            if e["flood"] and sc.weather == "RAIN":
                flood = 1.3
            if e["flood"] and sc.weather == "HEAVY_RAIN":
                flood = 2.0

            time_min = e["dist"] / e["speed"] * 60 * traffic_t * weather_t * road_t * flood
            risk = e["risk"] * e["dist"] * traffic_r * weather_r * road_r * flood
            cost = time_min + self.w * risk
            self.metrics[key] = (time_min, risk, e["dist"], cost)

    def neighbors(self, area):
        result = []
        for nxt in self.graph.adj[area]:
            key = self.graph.key(area, nxt)
            if key not in self.sc.closed:
                result.append((nxt, self.metrics[key][3]))
        return result

    def h(self, area):
        # straight line distance / best speed, never more than the real time
        d = haversine(self.graph.nodes[area], self.graph.nodes[self.goal])
        return d / MAX_SPEED * 60

    def path_metrics(self, path):
        t = r = d = c = 0.0
        for i in range(len(path) - 1):
            m = self.metrics[self.graph.key(path[i], path[i + 1])]
            t += m[0]
            r += m[1]
            d += m[2]
            c += m[3]
        return t, r, d, c
