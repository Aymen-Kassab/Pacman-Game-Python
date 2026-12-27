import math, random
import pygame
from main import *

THEMES = [(40, 110, 255), (230, 50, 200), (0, 210, 170), (255, 120, 40)]

def glow(radius, color):
    s = pygame.Surface((radius*2, radius*2))
    for r in range(radius, 0, -2):
        k = (1 - r / radius) * .55
        pygame.draw.circle(s, [int(c*k) for c in color], (radius, radius), r)
    return s

class FancyGame(Game):
    def __init__(self):
        super().__init__()
        self.cache, self.parts, self.pops, self.trail, self.shake = {}, [], [], [], 0
        self.stars = [(random.randrange(W), random.randrange(H), random.uniform(5, 35)) for _ in range(90)]

    def light(self, x, y, radius, color):
        key = radius, tuple(color)
        if key not in self.cache:
            self.cache[key] = glow(radius, color)
        self.screen.blit(self.cache[key], (x - radius, y - radius), special_flags=pygame.BLEND_RGB_ADD)

    def load_level(self, n):
        super().load_level(n)
        self.parts, self.pops, self.trail = [], [], []
        col = THEMES[n % len(THEMES)]
        bg = self.bg = pygame.Surface((W, H))
        for y in range(H):
            pygame.draw.line(bg, (4, 4, 12 + y*20//H), (0, y), (W, y))
        rnd = random.Random(n)
        wall = lambda r, c: 0 <= r < ROWS and 0 <= c < COLS and self.grid[r][c] == '#'
        # Draw connected capsules in layers so junctions have no internal seams.
        for radius, tint in [(16, [v//5 for v in col]), (14, [v//2 for v in col]),
                             (12, col), (10, (11, 16, 46))]:
            for r, row in enumerate(self.grid):
                for c, ch in enumerate(row):
                    if ch != '#':
                        continue
                    x, y = c*T+16, r*T+HUD+16
                    pygame.draw.circle(bg, tint, (x,y), radius)
                    for dr, dc in ((1,0),(0,1)):
                        if wall(r+dr,c+dc):
                            pygame.draw.line(bg,tint,(x,y),(x+dc*T,y+dr*T),radius*2-1)
        for r, row in enumerate(self.grid):
            for c, ch in enumerate(row):
                x, y = c*T, r*T + HUD
                if ch not in '#.':
                    pygame.draw.rect(bg, TERRAIN[ch], (x+1, y+1, T-2, T-2), border_radius=7)
                    for _ in range(9 if ch != '~' else 0):
                        px, py = x + rnd.randrange(4, T-4), y + rnd.randrange(6, T-4)
                        if ch == 'h':
                            pygame.draw.line(bg, (60, 160, 80), (px, py), (px + rnd.randint(-2, 2), py - 5))
                        else:
                            pygame.draw.circle(bg, (125, 85, 45), (px, py), rnd.randint(1, 3))
    def burst(self, x, y, color, n, speed):
        for _ in range(n):
            a, v = random.uniform(0, math.tau), random.uniform(speed*.3, speed)
            self.parts.append([x, y, math.cos(a)*v, math.sin(a)*v, random.uniform(.25, .7), color])

    def update(self, dt):
        score, lives, level = self.score, self.lives, self.level
        x, y = self.pac.pos()
        power = len(self.power)
        super().update(dt)
        if self.lives < lives:
            self.burst(x, y, SKINS[self.data['skin']], 60, 220)
            self.shake, self.trail = .4, []
        elif self.level == level and self.score > score:
            gain = self.score - score
            x, y = self.pac.pos()
            self.burst(x, y, (255, 220, 150), 4 if gain < 50 else 30, 70 if gain < 50 else 170)
            if gain >= 50:
                self.pops.append([x, y, f'+{gain}', 1.0])
            if len(self.power) < power:
                self.shake = .15

    def draw_ghost(self, x, y, color, d=(0, 1)):
        self.light(x, y, 30, color)
        super().draw_ghost(x, y, color, d)

    def draw_pac(self, x, y, r, angle, moving=True):
        self.light(x, y, int(r*2.4), SKINS[self.data['skin']])
        super().draw_pac(x, y, r, angle, moving)

    def draw_terrain_fx(self):
        pass

    def draw_board(self):
        dt, t, s = 1/60, self.clock_t, self.screen
        s.blit(self.bg, (0, 0))
        for r, row in enumerate(self.grid):
            for c, ch in enumerate(row):
                if ch == '~':
                    for k in (9, 20):
                        pts = [(c*T + i, r*T + HUD + k + math.sin(t*4 + (c*T+i)/6)*2) for i in range(3, T-2, 4)]
                        pygame.draw.lines(s, (90, 180, 255), False, pts, 2)
        self.draw_terrain_fx()
        if self.data['paths']:
            for i, (path, seen) in enumerate(self.paths):
                col = algos.COLORS[self.methods[i]]
                for r, c in seen:
                    pygame.draw.circle(s, col, (c*T + 8 + i*8, r*T + HUD + 7), 2)
                if len(path) > 1:
                    pygame.draw.lines(s, col, False, [(c*T+13+i*3, r*T+HUD+13+i*3) for r, c in path], 2)
        for r, c in self.dots:
            x, y = c*T + 16, r*T + HUD + 16
            self.light(x, y, 8, (255, 170, 90))
            pygame.draw.circle(s, (255, 225, 190), (x, y), 3)
        for r, c in self.power:
            x, y = c*T + 16, r*T + HUD + 16
            self.light(x, y, 26, (255, 255, 180))
            pygame.draw.circle(s, (255, 255, 255), (x, y), 7 + math.sin(t*6)*2)
        x, y = self.pac.pos()
        self.trail = (self.trail + [(x, y)])[-12:]
        for i, p in enumerate(self.trail):
            self.light(*p, 5 + i, SKINS[self.data['skin']])
        d = self.pac.dir
        self.draw_pac(x, y, (14*self.dying/.75 if self.dying else 14), math.atan2(d[0], d[1])+self.dying*12, self.pac.cell != self.pac.next)
        for i, g in enumerate(self.ghosts):
            if self.respawn[i]>0:
                continue
            col = GHOSTS[i][2]
            if self.fear:
                col = (40, 40, 220) if self.fear > 2 or int(t*6) % 2 else (230, 230, 255)
            self.draw_ghost(*g.pos(), col, g.dir)
        for p in self.parts:
            p[0] += p[2]*dt
            p[1] += p[3]*dt
            p[4] -= dt
            pygame.draw.circle(s, p[5], (p[0], p[1]), max(1, p[4]*6))
        self.parts = [p for p in self.parts if p[4] > 0]
        for p in self.pops:
            p[1] -= 40*dt
            p[3] -= dt
            self.text(p[2], p[1], (255, 255, 120), x=p[0])
        self.pops = [p for p in self.pops if p[3] > 0]
        if self.shake > 0:
            self.shake -= dt
            s.scroll(random.randint(-5, 5), random.randint(-5, 5))
        self.hud()
        if self.ready > 0:
            self.text('READY!', H//2, (255, 230, 0), self.big)
