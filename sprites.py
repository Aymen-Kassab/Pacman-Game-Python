"""Hand-pixelled 14 by 14 animation cels."""
from functools import lru_cache
import pygame as pg
from art import BLUE, GOLD, PINK

WHITE = (255,255,255)
RED = (255,0,0)
# Row masks from top to bottom. The jaw opens toward the right.
DISK = (0x3f0,0xffc,0x1ffe,0x1ffe,0x3fff,0x3fff,0x3fff)
JAWS = (DISK, DISK[:5]+(0x3ff8,0x3fc0),
        DISK[:3]+(0x1ffc,0x3ff8,0x3fe0,0x3fc0))
HEAD = (0x3f0,0xffc,0x1ffe,0x1ffe)+(0x3fff,)*7
FEET = ((0x3fff,0x3bde,0x318c),(0x3fff,0x37ef,0x23c7))
FRUIT = ('.........ggg..','........g.....','.......g.g....','......g..g....',
         '.....g....g...','....g.....g...','..rrr....rrr..','.rwrrr..rwrrr.',
         'rwrrrrrrwrrrrr','rrrrrrrrrrrrrr','rrrrrrrrrrrrrr','.rrrrr..rrrrr.',
         '..rrr....rrr..','..............')


def stamp(surface,rows,color):
    for y,row in enumerate(rows):
        for x in range(14):
            if row & (1<<(13-x)):
                surface.set_at((x,y),color)


@lru_cache(128)
def player(direction=(0,1),frame=2,color=GOLD,hat=0):
    s = pg.Surface((14,14),pg.SRCALPHA)
    half = JAWS[frame]
    stamp(s,half+half[::-1],color)
    s = pg.transform.rotate(s,{(0,1):0,(0,-1):180,(-1,0):90,(1,0):270}[direction])
    if hat==1:
        s.fill(RED,(3,0,8,2))
        s.fill(RED,(4,2,10,1))
    elif hat==2:
        s.fill(PINK,(1,0,3,3))
        s.fill(PINK,(5,0,3,3))
        s.set_at((4,1),RED)
    elif hat==3:
        stamp(s,(0,0,0,0x1ffe,0x1f7c,0xe38),(0,0,0))
    return s


@lru_cache(12)
def death(frame,color):
    s = pg.Surface((14,14),pg.SRCALPHA)
    if frame<3:
        return player((-1,0),frame,color)
    # Collapse the two halves into a narrow stem, then a burst.
    rows = {
        3:(0,0,0x1002,0x1806,0x3c0f,0x3e1f,0x3f3f)+DISK[::-1],
        4:(0,0,0,0,0,0x2001,0x381f)+DISK[::-1],
        5:(0,)*7+(0x1ffe,0x1ffe,0xffc,0xffc,0x7f8,0x7f8,0x3f0),
        6:(0,)*7+(0x180,0x3c0,0x7e0,0x7e0,0x7e0,0x3c0,0x3c0),
        7:(0,)*7+(0x180,)*7,
        8:(0,0,0,0x180,0x990,0x420,0,0x1818,0,0x420,0x990,0x180),
        9:(0x180,0x1002,0x804,0,0,0,0x3003,0,0,0,0x804,0x1002,0x180)}
    stamp(s,rows.get(frame,()),color)
    return s


@lru_cache(128)
def ghost(color,direction,frame,mode='normal'):
    s = pg.Surface((14,14),pg.SRCALPHA)
    if mode!='eyes':
        stamp(s,HEAD+FEET[frame],color if mode=='normal' else WHITE if mode=='flash' else BLUE)
    if mode in ('flash','fear'):
        stamp(s,(0,0,0,0,0x630,0x630,0,0,0x924,0x16da),RED if mode=='flash' else PINK)
    else:
        dy,dx = direction
        for x in (2,8):
            s.fill(WHITE,(x,5,4,4))
            s.fill(WHITE,(x+1,4,2,6))
            s.fill((0,0,222),(x+1+dx,6+dy*2,2,2))
    return s


@lru_cache(1)
def fruit():
    s = pg.Surface((14,14),pg.SRCALPHA)
    for y,row in enumerate(FRUIT):
        for x,ch in enumerate(row):
            if ch!='.':
                s.set_at((x,y),dict(r=RED,w=WHITE,g=(0,255,0))[ch])
    return s
