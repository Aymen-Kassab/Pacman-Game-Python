import array, json, math, random, time
from pathlib import Path
import pygame
import algos
import art
from levels import LEVELS, HOME, EXIT
from interface import Interface

ROOT = Path(__file__).parent
T, COLS, HUD = 18, 25, 44
W, H = 800, 600
GHOSTS = [('Blinky',0,(255,0,0)), ('Pinky',1,(255,184,255)),
          ('Inky',2,(0,255,255)), ('Clyde',2,(255,184,82))]
SKINS = [(255, 255, 0), (0, 230, 180), (255, 110, 180), (120, 200, 255)]
HATS = ['None', 'Cap', 'Bow', 'Glasses']
SPEEDS = {'Easy': 2.6, 'Normal': 3.3, 'Hard': 4.1}

def load_save():
    data = {'skin': 0, 'hat': 0, 'music': True, 'level': 'Normal', 'paths': False, 'scores': []}
    try:
        data.update(json.loads((ROOT / 'save.json').read_text()))
    except (OSError, ValueError):
        pass
    data.setdefault('unlocked',1)
    data.setdefault('stage_best',{})
    return data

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
        c = self.cell[1] + self.dir[1] * self.t
        return c * T + T / 2, r * T + T / 2 + HUD
    def step(self, dt, speed, g, choose):
        if self.cell == self.next:
            self.next = choose(self)
            if self.next == self.cell:
                return False
            self.dir = (self.next[0] - self.cell[0], self.next[1] - self.cell[1])
        if abs(self.dir[1])>1:
            self.dir = (0,-1 if self.dir[1]>0 else 1)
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
        self.font, self.big = art.Bitmap(2), art.Bitmap(4)
        self.data = load_save()
        self.methods = self.data.setdefault('methods',[m for _,m,_ in GHOSTS])
        self.effects = {}
        try:
            for name, freq in [('dot',680),('power',990),('hit',125),('catch',520)]:
                size = 900 if name=='dot' else 4200
                samples = array.array('h',(int(4200*math.sin(math.tau*freq*i/22050)*(1-i/size))
                                           for i in range(size)))
                self.effects[name] = pygame.mixer.Sound(buffer=samples.tobytes())
            # Short rising pulse sweep for a board clear.
            sweep = array.array('h',(int(4400*(1-i/15000)*
                math.sin(math.tau*(330*i+.037*i*i)/22050)) for i in range(15000)))
            self.effects['clear'] = pygame.mixer.Sound(buffer=sweep.tobytes())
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
        if hasattr(self,"stage_start"):
            self.record_stage()
        self.data['best'] = max(self.data.get('best',0),getattr(self,'score',0))
        (ROOT / 'save.json').write_text(json.dumps(self.data))

    def play_music(self):
        if self.music:
            self.music.stop()
            if self.data['music']:
                self.music.play(-1)

    def load_level(self, n: int):
        self.stage = LEVELS[n]
        self.stage_start = getattr(self,"score",0)
        self.grid = self.stage.grid()
        self.ghost_grid = self.stage.grid(ghosts=True)
        self.pac = Mover(self.stage.find('P')[0])
        self.ghosts = [Mover(c) for c in self.stage.find('F')]
        self.paths = [([], [])] * len(GHOSTS)
        self.power = set(self.stage.find('o'))
        self.dots = set(self.stage.find('.'))
        self.cells = algos.dijkstra(self.grid,self.pac.cell,None)[1]
        self.walkable = set(self.cells)
        self.returning = set()
        self.respawn = [0.0]*len(GHOSTS)
        self.dying = 0
        self.patrol = None
        self.release = [0,0.4,1.6,2.1]
        self.level, self.fear, self.ready = n, 0, 2.0
        self.want = (0, 0)

    def new_game(self, start=0):
        self.save()
        self.elapsed = 0
        self.score, self.lives = 0, 3
        self.load_level(start)
        self.state = 'play'

    def record_stage(self):
        records = self.data['stage_best']
        key = str(self.level+1)
        records[key] = max(records.get(key,0),self.score-self.stage_start)

    def clear_level(self):
        self.score += 500
        self.record_stage()
        self.data['unlocked'] = max(self.data['unlocked'],min(len(LEVELS),self.level+2))
        self.state = 'clear'
        self.clear_time = 2.2
        self.sound('clear')
        self.save()

    def end_game(self, won=False):
        self.record_stage()
        self.data['scores'] = sorted(self.data['scores'] + [[self.score, self.level + 1, time.strftime('%d/%m %H:%M')]], reverse=True)[:8]
        self.save()
        self.state, self.sel = ('victory' if won else 'over'), 0

    def pac_choose(self, m):
        for d in (self.want, m.dir):
            n = (m.cell[0] + d[0], m.cell[1] + d[1])
            n = (n[0],n[1]%COLS)
            if d != (0, 0) and n in algos.neighbors(self.grid, m.cell):
                return n
        return m.cell

    def target(self, i: int, mover: Mover) -> algos.Cell:
        player = self.pac.cell
        if i == 1:
            ahead = player
            for _ in range(self.stage.lookahead):
                step = tuple(a+b for a,b in zip(ahead,self.pac.dir))
                step = (step[0],step[1]%COLS)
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
        if i == 3 and algos.manhattan(player,mover.cell)>self.stage.chase_radius:
            if self.patrol in (None,mover.cell) or random.random()<.08:
                self.patrol = random.choice(self.cells)
            if self.patrol != mover.cell:
                return self.patrol
        return player

    def ghost_choose(self, i, m):
        if m.cell not in self.walkable:
            path = algos.astar(self.ghost_grid,m.cell,EXIT)[0]
            return path[1]
        if self.fear > 0:
            self.paths[i] = ([],[])
            return max(algos.neighbors(self.grid, m.cell), key=lambda n: algos.manhattan(n, self.pac.cell) + random.random())
        run = algos.Search(self.grid,m.cell,self.target(i,m),self.methods[i]).finish()
        self.paths[i] = (run.path,run.explored)
        return run.path[1] if len(run.path)>1 else m.cell

    def update(self, dt):
        if self.state=='clear':
            self.clear_time -= dt
            if self.clear_time<=0:
                if self.level+1==len(LEVELS):
                    self.end_game(won=True)
                else:
                    self.load_level(self.level+1)
                    self.state = 'play'
            return
        if self.dying:
            self.dying = max(0,self.dying-dt)
            if not self.dying:
                if not self.lives:
                    return self.end_game()
                self.release = [0,0.4,1.6,2.1]
                self.patrol = None
                self.returning.clear()
                self.respawn = [0.0]*4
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
                self.fear = self.stage.fear
                self.sound('power')
                self.paths = [([],[])]*len(GHOSTS)
        if not self.dots and not self.power:
            return self.clear_level()
        speed = self.stage.speed * SPEEDS[self.data['level']] / SPEEDS['Normal']
        for i, g in enumerate(self.ghosts):
            if self.release[i]>0:
                self.release[i] -= dt
                continue
            if i in self.returning:
                dest = HOME
                if g.cell == dest and g.next == dest:
                    self.returning.remove(i)
                    self.respawn[i] = self.fear + .2
                else:
                    g.step(dt,12,self.ghost_grid,lambda m: algos.astar(self.ghost_grid,m.cell,dest)[0][1])
                continue
            if self.respawn[i]>0:
                self.respawn[i] -= dt
                continue
            g.step(dt, speed * (.6 if self.fear else 1), self.ghost_grid, lambda m, i=i: self.ghost_choose(i, m))
            dx,dy = (abs(a-b) for a,b in zip(g.pos(),self.pac.pos()))
            dx = min(dx,COLS*T-dx)
            if math.hypot(dx,dy) < T * .6:
                if self.fear:
                    self.score += 200
                    self.sound('catch')
                    self.returning.add(i)
                    self.paths[i] = ([],[])
                else:
                    self.lives -= 1
                    self.sound('hit')
                    self.dying = .75
                    return
    def text(self, s, y, color=(255, 255, 255), font=None, x=None):
        img = (font or self.font).render(s, True, color)
        self.screen.blit(img, img.get_rect(center=(x or W // 2, y)))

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
