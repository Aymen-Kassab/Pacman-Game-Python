# Pac-Man | Haunted Maze

Run from this folder with Python 3.10+ and pygame-ce.

    python -m pip install -r requirements.txt
    python main.py
    python -m unittest -v

On this Windows installation, if python resolves to the Microsoft Store alias, use PowerShell.

    & "$env:LOCALAPPDATA\Programs\Python\Python314\python.exe" main.py

## Arcade

Click a menu item or use Up, Down and Enter. Use the arrow keys to steer.
Collect every dot and orb. Power orbs grant seven seconds of frightened mode.
Dots earn 10 points, orbs 50, ghosts 200 and a cleared level 500.
Select Next level to continue. The two supplied course maps precede generated mazes.
Ghost speed increases with level. Terrain slows movement using a scaled penalty.
The routing objective uses the full entry costs below.

- Esc pauses, resumes or leaves a lab. R restarts a game from play, pause or game over.
- E toggles explored dots and route lines. HUD underlines match algorithm colors.
  The number after each algorithm counts explored cells in its last search.
- 1 through 4 cycle individual assignments at the next routing decision.
  Red pursues, pink looks ahead, cyan flanks and orange roams until close.
  Frightened ghosts temporarily flee using local distance.
- F11 toggles fullscreen. Settings includes difficulty, paths, master volume,
  music and the original mansion theme. Customize changes color and accessories.
- save.json stores preferences, the best score and eight completed game scores.
  Graphics and sound are procedural. The game continues without an audio device.

## Demonstration

Choose AI Simulation for a large search view, Presentation for formulas and
pseudocode, or Algorithm Comparison for simultaneous maps and measured results.
Each experiment runs all three searches from P to S on the same map.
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

main.py handles game state, movement and targeting. gfx.py and mansion.py render
the themes. interface.py handles menus, input and display scaling. lab.py drives
the three educational screens. algos.py shares one incremental search engine
between the arcade and lab and preserves the original path and explored-list API.
test_game.py uses dummy SDL drivers and isolates save writes.
