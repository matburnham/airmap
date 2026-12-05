"""Things in the source data that the build does not fully understand (PLAN 5.6).

A new AIRAC cycle may bring a kind of airspace, a unit, a remark or a table row the
code has not seen. The build carries on (organiser, 2026-12-05: warn rather than
stop), but never silently: whatever can still be drawn is drawn, and every case is
collected here, printed at the end of the build, listed first in the build report and
printed on the sheet.

Parsers take an optional `issues` collector. Without one they raise, so that tests
and one-off use stay strict.
"""
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Issue:
    source: str    # "AIXM", "ENR 2.2", ...
    item: str      # which airspace, site, row
    problem: str   # what was not understood
    effect: str    # what the chart does about it


class Issues:
    def __init__(self):
        self.items = []

    def add(self, source, item, problem, effect):
        i = Issue(source, item.strip(), str(problem), effect)
        if i not in self.items:
            self.items.append(i)

    def as_dicts(self):
        return [asdict(i) for i in self.items]

    def __len__(self):
        return len(self.items)


def flag(issues, error, source, item, effect):
    """Record the problem, or raise it when there is nowhere to record it."""
    if issues is None:
        raise error
    issues.add(source, item, error, effect)


def line(i):
    return f"{i['source']}: {i['item']}: {i['problem']}. {i['effect']}"
