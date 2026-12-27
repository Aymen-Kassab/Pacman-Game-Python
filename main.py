import array, json, math, random, time
from pathlib import Path
import pygame
import algos
from interface import Interface

ROOT = Path(__file__).parent
T, COLS, ROWS, HUD = 32, 25, 17, 56
W, H = COLS * T, ROWS * T + HUD
TERRAIN = {'.': (12, 12, 32), 'h': (20, 62, 36), 'b': (84, 54, 30), '~': (18, 58, 120)}
GHOSTS = [('Chase', 0, (255,64,85)), ('Intercept', 1, (255,129,205)),
          ('Flank', 2, (60,232,255)), ('Roam', 2, (255,158,54))]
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

class Game(Interface):
    def __init__(self):
        pygame.mixer.pre_init(22050, -16, 1, allowedchanges=0)
        pygame.init()
        pygame.display.set_caption('Pac-Man: Haunted Maze')
        self.setup_ui()
        self.font, self.big = pygame.font.Font(None, 30), pygame.font.Font(None, 72)
        self.data = load_save()
        self.methods = self.data.setdefault('methods',[m for _,m,_ in GHOSTS])
        self.effects = {}
        try:
            for name, freq in [('dot',680),('power',990),('hit',125),('catch',520)]:
                size = 900 if name=='dot' else 4200
                samples = array.array('h',(int(4200*math.sin(math.tau*freq*i/22050)*(1-i/size))
                                           for i in range(size)))
                self.effects[name] = pygame.mixer.Sound(buffer=samples.tobytes())
            self.music = tune()
        except pygame.error:
            self.music = None
        self.play_music()
        self.state, self.sel = 'menu', 0
        self.clock_t = 0

    def sound(self,name):
        if name in self.effects:
            effect = self.effects[name]
            effect.set_volume(self.data.get('volume',60)/100)
            effect.play()

    def save(self):
        self.data['best'] = max(self.data.get('best',0),getattr(self,'score',0))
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
        self.paths = [([], [])] * len(GHOSTS)
        self.power = set(find('o'))
        _, reach = algos.dijkstra(self.grid, self.pac.cell, None)
        self.cells = reach
        self.power.intersection_update(reach)
        self.dots = set(reach) - self.power - {self.pac.cell}
        self.ghosts = [g for g in self.ghosts if g.cell in reach]
        while len(self.ghosts)<len(GHOSTS):
            occupied = [self.pac.cell]+[g.cell for g in self.ghosts]
            home = max(reach,key=lambda c:min(algos.manhattan(c,p) for p in occupied))
            self.ghosts.append(Mover(home))
        self.respawn = [0.0]*len(GHOSTS)
        self.dying = 0
        self.patrol = None
        self.level, self.fear, self.ready = n, 0, 2.0
        self.want = (0, 0)

    def new_game(self):
        self.save()
        self.elapsed = 0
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

    def target(self, i: int, mover: Mover) -> algos.Cell:
        player = self.pac.cell
        if i == 1:
            ahead = player
            for _ in range(4):
                step = tuple(a+b for a,b in zip(ahead,self.pac.dir))
                if step not in algos.neighbors(self.grid,ahead):
                    break
                ahead = step
            return ahead if ahead != mover.cell else player
        if i == 2:
            # Approach from the side opposite the pursuer.
            red = self.ghosts[0].cell
            flank = min(algos.neighbors(self.grid,player),
                        key=lambda c: -algos.manhattan(c,red))
            return flank if flank != mover.cell else player
        if i == 3 and algos.manhattan(player,mover.cell)>4:
            if self.patrol in (None,mover.cell) or random.random()<.08:
                self.patrol = random.choice(self.cells)
            if self.patrol != mover.cell:
                return self.patrol
        return player

    def ghost_choose(self, i, m):
        if self.fear > 0:
            self.paths[i] = ([],[])
            return max(algos.neighbors(self.grid, m.cell), key=lambda n: algos.manhattan(n, self.pac.cell) + random.random())
        run = algos.Search(self.grid,m.cell,self.target(i,m),self.methods[i]).finish()
        self.paths[i] = (run.path,run.explored)
        return run.path[1] if len(run.path)>1 else m.cell

    def update(self, dt):
        if self.dying:
            self.dying = max(0,self.dying-dt)
            if not self.dying:
                if not self.lives:
                    return self.end_game()
                self.pac = Mover(self.pac.home)
                self.ghosts = [Mover(x.home) for x in self.ghosts]
                self.paths = [([],[])]*len(GHOSTS)
                self.ready, self.want = 2.0, (0, 0)
            return
        if self.ready > 0:
            self.ready -= dt
            return
        self.elapsed += dt
        self.fear = max(0, self.fear - dt)
        if self.pac.step(dt, 6.0, self.grid, self.pac_choose):
            c = self.pac.cell
            if c in self.dots:
                self.dots.remove(c)
                self.score += 10
                self.sound('dot')
            if c in self.power:
                self.power.remove(c)
                self.score += 50
                self.fear = 7
                self.sound('power')
                self.paths = [([],[])]*len(GHOSTS)
        speed = SPEEDS[self.data['level']] + self.level * .15
        for i, g in enumerate(self.ghosts):
            if self.respawn[i]>0:
                self.respawn[i] -= dt
                continue
            g.step(dt, speed * (.6 if self.fear else 1), self.grid, lambda m, i=i: self.ghost_choose(i, m))
            if math.dist(g.pos(), self.pac.pos()) < T * .6:
                if self.fear:
                    self.score += 200
                    self.sound('catch')
                    self.respawn[i] = self.fear + .2
                    self.ghosts[i] = Mover(g.home)
                else:
                    self.lives -= 1
                    self.sound('hit')
                    self.dying = .75
                    return
        if not self.dots and not self.power:
            self.score += 500
            self.state,self.sel = 'victory',0
            self.save()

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

    def base_options(self):
        d = self.data
        return {
                'custom': [f'Color: {d["skin"]+1}', f'Accessory: {HATS[d["hat"]]}', 'Back'],
                'settings': [f'Music: {"On" if d["music"] else "Off"}', f'Difficulty: {d["level"]}', f'Show AI paths: {"On" if d["paths"] else "Off"}', 'Back'],
                'scores': ['Back'], 'over': ['Play again', 'Menu'], 'pause': ['Resume', 'Menu']}[self.state]

    def base_select(self):
        o, d = self.options()[self.sel], self.data
        go = {'Customize': 'custom', 'Settings': 'settings', 'High scores': 'scores', 'Back': 'menu', 'Menu': 'menu', 'Resume': 'play'}
        if o in go:
            self.state, self.sel = go[o], 0
        elif o == 'Play again':
            self.new_game()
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
            if pygame.K_1 <= k <= pygame.K_4:
                i = k-pygame.K_1
                self.methods[i] = (self.methods[i]+1)%3
                self.paths[i] = ([],[])
            elif k in moves:
                self.want = moves[k]
            elif k == pygame.K_e:
                self.data['paths'] = not self.data['paths']
            elif k == pygame.K_ESCAPE:
                self.state, self.sel = 'pause', 0
        elif k in (pygame.K_UP, pygame.K_DOWN):
            self.sel = (self.sel + moves[k][0]) % len(self.options())
        elif k in (pygame.K_RETURN, pygame.K_SPACE):
            self.select()

if __name__ == '__main__':
    from mansion import MansionGame
    MansionGame().run()
