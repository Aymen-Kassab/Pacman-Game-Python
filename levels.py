"""Campaign data and shared navigation rules. Validate all boards at startup."""
from dataclasses import dataclass
from pathlib import Path
import algos

ROOT = Path(__file__).parent / 'campaign'
EXIT = (10,12)
HOME = (13,12)


@dataclass(frozen=True)
class Level:
    name: str
    speed: float
    fear: float
    lookahead: int
    chase_radius: int
    rows: tuple[str,...]

    def find(self, symbol):
        return [(r,c) for r,row in enumerate(self.rows) for c,ch in enumerate(row) if ch==symbol]

    def grid(self, ghosts=False):
        return algos.TunnelGrid([
            '#' if ch=='#' or (not ghosts and (ch in 'x=' or (ch=='F' and r==13)))
            else '.' for ch in row] for r,row in enumerate(self.rows))

    def validate(self):
        def require(ok,message):
            if not ok:
                raise ValueError(f'{self.name}: {message}')
        require(len(self.rows)==29 and all(len(row)==25 for row in self.rows),'invalid dimensions')
        require(set(''.join(self.rows))<=set('#._oFP=x'),'unknown tile')
        require(len(self.find('P'))==1 and len(self.find('o'))==4,'player or power count')
        require(self.find('F')==[EXIT,(13,10),HOME,(13,14)],'ghost spawns')
        require(self.find('=')==[(11,12)],'gate')
        require(self.rows[0]==self.rows[-1]=='#'*25,'open top or bottom')
        require([r for r,row in enumerate(self.rows) if row[0]!='#' or row[-1]!='#']==[13],
                'unexpected tunnel')
        player = self.find('P')[0]
        for ghosts in (False,True):
            grid = self.grid(ghosts)
            for c,other,inside in [(0,24,1),(24,0,23)]:
                require(set(algos.neighbors(grid,(13,c)))=={(13,other),(13,inside)}
                        and grid[13][c]=='.','blocked tunnel')
            reached = set(algos.dijkstra(grid,player,None)[1])
            floor = {(r,c) for r,row in enumerate(grid) for c,v in enumerate(row) if v=='.'}
            require(reached==floor,'disconnected corridors')
            required = self.find('F') if ghosts else self.find('.')+self.find('o')+[player,EXIT]
            require(set(required)<=reached,'unreachable spawn or pellet')
            if not ghosts:
                require(HOME not in reached,'house accessible to player')
                require(len(list(algos.neighbors(grid,player)))>=2,'unsafe player spawn')


CONFIG = (
    ('The Classic',     2.65,7.0,2,3),
    ('The Crossroads',  2.95,6.5,3,4),
    ('The Labyrinth',   3.25,6.0,4,5),
    ('The Trap',        3.55,5.5,5,6),
    ('The Final Chase', 3.85,5.0,6,7),
)
LEVELS = tuple(Level(*settings,tuple((ROOT/f'{i}.txt').read_text().splitlines()))
               for i,settings in enumerate(CONFIG,1))
for level in LEVELS:
    level.validate()
