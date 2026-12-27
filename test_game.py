import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import pygame as pg
import algos
from lab import Lab
from mansion import MansionGame
from main import Mover, load_save


class Searches(unittest.TestCase):
    def test_weighted_detour(self):
        grid = ['.~.', '...']
        for f,cost in [(algos.dijkstra,4),(algos.astar,4),(algos.best_first,11)]:
            path,seen = f(grid,(0,0),(0,2))
            self.assertEqual(sum(algos.COSTS[grid[r][c]] for r,c in path[1:]),cost)
            self.assertEqual(len(seen),len(set(seen)))

    def test_boundaries(self):
        for i in range(3):
            run = algos.Search(['.#.'],(0,0),(0,2),i).finish()
            self.assertFalse(run.path)
            self.assertFalse(run.frontier)
            self.assertEqual(algos.Search(['.'],(0,0),(0,0),i).finish().path,[(0,0)])

    def test_sync(self):
        lab = Lab('comparison')
        lab.key(pg.K_n)
        lab.update(2)
        self.assertEqual([len(r.explored) for r in lab.runs],[1]*3)
        for cost in (48,36):
            lab.key(pg.K_r)
            self.assertFalse(any(lab.times))
            for _ in range(400):
                lab.advance()
            for r in lab.runs:
                self.assertEqual(len(r.parent),len(r.explored)+len(r.frontier))
                self.assertGreaterEqual(r.peak,len(r.frontier))
                self.assertEqual(r.path[-1],r.goal)
                if r.method != 1:
                    self.assertEqual(r.dist[r.goal],cost)
            lab.key(pg.K_m)


class Arcade(unittest.TestCase):
    def setUp(self):
        self.game = MansionGame()
        self.game.save = lambda: None
        self.game.new_game()
        self.game.ready = 0

    def test_routes(self):
        g = self.game
        for level in range(6):
            g.load_level(level)
            self.assertEqual(len(g.ghosts),4)
            for i,m in enumerate(g.ghosts):
                initial = g.methods[i]
                for _ in range(3):
                    g.key(pg.K_1+i)
                    self.assertIn(g.ghost_choose(i,m),algos.neighbors(g.grid,m.cell))
                self.assertEqual(initial,g.methods[i])
            g.data['paths'] = True
            g.draw()

    def test_frightened(self):
        g = self.game
        g.power = {(1,2)}
        g.dots.discard((1,2))
        g.ghosts[0] = Mover((1,2))
        g.update(.17)
        self.assertEqual(g.score,250)
        g.update(.02)
        self.assertEqual(g.score,250)
        self.assertGreater(g.respawn[0],0)

    def test_death_and_clear(self):
        g = self.game
        g.ghosts[0].cell = g.ghosts[0].next = g.pac.cell
        g.update(.01)
        self.assertEqual(g.lives,2)
        g.update(.8)
        g.ready = 0
        g.dots.clear()
        g.power.clear()
        g.update(.01)
        self.assertEqual(g.state,'victory')
        g.select()
        self.assertEqual(g.level,1)

    def test_save(self):
        with TemporaryDirectory() as temp, patch('main.ROOT',Path(temp)):
            g = self.game
            g.score = 99999
            MansionGame.save(g)
            self.assertEqual(load_save()['best'],99999)

    def test_screens(self):
        g = self.game
        for state in ('menu','help','custom','settings','scores','pause','over','victory',
                      'simulation','presentation','comparison'):
            g.state = state
            g.lab = Lab(state)
            g.draw()
        g.state = 'play'
        g.key(pg.K_ESCAPE)
        g.select()
        self.assertEqual(g.state,'play')
        pg.event.post(pg.event.Event(pg.QUIT))
        g.run()
