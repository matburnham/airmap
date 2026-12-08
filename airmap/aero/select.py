"""Which airspaces are drawn (PLAN 2.4, 5.6, 6.1, 6.2).

SELECTION maps (type, localType, activity) to a chart layer, or to None (not drawn,
with the reason). A combination that is not listed, a new kind of airspace in a later
AIRAC cycle, is drawn as UNCLASSIFIED and reported, so that nothing is dropped without
being looked at (airmap.issues).
Seeded from the 2026-11-26 file (every combination present is listed).
"""

import re

from airmap.issues import flag

CAS = "cas"            # controlled airspace: CTA, CTR, TMA (class letter, limits, banding)
ATZ = "atz"
TMZ = "tmz"
RMZ = "rmz"
PROHIBITED = "prohibited"
RESTRICTED = "restricted"
DANGER = "danger"
PARACHUTE = "parachute"
HANGGLIDING = "hang_glider"
UNCLASSIFIED = "unclassified"  # not in SELECTION: drawn conspicuously, with a warning

# (type, localType, activities joined by "|") -> (layer or None, reason)
SELECTION = {
    ("CTA", "", ""): (CAS, ""),
    ("CTR", "", ""): (CAS, ""),
    ("TMA", "", ""): (CAS, ""),
    ("RAS", "LFZ", "AD_TFC"): (CAS, "St Athan Local Flying Zone: class D from the surface"),
    ("RAS", "ATZ", "AD_TFC"): (ATZ, ""),
    ("OTHER:TMZ", "TMZ", ""): (TMZ, ""),
    ("RAS", "TMZ", ""): (TMZ, ""),
    ("RAS", "RMZ", ""): (RMZ, ""),
    ("P", "", ""): (PROHIBITED, ""),
    ("R", "", ""): (RESTRICTED, ""),
    ("D", "", ""): (DANGER, ""),
    ("D", "", "EXERCISE"): (DANGER, "Aberporth, West Wales: danger areas carrying an activity"),
    ("D_OTHER", "", "PARACHUTE"): (PARACHUTE, ""),
    ("D_OTHER", "", "HANGGLIDING"): (HANGGLIDING, ""),
    # Not drawn.
    ("R", "RPZ", ""): (None, "drone runway protection zone (trap 1)"),
    ("R", "FRZ", ""): (None, "drone flight restriction zone (trap 1)"),
    ("RAS", "FBZ", ""): (None, "drone flight restriction zone; no limits (trap 4)"),
    ("D_OTHER", "FBZ", "EXERCISE"): (None, "no limits (trap 4)"),
    ("RAS", "NPZ", ""): (None, "above FL245"),
    ("RAS", "FRA", ""): (None, "free route airspace, above FL195"),
    ("FIR", "", ""): (None, "flight information region"),
    ("UIR", "", ""): (None, "upper information region"),
    ("D_OTHER", "", "OTHER:KITE"): (None, "6.2 future: kite sites"),
    ("D_OTHER", "", "OTHER:ROCKET"): (None, "6.2 future: rocket sites"),
    ("D_OTHER", "", "HI_RADIO"): (None, "6.2 future: HIRTA"),
    ("D_OTHER", "", "GAS"): (None, "6.2 future: gas venting"),
    ("D_OTHER", "", "LASER"): (None, "6.2 future: laser sites"),
    ("D_OTHER", "", "SHOOTING"): (None, "6.2 future: small-arms ranges"),
    ("D_OTHER", "", "EXERCISE"): (None, "6.2 future: exercise areas"),
    ("D_OTHER", "", "MILOPS"): (None, "6.2 future: military operations areas"),
    ("D_OTHER", "", "RADIOSONDE"): (None, "6.2 future: radiosonde sites"),
    ("D_OTHER", "AIAA", "MILOPS"): (None, "6.2 future: AIAA"),
    ("D_OTHER", "ADVISORY RADIO AREAS", "MILOPS"): (None, "advisory radio area, above 5000 ft"),
    ("D_OTHER", "ATA", "MILOPS"): (None, "aerial tactics area, above 5000 ft"),
    ("D_OTHER", "TRA", "MILOPS"): (None, "temporary reserved area, FL195+"),
    ("D_OTHER", "TRAG", "MILOPS"): (None, "temporary reserved area (GAT)"),
    ("D_OTHER", "REFUEL", "MILOPS"): (None, "air-to-air refuelling area"),
    ("D_OTHER", "E3 ORBIT AREAS", "OTHER"): (None, "E3 orbit area (trap 4)"),
    ("D_OTHER", "E3 ORBIT LOBE AREAS", "OTHER"): (None, "E3 orbit lobe; no limits (trap 4)"),
    ("D_OTHER", "E7 OPERATING AREA", "OTHER"): (None, "E7 operating area"),
    ("D_OTHER", "FLARES AND ILLUMINANTS", "OTHER"): (None, "6.2 future"),
    ("D_OTHER", "MET RESEARCH AREA", "OTHER"): (None, "met research flights"),
    ("D_OTHER", "OFF-SHORE SAFETY AREAS", "OTHER"): (None, "offshore safety area"),
}

CHART_TOP_FT = 5000


class SelectionError(KeyError):
    pass


def layer(a, issues=None):
    """Chart layer for an Airspace, or None."""
    try:
        return SELECTION[a.key][0]
    except KeyError:
        flag(issues, SelectionError(f"unmapped airspace combination {a.key} ({a.name})"),
             "AIXM", a.name, "drawn as an unclassified area, if within the chart limit: KIND AND LIMITS MAY BE WRONG")
        return UNCLASSIFIED


MAX_FL = 660            # the highest flight level in the data, apart from 999 (UNL)
MIN_TOP_FT = 500        # the lowest top of a drawn airspace that is not above ground level


def _feet(l):
    return l.value * 100 if l.uom == "FL" else l.value


def limits_problem(a):
    """Text saying why the limits of an airspace do not make sense, or None (SAFETY_FIXES_2
    fix 3). A limit not understood at all (unit "?") is dealt with elsewhere."""
    for w, l in (("lower", a.lower), ("upper", a.upper)):
        if l is None:
            return f"no {w} limit"
    known = [(w, l) for w, l in (("lower", a.lower), ("upper", a.upper))
             if l is not None and l.uom != "?"]
    for w, l in known:
        if (l.uom == "FL" and l.ref != "STD") or (l.uom == "FT" and l.ref not in ("MSL", "SFC")):
            return f"{w} limit {l.value:g} {l.uom} with reference {l.ref}: unit and reference do not go together"
        if l.uom == "FL" and l.value > MAX_FL and l.value != 999:
            return f"{w} limit FL{l.value:g} is above FL{MAX_FL}"
        if l.uom not in ("FT", "FL"):
            return f"{w} limit in unit {l.uom}"
    lo, up = a.lower, a.upper
    if len(known) == 2:
        if _feet(lo) >= _feet(up):
            return f"base {_feet(lo):g} ft is at or above the top {_feet(up):g} ft"
    if up is not None and up.uom != "?" and _feet(up) < MIN_TOP_FT and up.ref != "SFC":
        return f"top {_feet(up):g} ft is under {MIN_TOP_FT} ft and not above ground level"
    if lo is not None and lo.uom == "FT" and lo.ref == "MSL" and 0 < lo.value < MIN_TOP_FT:
        return (f"base {lo.value:g} ft is above the surface and under {MIN_TOP_FT} ft: "
                "a flight level written in feet?")
    return None


def within_chart_limit(a, issues=None):
    """Legend rule (PLAN 2.4): shown if the base is at or below 5000 ft ALT; a base of
    FL55 is also shown unless a minimum altitude above 5000 ft applies. When in doubt
    (and warned) the airspace is shown."""
    lo = a.lower
    if lo is None or lo.uom == "?":
        flag(issues, SelectionError(f"{a.name}: drawn layer without a usable base"),
             "AIXM", a.name, "drawn: check whether it belongs on the chart")
        return True
    if lo.uom == "FT":
        return lo.value <= CHART_TOP_FT
    if lo.value < 55:
        return True
    if lo.value == 55:
        if a.minimum is not None and a.minimum.uom != "FT":
            flag(issues, SelectionError(f"{a.name}: minimum limit in {a.minimum.uom}, "
                                        "expected FT"),
                 "AIXM", a.name, "drawn: check the FL55 minimum altitude")
            return True
        return a.minimum is None or a.minimum.value <= CHART_TOP_FT
    return False


# Boundary style for P/R/D areas (PLAN 6.1): broken where the area is active only when
# notified by NOTAM; solid where it has published hours ("...; and as activated by
# NOTAM") or no activation statement (H24 or not stated). Reviewed exceptions by name.
NOTAM_OVERRIDES = {}


def see_above_h24(a):
    """ENR 5.1 'Hours: See above.' points back to the area's own remarks. For the
    Salisbury Plain areas (D123, D125, D126, D128) these hold an H24 normal limit
    ('Vertical Limit 3000 FT ALT H24'), so the area is always active and drawn solid.
    Returns None when the activation is not 'See above', else whether an H24 limit
    was found (False is an unresolved case, listed in the build report)."""
    if not any("see above" in t.lower() for t in a.activation):
        return None
    return any(re.search(r"\bH24\b", t) for _, t in a.notes)


def notam_only(a):
    if a.name in NOTAM_OVERRIDES:
        return NOTAM_OVERRIDES[a.name]
    text = " ".join(a.activation).lower()
    if "and as activated by notam" in text:
        return False
    return "activated by notam" in text or "published by notam" in text
