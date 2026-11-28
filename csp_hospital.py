# csp_hospital.py - choose the hospital using a CSP
# variables: PRIMARY hospital and BACKUP hospital
# unary constraints: has ER, has free bed, has the speciality needed
# binary constraint: backup must be a different hospital, 3 km or more away
# uses node consistency, AC-3 and backtracking (MRV)

from collections import deque
from algorithms import ALGORITHMS
from conditions import RoutingProblem
from map_data import GRAPH, HOSPITALS, haversine

EMERGENCIES = {
    "Accident / Trauma": "trauma",
    "Heart attack": "cardiac",
    "Stroke": "neuro",
    "Burns": "burns",
    "Child emergency": "pediatric",
    "Maternity": "maternity",
    "General": "general",
}


def far_enough(h1, h2):
    if h1 == h2:
        return False
    a = GRAPH.nodes[HOSPITALS[h1]["area"]]
    b = GRAPH.nodes[HOSPITALS[h2]["area"]]
    return haversine(a, b) >= 3.0


class HospitalCSP:
    def __init__(self, scenario, emergency):
        needed = EMERGENCIES[emergency]
        # node consistency: apply the unary constraints
        usable = []
        for name in HOSPITALS:
            if HOSPITALS[name]["er"] and scenario.beds[name] > 0:
                usable.append(name)
        primary = [h for h in usable if needed in HOSPITALS[h]["spec"]]
        self.domains = {"PRIMARY": primary, "BACKUP": list(usable)}
        self.arcs_revised = 0
        self.values_removed = 0
        self.assignments = 0
        self.backtracks = 0

    def constraint(self, x, vx, y, vy):
        # same check both ways
        return far_enough(vx, vy)

    def revise(self, x, y):
        self.arcs_revised += 1
        keep = []
        for vx in self.domains[x]:
            supported = False
            for vy in self.domains[y]:
                if self.constraint(x, vx, y, vy):
                    supported = True
                    break
            if supported:
                keep.append(vx)
        removed = len(self.domains[x]) - len(keep)
        self.values_removed += removed
        self.domains[x] = keep
        return removed > 0

    def ac3(self):
        queue = deque([("PRIMARY", "BACKUP"), ("BACKUP", "PRIMARY")])
        while queue:
            x, y = queue.popleft()
            if self.revise(x, y):
                if len(self.domains[x]) == 0:
                    return False
                queue.append((y, x))
        return True

    def backtrack(self, assignment):
        if len(assignment) == 2:
            return dict(assignment)
        left = [v for v in self.domains if v not in assignment]
        var = min(left, key=lambda v: len(self.domains[v]))
        for value in self.domains[var]:
            ok = True
            for other in assignment:
                if not self.constraint(var, value, other, assignment[other]):
                    ok = False
            if ok:
                self.assignments += 1
                assignment[var] = value
                answer = self.backtrack(assignment)
                if answer:
                    return answer
                del assignment[var]
                self.backtracks += 1
        return None


def find_best_hospital(scenario, start, emergency, algo_name="A*"):
    csp = HospitalCSP(scenario, emergency)
    before = {k: len(v) for k, v in csp.domains.items()}
    ok = csp.ac3()
    solution = csp.backtrack({}) if ok else None
    after = {k: len(v) for k, v in csp.domains.items()}

    out = {"before": before, "after": after, "solution": solution,
           "arcs_revised": csp.arcs_revised, "assignments": csp.assignments,
           "backtracks": csp.backtracks, "ranking": [], "best": None, "backup": None}
    if not solution:
        return out

    algo = ALGORITHMS[algo_name]
    # route to every valid primary hospital
    for h in csp.domains["PRIMARY"]:
        result = algo(RoutingProblem(GRAPH, scenario, start, HOSPITALS[h]["area"]))
        if result.found:
            out["ranking"].append((h, result))
    out["ranking"].sort(key=lambda item: item[1].cost)
    if not out["ranking"]:
        return out
    out["best"] = out["ranking"][0]

    # best backup hospital (different + far enough from the primary)
    best_backup = None
    for b in csp.domains["BACKUP"]:
        if far_enough(out["best"][0], b):
            result = algo(RoutingProblem(GRAPH, scenario, start, HOSPITALS[b]["area"]))
            if result.found and (best_backup is None or result.cost < best_backup[1].cost):
                best_backup = (b, result)
    out["backup"] = best_backup
    return out
