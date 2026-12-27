"""Five-column bitmap type. Each byte is one vertical strip, low bit first."""
import pygame as pg

GOLD = (255,255,0)
PINK = (255,184,174)
BLUE = (33,33,255)
CYAN = (0,255,255)
GLYPHS = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789',(
    '7e0909097e','7f49494936','3e41414122','7f4141221c','7f49494941',
    '7f09090901','3e41495172','7f0808087f','41417f4141','2040413f01',
    '7f08142241','7f40404040','7f020c027f','7f0408107f','3e4141413e',
    '7f09090906','3e4151215e','7f09192946','2649494932','01017f0101',
    '3f4040403f','1f2040201f','7f2018207f','6314081463','0304780403',
    '6151494543','3e4549513e','00427f4000','6251494946','2241494936',
    '1814127f10','2745454539','3e49494932','0101710907','3649494936','264949493e')))
GLYPHS.update({'!':'00005f0000','?':'0201590906','/':'6010080403',':':'0036360000',
    '.':'0060600000','-':'0808080808','+':'08083e0808','=':'1414141414',
    '*':'14083e0814','(':'001c224100',')':'0041221c00','%':'6313086463',
    ',':'0040300000',"'":'0000030000','>':'0041221408','<':'0008142241'})


class Bitmap:
    def __init__(self,scale):
        self.scale = scale
        self.cache = {}

    def render(self,text,aa,color):
        width = max(1,len(text)*6-1)
        s = pg.Surface((width,7),pg.SRCALPHA)
        for i,ch in enumerate(text.upper()):
            if ch not in GLYPHS:
                continue
            key = ch,tuple(color)
            if key not in self.cache:
                glyph = pg.Surface((5,7),pg.SRCALPHA)
                for x,bits in enumerate(bytes.fromhex(GLYPHS[ch])):
                    for y in range(7):
                        if bits & (1<<y):
                            glyph.set_at((x,y),color)
                self.cache[key] = glyph
            s.blit(self.cache[key],(i*6,0))
        return pg.transform.scale(s,(width*self.scale,7*self.scale))
