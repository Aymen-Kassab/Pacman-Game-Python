"""Fixed pixel cabinet renderer. All coordinates derive from the movement grid."""
import pygame as pg
import art
import sprites
import algos
from main import Game, GHOSTS, SKINS, T, HUD, W


def outlines(grid):
    width,height = len(grid[0])*T,len(grid)*T
    layer = pg.Surface((width,height))
    white = (255,255,255)
    walls = {(r,c) for r,row in enumerate(grid) for c,v in enumerate(row) if v=='#'}
    for r,c in walls:
        x,y = c*T,r*T
        pg.draw.rect(layer,white,(x,y,T,T),border_radius=7)
        if (r,c+1) in walls:
            layer.fill(white,(x+T//2,y,T,T))
        if (r+1,c) in walls:
            layer.fill(white,(x,y+T//2,T,T))
        if {(r,c+1),(r+1,c),(r+1,c+1)} <= walls:
            layer.fill(white,(x+T//2,y+T//2,T,T))
    # Successive one-pixel insets preserve connected contours at T junctions.
    result = pg.Surface(layer.get_size())
    for depth in range(6):
        inner = layer.copy()
        for dx,dy in ((0,1),(0,-1),(1,0),(-1,0)):
            inner.blit(layer,(dx,dy),special_flags=pg.BLEND_RGB_MIN)
        pg.draw.rect(inner,0,inner.get_rect(),1)
        if depth in (0,1,5):
            layer.blit(inner,(0,0),special_flags=pg.BLEND_RGB_SUB)
            result.blit(layer,(0,0),special_flags=pg.BLEND_RGB_MAX)
        layer = inner
    result.fill(art.BLUE,special_flags=pg.BLEND_RGB_MULT)
    return result


class FancyGame(Game):
    def load_level(self,n):
        super().load_level(n)
        self.bg = outlines(self.ghost_grid)
        self.flash = pg.mask.from_threshold(self.bg,art.BLUE,(1,1,1,255)).to_surface(
            setcolor='white',unsetcolor='black')
        for image in (self.bg,self.flash):
            image.fill(art.PINK,(12*T,11*T+7,T,4))
        self.area = self.bg.get_rect(center=(W//2,305))

    def point(self,cell):
        r,c = cell
        return self.area.left+c*T+T//2,self.area.top+r*T+T//2

    def actor(self,mover,sprite):
        x,y = mover.pos()
        x = self.area.left+round(x)%self.area.width
        y = self.area.top+round(y)-HUD
        self.screen.set_clip(self.area)
        for offset in (0,-self.area.width,self.area.width):
            self.screen.blit(sprite,(x+offset-7,y-7))
        self.screen.set_clip(None)

    def draw_board(self):
        if self.state=='clear':
            self.screen.blit(self.flash if int(self.clear_time*6)%2 else self.bg,self.area)
            self.hud()
            self.screen.fill(0,(301,332,198,19))
            self.text('LEVEL COMPLETE!',341,art.GOLD)
            return
        self.screen.blit(self.bg,self.area)
        if self.data['paths']:
            for i,(path,seen) in enumerate(self.paths):
                color = algos.COLORS[self.methods[i]]
                for cell in seen:
                    x,y = self.point(cell)
                    self.screen.fill(color,(x-6+i*3,y-6,2,2))
                for a,b in zip(path,path[1:]):
                    if algos.manhattan(a,b)==1:
                        pg.draw.line(self.screen,color,self.point(a),self.point(b))
        for cell in self.dots:
            x,y = self.point(cell)
            self.screen.fill(art.PINK,(x-1,y-1,2,2))
        if int(self.clock_t*5)%2==0:
            for cell in self.power:
                pg.draw.circle(self.screen,art.PINK,self.point(cell),5)
        color = SKINS[self.data['skin']]
        frame = (0,1,2,1)[int(self.clock_t*16)%4] if self.pac.cell!=self.pac.next else 1
        pac = sprites.player(self.pac.dir,frame,color,self.data['hat'])
        if self.dying:
            pac = sprites.death(int((.75-self.dying)*16),color)
        self.actor(self.pac,pac)
        for i,g in enumerate(self.ghosts):
            mode = 'normal'
            if i in self.returning or self.respawn[i]>0:
                mode = 'eyes'
            elif self.fear:
                mode = 'flash' if self.fear<2 and int(self.clock_t*7)%2 else 'fear'
            self.actor(g,sprites.ghost(GHOSTS[i][2],g.dir,int(self.clock_t*7)%2,mode))
        self.hud()
        if self.ready>0 or self.state=='over':
            over = self.state=='over'
            y = self.point((16,12))[1]
            self.screen.fill(0,(327,y-8,146,17))
            self.text('GAME OVER' if over else 'READY!',y,sprites.RED if over else art.GOLD)
