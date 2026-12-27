import heapq

COSTS = {'.': 1, 'h': 2, 'b': 5, '~': 10}

class TunnelGrid(list):
    """Only open pairs of horizontal endpoints connect."""


def neighbors(g, c):
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        r, k = c[0] + dr, c[1] + dc
        if dc and isinstance(g,TunnelGrid):
            k %= len(g[0])
        if 0 <= r < len(g) and 0 <= k < len(g[0]) and g[r][k] != '#':
            yield r, k

def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])

Cell = tuple[int, int]
NAMES = ('Dijkstra', 'Greedy', 'A*')
COLORS = ((78,215,255), (255,143,86), (193,143,255))


class Search:
    """One step settles one distinct node. Frontier excludes stale heap entries."""
    def __init__(self, grid, start: Cell, goal: Cell | None, method: int):
        self.grid, self.start, self.goal, self.method = grid, start, goal, method
        self.heap = [(0,start)]
        self.frontier = {start}
        self.parent = {start: None}
        self.dist = {start: 0}
        self.explored = []
        self.path = []
        self.peak = 1
        self.finished = False

    def step(self) -> None:
        if self.finished:
            return
        while self.heap:
            _, cur = heapq.heappop(self.heap)
            if cur in self.frontier:
                break
        self.frontier.remove(cur)
        self.explored.append(cur)
        if cur == self.goal:
            while cur is not None:
                self.path.append(cur)
                cur = self.parent[cur]
            self.path.reverse()
            self.finished = True
            return
        for n in neighbors(self.grid, cur):
            cost = self.dist[cur] + COSTS[self.grid[n[0]][n[1]]]
            if n in self.dist and (self.method == 1 or cost >= self.dist[n]):
                continue
            self.dist[n], self.parent[n] = cost, cur
            h = manhattan(n,self.goal) if self.method else 0
            if self.method and isinstance(self.grid,TunnelGrid):
                # Wrapped Manhattan is a lower bound even away from the tunnel.
                h = min(h,abs(n[0]-self.goal[0])+len(self.grid[0])-abs(n[1]-self.goal[1]))
            priority = h if self.method == 1 else cost+h
            heapq.heappush(self.heap,(priority,n))
            self.frontier.add(n)
        self.peak = max(self.peak,len(self.frontier))
        self.finished = not self.frontier

    def finish(self):
        while not self.finished:
            self.step()
        return self


def search(g, start, goal, use_g, use_h):
    result = Search(g,start,goal,2 if use_g and use_h else int(use_h)).finish()
    return result.path, result.explored


def dijkstra(g, s, t): return search(g, s, t, True, False)
def best_first(g, s, t): return search(g, s, t, False, True)
def astar(g, s, t): return search(g, s, t, True, True)
