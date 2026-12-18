"""Pineglass: shortest paths and a small prize-collecting tour, with no learned weights.

Written with OpenAI Codex for lyjlcbhtq. The only input is the current observation.
"""

from collections import deque
from functools import lru_cache

NUM_PARAMS = 0
MOVES = (("U", 0, -1), ("L", -1, 0), ("D", 0, 1), ("R", 1, 0))


@lru_cache(maxsize=64)
def _distance(width, height, walls, goal):
    """Grid distances from a house, shared across steps on the same board."""
    distance = {goal: 0}
    queue = deque([goal])
    while queue:
        x, y = queue.popleft()
        for _, dx, dy in MOVES:
            q = u, v = (x + dx, y + dy)
            if (0 <= u < width and 0 <= v < height
                    and q not in walls and q not in distance):
                distance[q] = distance[x, y] + 1
                queue.append(q)
    return distance


def _tour(start, houses, budget):
    """Maximize delivered value, then minimize moves. Return the first distance map."""
    # For each (delivered subset, last stop), a shorter walk dominates a longer one.
    # A shortest segment crossing another house can be split there at no extra cost.
    n = len(houses)
    dp = [{} for _ in range(1 << n)]
    value = [0] * (1 << n)
    for i, (_, _, dist) in enumerate(houses):
        dp[1 << i][i] = (dist[start], i)
    best = None
    for mask in range(1, 1 << n):
        low = mask & -mask
        value[mask] = value[mask ^ low] + houses[low.bit_length() - 1][1]
        for last, (elapsed, first) in dp[mask].items():
            key = (-value[mask], elapsed, first)
            if best is None or key < best:
                best = key
            here = houses[last][0]
            for j, (_, _, dist) in enumerate(houses):
                if mask & (1 << j):
                    continue
                arrival = elapsed + dist[here]
                if arrival <= budget:
                    future = dp[mask | (1 << j)]
                    path = (arrival, first)
                    if j not in future or path < future[j]:
                        future[j] = path
    return houses[best[2]][2]


def act(obs):
    """Replan on every observation, including after a wind displacement."""
    start = x, y = tuple(obs["pos"])
    board = obs["width"], obs["height"], frozenset(map(tuple, obs["obstacles"]))
    budget = obs["steps_left"]
    reachable = []
    for point, reward in obs["houses"]:
        goal = tuple(point)
        if goal == start:
            return "W"
        dist = _distance(*board, goal)
        if dist.get(start, budget + 1) <= budget:
            reachable.append((goal, reward, dist))
    if not reachable:
        return "W"

    # Exact for the four-stop opening map. Bound work on larger future challenges.
    if len(reachable) > 8:
        reachable.sort(key=lambda h: (-h[1] / h[2][start], h[2][start], h[0]))
        reachable = reachable[:8]
    route = _tour(start, reachable, budget)
    for action, dx, dy in MOVES:
        if route.get((x + dx, y + dy)) == route[start] - 1:
            return action
    return "W"
