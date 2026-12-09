"""Things in the source data that the build does not fully understand (PLAN 5.6).

A new AIRAC cycle may bring a kind of airspace, a unit, a remark or a table row the
code has not seen. The build carries on (organiser, 2026-12-05: warn rather than
stop), but never silently: whatever can still be drawn is drawn, and every case is
collected here, printed at the end of the build, listed first in the build report and
printed on the sheet.

Alarm words are written in capitals in an effect (ALARMS, WRONG); lower-case text never
counts, so "may be wrong" is a note and "MAY BE WRONG" is an alarm.

Parsers take an optional `issues` collector. Without one they raise, so that tests
and one-off use stay strict.
"""
import math
import re
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Issue:
    source: str    # "AIXM", "ENR 2.2", ...
    item: str      # which airspace, site, row
    problem: str   # what was not understood
    effect: str    # what the chart does about it
    bbox: tuple = None   # (west, south, east, north), lon/lat; None: concerns every sheet


ALARMS = ("NOT DRAWN", "NOT PRINTED", "MAY BE MISSING", "MAY BE HIDDEN", "HARD TO READ")


def _wrong(effect):
    return re.search(r"\bWRONG\b", effect) is not None


def incomplete(effect):
    """True when the effect carries an alarm word (something is missing, hidden, hard to
    read or wrong): the one rule for "INCOMPLETE SHEET" on a sheet and "INCOMPLETE MAP"
    in the viewer."""
    return any(w in effect for w in ALARMS) or _wrong(effect)


def severity(effect):
    """3: something is missing or not printed, 2: something is wrong, 1: the rest."""
    if "NOT DRAWN" in effect or "NOT PRINTED" in effect:
        return 3
    return 2 if _wrong(effect) else 1


def _union(a, b):
    if a is None or b is None:
        return None
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


def _text(item, problem):
    """The problem as one line: without the quotes a KeyError adds, and without the
    item's name where the message begins with it (the warning says the item first)."""
    text = problem.args[0] if isinstance(problem, KeyError) and problem.args else str(problem)
    text = str(text)
    return text[len(item) + 2:] if text.startswith(f"{item.strip()}: ") else text


class Issues:
    """The build's warnings: one per item and source. A second problem with the same
    item joins the first: problems joined, and every effect that carries an alarm, the most
    serious first (a MATZ with a stub not drawn may also be in the wrong place). Effects
    without an alarm are shown only when none has one."""

    def __init__(self):
        self.items = []
        self._seen = []     # per item: the base name, the keys of the items joined, the effects

    def add(self, source, item, problem, effect, bbox=None, key=None):
        """key: what makes this a separate item of the same name ("(n items)" counts distinct
        keys). By default the place: unnamed obstacles at separate places are separate items."""
        item, problem = item.strip(), _text(item, problem)
        key = bbox if key is None else key
        bbox = tuple(bbox) if bbox is not None else None
        for n, old in enumerate(self.items):
            base, keys, effects = self._seen[n]
            if (old.source, base) != (source, item):
                continue
            keys.add(key)
            problems = old.problem.split("; ")
            if problem not in problems:
                problems.append(problem)
            if effect not in effects:
                effects.append(effect)
            alarms = sorted((e for e in effects if incomplete(e)), key=severity, reverse=True)
            shown = f"{item} ({len(keys)} items)" if len(keys) > 1 else item
            self.items[n] = Issue(source, shown, "; ".join(problems), "; ".join(alarms or effects),
                                  _union(old.bbox, bbox))
            return
        self.items.append(Issue(source, item, problem, effect, bbox))
        self._seen.append((item, {key}, [effect]))

    def as_dicts(self):
        return [asdict(i) for i in self.items]

    def summarised(self, limit=20):
        """as_dicts, with more than `limit` items of one source that share a problem and an effect
        (a flag wrong in every row) made one line, "<n> <source> items", placed at the union of
        their places. For `report.md`; a sheet merges only what concerns it (`summarise`)."""
        return summarise(self.as_dicts(), limit, names=0)

    def __len__(self):
        return len(self.items)


def summarise(dicts, limit=20, names=10):
    """`dicts` (as_dicts), with more than `limit` of one source that share a problem and an effect
    made one line: "<n> <source> items: <name>, <name>, … and <k> more" (the first `names`
    distinct names; none if names is 0), placed at the union of their places, and carrying "n".
    Problems that differ (each naming its own height or distance) stay apart."""
    groups = {}
    for i in dicts:
        groups.setdefault((i["source"], i["problem"], i["effect"]), []).append(i)
    out, done = [], set()
    for i in dicts:
        key = (i["source"], i["problem"], i["effect"])
        if len(groups[key]) <= limit:
            out.append(i)
        elif key not in done:
            done.add(key)
            rows = groups[key]
            box = rows[0]["bbox"]
            for j in rows[1:]:
                box = _union(box, j["bbox"])
            n = sum(j.get("n", 1) for j in rows)
            item = f"{n} {i['source']} items"
            if names:
                seen = list(dict.fromkeys(j["item"] for j in rows))
                item += ": " + ", ".join(seen[:names]) + (
                    f" and {len(seen) - names} more" if len(seen) > names else "")
            out.append({"source": i["source"], "item": item, "problem": i["problem"],
                        "effect": i["effect"], "bbox": box, "n": n})
    return out


def count(dicts):
    """How many items the warnings are of: a merged line counts as the items it holds."""
    return sum(i.get("n", 1) for i in dicts)


class Pending:
    """Collects problems unmerged, for one item whose place or relevance is not yet
    known (an airspace that may turn out never to be drawn)."""

    def __init__(self):
        self.items = []

    def add(self, source, item, problem, effect, bbox=None, key=None):
        self.items.append(Issue(source, item.strip(), _text(item, problem), effect, bbox))   # one release, one key

    def __len__(self):
        return len(self.items)

    def release(self, issues, bbox=None):
        """Record every problem in `issues`, placed at bbox."""
        key = object()       # the problems of one release are of one item
        for i in self.items:
            issues.add(i.source, i.item, i.problem, i.effect, i.bbox or bbox, key=key)


def flag(issues, error, source, item, effect, bbox=None, key=None):
    """Record the problem, or raise it when there is nowhere to record it. bbox: where
    on the map it matters (west, south, east, north), or None for every sheet. key: what makes
    this a separate item of the same name (default: the place); problems of one VRP or MATZ
    found at different places pass one key, so that they are one item, not "(2 items)"."""
    if issues is None:
        raise error
    issues.add(source, item, error, effect, bbox, key=key)


def around(lon, lat, km):
    """Bounds of a square of half-width `km` about a position."""
    dlat = km / 111.0
    dlon = dlat / max(0.2, math.cos(math.radians(lat)))
    return (lon - dlon, lat - dlat, lon + dlon, lat + dlat)


def line(i):
    return f"{i['source']}: {i['item']}: {i['problem']}. {i['effect']}"
