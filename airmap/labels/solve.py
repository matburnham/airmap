"""Choosing a position for every label (docs/LABELS.md 4.6).

Greedy by tier and by how hard a label is to place, then repair, displace, improve and, for
tier 1 only, a last resort that overlaps another tier 1 label and says so. Nothing is random:
ties are broken by position, so the same input gives the same output.
"""
from collections import defaultdict

import numpy as np

from airmap.labels.model import MUST

TOUCH_MM = 0.05          # boxes closer than this overlap by less than a printed line
CELL = 10.0              # grid of the index of placed boxes, mm


def _overlap(a, b):
    return a[0] < b[2] - TOUCH_MM and b[0] < a[2] - TOUCH_MM and \
        a[1] < b[3] - TOUCH_MM and b[1] < a[3] - TOUCH_MM


def _hit(c, d):
    """Whether candidate c overlaps candidate d (each may be a chain of boxes)."""
    if not _overlap(c.box, d.box):
        return False
    return any(_overlap(a, b) for a in c.parts for b in d.parts)


class _Placed:
    """Boxes already placed, found by position."""

    def __init__(self):
        self.grid = defaultdict(set)
        self.of = {}

    def _cells(self, b):
        for i in range(int(b[0] // CELL), int(b[2] // CELL) + 1):
            for j in range(int(b[1] // CELL), int(b[3] // CELL) + 1):
                yield i, j

    def add(self, label):
        self.of[label.id] = label
        for p in label.chosen.parts:
            for c in self._cells(p):
                self.grid[c].add(label.id)

    def remove(self, label):
        for p in label.chosen.parts:
            for c in self._cells(p):
                self.grid[c].discard(label.id)
        del self.of[label.id]

    def clashes(self, cand, skip=None):
        """Placed labels that candidate `cand` would overlap."""
        seen = set()
        for p in cand.parts:
            for c in self._cells(p):
                seen |= self.grid.get(c, set())
        return [self.of[i] for i in sorted(seen)
                if i != skip and _hit(cand, self.of[i].chosen)]


def _named(fixed):
    """(boxes, what each is): `fixed` holds boxes, or (box, what) pairs saying what the box is."""
    pairs = [f if len(f) == 2 and not isinstance(f[0], (int, float)) else (f, "a symbol")
             for f in fixed]
    return [p[0] for p in pairs], [p[1] for p in pairs]


def price(labels, fixed, costmap, weights, ok_box):
    """Remove the positions that break a hard limit, and add what each covers to its cost.
    fixed: boxes no label may cover, or (box, what) pairs. ok_box(box) -> whether the box is
    allowed on the page. A tier 1 position that had to break a limit says what it lies over."""
    fixed, whats = _named(fixed)
    for lab in labels:
        keep = [c for c in lab.candidates
                if all(ok_box(p) for p in c.parts)
                and not any(_overlap(p, f) for p in c.parts for f in fixed)]
        if not keep and lab.tier == MUST:
            # Never lose a fact: relax the limits one at a time (the frame first), and say so.
            for note, test in (("over a symbol", lambda c: all(ok_box(p) for p in c.parts)),
                               ("off the frame", lambda c: not any(_overlap(p, f) for p in c.parts for f in fixed)),
                               ("anywhere", lambda c: True)):
                keep = [c for c in lab.candidates if test(c)]
                if keep:
                    for c in keep:
                        c.note = f"{c.note} {note}".strip()
                        c.cost += 1000.0
                        c.covers = sorted({w for p in c.parts for f, w in zip(fixed, whats)
                                           if _overlap(p, f)})
                        c.off = not all(ok_box(p) for p in c.parts)
                    break
        if keep and costmap is not None:
            w = lab.weights if lab.weights is not None else weights
            single = [c for c in keep if len(c.parts) == 1]
            if single:
                for c, e in zip(single, costmap.cost([c.box for c in single], w)):
                    c.cost += float(e)
            for c in keep:
                if len(c.parts) > 1:
                    c.cost += float(costmap.cost(c.parts, w).sum())
        lab.candidates = sorted(keep, key=lambda c: (c.cost, c.box))


def solve(labels):
    """Place `labels` (candidates already priced). Fills in chosen, overlap and dropped."""
    placed = _Placed()
    queue = sorted(labels, key=lambda l: (l.tier, len(l.candidates), l.anchor, l.id))
    stuck = []

    def free(lab):
        for c in lab.candidates:
            if not placed.clashes(c, skip=lab.id):
                return c
        return None

    def put(lab, c, overlap=False, over=()):
        lab.chosen, lab.overlap, lab.dropped = c, overlap, ""
        lab.overlaps = [" ".join(h.text.split()) for h in over]
        placed.add(lab)

    for lab in queue:
        c = free(lab)
        if c:
            put(lab, c)
        else:
            stuck.append(lab)

    # Repair: a label that clashes with exactly one other takes its position if that one can move.
    for lab in list(stuck):
        for c in lab.candidates:
            hit = placed.clashes(c)
            if len(hit) != 1 or hit[0].tier < lab.tier:
                continue
            other = hit[0]
            placed.remove(other)
            other_c = next((o for o in other.candidates
                            if o.box != other.chosen.box and not _hit(o, c)
                            and not placed.clashes(o)), None)
            if other_c is None:
                placed.add(other)
                continue
            put(other, other_c)
            put(lab, c)
            stuck.remove(lab)
            break

    # Displace: a tier 1 or 2 label takes the position of labels of a lower tier, which try again.
    redo = []
    for lab in [l for l in stuck if l.tier <= 2]:
        for c in lab.candidates:
            hit = placed.clashes(c)
            if hit and all(h.tier > lab.tier for h in hit):
                for h in hit:
                    placed.remove(h)
                    h.chosen = None
                    redo.append(h)
                put(lab, c)
                stuck.remove(lab)
                break
    for lab in sorted(redo, key=lambda l: (l.tier, len(l.candidates), l.anchor, l.id)):
        c = free(lab)
        if c:
            put(lab, c)
        else:
            stuck.append(lab)

    # Improve: move a label to a cheaper free position.
    for _ in range(2):
        moved = False
        for lab in sorted(placed.of.values(), key=lambda l: (l.tier, l.anchor, l.id)):
            for c in lab.candidates:
                if c.cost >= lab.chosen.cost - 1e-9:
                    break
                if not placed.clashes(c, skip=lab.id):
                    placed.remove(lab)
                    put(lab, c)
                    moved = True
                    break
        if not moved:
            break

    # Last resort, tier 1 only: the cheapest position that overlaps only tier 1 text.
    for lab in list(stuck):
        if lab.tier != MUST:
            continue
        for c in lab.candidates:
            hit = placed.clashes(c)
            if all(h.tier == MUST for h in hit):
                put(lab, c, overlap=True, over=hit)
                stuck.remove(lab)
                break
    for lab in stuck:
        lab.chosen = None
        lab.dropped = "no position" if not lab.candidates else "no room"
    return labels


def report(labels):
    """Counts by kind: placed, dropped, overlapping."""
    out = {}
    for lab in labels:
        r = out.setdefault(lab.kind, {"placed": 0, "dropped": 0, "overlap": 0})
        r["placed" if lab.placed else "dropped"] += 1
        r["overlap"] += lab.overlap
    return out


def total_cost(labels):
    return float(np.sum([l.chosen.cost for l in labels if l.placed]))
