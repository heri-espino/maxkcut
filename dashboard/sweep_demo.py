"""Readable, dependency-free hyperplane sweep on the dashboard's toy graph.

Python 3. Run: python dashboard/sweep_demo.py
This is a reference implementation, not the optimized research kernel.
"""
import math
import random


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def unit(v):
    length = math.sqrt(dot(v, v))
    if length <= 1e-12:
        raise ValueError("Cannot normalize a near-zero vector")
    return tuple(x / length for x in v)


def labels(Y, r):
    # Same convention as the research implementation: zero is negative.
    return tuple(1 if dot(y, r) > 0 else -1 for y in Y)


def cut(E, x):
    # Each undirected edge (i, j, weight) appears once; indices start at 0.
    return sum(w for i, j, w in E if x[i] != x[j])


def sweep(Y, E, r, z):
    """Return best normal, its cut, and the open-interval trace."""
    r = unit(r)
    h = tuple(zi - dot(z, r) * ri for zi, ri in zip(z, r))
    u = unit(h)
    a = [dot(y, r) for y in Y]
    b = [dot(y, u) for y in Y]

    # Each crossing solves a_i cos(theta) + b_i sin(theta) = 0.
    # atan is on (-pi/2, pi/2); exact ties share one boundary.
    events = sorted({math.atan(-ai / bi) for ai, bi in zip(a, b)
                     if bi != 0})
    bounds = [-math.pi / 2] + [t for t in events
                              if -math.pi / 2 < t < math.pi / 2] + [math.pi / 2]

    best_r, best_cut = r, cut(E, labels(Y, r))
    trace = []
    for lo, hi in zip(bounds, bounds[1:]):
        theta = lo + (hi - lo) / 2
        if not lo < theta < hi:
            continue  # no representable interior angle
        q = unit(tuple(ri * math.cos(theta) + ui * math.sin(theta)
                       for ri, ui in zip(r, u)))
        value = cut(E, labels(Y, q))
        trace.append((lo, hi, value))
        if value > best_cut:  # retain incumbent on ties
            best_r, best_cut = q, value
    return best_r, best_cut, trace


def repeated_sweep(Y, E, r, steps=10, seed=7):
    rng = random.Random(seed)
    r = unit(r)
    history = [cut(E, labels(Y, r))]
    for _ in range(steps):
        z = [rng.gauss(0, 1) for _ in r]
        try:
            r, value, _ = sweep(Y, E, r, z)
        except ValueError:  # numerically parallel proposal
            value = history[-1]
        history.append(value)
    return r, history


# The same synthetic embedding and signed edges used in the browser.
Y = list(map(unit, [
    (.85,.2,.48), (-.75,.35,.56), (.2,-.93,.31),
    (-.2,-.3,-.93), (.55,.75,-.37), (-.65,-.6,-.45),
    (.15,.9,.4), (.9,-.4,-.15),
]))
E = [(0,1,3),(0,2,2),(0,4,1),(1,3,4),(1,6,2),
     (2,3,3),(2,7,2),(3,4,2),(4,5,3),(5,6,4),
     (6,7,3),(0,7,-2),(1,5,-1)]

if __name__ == "__main__":
    r = (0, 0, 1)
    z = (.9, .6, .8)
    q, best, trace = sweep(Y, E, r, z)
    print("Initial cut:", cut(E, labels(Y, r)))
    print("First sweep:", best)
    print("Winning normal:", q)
    print("Interval cuts:", [value for _, _, value in trace])
    print("Repeated sweep:", repeated_sweep(Y, E, q)[1])
    assert cut(E, labels(Y, r)) == 14
    assert best == cut(E, labels(Y, q)) == 23
    assert len(trace) == 9
    history = repeated_sweep(Y, E, r)[1]
    assert all(a <= b for a, b in zip(history, history[1:]))
    # Simultaneous crossings, negative edges, and b=0.
    T = [(1,0), (0,1), (0,-1)]
    A = [(0,1,2), (0,2,-3), (1,2,4)]
    q, best, trace = sweep(T, A, (1,0), (0,1))
    assert len(trace) == 2
    assert best == cut(A, labels(T, q)) == 6
