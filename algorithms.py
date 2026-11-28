# algorithms.py - all the search algorithms

import heapq
import math
import random
import time
from collections import deque


class Result:
    def __init__(self, algo):
        self.algo = algo
        self.found = False
        self.path = []
        self.cost = 0
        self.time_min = 0
        self.risk = 0
        self.dist_km = 0
        self.expanded = 0       # number of states expanded
        self.generated = 0      # number of states generated
        self.runtime_ms = 0
        self.explored = []      # order in which areas were explored (for animation)


def get_path(parent, node):
    path = []
    while node is not None:
        path.append(node)
        node = parent[node]
    path.reverse()
    return path


def make_result(name, problem, path, explored, generated, start_time):
    res = Result(name)
    res.runtime_ms = (time.perf_counter() - start_time) * 1000
    res.explored = explored
    res.expanded = len(explored)
    res.generated = generated
    if path:
        res.found = True
        res.path = path
        res.time_min, res.risk, res.dist_km, res.cost = problem.path_metrics(path)
    return res


# breadth first search  (fewest roads, ignores cost)
def bfs(problem):
    start_time = time.perf_counter()
    queue = deque([problem.start])
    parent = {problem.start: None}
    explored = []
    generated = 1

    while queue:
        node = queue.popleft()
        explored.append(node)
        if node == problem.goal:
            return make_result("BFS", problem, get_path(parent, node), explored, generated, start_time)
        for nxt, cost in problem.neighbors(node):
            if nxt not in parent:
                parent[nxt] = node
                queue.append(nxt)
                generated += 1
    return make_result("BFS", problem, None, explored, generated, start_time)


# depth first search  (goes deep first, route can be very long)
def dfs(problem):
    start_time = time.perf_counter()
    stack = [(problem.start, None)]
    parent = {}
    explored = []
    generated = 1

    while stack:
        node, par = stack.pop()
        if node in parent:
            continue
        parent[node] = par
        explored.append(node)
        if node == problem.goal:
            return make_result("DFS", problem, get_path(parent, node), explored, generated, start_time)
        for nxt, cost in reversed(problem.neighbors(node)):
            if nxt not in parent:
                stack.append((nxt, node))
                generated += 1
    return make_result("DFS", problem, None, explored, generated, start_time)


# iterative deepening search  (dfs with increasing depth limit)
def ids(problem):
    start_time = time.perf_counter()
    total_expanded = 0
    total_generated = 0

    for limit in range(len(problem.graph.nodes)):
        best_depth = {problem.start: limit}   # remembers the deepest remaining depth per node
        explored = []
        generated = [0]

        def depth_limited(node, remaining, path):
            explored.append(node)
            if node == problem.goal:
                return list(path)
            if remaining == 0:
                return None
            for nxt, cost in problem.neighbors(node):
                if nxt in path:
                    continue
                if best_depth.get(nxt, -1) >= remaining - 1:
                    continue
                best_depth[nxt] = remaining - 1
                generated[0] += 1
                path.append(nxt)
                answer = depth_limited(nxt, remaining - 1, path)
                path.pop()
                if answer:
                    return answer
            return None

        answer = depth_limited(problem.start, limit, [problem.start])
        total_expanded += len(explored)
        total_generated += generated[0]
        if answer:
            res = make_result("IDS", problem, answer, explored, total_generated, start_time)
            res.expanded = total_expanded     # count work of all iterations
            return res
    return make_result("IDS", problem, None, [], total_generated, start_time)


# uniform cost search  (always expand the cheapest path so far)
def ucs(problem):
    start_time = time.perf_counter()
    counter = 0                                  # tie breaker for the heap
    heap = [(0, counter, problem.start)]
    best_cost = {problem.start: 0}
    parent = {problem.start: None}
    done = set()
    explored = []
    generated = 1

    while heap:
        g, _, node = heapq.heappop(heap)
        if node in done:
            continue
        done.add(node)
        explored.append(node)
        if node == problem.goal:
            return make_result("UCS", problem, get_path(parent, node), explored, generated, start_time)
        for nxt, cost in problem.neighbors(node):
            new_g = g + cost
            if new_g < best_cost.get(nxt, math.inf):
                best_cost[nxt] = new_g
                parent[nxt] = node
                counter += 1
                generated += 1
                heapq.heappush(heap, (new_g, counter, nxt))
    return make_result("UCS", problem, None, explored, generated, start_time)


# greedy best first search  (only looks at heuristic h(n))
def greedy(problem):
    start_time = time.perf_counter()
    counter = 0
    heap = [(problem.h(problem.start), counter, problem.start)]
    parent = {problem.start: None}
    done = set()
    explored = []
    generated = 1

    while heap:
        _, _, node = heapq.heappop(heap)
        if node in done:
            continue
        done.add(node)
        explored.append(node)
        if node == problem.goal:
            return make_result("Greedy", problem, get_path(parent, node), explored, generated, start_time)
        for nxt, cost in problem.neighbors(node):
            if nxt not in parent:
                parent[nxt] = node
                counter += 1
                generated += 1
                heapq.heappush(heap, (problem.h(nxt), counter, nxt))
    return make_result("Greedy", problem, None, explored, generated, start_time)


# a* search  (f(n) = g(n) + h(n))
def astar(problem):
    start_time = time.perf_counter()
    counter = 0
    heap = [(problem.h(problem.start), counter, 0, problem.start)]
    best_cost = {problem.start: 0}
    parent = {problem.start: None}
    done = set()
    explored = []
    generated = 1

    while heap:
        f, _, g, node = heapq.heappop(heap)
        if node in done:
            continue
        done.add(node)
        explored.append(node)
        if node == problem.goal:
            return make_result("A*", problem, get_path(parent, node), explored, generated, start_time)
        for nxt, cost in problem.neighbors(node):
            new_g = g + cost
            if new_g < best_cost.get(nxt, math.inf):
                best_cost[nxt] = new_g
                parent[nxt] = node
                counter += 1
                generated += 1
                heapq.heappush(heap, (new_g + problem.h(nxt), counter, new_g, nxt))
    return make_result("A*", problem, None, explored, generated, start_time)


# local search helpers: try to improve an existing path
def random_detour(problem, a, b, forbidden, rng, avoid_direct):
    steps = [0]

    def search(node, path, depth):
        if node == b:
            return list(path)
        if depth == 0 or steps[0] > 400:
            return None
        options = []
        for nxt, cost in problem.neighbors(node):
            if nxt in forbidden or nxt in path:
                continue
            if avoid_direct and node == a and nxt == b:
                continue
            options.append(nxt)
        rng.shuffle(options)
        for nxt in options:
            steps[0] += 1
            path.append(nxt)
            answer = search(nxt, path, depth - 1)
            path.pop()
            if answer:
                return answer
        return None

    return search(a, [a], 6)


def neighbour_path(problem, path, rng):
    if len(path) < 2:
        return None
    i = rng.randrange(0, len(path) - 1)
    j = rng.randint(i + 1, min(len(path) - 1, i + 7))
    forbidden = set(path[:i]) | set(path[j + 1:])
    detour = random_detour(problem, path[i], path[j], forbidden, rng, j == i + 1)
    if detour is None or detour == path[i:j + 1]:
        return None
    return path[:i] + detour + path[j + 1:]


# hill climbing  (accept only better paths)
def hill_climbing(problem, seed=1):
    start_time = time.perf_counter()
    rng = random.Random(seed)
    first = bfs(problem)                     # starting solution
    if not first.found:
        return make_result("Hill Climbing", problem, None, [], 0, start_time)

    current = first.path
    current_cost = first.cost
    tries = 0
    no_improve = 0

    for _ in range(400):
        new_path = neighbour_path(problem, current, rng)
        if new_path is not None:
            tries += 1
            new_cost = problem.path_metrics(new_path)[3]
            if new_cost < current_cost:
                current, current_cost = new_path, new_cost
                no_improve = 0
                continue
        no_improve += 1
        if no_improve >= 150:
            break

    res = make_result("Hill Climbing", problem, current, list(current), tries, start_time)
    res.expanded = tries                     # number of paths evaluated
    return res


# simulated annealing  (sometimes accepts worse paths to escape local minima)
def simulated_annealing(problem, seed=1):
    start_time = time.perf_counter()
    rng = random.Random(seed)
    first = bfs(problem)
    if not first.found:
        return make_result("Sim. Annealing", problem, None, [], 0, start_time)

    current = first.path
    current_cost = first.cost
    best, best_cost = current, current_cost
    temperature = 20.0
    tries = 0

    for _ in range(800):
        new_path = neighbour_path(problem, current, rng)
        if new_path is not None:
            tries += 1
            new_cost = problem.path_metrics(new_path)[3]
            diff = new_cost - current_cost
            # always accept better, accept worse with probability e^(-diff/T)
            if diff < 0 or rng.random() < math.exp(-diff / temperature):
                current, current_cost = new_path, new_cost
                if current_cost < best_cost:
                    best, best_cost = current, current_cost
        temperature = temperature * 0.985      # cooling

    res = make_result("Sim. Annealing", problem, best, list(best), tries, start_time)
    res.expanded = tries
    return res


# used by the gui and benchmark
ALGORITHMS = {
    "BFS": bfs,
    "DFS": dfs,
    "IDS": ids,
    "UCS": ucs,
    "Greedy": greedy,
    "A*": astar,
    "Hill Climbing": hill_climbing,
    "Sim. Annealing": simulated_annealing,
}
