# 64-Maze Blitz solver: bidirectional bitboard BFS, with a cell-level
# bidirectional BFS fallback for corridor mazes.
#
# Each maze block (rows joined by their LF bytes) is translated once, in C,
# to a '0'/'1' byte string where open cells are '1' and walls *and* the LF
# at each row end are '0'.  int(block, 2) turns that into a bitboard whose
# row stride is C+1, so the LF column is a built-in wall column: shifting
# the frontier left/right can never wrap into the neighbouring row, and no
# column masks are needed.  One BFS layer is then a handful of big-int
# shifts/ors/ands executed in C over the whole grid at once, instead of a
# Python-level visit per cell.
#
# The search runs from both ends, always expanding the smaller frontier
# (bit_count is a C scan).  That makes the "S or E shut in a small pocket"
# mazes finish after exploring only the pocket.  Exactness: the two visited
# sets are disjoint before every expansion, so the true distance L obeys
# L > da + db; the first expansion whose new layer touches the other side's
# visited set gives L <= da + db + 1, hence L == da + db + 1 exactly,
# however unbalanced the two frontiers were.  An empty new layer means the
# exit is unreachable.
#
# Bitboard layers cost O(grid bits) each, which loses on serpentine /
# perfect mazes where a layer covers one or two cells but there are
# thousands of layers.  So after the first dozen expansions, if the average
# number of newly covered cells per expansion is below the break-even width
# for this grid size, the maze is restarted with a plain bidirectional BFS
# over flat cell indices (the translated block plus a wall row top and
# bottom, so neighbour checks need no bounds tests).  The dozen wasted
# bitboard layers are negligible next to either search.
from os import listdir, write, _exit, open as _open


def _cell_bfs(block, width, start, goal):
    """Bidirectional BFS over flat indices into the '0'/'1' block."""
    pad = b'0' * width
    grid = pad + block + pad
    size = len(grid)
    dist_a = [-1] * size
    dist_b = [-1] * size
    start += width
    goal += width
    dist_a[start] = 0
    dist_b[goal] = 0
    front_a = [start]
    front_b = [goal]
    depth_a = 0
    depth_b = 0
    while front_a and front_b:
        if len(front_a) <= len(front_b):
            depth_a += 1
            nxt = []
            append = nxt.append
            for pos in front_a:
                for nb in (pos - 1, pos + 1, pos - width, pos + width):
                    if grid[nb] == 49 and dist_a[nb] < 0:
                        if dist_b[nb] >= 0:
                            return depth_a + dist_b[nb]
                        dist_a[nb] = depth_a
                        append(nb)
            front_a = nxt
        else:
            depth_b += 1
            nxt = []
            append = nxt.append
            for pos in front_b:
                for nb in (pos - 1, pos + 1, pos - width, pos + width):
                    if grid[nb] == 49 and dist_b[nb] < 0:
                        if dist_a[nb] >= 0:
                            return depth_b + dist_a[nb]
                        dist_b[nb] = depth_b
                        append(nb)
            front_b = nxt
    return -1


def _solve(data):
    # '.' (46), 'S' (83), 'E' (69) -> '1'; everything else ('#', LF,
    # digits, spaces) -> '0'.
    table = bytes(49 if i in (46, 83, 69) else 48 for i in range(256))
    bits = data.translate(table)
    pos = data.find(b'\n') + 1
    answers = []
    for _ in range(int(data[:pos])):
        sp = data.find(b' ', pos)
        nl = data.find(b'\n', sp)
        rows = int(data[pos:sp])
        cols = int(data[sp + 1:nl])
        start = nl + 1
        end = start + rows * (cols + 1)
        block = bits[start:end]
        open_cells = int(block, 2)
        last = len(block) - 1
        s_at = data.find(b'S', start, end) - start
        e_at = data.find(b'E', start, end) - start
        front_a = 1 << (last - s_at)
        front_b = 1 << (last - e_at)
        seen_a = front_a
        seen_b = front_b
        depth_a = 0
        depth_b = 0
        width = cols + 1
        # Break-even frontier width: a bitboard layer costs roughly
        # area/400 cell-visits.
        min_width = rows * cols // 400
        if min_width < 4:
            min_width = 4
        while True:
            if front_a.bit_count() <= front_b.bit_count():
                front_a = ((front_a << 1) | (front_a >> 1)
                           | (front_a << width) | (front_a >> width)) \
                    & open_cells & ~seen_a
                depth_a += 1
                if front_a & seen_b:
                    answers.append(str(depth_a + depth_b))
                    break
                if not front_a:
                    answers.append('-1')
                    break
                seen_a |= front_a
            else:
                front_b = ((front_b << 1) | (front_b >> 1)
                           | (front_b << width) | (front_b >> width)) \
                    & open_cells & ~seen_b
                depth_b += 1
                if front_b & seen_a:
                    answers.append(str(depth_a + depth_b))
                    break
                if not front_b:
                    answers.append('-1')
                    break
                seen_b |= front_b
            expansions = depth_a + depth_b
            if expansions == 12 and seen_a.bit_count() \
                    + seen_b.bit_count() < expansions * min_width:
                answers.append(str(_cell_bfs(block, width, s_at, e_at)))
                break
        pos = end
    return ('\n'.join(answers) + '\n').encode()


try:
    _name = listdir('/input')[0]
    _data = open('/input/' + _name, 'rb').read()
    _out = '/output/' + (_name[:-3] + '.out' if _name.endswith('.in')
                         else _name + '.out')
except Exception:
    _data = open(0, 'rb').read()
    _out = None

_result = _solve(_data)
if _out is None:
    write(1, _result)
else:
    write(_open(_out, 577, 0o644), _result)  # O_WRONLY|O_CREAT|O_TRUNC
_exit(0)  # skip interpreter teardown; the write above is already complete
# Revision (coordinator review, 10 Dec 2026): bitboard stride C+1 makes the
# LF column a built-in wall, so shifts never wrap rows; corridor fallback
# covers serpentine mazes where bitboard layers stay thin. Kept as built.
