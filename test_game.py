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
from levels import LEVELS
from dataclasses import replace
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
        self.game.data.update(unlocked=1,stage_best={})
        self.game.new_game()
        self.game.ready = 0

    def test_routes(self):
        g = self.game
        for level in range(len(LEVELS)):
            g.load_level(level)
            self.assertEqual(len(g.ghosts),4)
            for i,m in enumerate(g.ghosts):
                initial = g.methods[i]
                for _ in range(3):
                    g.key(pg.K_1+i)
                    self.assertIn(g.ghost_choose(i,m),algos.neighbors(g.ghost_grid,m.cell))
                self.assertEqual(initial,g.methods[i])
            g.data['paths'] = True
            g.draw()

    def test_frightened(self):
        g = self.game
        g.pac = Mover((1,1))
        g.power = {(1,2)}
        g.dots.discard((1,2))
        g.ghosts[0] = Mover((1,2))
        g.update(.17)
        self.assertEqual(g.score,250)
        g.update(.02)
        self.assertEqual(g.score,250)
        self.assertIn(0,g.returning)
        for _ in range(250):
            g.update(.02)
            if 0 not in g.returning:
                break
        self.assertEqual(g.ghosts[0].cell,(13,12))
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
        self.assertEqual(g.state,'clear')
        g.update(2.3)
        self.assertEqual(g.level,1)

    def test_save(self):
        with TemporaryDirectory() as temp, patch('main.ROOT',Path(temp)):
            g = self.game
            g.score = 99999
            MansionGame.save(g)
            self.assertEqual(load_save()['best'],99999)
            g.clear_level()
            MansionGame.save(g)
            self.assertEqual(load_save()['unlocked'],2)
            self.assertEqual(load_save()['stage_best']['1'],100499)

    def test_tunnel(self):
        g = self.game
        for start,goal,direction in [((13,0),(13,24),-1),((13,24),(13,0),1)]:
            for fn in (algos.dijkstra,algos.astar,algos.best_first):
                self.assertEqual(fn(g.grid,start,goal)[0],[start,goal])
            g.pac = Mover(start)
            g.want = (0,direction)
            for _ in range(11):
                g.update(1/60)
            self.assertEqual(g.pac.cell,goal)
            self.assertEqual(g.pac.dir,g.want)

    def test_grid(self):
        g = self.game
        self.assertEqual(len(g.power),4)
        self.assertEqual(len(g.cells),sum(c!='#' for row in g.grid for c in row))
        self.assertNotIn((11,12),algos.neighbors(g.grid,(10,12)))
        self.assertIn((11,12),algos.neighbors(g.ghost_grid,(10,12)))

    def test_bad_layouts(self):
        stage = LEVELS[0]
        for r,c in [(13,0),(13,1),(22,12),(13,12),(3,1)]:
            rows = list(stage.rows)
            rows[r] = rows[r][:c]+'#'+rows[r][c+1:]
            with self.assertRaises(ValueError):
                replace(stage,rows=tuple(rows)).validate()

    def test_escape_routes(self):
        for level in LEVELS:
            grid = level.grid()
            cells = algos.dijkstra(grid,level.find('P')[0],None)[1]
            for r,c in cells:
                grid[r][c] = '#'
                start = cells[0] if cells[0]!=(r,c) else cells[1]
                seen = {start}
                queue = [start]
                for v in queue:
                    for n in algos.neighbors(grid,v):
                        if n not in seen:
                            seen.add(n)
                            queue.append(n)
                self.assertEqual(len(seen),len(cells)-1,(level.name,r,c))
                grid[r][c] = '.'

    def test_campaign(self):
        g = self.game
        g.lives = 2
        total = 0
        for i,stage in enumerate(LEVELS):
            with self.subTest(stage=stage.name):
                self.assertEqual(g.level,i)
                self.assertEqual(g.lives,2)
                self.assertEqual(g.pac.cell,g.pac.home)
                self.assertTrue(all(m.cell==m.home for m in g.ghosts))
                self.assertFalse(any(path or seen for path,seen in g.paths))
                self.assertIsNone(g.patrol)
                self.assertEqual(g.fear,0)
                points = 10*len(g.dots)+50*4+500
                total += points
                g.ready = 0
                g.respawn = [9999]*4
                # Drive the movement and scoring code through all collectibles.
                while g.dots or g.power:
                    route = algos.astar(g.grid,g.pac.cell,min(g.dots|g.power))[0]
                    self.assertGreater(len(route),1)
                    for r,c in route[1:]:
                        dx = c-g.pac.cell[1]
                        g.want = (r-g.pac.cell[0],(dx+12)%25-12)
                        for _ in range(4):
                            g.update(1/24)
                        self.assertEqual(g.pac.cell,(r,c))
                self.assertEqual(g.state,'clear')
                self.assertEqual(g.score,total)
                self.assertEqual(g.data['stage_best'][str(i+1)],points)
                self.assertEqual(g.data['unlocked'],min(i+2,5))
                g.draw()
                g.update(2.3)
                self.assertEqual(g.score,total)
                if i<4:
                    self.assertEqual(g.state,'play')
                    self.assertGreater(g.ready,0)
        self.assertEqual(g.state,'victory')
        self.assertEqual(g.lives,2)
        self.assertGreater(g.elapsed,0)
        g.draw()
        g.select()
        self.assertEqual((g.level,g.score,g.lives),(0,0,3))

    def test_all_boards(self):
        g = self.game
        lab = Lab('comparison')
        for i,stage in enumerate(LEVELS):
            with self.subTest(stage=stage.name):
                g.load_level(i)
                g.ready = 0
                for a,b in [(0,24),(24,0)]:
                    g.pac = Mover((13,a))
                    g.want = (0,-1 if a==0 else 1)
                    g.update(.17)
                    self.assertEqual(g.pac.cell,(13,b))
                g.pac = Mover((10,12))
                g.want = g.pac.dir = (1,0)
                self.assertEqual(g.pac_choose(g.pac),g.pac.cell)
                g.ghosts[0] = Mover(g.pac.cell)
                lives = g.lives
                g.update(.01)
                self.assertEqual(g.lives,lives-1)
                lab.choose_level(i)
                self.assertEqual(lab.grid,g.grid)
                for run in lab.runs:
                    run.finish()
                    self.assertTrue(run.path)
                    for a,b in zip(run.path,run.path[1:]):
                        self.assertIn(b,algos.neighbors(g.grid,a))
                self.assertEqual(len(lab.runs[0].path),len(lab.runs[2].path))
                g.load_level(i)
                g.ready = 0
                for _ in range(180):
                    g.update(1/60)
                    for m in g.ghosts:
                        self.assertNotEqual(g.ghost_grid[m.cell[0]][m.cell[1]],'#')
                        if m.next!=m.cell:
                            self.assertIn(m.next,algos.neighbors(g.ghost_grid,m.cell))

    def test_selector(self):
        g = self.game
        g.state,g.sel = 'menu',0
        g.select()
        g.sel = 4
        g.select()
        self.assertEqual(g.state,'levels')
        g.draw()
        g.state,g.sel = 'menu',2
        g.select()
        self.assertEqual(g.state,'lab_levels')
        g.sel = 4
        g.select()
        self.assertEqual(g.lab.title,LEVELS[4].name)
        self.assertEqual(g.data['unlocked'],1)

    def test_character_frames(self):
        import sprites
        for direction in ((1,0),(0,-1),(-1,0),(0,1)):
            for frame in range(3):
                self.assertEqual(sprites.player(direction,frame).get_size(),(14,14))
            for mode in ('normal','eyes','flash','fear'):
                for i in range(2):
                    self.assertEqual(sprites.ghost((255,0,0),direction,i,mode).get_size(),(14,14))
        for frame in range(12):
            self.assertEqual(sprites.death(frame,(255,255,0)).get_size(),(14,14))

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
