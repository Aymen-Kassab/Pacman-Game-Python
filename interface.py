import math
import algos
import pygame as pg

MINT = (78, 245, 214)
DIM = (155, 172, 216)
MENU = {'Play Game':'play', 'AI Simulation':'simulation', 'Algorithm Comparison':'comparison',
        'Presentation':'presentation', 'Settings':'settings', 'How to Play':'help',
        'Customize':'custom', 'High scores':'scores', 'Exit':'exit'}
HELP = ['Arrow keys steer   /   Esc pauses   /   R restarts',
        'Collect every dot and power orb to advance.',
        'Bright orbs let you catch ghosts for seven seconds.',
        'Floor 1    Grass 2    Mud 5    Water 10',
        'E shows search trails. Keys 1 - 4 change ghost algorithms.',
        'F11 toggles fullscreen. Click or use arrows and Enter.']


class Interface:
    def setup_ui(self):
        self.full = False
        self.screen = pg.Surface((800,600))
        self.small = pg.font.SysFont('segoeui', 16, bold=True)
        self.last = None
        self.resize()

    def resize(self):
        self.window = pg.display.set_mode((0,0) if self.full else (800,600),
                                          pg.FULLSCREEN if self.full else pg.RESIZABLE)

    def hud(self):
        best = max([self.score,self.data.get("best",0)]+[s[0] for s in self.data['scores']])
        self.text(f'SCORE  {self.score:06}      BEST  {best:06}      LV  {self.level+1}      LIVES  {self.lives}      {int(self.elapsed)//60:02}:{int(self.elapsed)%60:02}',16,MINT)
        from main import GHOSTS
        for i,(name,_,color) in enumerate(GHOSTS):
            self.text(f'{i+1}  {name}  {algos.NAMES[self.methods[i]]}  {len(self.paths[i][1])}',41,color,self.small,100+i*200)

            if self.data['paths']:
                pg.draw.line(self.screen,algos.COLORS[self.methods[i]],(34+i*200,53),(166+i*200,53),2)

    def options(self):
        if self.state == 'menu':
            return list(MENU)
        if self.state == 'help':
            return ['Back']
        if self.state == 'victory':
            return ['Next level','Menu']
        items = self.base_options()
        if self.state == 'settings':
            items[-1:-1] = [f"Volume   {self.data.get('volume', 60)}%",
                            'Maze   '+('Mansion' if self.data.get('classic') else 'Neon'), 'Fullscreen']
        return items

    def volume(self):
        if self.music:
            self.music.set_volume(self.data.get('volume',60)/100)

    def select(self):
        item = self.options()[self.sel]
        if item == 'Exit':
            self.save()
            raise SystemExit
        if item == 'Play Game':
            self.new_game()
        elif item == 'Next level':
            self.load_level(self.level+1)
            self.state = 'play'
        elif item in MENU:
            self.state, self.sel = MENU[item], 0
            if self.state in ('simulation','comparison','presentation'):
                from lab import Lab
                self.lab = Lab(self.state)
        elif item == 'Fullscreen':
            self.toggle()
        elif item.startswith('Volume'):
            self.data['volume'] = (self.data.get('volume',60)+10)%110
            self.volume()
        elif item.startswith('Maze'):
            self.data['classic'] = not self.data.get('classic')
        else:
            return self.base_select()
        self.save()

    def toggle(self):
        self.full = not self.full
        self.resize()

    def buttons(self):
        items = self.options()
        start = 515 if self.state in ('scores','help') else 330-len(items)*21
        for i,item in enumerate(items):
            yield i,item,pg.Rect(225,start+i*43,350,37)

    def draw_menu(self):
        t = self.clock_t
        for x,y,v in self.stars:
            self.light(x,(y+t*v)%600,5,DIM)
        self.light(400,70,260,(22,44,105))
        title = dict(menu='PAC-MAN',custom='CUSTOMIZE',scores='HIGH SCORES',over='GAME OVER',
                     pause='PAUSED',help='HOW TO PLAY',victory='LEVEL CLEAR')
        self.text(title.get(self.state,self.state.upper()),62,(255,222,83),self.big)
        self.text('H A U N T E D    M A Z E      /      A I    A R C A D E',106,MINT,self.small)
        if self.state == 'menu':
            from main import GHOSTS
            x = (t*115)%1080-40
            for p in range(20,800,24):
                if p>x:
                    pg.draw.circle(self.screen,DIM,(p,566),2)
            self.draw_pac(x,566,17,0)
            for i,(_,_,col) in enumerate(GHOSTS):
                self.draw_ghost(x-52-i*38,566,col)
        elif self.state == 'custom':
            self.draw_pac(400,191,42,0)
        elif self.state in ('over','victory','pause'):
            self.text(f'LEVEL {self.level+1}     /     {self.score} PTS',200,MINT)
            if self.state == 'victory':
                for x,y,v in self.stars:
                    pg.draw.circle(self.screen,(255,219,86),(x,(y+t*v*6)%600),2)
        elif self.state in ('scores','help'):
            lines = HELP if self.state=='help' else [
                f'{i+1}.    {s} pts      Level {lv}      {date}' for i,(s,lv,date) in enumerate(self.data['scores'])]
            for i,line in enumerate(lines or ['No scores yet']):
                self.text(line,170+i*42,DIM)
        for i,item,rect in self.buttons():
            on = self.sel == i
            if on:
                rect.inflate_ip(12+6*math.sin(t*5),0)
            pg.draw.rect(self.screen,MINT if on else (23,31,62),rect,border_radius=11)
            self.text(item,rect.centery,(7,17,36) if on else (214,224,255))

    def draw(self):
        self.screen.fill((6,9,24))
        if self.state == 'play':
            self.draw_board()
        elif self.state in ('simulation','comparison','presentation'):
            self.lab.draw(self)
        else:
            self.draw_menu()
        if self.last != self.state:
            self.last,self.changed = self.state,self.clock_t
        alpha = 130-850*(self.clock_t-self.changed)
        if alpha>0:
            shade = pg.Surface((800,600))
            shade.set_alpha(int(alpha))
            self.screen.blit(shade,(0,0))

    def event(self,e):
        lab = self.state in ('simulation','comparison','presentation')
        if e.type == pg.KEYDOWN:
            if e.key == pg.K_F11:
                self.toggle()
            elif e.key == pg.K_ESCAPE and self.state!='play':
                self.state,self.sel = ('play' if self.state=='pause' else 'menu'),0
            elif lab:
                self.lab.key(e.key)
            elif e.key == pg.K_r and self.state in ('play','pause','over'):
                self.new_game()
            else:
                self.key(e.key)
        elif e.type in (pg.MOUSEMOTION,pg.MOUSEBUTTONDOWN) and not lab and self.state!='play':
            area = self.screen.get_rect().fit(self.window.get_rect())
            pos = ((e.pos[0]-area.x)*800/area.w,(e.pos[1]-area.y)*600/area.h)
            for i,_,rect in self.buttons():
                if rect.collidepoint(pos):
                    self.sel = i
                    if e.type==pg.MOUSEBUTTONDOWN and e.button==1:
                        self.select()
                    break

    def run(self):
        clock = pg.time.Clock()
        self.volume()
        while True:
            dt = min(clock.tick(60)/1000,.05)
            self.clock_t += dt
            for e in pg.event.get():
                if e.type == pg.QUIT:
                    self.save()
                    return
                self.event(e)
            if self.state == 'play':
                self.update(dt)
            elif self.state in ('simulation','comparison','presentation'):
                self.lab.update(dt)
            self.draw()
            area = self.screen.get_rect().fit(self.window.get_rect())
            self.window.fill(0)
            frame = self.screen if area.size == self.screen.get_size() else pg.transform.smoothscale(self.screen,area.size)
            self.window.blit(frame,area)
            pg.display.flip()
