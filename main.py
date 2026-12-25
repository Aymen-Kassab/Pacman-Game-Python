import array, json, math, random, sys, time
from pathlib import Path
import pygame
import algos

ROOT = Path(__file__).parent
T, COLS, ROWS, HUD = 32, 25, 17, 56
W, H = COLS * T, ROWS * T + HUD
TERRAIN = {'.': (12, 12, 32), 'h': (20, 62, 36), 'b': (84, 54, 30), '~': (18, 58, 120)}
GHOSTS = [('Dijkstra', algos.dijkstra, (255, 150, 40)),
          ('Best-First', algos.best_first, (255, 70, 90)),
          ('A*', algos.astar, (180, 100, 255))]
SKINS = [(255, 220, 0), (0, 230, 180), (255, 110, 180), (120, 200, 255)]
HATS = ['None', 'Cap', 'Bow', 'Glasses']
SPEEDS = {'Easy': 2.6, 'Normal': 3.3, 'Hard': 4.1}

def load_save():
    data = {'skin': 0, 'hat': 0, 'music': True, 'level': 'Normal', 'paths': False, 'scores': []}
    try:
        data.update(json.loads((ROOT / 'save.json').read_text()))
    except (OSError, ValueError):
        pass
    return data

def random_maze(seed):
    rnd = random.Random(seed)
    g = [['#'] * COLS for _ in range(ROWS)]
    g[1][1], stack = '.', [(1, 1)]
    while stack:
        r, c = stack[-1]
        opts = [(a, b) for a, b in ((r+2, c), (r-2, c), (r, c+2), (r, c-2))
                if 0 < a < ROWS-1 and 0 < b < COLS-1 and g[a][b] == '#']
        if not opts:
            stack.pop()
            continue
        a, b = rnd.choice(opts)
        g[a][b] = g[(a+r)//2][(b+c)//2] = '.'
        stack.append((a, b))
    for r in range(1, ROWS-1):
        for c in range(1, COLS-1):
            if g[r][c] == '#' and rnd.random() < .25:
                g[r][c] = '.'
            if g[r][c] == '.' and rnd.random() < .08:
                g[r][c] = rnd.choice('hhb~')
    for r, c, ch in [(1,1,'P'), (15,23,'F'), (1,23,'F'), (15,1,'F'), (3,21,'o'), (13,3,'o'), (9,11,'o'), (5,5,'o')]:
        g[r][c] = ch
    return [''.join(row) for row in g]

def tune():
    notes = [262, 330, 392, 523, 392, 330, 294, 349, 440, 587, 440, 349]
    buf = array.array('h')
    for f in notes:
        for i in range(3969):
            buf.append(int((1500 if (i * f * 2 // 22050) % 2 else -1500) * (1 - i / 3969)))
    return pygame.mixer.Sound(buffer=buf.tobytes())

class Mover:
    def __init__(self, cell):
        self.home = self.cell = self.next = cell
        self.t, self.dir = 0.0, (0, 1)
    def pos(self):
        r = self.cell[0] + (self.next[0] - self.cell[0]) * self.t
        c = self.cell[1] + (self.next[1] - self.cell[1]) * self.t
        return c * T + T / 2, r * T + T / 2 + HUD
    def step(self, dt, speed, g, choose):
        if self.cell == self.next:
            self.next = choose(self)
            if self.next == self.cell:
                return False
            self.dir = (self.next[0] - self.cell[0], self.next[1] - self.cell[1])
        cost = algos.COSTS[g[self.next[0]][self.next[1]]]
        self.t += dt * speed / (1 + (cost - 1) * .15)
        if self.t >= 1:
            self.cell, self.t = self.next, 0.0
            return True
        return False

class Game:
    def __init__(self):
        pygame.mixer.pre_init(22050, -16, 1, allowedchanges=0)
        pygame.init()
        pygame.display.set_caption('Pac-Man: Haunted Maze')
        self.screen = pygame.display.set_mode((W, H))
        self.font, self.big = pygame.font.Font(None, 30), pygame.font.Font(None, 72)
        self.data = load_save()
        try:
            self.music = tune()
        except pygame.error:
            self.music = None
        self.play_music()
        self.state, self.sel = 'menu', 0
        self.clock_t = 0

    def save(self):
        (ROOT / 'save.json').write_text(json.dumps(self.data))

    def play_music(self):
        if self.music:
            self.music.stop()
            if self.data['music']:
                self.music.play(-1)

    def load_level(self, n):
        files = sorted((ROOT / 'maps').glob('*.txt'))
        lines = files[n].read_text().split() if n < len(files) else random_maze(random.randrange(10**6))
        self.grid = [['.' if ch in 'PFSo' else ch for ch in l] for l in lines]
        find = lambda s: [(r, c) for r, l in enumerate(lines) for c, ch in enumerate(l) if ch == s]
        self.pac = Mover(find('P')[0])
        self.ghosts = [Mover(c) for c in find('F')[:3]]
        self.paths = [([], [])] * 3
        self.power = set(find('o'))
        _, reach = algos.dijkstra(self.grid, self.pac.cell, None)
        self.dots = set(reach) - self.power - {self.pac.cell}
        self.level, self.fear, self.ready = n, 0, 2.0
        self.want = (0, 0)

    def new_game(self):
        self.score, self.lives = 0, 3
        self.load_level(0)
        self.state = 'play'

    def end_game(self):
        self.data['scores'] = sorted(self.data['scores'] + [[self.score, self.level + 1, time.strftime('%d/%m %H:%M')]], reverse=True)[:8]
        self.save()
        self.state, self.sel = 'over', 0

    def pac_choose(self, m):
        for d in (self.want, m.dir):
            n = (m.cell[0] + d[0], m.cell[1] + d[1])
            if d != (0, 0) and n in algos.neighbors(self.grid, m.cell):
                return n
        return m.cell

    def ghost_choose(self, i, m):
        path, seen = GHOSTS[i][1](self.grid, m.cell, self.pac.cell)
        self.paths[i] = (path, seen)
        if self.fear > 0:
            return max(algos.neighbors(self.grid, m.cell), key=lambda n: algos.manhattan(n, self.pac.cell) + random.random())
        return path[1] if len(path) > 1 else m.cell

    def update(self, dt):
        if self.ready > 0:
            self.ready -= dt
            return
        self.fear = max(0, self.fear - dt)
        if self.pac.step(dt, 6.0, self.grid, self.pac_choose):
            c = self.pac.cell
            if c in self.dots:
                self.dots.remove(c)
                self.score += 10
            if c in self.power:
                self.power.remove(c)
                self.score += 50
                self.fear = 7
        speed = SPEEDS[self.data['level']] + self.level * .15
        for i, g in enumerate(self.ghosts):
            g.step(dt, speed * (.6 if self.fear else 1), self.grid, lambda m, i=i: self.ghost_choose(i, m))
            if math.dist(g.pos(), self.pac.pos()) < T * .6:
                if self.fear:
                    self.score += 200
                    self.ghosts[i] = Mover(g.home)
                else:
                    self.lives -= 1
                    if not self.lives:
                        return self.end_game()
                    self.pac = Mover(self.pac.home)
                    self.ghosts = [Mover(x.home) for x in self.ghosts]
                    self.ready, self.want = 2.0, (0, 0)
                    return
        if not self.dots and not self.power:
            self.score += 500
            self.load_level(self.level + 1)

    def text(self, s, y, color=(255, 255, 255), font=None, x=None):
        img = (font or self.font).render(s, True, color)
        self.screen.blit(img, img.get_rect(center=(x or W // 2, y)))

    def draw_pac(self, x, y, r, angle, moving=True):
        color = SKINS[self.data['skin']]
        mouth = abs(math.sin(self.clock_t * 12)) * .8 if moving else .35
        pts = [(x, y)]
        for k in range(25):
            a = angle + mouth / 2 + (math.tau - mouth) * k / 24
            pts.append((x + math.cos(a) * r, y + math.sin(a) * r))
        pygame.draw.polygon(self.screen, color, pts)
        pygame.draw.circle(self.screen, (0, 0, 0), (x + r*.1, y - r*.5), r*.14)
        hat = HATS[self.data['hat']]
        if hat == 'Cap':
            pygame.draw.rect(self.screen, (230, 40, 50), (x - r*.7, y - r*1.15, r*1.3, r*.45), border_radius=5)
            pygame.draw.rect(self.screen, (230, 40, 50), (x, y - r*.85, r*1.2, r*.18))
        elif hat == 'Bow':
            for s in (-1, 1):
                pygame.draw.polygon(self.screen, (255, 50, 130), [(x - r*.2, y - r*.9), (x - r*.2 + s*r*.6, y - r*1.3), (x - r*.2 + s*r*.6, y - r*.5)])
        elif hat == 'Glasses':
            pygame.draw.circle(self.screen, (240, 240, 240), (x + r*.15, y - r*.45), r*.32, 3)
            pygame.draw.line(self.screen, (240, 240, 240), (x - r*.15, y - r*.45), (x - r*.8, y - r*.4), 3)

    def draw_ghost(self, x, y, color, d=(0, 1)):
        y += math.sin(self.clock_t * 6 + x / 40) * 2
        pygame.draw.circle(self.screen, color, (x, y - 2), 13)
        wave = int(self.clock_t * 8) % 2 * 3
        pts = [(x-13, y-2), (x+13, y-2)] + [(x + 13 - k*26/6, y + 13 - ((k + wave//3) % 2) * 5) for k in range(7)]
        pygame.draw.polygon(self.screen, color, pts)
        for s in (-5, 5):
            pygame.draw.circle(self.screen, (255, 255, 255), (x+s, y-4), 4)
            pygame.draw.circle(self.screen, (20, 20, 90), (x+s + d[1]*2, y-4 + d[0]*2), 2)

    def draw_board(self):
        for r, row in enumerate(self.grid):
            for c, ch in enumerate(row):
                rect = pygame.Rect(c*T, r*T + HUD, T, T)
                if ch == '#':
                    pygame.draw.rect(self.screen, (50, 80, 255), rect.inflate(-4, -4), 2, border_radius=8)
                else:
                    pygame.draw.rect(self.screen, TERRAIN[ch], rect)
        if self.data['paths']:
            for i, (path, seen) in enumerate(self.paths):
                col = GHOSTS[i][2]
                for r, c in seen:
                    pygame.draw.circle(self.screen, col, (c*T + 8 + i*8, r*T + HUD + 7), 2)
                if len(path) > 1:
                    pygame.draw.lines(self.screen, col, False, [(c*T+16+i*3-3, r*T+HUD+16+i*3-3) for r, c in path], 2)
        for r, c in self.dots:
            pygame.draw.circle(self.screen, (255, 210, 170), (c*T+16, r*T+HUD+16), 3)
        for r, c in self.power:
            pygame.draw.circle(self.screen, (255, 255, 255), (c*T+16, r*T+HUD+16), 7 + math.sin(self.clock_t*6)*2)
        d = self.pac.dir
        self.draw_pac(*self.pac.pos(), 14, math.atan2(d[0], d[1]), self.pac.cell != self.pac.next)
        for i, g in enumerate(self.ghosts):
            col = GHOSTS[i][2]
            if self.fear:
                col = (40, 40, 220) if self.fear > 2 or int(self.clock_t*6) % 2 else (230, 230, 255)
            self.draw_ghost(*g.pos(), col, g.dir)
        self.text(f'Score {self.score}   Level {self.level+1}   Lives {self.lives}', 18)
        for i, (name, _, col) in enumerate(GHOSTS):
            self.text(f'{name}: {len(self.paths[i][1])} nodes', 42, col, x=160 + i*240)
        if self.ready > 0:
            self.text('READY!', H//2, (255, 230, 0), self.big)

    def options(self):
        d = self.data
        return {'menu': ['Play', 'Customize', 'Settings', 'High scores', 'Quit'],
                'custom': [f'Color: {d["skin"]+1}', f'Accessory: {HATS[d["hat"]]}', 'Back'],
                'settings': [f'Music: {"On" if d["music"] else "Off"}', f'Difficulty: {d["level"]}', f'Show AI paths: {"On" if d["paths"] else "Off"}', 'Back'],
                'scores': ['Back'], 'over': ['Play again', 'Menu'], 'pause': ['Resume', 'Menu']}[self.state]

    def select(self):
        o, d = self.options()[self.sel], self.data
        go = {'Customize': 'custom', 'Settings': 'settings', 'High scores': 'scores', 'Back': 'menu', 'Menu': 'menu', 'Resume': 'play'}
        if o in go:
            self.state, self.sel = go[o], 0
        elif o in ('Play', 'Play again'):
            self.new_game()
        elif o == 'Quit':
            sys.exit()
        elif o.startswith('Color'):
            d['skin'] = (d['skin'] + 1) % len(SKINS)
        elif o.startswith('Acc'):
            d['hat'] = (d['hat'] + 1) % len(HATS)
        elif o.startswith('Music'):
            d['music'] = not d['music']
            self.play_music()
        elif o.startswith('Diff'):
            names = list(SPEEDS)
            d['level'] = names[(names.index(d['level']) + 1) % 3]
        elif o.startswith('Show'):
            d['paths'] = not d['paths']
        self.save()

    def key(self, k):
        moves = {pygame.K_UP: (-1, 0), pygame.K_DOWN: (1, 0), pygame.K_LEFT: (0, -1), pygame.K_RIGHT: (0, 1)}
        if self.state == 'play':
            if k in moves:
                self.want = moves[k]
            elif k == pygame.K_e:
                self.data['paths'] = not self.data['paths']
            elif k == pygame.K_ESCAPE:
                self.state, self.sel = 'pause', 0
        elif k in (pygame.K_UP, pygame.K_DOWN):
            self.sel = (self.sel + moves[k][0]) % len(self.options())
        elif k in (pygame.K_RETURN, pygame.K_SPACE):
            self.select()

    def draw(self):
        self.screen.fill((6, 6, 18))
        if self.state == 'play':
            return self.draw_board()
        title = {'menu': 'PAC-MAN', 'custom': 'CUSTOMIZE', 'settings': 'SETTINGS', 'scores': 'HIGH SCORES', 'over': 'GAME OVER', 'pause': 'PAUSED'}[self.state]
        self.text(title, 80, (255, 220, 0), self.big)
        y = 250
        if self.state == 'menu':
            x = (self.clock_t * 140) % (W + 260) - 60
            self.draw_pac(x, 160, 20, 0)
            for i, g in enumerate(GHOSTS):
                self.draw_ghost(x - 70 - i*45, 160, g[2])
        elif self.state == 'custom':
            self.draw_pac(W//2, 170, 44, 0)
        elif self.state == 'over':
            self.text(f'Score: {self.score}', 170)
        elif self.state == 'scores':
            for i, (s, lv, when) in enumerate(self.data['scores']):
                self.text(f'{i+1}.  {s} pts   level {lv}   {when}', 150 + i*34)
            y = 480
        for i, o in enumerate(self.options()):
            on = i == self.sel
            self.text(f'>  {o}  <' if on else o, y + i*46, (255, 220, 0) if on else (170, 170, 200))

    def run(self):
        clock = pygame.time.Clock()
        while True:
            dt = min(clock.tick(60) / 1000, .05)
            self.clock_t += dt
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    return
                if e.type == pygame.KEYDOWN:
                    self.key(e.key)
            if self.state == 'play':
                self.update(dt)
            self.draw()
            pygame.display.flip()

if __name__ == '__main__':
    Game().run()
