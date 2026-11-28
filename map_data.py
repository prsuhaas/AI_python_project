# map_data.py - the road map (15 areas around Chennai) and the hospitals
import math
import random

# (latitude, longitude) of each area
AREAS = {
    "Chennai Central": (13.0827, 80.2707),
    "T Nagar": (13.0418, 80.2341),
    "Anna Nagar": (13.0850, 80.2101),
    "Guindy": (13.0067, 80.2206),
    "Adyar": (13.0012, 80.2565),
    "Velachery": (12.9815, 80.2180),
    "Porur": (13.0382, 80.1565),
    "Tambaram": (12.9249, 80.1000),
    "Sholinganallur": (12.9010, 80.2279),
    "Avadi": (13.1067, 80.1010),
    "Tiruvallur": (13.1430, 79.9080),
    "Ponneri": (13.3380, 80.1950),
    "Sriperumbudur": (12.9690, 79.9420),
    "Chengalpattu": (12.6819, 79.9888),
    "Mahabalipuram": (12.6208, 80.1923),
}

CENTER = AREAS["Chennai Central"]

# roads: (area 1, area 2, type, road name)
ROADS = [
    ("Chennai Central", "T Nagar", "arterial", "Mount Road"),
    ("Chennai Central", "Anna Nagar", "arterial", "Poonamallee High Road"),
    ("Chennai Central", "Adyar", "arterial", "Santhome Road"),
    ("Chennai Central", "Ponneri", "highway", "NH16 North"),
    ("T Nagar", "Anna Nagar", "arterial", "Inner Ring Road"),
    ("T Nagar", "Guindy", "arterial", "Inner Ring Road"),
    ("T Nagar", "Adyar", "arterial", "Mount Road"),
    ("T Nagar", "Porur", "arterial", "Arcot Road"),
    ("Anna Nagar", "Porur", "arterial", "Inner Ring Road"),
    ("Anna Nagar", "Avadi", "arterial", "Avadi Road"),
    ("Guindy", "Adyar", "arterial", "Sardar Patel Road"),
    ("Guindy", "Velachery", "arterial", "Velachery Main Road"),
    ("Guindy", "Porur", "arterial", "Mount Poonamallee Road"),
    ("Guindy", "Tambaram", "highway", "GST Road"),
    ("Adyar", "Sholinganallur", "expressway", "OMR"),
    ("Adyar", "Mahabalipuram", "highway", "ECR"),
    ("Velachery", "Sholinganallur", "arterial", "Pallikaranai Road"),
    ("Velachery", "Tambaram", "arterial", "Medavakkam Road"),
    ("Sholinganallur", "Mahabalipuram", "expressway", "OMR"),
    ("Sholinganallur", "Tambaram", "local", "Medavakkam Link Road"),
    ("Porur", "Avadi", "arterial", "Avadi Link Road"),
    ("Porur", "Sriperumbudur", "highway", "NH48"),
    ("Avadi", "Tiruvallur", "arterial", "Avadi Road"),
    ("Tiruvallur", "Ponneri", "local", "Ponneri Road"),
    ("Tiruvallur", "Sriperumbudur", "local", "Sriperumbudur Road"),
    ("Tambaram", "Chengalpattu", "highway", "GST Road"),
    ("Tambaram", "Sriperumbudur", "local", "Sunguvarchatram Road"),
    ("Sriperumbudur", "Chengalpattu", "local", "Oragadam Road"),
    ("Chengalpattu", "Mahabalipuram", "local", "Chengalpattu Road"),
]

# speed (km/h) and accident risk per km for each road type
ROAD_TYPES = {
    "expressway": (70, 0.35),
    "highway": (60, 0.50),
    "arterial": (40, 0.60),
    "local": (30, 0.75),
}
# chance of potholes on each road type
POTHOLE_CHANCE = {"expressway": 0.08, "highway": 0.15, "arterial": 0.25, "local": 0.45}

# low lying areas which get flooded in heavy rain
FLOOD_AREAS = ["Velachery", "Adyar", "Sholinganallur", "Ponneri"]

MAX_SPEED = 70   # fastest speed on any road, used for the heuristic
WINDING = 1.25   # roads are longer than the straight line


def haversine(a, b):
    # distance between two (lat, lon) points in km
    lat1, lon1, lat2, lon2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


class Graph:
    def __init__(self):
        self.nodes = dict(AREAS)
        self.adj = {}
        for n in self.nodes:
            self.adj[n] = []
        self.edges = {}
        rng = random.Random(42)

        for a, b, kind, name in ROADS:
            speed, risk = ROAD_TYPES[kind]
            dist = haversine(self.nodes[a], self.nodes[b]) * WINDING
            far = haversine(CENTER, self.nodes[a]) > 25
            chance = POTHOLE_CHANCE[kind]
            if far:
                chance = chance * 1.3
            self.edges[self.key(a, b)] = {
                "u": a, "v": b, "name": name, "type": kind, "dist": dist, "speed": speed,
                "risk": risk * (0.85 + 0.3 * rng.random()),
                "flood": (a in FLOOD_AREAS or b in FLOOD_AREAS) and kind != "expressway",
                "pothole_p": chance,
            }
            self.adj[a].append(b)
            self.adj[b].append(a)
        for n in self.adj:
            self.adj[n].sort()

    def key(self, a, b):
        # a road has the same key in both directions
        if a < b:
            return (a, b)
        return (b, a)


GRAPH = Graph()

ALL = {"trauma", "cardiac", "neuro", "burns", "pediatric", "maternity", "general"}

# hospital names are real, but beds and specialities are made up for the project
HOSPITALS = {
    "Rajiv Gandhi Govt General Hospital": {"area": "Chennai Central", "er": True, "spec": ALL, "cap": 40},
    "Vijaya Hospital": {"area": "T Nagar", "er": True, "spec": {"general", "cardiac"}, "cap": 10},
    "Billroth Hospital": {"area": "Anna Nagar", "er": True, "spec": {"general", "maternity", "pediatric"}, "cap": 10},
    "Kalaignar Centenary Hospital": {"area": "Guindy", "er": True, "spec": ALL, "cap": 30},
    "Fortis Malar Hospital": {"area": "Adyar", "er": True, "spec": {"cardiac", "general", "maternity"}, "cap": 12},
    "Velachery Health Centre": {"area": "Velachery", "er": False, "spec": {"general"}, "cap": 3},
    "Sri Ramachandra Medical Centre": {"area": "Porur", "er": True, "spec": ALL, "cap": 30},
    "MIOT International": {"area": "Porur", "er": True, "spec": {"trauma", "neuro", "cardiac", "general"}, "cap": 25},
    "Tambaram Govt Hospital": {"area": "Tambaram", "er": True, "spec": {"general", "maternity"}, "cap": 10},
    "Gleneagles Global Health City": {"area": "Sholinganallur", "er": True, "spec": {"cardiac", "neuro", "general", "pediatric"}, "cap": 15},
    "Avadi Govt Hospital": {"area": "Avadi", "er": True, "spec": {"general", "maternity"}, "cap": 8},
    "Tiruvallur Govt Hospital": {"area": "Tiruvallur", "er": True, "spec": {"general", "trauma"}, "cap": 12},
    "Ponneri Govt Hospital": {"area": "Ponneri", "er": True, "spec": {"general"}, "cap": 6},
    "Sriperumbudur Govt Hospital": {"area": "Sriperumbudur", "er": True, "spec": {"general", "trauma"}, "cap": 8},
    "Chengalpattu Govt Medical College Hospital": {"area": "Chengalpattu", "er": True, "spec": {"trauma", "burns", "general", "maternity"}, "cap": 25},
    "Mahabalipuram Govt Hospital": {"area": "Mahabalipuram", "er": True, "spec": {"general"}, "cap": 5},
}
