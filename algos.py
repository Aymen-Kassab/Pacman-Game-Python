import heapq

COSTS = {'.': 1, 'h': 2, 'b': 5, '~': 10}

def neighbors(g, c):
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        r, k = c[0] + dr, c[1] + dc
        if 0 <= r < len(g) and 0 <= k < len(g[0]) and g[r][k] != '#':
            yield r, k

def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])

def search(g, start, goal, use_g, use_h):
    """Returns (path, explored). Dijkstra: g. Best-First: h. A*: g + h."""
    heap, parent, dist, done = [(0, start)], {start: None}, {start: 0}, []
    seen = set()
    while heap:
        _, cur = heapq.heappop(heap)
        if cur in seen:
            continue
        seen.add(cur)
        done.append(cur)
        if cur == goal:
            path = []
            while cur:
                path.append(cur)
                cur = parent[cur]
            return path[::-1], done
        for n in neighbors(g, cur):
            d = dist[cur] + COSTS[g[n[0]][n[1]]]
            better = d < dist.get(n, float('inf')) if use_g else n not in parent
            if better and n not in seen:
                dist[n], parent[n] = d, cur
                heapq.heappush(heap, ((d if use_g else 0) + (manhattan(n, goal) if use_h else 0), n))
    return [], done

def dijkstra(g, s, t): return search(g, s, t, True, False)
def best_first(g, s, t): return search(g, s, t, False, True)
def astar(g, s, t): return search(g, s, t, True, True)
