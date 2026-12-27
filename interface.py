import art
from levels import LEVELS
import sprites
import algos
import pygame as pg

MINT = art.CYAN
DIM = sprites.WHITE
MENU = {'Play Game':'play', 'AI Simulation':'simulation', 'Algorithm Comparison':'comparison',
        'Presentation':'presentation', 'Settings':'settings', 'How to Play':'help',
        'Customize':'custom', 'High scores':'scores', 'Exit':'exit'}
HELP = ['Arrow keys steer   /   Esc pauses   /   R restarts',
        'Collect every dot and power orb to advance.',
        'Power lasts 7 to 5 seconds as levels advance.',
        'Floor 1    Grass 2    Mud 5    Water 10',
        'E shows search trails. Keys 1 - 4 change ghost algorithms.',
        'F11 toggles fullscreen. Click or use arrows and Enter.']


class Interface:
    def setup_ui(self):
        self.full = False
        self.screen = pg.Surface((800,600))
        self.small = art.Bitmap(2)
        self.tiny = art.Bitmap(1)
        self.logo = art.Bitmap(8)
        self.item_font = self.small
        self.previews = {}
        self.resize()

    def resize(self):
        self.window = pg.display.set_mode((0,0) if self.full else (800,600),
                                          pg.FULLSCREEN if self.full else pg.RESIZABLE)

    def hud(self):
        best = max([self.score,self.data.get("best",0)]+[s[0] for s in self.data['scores']])
        self.text('1UP',11,x=259)
        self.text('HIGH SCORE',11,x=431)
        self.text(str(self.score).zfill(2),31,x=259)
        self.text(str(best).zfill(2),31,x=431)
        self.text('LV '+str(self.level+1),31,art.PINK,x=566)
        for i in range(self.lives):
            self.icon(sprites.player((0,-1)),195+29*i,583)
        for i in range(min(7,self.level+1)):
            self.icon(sprites.fruit(),601-24*i,583)
        if self.data['paths']:
            from main import GHOSTS
            for i,(name,_,color) in enumerate(GHOSTS):
                self.text(str(i+1)+' '+name,165+i*62,color,x=88)
                self.text(algos.NAMES[self.methods[i]],186+i*62,algos.COLORS[self.methods[i]],x=88)
                self.text(str(len(self.paths[i][1]))+' NODES',202+i*62,DIM,self.tiny,88)
            self.text(str(int(self.elapsed))+' SEC',450,x=88)

    def icon(self,sprite,x,y,scale=1):
        img = pg.transform.scale_by(sprite,scale)
        self.screen.blit(img,img.get_rect(center=(x,y)))

    def options(self):
        if self.state == 'menu':
            return list(MENU)
        if self.state in ('levels','lab_levels'):
            return [stage.name for stage in LEVELS]
        if self.state == 'help':
            return ['Back']
        if self.state == 'victory':
            return ['Restart Game','Return to Main Menu']
        items = self.base_options()
        if self.state == 'settings':
            items[-1:-1] = [f"Volume   {self.data.get('volume', 60)}%",
                            'Fullscreen']
        return items

    def volume(self):
        if self.music:
            self.music.set_volume(self.data.get('volume',60)/100)

    def select(self):
        item = self.options()[self.sel]
        if item == 'Exit':
            self.save()
            raise SystemExit
        if self.state=='levels':
            if self.sel<self.data['unlocked']:
                self.new_game(self.sel)
            return
        if self.state=='lab_levels':
            self.lab.choose_level(self.sel)
            self.state,self.sel = self.lab.mode,0
            return
        if item == 'Play Game':
            self.state,self.sel = 'levels',0
        elif item=='Restart Game':
            self.new_game()
        elif item=='Return to Main Menu':
            self.state,self.sel = 'menu',0
        elif item in MENU:
            self.state, self.sel = MENU[item], 0
            if self.state in ('simulation','comparison','presentation'):
                from lab import Lab
                self.lab = Lab(self.state)
                self.state = 'lab_levels'
        elif item == 'Fullscreen':
            self.toggle()
        elif item.startswith('Volume'):
            self.data['volume'] = (self.data.get('volume',60)+10)%110
            self.volume()
        else:
            return self.base_select()
        self.save()

    def toggle(self):
        self.full = not self.full
        self.resize()

    def buttons(self):
        items = self.options()
        start = 248 if self.state=='menu' else 500 if self.state in ('help','scores') else 308
        if self.state=='settings':
            start = 152
        if self.state=='over':
            start = 444
        if self.state in ('levels','lab_levels'):
            for i,item in enumerate(items):
                yield i,item,pg.Rect(55,149+i*60,350,50)
            return
        if self.state=='victory':
            start = 400
        for i,item in enumerate(items):
            yield i,item,pg.Rect(230,start+i*34,340,32)

    def draw_levels(self):
        lab = self.state=='lab_levels'
        self.text('AI LAB' if lab else 'SELECT LEVEL',60,art.GOLD,self.big)
        self.text('ALL MAZES OPEN' if lab else 'CAMPAIGN',106,art.PINK)
        for i,name,rect in self.buttons():
            locked = not lab and i>=self.data['unlocked']
            tint = art.GOLD if self.sel==i else art.PINK if locked else DIM
            self.text(f'{i+1}  {name}',rect.centery,tint,x=230)
            if locked:
                self.text('LOCKED',rect.centery+19,art.PINK,self.tiny,230)
            if self.sel==i:
                self.icon(sprites.player(),72,rect.centery)
        if self.sel not in self.previews:
            from gfx import outlines
            stage = LEVELS[self.sel]
            board = outlines(stage.grid(True))
            board.fill(art.PINK,(216,205,18,4))
            for r,c in stage.find('o'):
                pg.draw.circle(board,art.PINK,(18*c+9,18*r+9),7)
            self.previews[self.sel] = pg.transform.scale(board,(225,261))
        self.screen.blit(self.previews[self.sel],(470,138))
        self.text('DIFFICULTY  '+'*'*(self.sel+1),430,art.CYAN,x=582)
        best = self.data['stage_best'].get(str(self.sel+1),0)
        self.text(f'HIGH SCORE  {best}',465,art.GOLD,x=582)
        self.text('UP / DOWN    ENTER TO START    ESC TO MENU',550)

    def draw_menu(self):
        from main import GHOSTS,SKINS
        if self.state=='menu':
            self.text('PAC-MAN',61,art.GOLD,self.logo)
            self.text('HAUNTED MAZE',119,art.PINK)
            for i,(name,_,color) in enumerate(GHOSTS):
                x = 213+i*125
                d = (0,1 if int(self.clock_t)%2 else -1)
                self.icon(sprites.ghost(color,d,int(self.clock_t*6)%2),x,177,3)
                self.text(name,221,color,x=x)
        elif self.state=='over':
            self.draw_board()
            self.screen.fill(0,(220,438,360,80))
        else:
            title = dict(custom='CUSTOMIZE',scores='HIGH SCORES',pause='PAUSED',
                         help='HOW TO PLAY',victory='GAME COMPLETE!')
            self.text(title.get(self.state,self.state),74,art.GOLD,self.big)
        if self.state=='custom':
            self.icon(sprites.player((0,1),int(self.clock_t*6)%3,
                      SKINS[self.data['skin']],self.data['hat']),400,195,7)
        elif self.state=='victory':
            for i in range(len(LEVELS)):
                self.icon(sprites.fruit(),300+i*50,145,2)
            self.text(f'FINAL SCORE    {self.score}',215,art.GOLD)
            self.text(f'REMAINING LIVES    {self.lives}',262,art.PINK)
            mins,secs = divmod(int(self.elapsed),60)
            self.text(f'TOTAL TIME    {mins:02}:{secs:02}',309,art.CYAN)
            self.icon(sprites.player((0,1),(0,1,2,1)[int(self.clock_t*10)%4]),
                      140+int(self.clock_t*100)%520,540,2)
        elif self.state=='pause':
            self.text(f'LEVEL {self.level+1}    SCORE {self.score}',191,art.CYAN)
        elif self.state in ('scores','help'):
            lines = HELP if self.state=='help' else [
                f'{i+1}.    {score} PTS    LV {lv}    {date}' for i,(score,lv,date) in enumerate(self.data['scores'])]
            for i,line in enumerate(lines or ['NO SCORES YET']):
                self.text(line,151+i*42,art.PINK)
        for i,item,rect in self.buttons():
            on = i==self.sel
            if on:
                self.icon(sprites.player((0,1),(0,1,2,1)[int(self.clock_t*9)%4]),rect.left+8,rect.centery)
            self.text(item,rect.centery,art.GOLD if on else DIM)
        if self.state=='menu':
            self.text('ARROWS  MOVE     ENTER  SELECT',578,art.CYAN)

    def draw(self):
        self.screen.fill(0)
        if self.state in ('play','clear'):
            self.draw_board()
        elif self.state in ('levels','lab_levels'):
            self.draw_levels()
        elif self.state in ('simulation','comparison','presentation'):
            self.lab.draw(self)
        else:
            self.draw_menu()

    def event(self,e):
        if self.state=="clear":
            return
        lab = self.state in ('simulation','comparison','presentation')
        if e.type == pg.KEYDOWN:
            if e.key == pg.K_F11:
                self.toggle()
            elif e.key == pg.K_ESCAPE and self.state!='play':
                self.state,self.sel = ('play' if self.state=='pause' else 'menu'),0
            elif lab and e.key==pg.K_l:
                self.state,self.sel = 'lab_levels',max(0,self.lab.map_id-len(self.lab.files))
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
            if self.state in ('play','clear'):
                self.update(dt)
            elif self.state in ('simulation','comparison','presentation'):
                self.lab.update(dt)
            self.draw()
            area = self.screen.get_rect().fit(self.window.get_rect())
            self.window.fill(0)
            frame = self.screen if area.size == self.screen.get_size() else pg.transform.scale(self.screen,area.size)
            self.window.blit(frame,area)
            pg.display.flip()
