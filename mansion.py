import math, random
import pygame
from main import *
from gfx import FancyGame

class MansionGame(FancyGame):
    def load_level(self, n):
        super().load_level(n)
        if not self.data.get("classic"):
            self.torches = []
            return
        rnd = random.Random(n)
        bg = self.bg = pygame.Surface((W, H))
        bg.fill((14, 10, 20))
        wall = lambda r, c: not (0 <= r < ROWS and 0 <= c < COLS) or self.grid[r][c] == '#'
        self.torches = []
        for r, row in enumerate(self.grid):
            for c, ch in enumerate(row):
                x, y = c*T, r*T + HUD
                if ch != '#':
                    v = rnd.randint(-4, 4)
                    base = {'.': (38, 32, 42), 'h': (34, 56, 34), 'b': (70, 46, 28), '~': (20, 46, 76)}[ch]
                    pygame.draw.rect(bg, [a+v for a in base], (x+1, y+1, T-2, T-2), border_radius=3)
                    for _ in range(5):
                        p = (x + rnd.randrange(3, T-3), y + rnd.randrange(3, T-3))
                        pygame.draw.circle(bg, [a+18 for a in base], p, 1)
                    if wall(r-1, c):
                        shade = pygame.Surface((T, 9), pygame.SRCALPHA)
                        shade.fill((0, 0, 0, 110))
                        bg.blit(shade, (x, y))
                    continue
                front = not wall(r+1, c)
                pygame.draw.rect(bg, (44, 38, 54), (x, y, T, T))
                for k in range(4):
                    off = 8 if k % 2 else 0
                    for bx in (off - 16, off, off + 16):
                        brick = pygame.Rect(x+bx+1, y+k*8+1, 14, 6).clip((x, y, T, T))
                        v = rnd.randint(-10, 10)
                        pygame.draw.rect(bg, (92+v, 80+v, 98+v) if front else (60+v, 52+v, 72+v), brick)
                pygame.draw.line(bg, (140, 125, 150), (x, y), (x+T, y), 2)
                if front:
                    pygame.draw.rect(bg, (18, 12, 24), (x, y+T-4, T, 4))
                    if c % 4 == 2:
                        self.torches.append((x + 16, y + 16))
                elif rnd.random() < .06:
                    for k in (8, 14, 20):
                        pygame.draw.line(bg, (150, 150, 165), (x, y), (x+k, y+22-k))

    def draw_terrain_fx(self):
        t = self.clock_t
        for x, y in self.torches:
            f = math.sin(t*11 + x) * 1.5 + math.sin(t*23 + y)
            self.light(x, y, 46, (150, 70, 15))
            pygame.draw.rect(self.screen, (110, 70, 35), (x-2, y, 4, 11))
            pygame.draw.ellipse(self.screen, (255, 120, 20), (x-5, y-10-f, 10, 13+f))
            pygame.draw.ellipse(self.screen, (255, 230, 120), (x-2, y-5-f/2, 5, 7))
