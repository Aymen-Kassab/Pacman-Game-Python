# Pac-Man | Haunted Maze

Run from this folder with Python 3.10+ and pygame-ce.

    python -m pip install -r requirements.txt
    python main.py
    python -m unittest -v

On this Windows installation, if python resolves to the Microsoft Store alias, use PowerShell.

    & "$env:LOCALAPPDATA\Programs\Python\Python314\python.exe" main.py

## Arcade

Click a menu item or use Up, Down and Enter. Use the arrow keys to steer.
Choose Play Game and select an unlocked board. Starting at any unlocked level
begins a fresh run with three lives and zero points. Clearing the board automatically
unlocks and loads the next one. The fifth clear ends the run. Total time counts
active play across the selected stages, excluding pauses and intermissions.
Dots earn 10 points, power pellets 50, ghosts 200 and a cleared level 500.
Each stage record counts points earned on that board, including its clear bonus.

| Board | Normal speed (tiles/s) | Power seconds | Pink lookahead | Orange chase radius |
|---|---:|---:|---:|---:|
| The Classic | 2.65 | 7 | 2 | 3 |
| The Crossroads | 2.95 | 6.5 | 3 | 4 |
| The Labyrinth | 3.25 | 6 | 4 | 5 |
| The Trap | 3.55 | 5.5 | 5 | 6 |
| The Final Chase | 3.85 | 5 | 6 | 7 |

The cabinet tunnel links both edges of row 13. A* uses wrapped horizontal distance
on that board. The player cannot enter the pink gate. Captured ghosts return as
eyes along the ghost grid, then wait in the pen until power mode ends.
Cherries on the lower border indicate progress and are decorative.
The difficulty setting scales ghost speed independently of search costs.

- Esc pauses, resumes or leaves a lab. R restarts a game from play, pause or game over.
- E toggles explored dots and route lines. HUD labels match algorithm colors.
  The number after each algorithm counts explored cells in its last search.
- 1 through 4 cycle individual assignments at the next routing decision.
  Red pursues, pink looks ahead, cyan flanks and orange roams until close.
  Frightened ghosts temporarily flee using local distance.
- F11 toggles fullscreen. Settings includes difficulty, paths, master volume,
  and music. Customize changes color and accessories.
- save.json stores unlocked boards, stage records, preferences, the best score and eight completed game scores.
  Graphics and sound are procedural. The game continues without an audio device.

## Demonstration

Choose AI Simulation for a large search view, Presentation for formulas and
pseudocode, or Algorithm Comparison for simultaneous maps and measured results.
The AI Lab selector opens all five boards immediately. Press L to reopen it.
Each experiment runs all three searches from the player spawn to the first power
pellet in reading order. M also cycles through the two original weighted course
maps, which use their P and S markers. Campaign steps cost one, including tunnels.
Space pauses or resumes. N or Right pauses and advances one expansion per
unfinished search. R resets, M changes maps and Up/Down change speed.
In the single-map views use Tab or 1, 2, 3 to switch the displayed search.

Each orthogonal move costs the destination terrain value. Floor costs 1,
grass 2, mud 5 and water 10. The starting tile is free. Ties use row then column.

- Blue Dijkstra ranks by accumulated cost g. It guarantees minimum cost here.
- Orange Greedy Best-First ranks by Manhattan distance h. It can favor expensive shortcuts.
- Purple A* ranks by g + h. Manhattan distance changes by at most one per edge.
  Every edge costs at least one, so the heuristic is consistent and A* is optimal.

Try Manoir. Greedy explores 80 cells for cost 73. A* explores 134 and
Dijkstra 195 for cost 48. Switch to Marais to see Greedy also find cost 36.
The pink guide shows absolute row and column differences, ignoring walls.

Generated counts distinct discovered cells including the start. Explored counts
distinct cells removed for processing including the goal. Peak open measures
the largest distinct unsettled frontier. Bars share a linear scale for node counts.
Steps count edges. Cost sums entry weights. A dash means no route is available yet.
Time sums perf_counter_ns intervals around search steps, including reconstruction
and instrumentation. It excludes setup, drawing, pauses and frame delays.
Repeat runs before interpreting small timing differences.

## Code

main.py handles game state, movement and targeting. levels.py validates the layouts in
campaign/ and holds the speed, fear and targeting configuration. Each file uses
# for walls, . for dots, o for power, _ for empty corridors, P and F for spawns,
x for the house and = for the gate. Add a numbered file and a CONFIG entry
to extend the campaign. gfx.py draws the grid,
sprites.py supplies animation frames and art.py provides bitmap type. interface.py handles menus, input and display scaling. lab.py drives
the three educational screens. algos.py shares one incremental search engine
between the arcade and lab and preserves the original path and explored-list API.
test_game.py uses dummy SDL drivers and isolates save writes.
