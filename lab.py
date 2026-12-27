import art
from levels import LEVELS
"""Synchronized four-neighbor search experiments on the actual course maps."""
from time import perf_counter_ns
import pygame as pg
from algos import Search, COLORS, NAMES, manhattan
from interface import MINT, DIM

GOLD = (255,222,98)
WHITE = (238,244,255)
TERRAIN = {'.':(14,20,42),'h':(23,66,53),'b':(85,51,36),'~':(24,54,104)}
NOTES = [
    ('g(n)', 'Expand the cheapest known route.', 'Optimal with nonnegative costs.',
     'May explore far from the goal.', 'priority = new_cost'),
    ('h(n)', 'Expand the closest estimate.', 'Often reaches the target quickly.',
     'Ignores cost and can cross mud.', 'priority = Manhattan(next, goal)'),
    ('g(n) + h(n)', 'Balance cost and remaining distance.', 'Optimal here: every move costs >= 1.',
     'Weak estimates approach Dijkstra.', 'priority = new_cost + h(next)')]


class Lab:
    def __init__(self, mode: str):
        from main import ROOT
        self.files = sorted((ROOT/'maps').glob('*.txt'))
        self.mode = mode
        self.map_id = self.method = 0
        self.speed = 30
        self.paused = False
        self.reset()

    def choose_level(self,index):
        self.map_id = len(self.files)+index
        self.paused = False
        self.reset()

    def reset(self):
        self.campaign = self.map_id>=len(self.files)
        if self.campaign:
            stage = LEVELS[self.map_id-len(self.files)]
            self.title = stage.name
            self.grid = stage.grid()
            start = stage.find('P')[0]
            goal = stage.find('o')[0]
        else:
            file = self.files[self.map_id]
            self.title = file.stem
            lines = file.read_text().split()
            marks = {v:(r,c) for r,row in enumerate(lines) for c,v in enumerate(row) if v in 'PS'}
            self.grid = [['.' if v in 'PFSo' else v for v in row] for row in lines]
            start,goal = marks['P'],marks['S']
        self.runs = [Search(self.grid,start,goal,i) for i in range(3)]
        self.times = [0]*3
        self.credit = 0

    def advance(self):
        for i,run in enumerate(self.runs):
            if not run.finished:
                before = perf_counter_ns()
                run.step()
                self.times[i] += perf_counter_ns()-before

    def update(self, dt: float):
        if not self.paused:
            self.credit += dt*self.speed
            while self.credit >= 1:
                self.advance()
                self.credit -= 1

    def key(self,k):
        if k == pg.K_SPACE:
            self.paused = not self.paused
        elif k in (pg.K_n, pg.K_RIGHT):
            self.paused = True
            self.advance()
        elif k in (pg.K_UP, pg.K_DOWN):
            self.speed = max(1,min(960,self.speed*2 if k==pg.K_UP else self.speed//2))
        elif k in (pg.K_r, pg.K_m):
            if k == pg.K_m:
                self.map_id = (self.map_id+1)%(len(self.files)+len(LEVELS))
            self.reset()
        elif k == pg.K_TAB:
            self.method = (self.method+1)%3
        elif k in (pg.K_1,pg.K_2,pg.K_3):
            self.method = k-pg.K_1

    def board(self,screen,run,x,y,size):
        color = COLORS[run.method]
        def point(cell):
            r,c = cell
            return x+c*size+size//2,y+r*size+size//2
        for r,row in enumerate(self.grid):
            for c,v in enumerate(row):
                pg.draw.rect(screen,TERRAIN.get(v,(54,66,106)),
                             (x+c*size,y+r*size,size-1,size-1),border_radius=2)
        radius = size//4
        for cell in run.explored:
            pg.draw.circle(screen,color,point(cell),radius)
        for cell in run.frontier:
            pg.draw.circle(screen,GOLD,point(cell),radius,1)
        if len(run.path)>1:
            for a,b in zip(run.path,run.path[1:]):
                if manhattan(a,b)==1:
                    pg.draw.line(screen,WHITE,point(a),point(b),max(2,size//5))
                else:
                    for cell in (a,b):
                        pg.draw.circle(screen,WHITE,point(cell),size//2)
        elif size>10 and run.explored:
            a,b = point(run.explored[-1]), point(run.goal)
            if self.campaign and abs(a[0]-b[0])>len(self.grid[0])*size//2:
                left,right = sorted((a[0],b[0]))
                pg.draw.line(screen,art.PINK,a,(a[0],b[1]),2)
                pg.draw.line(screen,art.PINK,(x,b[1]),(left,b[1]),2)
                pg.draw.line(screen,art.PINK,(right,b[1]),(x+len(self.grid[0])*size,b[1]),2)
            else:
                pg.draw.lines(screen,(255,119,190),False,[a,(a[0],b[1]),b],2)
            pg.draw.circle(screen,WHITE,a,radius+2,2)
        for cell,tint in [(run.start,MINT),(run.goal,(255,89,124))]:
            pg.draw.circle(screen,tint,point(cell),size//2)

    def draw(self,game):
        def label(s,x,y,color=DIM,big=False):
            game.text(str(s),y,color,game.font if big or len(str(s))<12 else game.tiny,x)

        pg.draw.line(game.screen,(46,52,93),(18,527),(782,527))
        complete = all(r.finished for r in self.runs)
        status = 'Complete' if complete else 'Paused' if self.paused else 'Running'
        game.text(self.mode.upper(),24,art.GOLD,game.item_font,126)
        label(f'{self.title.upper()}    /    {status}    /    {self.speed} nodes per second',530,24)
        if self.mode == 'comparison':
            self.compare(game.screen,label)
        else:
            i = self.method
            run = self.runs[i]
            self.board(game.screen,run,98,63,11) if self.campaign else self.board(game.screen,run,12,68,18)
            formula,desc,pro,con,priority = NOTES[i]
            label(NAMES[i],627,75,COLORS[i],True)
            label('f(n) = '+formula,627,111,WHITE,True)
            cur = run.explored[-1] if run.explored else run.start
            dy,dx = [abs(a-b) for a,b in zip(cur,run.goal)]
            if self.campaign:
                dx = min(dx,len(self.grid[0])-dx)
                priority = priority.replace('Manhattan','wrapped_distance')
            lines = [desc,pro,con,'',f'g = {run.dist[cur]}    h = {dy} + {dx} = {dy+dx}',
                     'Pink guide = wrapped distance' if self.campaign else 'Pink guide = Manhattan distance',f'Explored {len(run.explored)}    Open {len(run.frontier)}',
                     f'Cost {run.dist[run.goal]}' if run.path else 'No route' if run.finished else 'Searching']
            for j,line in enumerate(lines):
                label(line,627,155+27*j,MINT if j==4 else DIM)
            if self.mode=='presentation':
                label('POP minimum priority   /   stop if goal   /   FOR each walkable neighbor',400,403,WHITE)
                label(('If undiscovered' if i==1 else 'If new or cheaper')+' : store parent and cost, then PUSH with '+priority,400,435,COLORS[i])
                label('h = row difference + shorter horizontal distance including wrap' if self.campaign else 'g = cost from start     /     h = absolute row difference + absolute column difference',400,468)
            else:
                for j,r in enumerate(self.runs):
                    label(f'{j+1}   {NAMES[j]}     /     {len(r.explored)} explored',135+265*j,421,COLORS[j])
                label('All steps cost 1    /    Tunnel endpoints are neighbors' if self.campaign else 'Move costs     Floor 1      Grass 2      Mud 5      Water 10',400,469)
        for x,s,col in [(80,'Solid: explored',WHITE),(240,'Ring: frontier',GOLD),(400,'Line: path',WHITE),
                        (550,'Start',MINT),(693,'Goal',(255,89,124))]:
            label(s,x,507,col)
        label('SPACE   pause / run       N   step       R   reset       UP / DOWN   speed       M   cycle   L   levels',400,548,WHITE)
        label('ESC   menu' if self.mode=='comparison' else '1 / 2 / 3   select algorithm       TAB   cycle       ESC   menu',400,577)

    def compare(self,screen,label):
        for i,r in enumerate(self.runs):
            x = 14+i*262
            label(NAMES[i],x+125,62,COLORS[i],True)
            self.board(screen,r,x+50,80,6) if self.campaign else self.board(screen,r,x,80,10)
        rows = ['Result','Time (ms)','Explored','Generated','Steps','Cost','Peak open']
        for j,title in enumerate(rows):
            label(title,72,278+j*26)
        for i,r in enumerate(self.runs):
            values = ['Found' if r.path else 'Failed' if r.finished else 'Running',
                      f'{self.times[i]/1e6:.3f}',len(r.explored),len(r.parent),
                      len(r.path)-1 if r.path else '-',r.dist[r.goal] if r.path else '-',r.peak]
            for j,value in enumerate(values):
                x,y = 220+i*217,278+j*26
                if j in (2,3,6):
                    pg.draw.rect(screen,COLORS[i],(x-77,y+10,max(1,int(value*150/350)),3))
                label(value,x,y,COLORS[i])
        label('Greedy ignores terrain. A* uses distance to focus the cost search. Dijkstra spreads by cost.',400,477)
