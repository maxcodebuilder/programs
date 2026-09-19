"""Colorful Terminal Pac-Man. Run with: python3 pacman.py (macOS/Linux, 256-color terminal)."""
import curses
import random
import time

# Maze dimensions (must be odd for the generator lattice).
MAZE_W, MAZE_H = 19, 21

# Rendering scale: old game was 2 cols x 1 row per cell.
# Now 6 cols x 2 rows per cell = 3x as wide, 2x as tall (114 x 42 for this maze).
CELL_W, CELL_H = 6, 2


def _carve_base(w, h, rng):
    """Recursive-backtracker lattice, mirrored left-right.

    Carves 2 steps at a time on odd coordinates so every corridor is exactly
    one cell wide, and every carve is mirrored (x -> w-1-x) to keep the maze
    left-right symmetrical.
    """
    g = [["#" for _ in range(w)] for _ in range(h)]
    cx = w // 2

    def mir(x):
        return w - 1 - x

    def open_pair(x, y):
        g[y][x] = " "
        g[y][mir(x)] = " "

    start = (1, 1)
    visited = {start, (mir(1), 1)}
    open_pair(1, 1)
    stack = [start]
    while stack:
        x, y = stack[-1]
        cands = []
        for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
            nx, ny = x + dx, y + dy
            if 1 <= nx <= w - 2 and 1 <= ny <= h - 2 and nx % 2 == 1 and ny % 2 == 1:
                if (nx, ny) not in visited and (mir(nx), ny) not in visited:
                    cands.append((nx, ny, dx, dy))
        if not cands:
            stack.pop()
            continue
        nx, ny, dx, dy = rng.choice(cands)
        wx, wy = x + dx // 2, y + dy // 2
        g[wy][wx] = " "
        g[wy][mir(wx)] = " "
        open_pair(nx, ny)
        visited.add((nx, ny))
        visited.add((mir(nx), ny))
        stack.append((nx, ny))
    return g


def _creates_2x2(g, x, y):
    """True if opening (x, y) would complete a 2x2 all-open block."""
    w, h = len(g[0]), len(g)
    for oy in (-1, 0):
        for ox in (-1, 0):
            bx, by = x + ox, y + oy
            if 0 <= bx < w - 1 and 0 <= by < h - 1:
                cells = [(bx, by), (bx + 1, by), (bx, by + 1), (bx + 1, by + 1)]
                if all((px == x and py == y) or g[py][px] != "#" for px, py in cells):
                    return True
    return False


def _validate_rows(rows):
    """Returns (symmetric, unreachable, open_2x2_blocks)."""
    from collections import deque
    h, w = len(rows), len(rows[0])
    walls = {(x, y) for y in range(h) for x in range(w) if rows[y][x] == "#"}
    # wall symmetry must be exact; walkable cells must mirror to walkable
    for y in range(h):
        for x in range(w):
            m = rows[y][w - 1 - x]
            c = rows[y][x]
            if (c == "#") != (m == "#"):
                return False, -1, []
    try:
        pac = next((x, y) for y in range(h) for x in range(w) if rows[y][x] == "P")
    except StopIteration:
        return True, 10**9, []
    seen = {pac}
    q = deque([pac])
    while q:
        x, y = q.popleft()
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            nx, ny = (x + dx) % w, y + dy
            if 0 <= ny < h and (nx, ny) not in walls and (nx, ny) not in seen:
                seen.add((nx, ny))
                q.append((nx, ny))
    targets = [(x, y) for y in range(h) for x in range(w) if rows[y][x] in ".oPG-"]
    unreach = sum(1 for p in targets if p not in seen)
    bad = []
    for y in range(h - 1):
        for x in range(w - 1):
            if all(rows[y + dy][x + dx] != "#" for dx in (0, 1) for dy in (0, 1)):
                bad.append((x, y))
    sym = True
    return sym, unreach, bad


def build_maze(seed=None, nloops=10, max_attempts=500):
    """Generate a symmetric, fully connected, single-width-corridor maze.

    - Left-right mirror symmetry (every carve/addition is mirrored).
    - Flood-fill validated: Pac-Man can reach every dot, pellet and ghost.
    - No 2x2 all-open blocks outside walls, so movement is single-file.
    Retries with new seeds until all three hold (or raises).
    """
    w, h = MAZE_W, MAZE_H
    cx = w // 2
    hy = h // 2 - 1
    tunnel_y = h // 2
    base = seed if seed is not None else random.randint(0, 10**9)
    for attempt in range(max_attempts):
        rng = random.Random(base + attempt)
        g = _carve_base(w, h, rng)

        def mir(x):
            return w - 1 - x

        # A perfect maze has no loops (every route is forced). Knock a few
        # symmetric walls to add alternate routes, never creating 2x2 opens.
        cands = []
        for y in range(1, h - 1):
            for x in range(1, cx + 1):
                if g[y][x] != "#":
                    continue
                mx = mir(x)
                if g[y][mx] != "#":
                    continue
                horiz = g[y][x - 1] != "#" and g[y][x + 1] != "#" and g[y][mx - 1] != "#" and g[y][mx + 1] != "#"
                vert = g[y - 1][x] != "#" and g[y + 1][x] != "#" and g[y - 1][mx] != "#" and g[y + 1][mx] != "#"
                if horiz or vert:
                    cands.append((x, y))
        rng.shuffle(cands)
        added = 0
        for x, y in cands:
            if added >= nloops:
                break
            mx = mir(x)
            if _creates_2x2(g, x, y) or (mx != x and _creates_2x2(g, mx, y)):
                continue
            g[y][x] = " "
            g[y][mx] = " "
            added += 1

        # Side tunnel mouths (wrap-around row).
        g[tunnel_y][0] = " "
        g[tunnel_y][w - 1] = " "
        for tx in (1, w - 2):
            if g[tunnel_y][tx] == "#":
                g[tunnel_y][tx] = " "  # re-validated below; rejected if it breaks rules

        # Ghost house: 7-wide outer, 5-wide interior, door on top middle.
        hx0 = cx - 3
        for x in range(hx0, hx0 + 7):
            g[hy][x] = "#"
            g[hy + 2][x] = "#"
        g[hy + 1][hx0] = "#"
        g[hy + 1][hx0 + 6] = "#"
        for x in range(hx0 + 1, hx0 + 6):
            g[hy + 1][x] = "G"
        g[hy][cx] = "-"

        # Pac-Man start: first open cell below the house on the center line.
        pac = None
        for y in range(hy + 2, h - 1):
            if g[y][cx] != "#":
                pac = (cx, y)
                break
        if pac is None:
            pac = (cx, h - 2)
            g[h - 2][cx] = " "
        g[pac[1]][pac[0]] = "P"

        # Dots everywhere walkable, then clear the house interior.
        for y in range(h):
            for x in range(w):
                if g[y][x] == " ":
                    g[y][x] = "."
        for x in range(hx0, hx0 + 7):
            for y in range(hy, hy + 3):
                if g[y][x] == ".":
                    g[y][x] = " "
        g[hy][cx] = "-"
        for x in range(hx0 + 1, hx0 + 6):
            if g[hy + 1][x] in (".", " "):
                g[hy + 1][x] = "G"
        g[hy + 1][cx] = " "  # center aisle stays open so ghosts funnel to the door
        g[pac[1]][pac[0]] = "P"
        for qx, qy in ((1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2)):
            g[qy][qx] = "o"

        rows = ["".join(r) for r in g]
        _, unreach, bad = _validate_rows(rows)
        if unreach == 0 and not bad:
            return rows
    raise RuntimeError("could not generate a valid maze")


# Default layout (deterministic so tests/imports are stable).
# A fresh random maze is generated per game in play().
MAZE = build_maze(seed=7)

# Speed: one loop tick = 0.15s (was 0.09s). Pac moves every 2 ticks (~3.3 cells/s),
# ghosts every 3 ticks (~2.2 cells/s) so the game is slower and fair.
TICK_DELAY = 0.15
PAC_EVERY = 2
GHOST_EVERY = 3
FRIGHT_TICKS = 50  # ~7.5s

# color pair ids
C_PAC, C_BLINKY, C_PINKY, C_INKY, C_CLYDE, C_WALL, C_DOT, C_FRIGHT = 1, 2, 3, 4, 5, 6, 7, 8

GHOST_DEFS = [
    ("B", C_BLINKY, curses.COLOR_RED),
    ("P", C_PINKY, curses.COLOR_MAGENTA),
    ("I", C_INKY, curses.COLOR_CYAN),
    ("C", C_CLYDE, curses.COLOR_GREEN),
]

DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
OPPOSITE = {"up": "down", "down": "up", "left": "right", "right": "left"}


def parse_maze(rows=None):
    rows = rows if rows is not None else MAZE
    walls, dots, powers = set(), set(), set()
    pac, ghosts, door = None, [], None
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == "#":
                walls.add((x, y))
            elif ch == ".":
                dots.add((x, y))
            elif ch == "o":
                powers.add((x, y))
            elif ch == "P":
                pac = (x, y)
            elif ch == "G":
                ghosts.append((x, y))
            elif ch == "-":
                door = (x, y)
    return walls, dots, powers, pac, ghosts, door


def is_wall(pos, walls, w, h):
    x, y = pos
    if y < 0 or y >= h:
        return True
    if x < 0 or x >= w:
        return False  # side tunnel wraps
    return pos in walls


def valid_dirs(pos, walls, w, h):
    out = []
    for name, (dx, dy) in DIRS.items():
        nx, ny = (pos[0] + dx) % w, pos[1] + dy
        if 0 <= ny < h and not is_wall((nx, ny), walls, w, h):
            out.append(name)
    return out


def greedy_step(pos, target, walls, w, h, cur_dir, frightened=False):
    opts = valid_dirs(pos, walls, w, h)
    if not opts:
        return cur_dir
    # don't reverse unless dead end
    if len(opts) > 1 and OPPOSITE.get(cur_dir) in opts:
        opts = [d for d in opts if d != OPPOSITE.get(cur_dir)]
    if frightened:
        return random.choice(opts)
    best, best_d = opts[0], None
    for d in opts:
        dx, dy = DIRS[d]
        nx, ny = (pos[0] + dx) % w, pos[1] + dy
        dist = abs(nx - target[0]) + abs(ny - target[1])
        if best_d is None or dist < best_d:
            best, best_d = d, dist
    return best


def reachable_cells(start, walls, w, h):
    from collections import deque
    seen = {start}
    q = deque([start])
    while q:
        x, y = q.popleft()
        for dx, dy in DIRS.values():
            nx, ny = (x + dx) % w, y + dy
            if 0 <= ny < h and (nx, ny) not in walls and (nx, ny) not in seen:
                seen.add((nx, ny))
                q.append((nx, ny))
    return seen


class Ghost:
    def __init__(self, gid, pos, home):
        self.gid = gid
        self.pos = pos
        self.home = home
        self.dir = random.choice(["up", "left", "right"])
        self.eaten = False
        self.fright = 0


def init_colors():
    curses.start_color()
    try:
        curses.use_default_colors()
    except Exception:
        pass
    curses.init_pair(C_PAC, curses.COLOR_YELLOW, -1)
    curses.init_pair(C_BLINKY, curses.COLOR_RED, -1)
    curses.init_pair(C_PINKY, curses.COLOR_MAGENTA, -1)
    curses.init_pair(C_INKY, curses.COLOR_CYAN, -1)
    curses.init_pair(C_CLYDE, curses.COLOR_GREEN, -1)
    curses.init_pair(C_WALL, curses.COLOR_BLUE, -1)
    curses.init_pair(C_DOT, curses.COLOR_WHITE, -1)
    curses.init_pair(C_FRIGHT, curses.COLOR_BLUE, curses.COLOR_WHITE)


def pac_sprite(pac_dir, open_mouth):
    if not open_mouth:
        return [" ████ ", "██████"]
    if pac_dir == "right":
        return [" ████ ", "███   "]
    if pac_dir == "left":
        return [" ████ ", "   ███"]
    if pac_dir == "up":
        return [" █  █ ", "██████"]
    return [" ████ ", "██  ██"]  # down


def ghost_sprite(gid, frightened=False, eaten=False):
    if eaten:
        return ["      ", f"██{gid}███"]
    if frightened:
        return [" ████ ", "██?███"]
    return [" ████ ", f"██{gid}███"]


def draw(stdscr, walls, dots, powers, pac, pac_dir, ghosts, fright_t, score, lives, level, msg=""):
    stdscr.erase()
    h, w = len(MAZE), len(MAZE[0])
    max_y, max_x = stdscr.getmaxyx()
    need_w, need_h = w * CELL_W, h * CELL_H + 2
    blink = int(time.time() * 3) % 2 == 0
    mouth_open = int(time.time() * 6) % 2 == 0
    ox = max(0, (max_x - need_w) // 2)
    oy = 1

    def put(sy, sx, text, attr):
        if 0 <= sy < max_y and 0 <= sx < max_x - 1:
            try:
                stdscr.addstr(sy, sx, text[: max(0, max_x - sx - 1)], attr)
            except curses.error:
                pass

    for y in range(h):
        for x in range(w):
            p = (x, y)
            bx, by = ox + x * CELL_W, oy + y * CELL_H
            if p in walls:
                for dy in range(CELL_H):
                    put(by + dy, bx, "██████", curses.color_pair(C_WALL) | curses.A_BOLD)
            elif p == pac:
                for dy, row in enumerate(pac_sprite(pac_dir, mouth_open)):
                    put(by + dy, bx, row, curses.color_pair(C_PAC) | curses.A_BOLD)
            elif any(g.pos == p and not g.eaten for g in ghosts):
                g = next(g for g in ghosts if g.pos == p and not g.eaten)
                fr = fright_t > 0
                pair = C_FRIGHT if fr else {"B": C_BLINKY, "P": C_PINKY, "I": C_INKY, "C": C_CLYDE}[g.gid]
                attr = curses.color_pair(pair) | curses.A_BOLD
                if fr and fright_t < 15 and blink:
                    attr = curses.color_pair(C_DOT) | curses.A_BOLD
                for dy, row in enumerate(ghost_sprite(g.gid, frightened=fr)):
                    put(by + dy, bx, row, attr)
            elif any(g.pos == p and g.eaten for g in ghosts):
                for dy, row in enumerate(ghost_sprite("e", eaten=True)):
                    put(by + dy, bx, row, curses.color_pair(C_DOT) | curses.A_DIM)
            elif p in powers:
                ch = "●●" if blink else "○○"
                put(by, bx, "      ", curses.color_pair(C_DOT))
                put(by + 1, bx, f"  {ch}  ", curses.color_pair(C_DOT) | curses.A_BOLD)
            elif p in dots:
                put(by, bx, "      ", curses.color_pair(C_DOT))
                put(by + 1, bx, "  ·   ", curses.color_pair(C_DOT) | curses.A_DIM)
            elif MAZE[y][x] == "-":
                put(by, bx, "      ", curses.color_pair(C_DOT))
                put(by + 1, bx, "──────", curses.color_pair(C_DOT) | curses.A_DIM)
            else:
                for dy in range(CELL_H):
                    put(by + dy, bx, "      ", curses.color_pair(C_DOT))
    hud = f" SCORE {score}  LIVES {'♥'*lives}  LEVEL {level}  (arrows/WASD, P pause, Q quit) {msg}"
    put(0, 0, hud[: max_x - 1], curses.A_BOLD)
    if max_x < need_w or max_y < need_h:
        put(max_y - 1, 0, f"Window {max_x}x{max_y} < needed {need_w}x{need_h}: enlarge terminal!", curses.A_BOLD)
    stdscr.refresh()


def reset_positions(pac_start, ghost_starts):
    ghosts = [Ghost(gid, pos, pos) for (gid, _, _), pos in zip(GHOST_DEFS, ghost_starts)]
    return pac_start, "left", ghosts


def play(stdscr):
    global MAZE
    curses.curs_set(0)
    stdscr.nodelay(True)
    stdscr.keypad(True)
    init_colors()
    MAZE = build_maze()  # fresh symmetric maze every game
    H, W = len(MAZE), len(MAZE[0])
    walls, dots0, powers0, pac_start, ghost_starts, _ = parse_maze()
    while len(ghost_starts) < 4:  # pad if map has fewer G slots
        ghost_starts.append(ghost_starts[-1])

    stdscr.clear()
    stdscr.addstr(2, 2, "  PAC-MAN  (color terminal edition)", curses.A_BOLD)
    stdscr.addstr(4, 2, "Eat all dots. Avoid B P I C ghosts. o = power pellet.", curses.A_NORMAL)
    stdscr.addstr(6, 2, "Move: Arrow keys or WASD.  Press any key to start (Q quits)...", curses.A_BOLD)
    stdscr.refresh()
    stdscr.nodelay(False)
    if stdscr.getch() in (ord("q"), ord("Q")):
        return
    stdscr.nodelay(True)

    score, lives, level = 0, 3, 1
    dots, powers = set(dots0), set(powers0)
    pac, pac_dir, buf = pac_start, "left", "left"
    ghosts = [Ghost(gid, pos, pos) for (gid, _, _), pos in zip(GHOST_DEFS, ghost_starts)]
    fright_t = 0
    keymap = {curses.KEY_UP: "up", curses.KEY_DOWN: "down", curses.KEY_LEFT: "left", curses.KEY_RIGHT: "right"}
    ghost_every = GHOST_EVERY
    tick = 0
    paused = False

    while True:
        tick += 1
        ch = stdscr.getch()
        if ch != -1:
            if ch in (ord("q"), ord("Q")):
                return
            if ch in (ord("p"), ord("P")):
                paused = not paused
            for k in (ord("w"), ord("W")):
                if ch == k:
                    buf = "up"
            for k in (ord("s"), ord("S")):
                if ch == k:
                    buf = "down"
            for k in (ord("a"), ord("A")):
                if ch == k:
                    buf = "left"
            for k in (ord("d"), ord("D")):
                if ch == k:
                    buf = "right"
            if ch in keymap:
                buf = keymap[ch]
        if paused:
            draw(stdscr, walls, dots, powers, pac, pac_dir, ghosts, fright_t, score, lives, level, "-- PAUSED --")
            time.sleep(0.1)
            continue

        # Pac-Man moves every PAC_EVERY ticks (slower than before)
        if tick % PAC_EVERY == 0:
            dx, dy = DIRS[buf]
            npac = ((pac[0] + dx) % W, pac[1] + dy)
            if 0 <= npac[1] < H and not is_wall(npac, walls, W, H):
                pac_dir, pac = buf, npac
            else:
                dx, dy = DIRS[pac_dir]
                npac = ((pac[0] + dx) % W, pac[1] + dy)
                if 0 <= npac[1] < H and not is_wall(npac, walls, W, H):
                    pac = npac

        if pac in dots:
            dots.remove(pac)
            score += 10
        if pac in powers:
            powers.remove(pac)
            score += 50
            fright_t = FRIGHT_TICKS
            for g in ghosts:
                if not g.eaten:
                    g.fright = FRIGHT_TICKS

        if fright_t > 0:
            fright_t -= 1

        # Ghosts move every ghost_every ticks (slower than Pac-Man)
        if tick % ghost_every == 0:
            for g in ghosts:
                if g.eaten:
                    if g.pos == g.home:
                        g.eaten = False
                    else:
                        g.dir = greedy_step(g.pos, g.home, walls, W, H, g.dir)
                        dx, dy = DIRS[g.dir]
                        g.pos = ((g.pos[0] + dx) % W, g.pos[1] + dy)
                    continue
                fr = fright_t > 0
                g.dir = greedy_step(g.pos, pac, walls, W, H, g.dir, frightened=fr)
                dx, dy = DIRS[g.dir]
                nxt = ((g.pos[0] + dx) % W, g.pos[1] + dy)
                if 0 <= nxt[1] < H and not is_wall(nxt, walls, W, H):
                    g.pos = nxt

        # collisions
        for g in ghosts:
            if g.pos == pac and not g.eaten:
                if fright_t > 0:
                    g.eaten = True
                    score += 200
                else:
                    lives -= 1
                    if lives <= 0:
                        draw(stdscr, walls, dots, powers, pac, pac_dir, ghosts, fright_t, score, lives, level)
                        stdscr.nodelay(False)
                        stdscr.addstr(H * CELL_H + 2, 2, f" GAME OVER! Score {score}. Press any key...", curses.A_BOLD)
                        stdscr.getch()
                        return
                    pac, pac_dir, buf = pac_start, "left", "left"
                    for gg, pos in zip(ghosts, ghost_starts):
                        gg.pos, gg.dir, gg.eaten = pos, "left", False
                    fright_t = 0
                    time.sleep(0.8)
                    break

        if not dots and not powers:
            level += 1
            score += 500
            MAZE = build_maze()  # new symmetric layout each level
            H, W = len(MAZE), len(MAZE[0])
            walls, dots0, powers0, pac_start, ghost_starts, _ = parse_maze()
            while len(ghost_starts) < 4:
                ghost_starts.append(ghost_starts[-1])
            dots, powers = set(dots0), set(powers0)
            pac, pac_dir, buf = pac_start, "left", "left"
            for gg, pos in zip(ghosts, ghost_starts):
                gg.pos, gg.dir, gg.eaten = pos, "left", False
            fright_t = 0
            ghost_every = max(2, ghost_every - 1) if level % 2 == 0 else ghost_every
            draw(stdscr, walls, dots, powers, pac, pac_dir, ghosts, fright_t, score, lives, level, "LEVEL UP!")
            time.sleep(1.0)

        draw(stdscr, walls, dots, powers, pac, pac_dir, ghosts, fright_t, score, lives, level)
        time.sleep(TICK_DELAY)


def main():
    curses.wrapper(play)


if __name__ == "__main__":
    main()
