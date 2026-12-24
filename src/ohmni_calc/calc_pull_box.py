"""Pull box: how big the box has to be for a straight, angle, or U pull of 4 AWG and larger.

The box is worked in plan, north at the top. Length runs west to east, width north to south. Pipes on the
west and east walls are counted and measured from the north wall; pipes on the north and south walls from
the west wall. Which pipe carries the same wires as which (the pairs) decides the spacing between openings.
When the pairs are not given, the box passes only if it works for every way the pipes could pair up, fails
only if it works for none, and is MARGINAL in between with the question that settles it."""
from __future__ import annotations

import itertools
import math
import re
import textwrap
from fractions import Fraction

from . import svg, tables
from .core import Result, fmt, inches, need, register, yes_no, article

EXAMPLE = {
    "pull": "angle",
    "walls": {
        "west": [{"trade_size": "3", "count": 2}],
        "north": [{"trade_size": "3", "count": 2}],
    },
    "pairs": [["west 1", "north 1"], ["west 2", "north 2"]],
    "box_length_in": 24,
    "box_width_in": 24,
}

TALK = [
    "Is it a straight pull, an angle pull, or a U pull? I check that against the walls the pipes are on.",
    "Which walls do the pipes come in on: north, south, east, west? Looking down at the box with north at the top.",
    "On each wall, the pipe trade sizes in inches and how many of each, in order. On the north and south walls "
    "go west to east. On the west and east walls go north to south.",
    "Are the pipes on a wall in one row or stacked in more than one row?",
    "On a straight pull: are any of the wires spliced in the box, or do they all pull straight through? "
    "Yes, no, or some.",
    "Which pipes carry the same wires? Like west 1 with north 2. If you don't know yet, I size it for every way "
    "they could pair up.",
    "Do you already have a box? What are its inside length (west to east) and width (north to south), in inches?",
    "If the knockouts are already punched, where is each pipe's center? On the west and east walls measure from "
    "the north wall; on the north and south walls measure from the west wall.",
]

tables.TABLES.setdefault("pull_box_rule", {
    "basis": "rule",
    "believed_to_match": "314.28(A), for raceways with conductors 4 AWG or larger: straight pull 8 x largest trade "
                         "size; angle or U pull, and any box where splices are made, 6 x largest + sum of others in "
                         "the row on the same wall; 6 x the larger trade size between entries of the same conductor. "
                         "Not worked here: the exception for an entry opposite a removable cover, and listed smaller "
                         "boxes under 314.28(A)(3)",
    "values": {"straight pull multiplier": 8, "angle or U pull multiplier": 6, "same conductor entry multiplier": 6},
})

CLEAR = 1.5   # the pack's own figure for locknut and bushing room between pipe edges, and from a pipe to a wall


def _mults():
    """The three multipliers, read from the rule table every run."""
    v = tables.TABLES["pull_box_rule"]["values"]
    return (float(v["straight pull multiplier"]), float(v["angle or U pull multiplier"]),
            float(v["same conductor entry multiplier"]))


WALLS = ("north", "south", "east", "west")
OPPOSITE = {"north": "south", "south": "north", "east": "west", "west": "east"}
INWARD = {"west": (1, 0), "east": (-1, 0), "north": (0, 1), "south": (0, -1)}
FROM = {"west": "north", "east": "north", "north": "west", "south": "west"}   # the wall positions are measured from
WALL_WORDS = {"n": "north", "s": "south", "e": "east", "w": "west"}


def trade_num(ts: str) -> float:
    """'2-1/2' -> 2.5, '3' -> 3.0, '1/2' -> 0.5."""
    s = str(ts).strip().replace('"', "")
    if "-" in s:
        whole, frac = s.split("-", 1)
        return float(whole) + float(Fraction(frac))
    return float(Fraction(s))


def _num(inputs, key, default, hint="", **rng):
    """need() with a range; the default when an optional input was left off."""
    if inputs.get(key) in (None, ""):
        return default
    try:
        return need(inputs, key, float, **rng)
    except ValueError as exc:
        raise ValueError(f"{exc} {hint}".strip())


def _od(ts: str) -> float:
    v = tables.lookup("conduit_od_in", ts, "RMC")
    if v is None:
        raise ValueError(f"No outside diameter for {ts} inch in the table.")
    return float(v)


def _wall_name(w) -> str:
    s = " ".join(str(w).strip().lower().replace("_", " ").replace("-", " ").split())
    for tail in (" wall", " side"):
        if s.endswith(tail):
            s = s[: -len(tail)].strip()
    s = WALL_WORDS.get(s, s)
    if s not in WALLS:
        raise ValueError(f"Wall '{w}' should be north, south, east, or west.")
    return s


def _groups(walls_in):
    """{wall: [(trade size, count, row, positions or None), ...]} with every number read through need()."""
    if not hasattr(walls_in, "items"):
        raise ValueError("Input 'walls' should name each wall with its pipes, like {\"west\": [{\"trade_size\": \"3\", "
                         "\"count\": 2}]}. Ask the user.")
    out, rows_said, seen = {}, False, {}
    for w, groups in walls_in.items():
        wl = _wall_name(w)
        if wl in seen:
            raise ValueError(f"The walls input names the {wl} wall twice ('{seen[wl]}' and '{w}'). Nothing was sized. "
                             f"Put every pipe on the {wl} wall under one name, in order along the wall, and ask the "
                             "user if the order is not clear.")
        seen[wl] = w
        if groups in (None, "", []):
            continue
        if not isinstance(groups, list):
            groups = [groups]
        rows = []
        for i, g in enumerate(groups):
            if not hasattr(g, "get"):
                raise ValueError(f"The {wl} wall row {i + 1} is not shaped like a pipe row: {g!r}. Each row is a trade "
                                 "size and a count, like {\"trade_size\": \"3\", \"count\": 2}. Ask the user.")
            ts = need(g, "trade_size", str)
            count = need(g, "count", int, minimum=0, maximum=40)
            rows_said = rows_said or g.get("row") not in (None, "")
            row = need(g, "row", int, 1, minimum=1, maximum=10)
            if count == 0:
                raise ValueError(f"The {wl} wall has a row of {ts} inch pipe with a count of 0. A wall with no pipe on "
                                 f"it is left out. Ask how many pipes really come in on the {wl} wall.")
            pos = None
            raw = g.get("positions_in")
            if raw not in (None, "", []):
                raw = raw if isinstance(raw, list) else [raw]
                if len(raw) != count:
                    raise ValueError(f"The {wl} wall row of {count} x {ts} inch has {len(raw)} measured centers in "
                                     f"positions_in. Give one center for each pipe, measured from the {FROM[wl]} wall, "
                                     "or leave positions_in off.")
                pos = [need({"positions_in": v}, "positions_in", float, minimum=0.25, maximum=240) for v in raw]
            rows.append((ts, count, row, pos))
        out[wl] = rows
    return out, rows_said


def _pull_from_walls(walls) -> str:
    """What the walls say: one wall is a U pull, two opposite walls a straight pull, two side by side an angle
    pull, three or four walls an angle pull with a straight run across."""
    ws = list(walls)
    if len(ws) == 1:
        return "u"
    if len(ws) == 2:
        return "straight" if OPPOSITE[ws[0]] == ws[1] else "angle"
    return "angle"


def _pull_kind(said):
    """(straight, angle, u, or None for a splice box, spliced?) from however the user said it."""
    word = str(said).strip().lower()
    for ch in "-_.":
        word = word.replace(ch, " ")
    word = " ".join(word.split())
    for tail in (" pull", " box"):
        if word.endswith(tail):
            word = word[: -len(tail)].strip()
    if word.endswith("pull") and word != "pull":
        word = word[: -len("pull")].strip()
    if word in ("splice", "splices", "spliced", "splicing"):
        return None, True
    if word in ("straight", "angle", "u"):
        return word, False
    raise ValueError(f"Input 'pull' is {said!r}. It takes straight, angle, U, or splice, with or without the word "
                     "pull. Ask the user which pull it is.")


def _splices(inputs, needed: bool, forced: bool):
    """yes, no, or some. Must-have on a straight run; 'splice' as the pull kind means yes."""
    raw = inputs.get("splices")
    if raw in (None, ""):
        if forced:
            return "yes"
        if needed:
            raise ValueError("Missing input: splices. Ask: are any of the wires spliced in this box, or do they all "
                             "pull straight through? Yes, no, or some. Spliced wires put the box on the 6 times rule. "
                             "Do not guess.")
        return None
    word = " ".join(str(raw).strip().lower().split()) if isinstance(raw, str) else None
    if word in ("some", "partly", "part", "mixed", "a few", "some of them", "some spliced"):
        val = "some"
    elif word in ("not sure", "unsure", "unknown", "don't know", "dont know", "do not know", "maybe", "not known",
                  "not yet", "undecided"):
        val = "unsure"
    else:
        try:
            val = "yes" if yes_no(raw, "splices") else "no"
        except ValueError:
            raise ValueError(f"Input 'splices' is {raw!r}. It takes yes, no, some (some spliced, some through), or "
                             "not sure. Ask the user.")
    if forced and val == "no":
        raise ValueError("You called it a splice box, and splices says no. Ask the user whether any wires are spliced "
                         "in the box.")
    return val


_ENTRY_RE = re.compile(r"\b(north|south|east|west|n|s|e|w)\s*(?:wall|side)?\s*(?:pipe)?\s*(?:no\.?|number)?\s*[-#]?\s*(\d+)\b")


def _entry_refs(text: str) -> list:
    return [(_wall_name(m.group(1)), int(m.group(2))) for m in _ENTRY_RE.finditer(str(text).lower())]


def _pairs(raw, entries_by_wall, m_same):
    """The pairs the user gave, as [(entry, entry, gap, kind)]. Every pipe has to be in at least one pair."""
    if not isinstance(raw, list) or not raw:
        raise ValueError("Input 'pairs' is a list of the pipes that carry the same wires, like "
                         "[[\"west 1\", \"north 1\"], [\"west 2\", \"north 2\"]]. Ask the user, or leave it off.")
    out, seen = [], set()
    for item in raw:
        if isinstance(item, list) and len(item) == 2:
            refs = [r for x in item for r in _entry_refs(x)]
            ok = all(len(_entry_refs(x)) == 1 for x in item)
        else:
            refs = _entry_refs(item) if isinstance(item, str) else []
            ok = len(refs) == 2
        if not ok or len(refs) != 2:
            raise ValueError(f"The pair {item!r} does not name two pipes. Name each pipe by its wall and its number "
                             "along that wall, like [\"west 1\", \"north 2\"]. Ask the user.")
        ents = []
        for wall, k in refs:
            es = entries_by_wall.get(wall, [])
            if not 1 <= k <= len(es):
                raise ValueError(f"The pair {item!r} names {wall} {k}, but the {wall} wall has "
                                 f"{len(es) if es else 'no'} pipe{'' if len(es) == 1 else 's'}. Read the pairs back "
                                 "and ask the user.")
            ents.append(es[k - 1])
        a, b = ents
        if a is b:
            raise ValueError(f"The pair {item!r} names the same pipe twice. Ask which other pipe its wires go to.")
        key = tuple(sorted((a["id"], b["id"])))
        if key in seen:
            continue
        seen.add(key)
        out.append(_pair(a, b, m_same))
    named = {e["id"] for p in out for e in p[:2]}
    left = [e["id"] for es in entries_by_wall.values() for e in es if e["id"] not in named]
    if left:
        raise ValueError(f"These pipes are in no pair: {', '.join(left)}. Every pipe's wires go to some other pipe. "
                         "Ask the user where they go.")
    return out


def _pair(a, b, m_same):
    kind = "u" if a["wall"] == b["wall"] else "straight" if OPPOSITE[a["wall"]] == b["wall"] else "angle"
    if kind == "u" and a["k"] > b["k"]:
        a, b = b, a
    return (a, b, m_same * max(a["tn"], b["tn"]), kind)


def _say_pairs(sc) -> str:
    return ", ".join(f"{a['id']} with {b['id']}" for a, b, _, _ in sc)


def _matchings(items):
    if not items:
        yield []
        return
    first = items[0]
    for i in range(1, len(items)):
        for m in _matchings(items[1:i] + items[i + 1:]):
            yield [(first, items[i])] + m


# ---------------------------------------------------------------- layout engine
# Each wall is a line. A pipe's position is its center, measured along the wall from its reference end.
# Constraints are differences between positions, solved exactly as a longest path (Bellman-Ford).

def _solve(n, cons):
    """Smallest positions meeting every constraint, or None. cons: ('lo', i, v) p_i >= v; ('hi', i, v) p_i <= v;
    ('sep', i, j, v) p_j - p_i >= v."""
    neg = -1e18
    d = [neg] * n + [0.0]
    edges = []
    for con in cons:
        if con[0] == "lo":
            edges.append((n, con[1], con[2]))
        elif con[0] == "hi":
            edges.append((con[1], n, -con[2]))
        else:
            edges.append((con[1], con[2], con[3]))
    for _ in range(n + 2):
        changed = False
        for u, v, w in edges:
            if d[u] > neg / 2 and d[u] + w > d[v] + 1e-9:
                d[v] = d[u] + w
                changed = True
        if not changed:
            break
    else:
        return None
    if d[n] > 1e-9:
        return None
    return d[:n]


def _solve_max(n, cons, S):
    """Largest positions meeting every constraint, or None, by solving the wall seen from its far end."""
    mc = []
    for con in cons:
        if con[0] == "lo":
            mc.append(("hi", con[1], S - con[2]))
        elif con[0] == "hi":
            mc.append(("lo", con[1], S - con[2]))
        else:
            mc.append(("sep", con[2], con[1], con[3]))
    q = _solve(n, mc)
    return None if q is None else [S - x for x in q]


def _end(wall, toward):
    """Which end of `wall` touches the corner it shares with `toward`."""
    return "start" if toward in ("north", "west") else "far"


class _Box:
    """The entries in one box of a given size, with a given clear space, ready to test a pairing."""

    def __init__(self, by_wall, L, W, c, row_sp=None):
        self.by_wall, self.c, self.row_sp, self.rows_doubt = by_wall, c, row_sp, False
        self.S = {"west": W, "east": W, "north": L, "south": L}
        self.L, self.W = L, W
        self.base = {}
        self.stacked = []
        for w, es in by_wall.items():
            S, cons = self.S[w], []
            for e in es:
                cons += [("lo", e["k"], e["r"] + c), ("hi", e["k"], S - c - e["r"])]
                if e["fix"] is not None:
                    cons += [("lo", e["k"], e["fix"]), ("hi", e["k"], e["fix"])]
            rows = {}
            for e in es:
                rows.setdefault(e["row"], []).append(e)
            for row in rows.values():
                for p, q in zip(row, row[1:]):
                    cons.append(("sep", p["k"], q["k"], p["r"] + q["r"] + c))
            if len(rows) > 1 and row_sp is not None:
                # Physical clearance applies even to openings serving different pulls.
                self.stacked.extend((a, b, c, "u") for a, b in itertools.combinations(es, 2)
                                    if a["row"] != b["row"])
            self.base[w] = cons

    def near(self, e, end, p):
        return p - e["r"] if end == "start" else self.S[e["wall"]] - p - e["r"]

    def bound(self, e, end, g):
        g = round(g, 6)
        return ("lo", e["k"], g + e["r"]) if end == "start" else ("hi", e["k"], round(self.S[e["wall"]] - g - e["r"], 6))

    def room(self):
        """True when every wall's pipes fit in order with the clear space, ignoring pairs."""
        return all(_solve(len(self.by_wall[w]), self.base[w]) is not None for w in self.by_wall)

    def spread(self):
        """Pipes spread out on each wall with no pairs: halfway between packed one way and packed the other."""
        out = {}
        for w, es in self.by_wall.items():
            lo = _solve(len(es), self.base[w])
            hi = _solve_max(len(es), self.base[w], self.S[w])
            if lo is None or hi is None:
                return None
            for e in es:
                out[e["id"]] = (lo[e["k"]] + hi[e["k"]]) / 2
        return out

    def effective(self, a, b, gap, kind):
        """(gap to hold in plan, doubtful?) for one pair. Pipes in different rows sit at different heights: with
        the row spacing given, the height between them counts; without it, the plan gap is held, which can only
        under-count the room, so a pass in plan is a pass and a miss in plan is a doubt, never a failure."""
        if kind == "straight" or a["row"] == b["row"]:
            return gap, False
        if self.row_sp is None:
            return gap, True
        dy = abs(a["row"] - b["row"]) * self.row_sp
        if kind == "u":
            cneed = math.sqrt(max((gap + a["r"] + b["r"]) ** 2 - dy * dy, 0.0))
            return (cneed - a["r"] - b["r"] if cneed > 1e-9 else None), False
        g = math.sqrt(max(gap * gap - max(dy - a["r"] - b["r"], 0.0) ** 2, 0.0))
        return (g if g > 1e-9 else None), False

    def test(self, sc, budget=None):
        """('yes', positions), ('no', None) when no layout can work, or ('unknown', None)."""
        sc = [*sc, *self.stacked]
        budget = [3000]
        exact = {w: list(self.base[w]) for w in self.by_wall}
        free_angle, cross_u, doubtful, missed = [], [], False, False
        for a, b, gap0, kind in sc:
            gap, doubt = self.effective(a, b, gap0, kind)
            if gap is None:
                continue
            doubtful = doubtful or doubt
            if kind == "straight":
                across = self.L if a["wall"] in ("west", "east") else self.W
                if across + 1e-9 < gap:
                    return "no", None
                continue
            if kind == "u":
                if a["fix"] is not None and b["fix"] is not None:
                    if abs(b["fix"] - a["fix"]) - a["r"] - b["r"] + 1e-9 < gap:
                        if not doubt:
                            return "no", None
                        missed = True
                elif a["row"] == b["row"]:
                    exact[a["wall"]].append(("sep", a["k"], b["k"], a["r"] + b["r"] + gap))
                else:
                    cross_u.append((a, b, gap, doubt))
                continue
            ea, eb = _end(a["wall"], b["wall"]), _end(b["wall"], a["wall"])
            if a["fix"] is not None and b["fix"] is not None:
                if math.hypot(self.near(a, ea, a["fix"]), self.near(b, eb, b["fix"])) + 1e-9 < gap:
                    if not doubt:
                        return "no", None
                    missed = True
            elif (a["fix"] is not None or b["fix"] is not None) and not doubt:
                f, fe, o, oe = (a, ea, b, eb) if a["fix"] is not None else (b, eb, a, ea)
                df = max(self.near(f, fe, f["fix"]), 0.0)
                if df < gap:
                    exact[o["wall"]].append(self.bound(o, oe, math.sqrt(gap * gap - df * df)))
            else:
                free_angle.append((a, ea, b, eb, gap, doubt))
        ext = {}
        for w, es in self.by_wall.items():
            lo = _solve(len(es), exact[w])
            if lo is None:
                return "no", None
            ext[w] = (lo, _solve_max(len(es), exact[w], self.S[w]))
        for a, ea, b, eb, gap, doubt in free_angle:
            def far_near(e, end):
                lo, hi = ext[e["wall"]]
                return (hi[e["k"]] - e["r"]) if end == "start" else (self.S[e["wall"]] - lo[e["k"]] - e["r"])
            if math.hypot(far_near(a, ea), far_near(b, eb)) + 1e-9 < gap:
                if not doubt:
                    return "no", None
                missed = True
        for a, b, gap, doubt in cross_u:
            lo, hi = ext[a["wall"]]
            best = max(hi[b["k"]] - lo[a["k"]], hi[a["k"]] - lo[b["k"]]) - a["r"] - b["r"]
            if best + 1e-9 < gap:
                if not doubt:
                    return "no", None
                missed = True

        def unsure():
            if doubtful:
                self.rows_doubt = True
            return "unknown", None
        if missed:
            return unsure()
        # a layout that works: cross-row U pairs in the listed order, each free angle pair split at an angle
        static = {w: exact[w] + [("sep", a["k"], b["k"], a["r"] + b["r"] + gap) for a, b, gap, _ in cross_u
                                 if a["wall"] == w] for w in self.by_wall}
        for w, es in self.by_wall.items():
            if _solve(len(es), static[w]) is None:
                return unsure()
        k = len(free_angle)
        angles = ([45, 0, 90, 30, 60, 22.5, 67.5, 15, 75] if k <= 3 else [45, 0, 90, 30, 60] if k <= 6
                  else [45, 0, 90])
        memo, extras = {}, {w: () for w in self.by_wall}

        def ok(w, extra):
            key = (w, extra)
            if key not in memo:
                budget[0] -= 1
                memo[key] = _solve(len(self.by_wall[w]), static[w] + list(extra)) is not None
            return memo[key]

        def rec(i):
            if budget[0] <= 0:
                return False
            if i == k:
                return True
            a, ea, b, eb, gap, _ = free_angle[i]
            wa, wb = a["wall"], b["wall"]
            for th in angles:
                ga, gb = gap * math.cos(math.radians(th)), gap * math.sin(math.radians(th))
                olda, oldb = extras[wa], extras[wb]
                extras[wa] = olda + ((self.bound(a, ea, ga),) if ga > 1e-6 else ())
                extras[wb] = oldb + ((self.bound(b, eb, gb),) if gb > 1e-6 else ())
                if ok(wa, extras[wa]) and ok(wb, extras[wb]) and rec(i + 1):
                    return True
                extras[wa], extras[wb] = olda, oldb
            return False

        if not rec(0):
            return unsure()
        pos = {}
        for w, es in self.by_wall.items():
            cons = static[w] + list(extras[w])
            lo, hi = _solve(len(es), cons), _solve_max(len(es), cons, self.S[w])
            for e in es:
                pos[e["id"]] = (lo[e["k"]] + hi[e["k"]]) / 2
            for e in es:
                if e["fix"] is not None:
                    pos[e["id"]] = e["fix"]
        if not self.holds(sc, pos):
            return unsure()
        return "yes", self.tape_marks(sc, pos)

    def tape_marks(self, sc, pos):
        """Only give rounded marks that still satisfy wall and pair spacing."""
        free = [e["id"] for es in self.by_wall.values() for e in es if e["fix"] is None]
        choices = []
        for key in free:
            x = 16 * pos[key]
            neighbors = {math.floor(x), math.ceil(x)}
            choices.append(sorted(neighbors, key=lambda n: (abs(n - x), n)))
        for marks in itertools.islice(itertools.product(*choices), 64):
            test = {**pos, **{key: mark / 16 for key, mark in zip(free, marks)}}
            if not self.holds(sc, test):
                continue
            for wall, entries in self.by_wall.items():
                constraints = list(self.base[wall])
                for entry in entries:
                    x = test[entry["id"]]
                    constraints.extend([("lo", entry["k"], x), ("hi", entry["k"], x)])
                if _solve(len(entries), constraints) is None:
                    break
            else:
                return test
        # A mathematically feasible layout can have no sixteenth-inch solution.
        return pos

    def holds(self, sc, pos):
        for a, b, gap0, kind in sc:
            gap, _ = self.effective(a, b, gap0, kind)
            if kind == "straight" or gap is None:
                continue
            pa, pb = pos[a["id"]], pos[b["id"]]
            if kind == "u":
                d = abs(pb - pa) - a["r"] - b["r"]
            else:
                d = math.hypot(self.near(a, _end(a["wall"], b["wall"]), pa),
                               self.near(b, _end(b["wall"], a["wall"]), pb))
            if d + 1e-6 < gap:
                return False
        return True


@register("pull-box", "How big a pull box has to be for a straight, angle, or U pull.", EXAMPLE, TALK)
def pull_box(inputs: dict) -> Result:
    pull, splice_word = _pull_kind(need(inputs, "pull", str))
    walls, rows_said = _groups(inputs.get("walls") or {})
    if not walls:
        raise ValueError("Missing input: walls. Ask which walls the pipes come in on and their sizes. Do not guess.")
    said = _pull_from_walls(walls)
    if pull is None:
        pull = said
    if said != pull:
        where = " and ".join(walls)
        what = {"u": "a U pull, in and out the same wall", "straight": "a straight pull, wall to the opposite wall",
                "angle": "an angle pull" + (" with a straight run across" if len(walls) > 2 else "")}[said]
        raise ValueError(f"You called it {'a U' if pull == 'u' else 'an angle' if pull == 'angle' else 'a straight'} "
                         f"pull, but the pipes are on the {where} wall{'s' if len(walls) > 1 else ''}. That is "
                         f"{what}. The walls decide the rule, so nothing was sized. Ask the user which walls the "
                         "pipes really come in on.")
    m_str, m_ang, m_same = _mults()

    # every pipe, numbered along its wall in plan order
    by_wall = {}
    for w, groups in walls.items():
        es = []
        for ts, count, row, pos in groups:
            for i in range(count):
                od = _od(ts)
                es.append({"id": f"{w} {len(es) + 1}", "wall": w, "k": len(es), "ts": str(ts), "tn": trade_num(ts),
                           "od": od, "r": od / 2, "row": row, "fix": pos[i] if pos else None})
        by_wall[w] = es
    entries = [e for es in by_wall.values() for e in es]
    any_fixed = any(e["fix"] is not None for e in entries)

    pairs_raw = inputs.get("pairs")
    given = _pairs(pairs_raw, by_wall, m_same) if pairs_raw not in (None, "", []) else None
    straight_known = (pull == "straight" and len(walls) == 2) or bool(given and any(p[3] == "straight" for p in given))
    splices = _splices(inputs, straight_known, splice_word)

    typed_clear = _num(inputs, "clear_between_in", None, minimum=0.25, maximum=12)
    row_sp = _num(inputs, "row_spacing_in", None, minimum=0.5, maximum=48,
                  hint="It is the distance between rows, center to center, in inches.")
    made = []

    def Box(bw, L, W, c):
        b = _Box(bw, L, W, c, row_sp)
        made.append(b)
        return b
    c_pass = max(typed_clear, CLEAR) if typed_clear is not None else CLEAR
    c_fail = typed_clear if typed_clear is not None else CLEAR
    dims = ("Give the inside dimension in inches. If the user gave feet, pass it with the unit, like '3 ft' or "
            "'2 ft 6', and it reads as inches.")
    box_L = _num(inputs, "box_length_in", None, minimum=4, maximum=240, hint=dims)
    box_W = _num(inputs, "box_width_in", None, minimum=4, maximum=240, hint=dims)
    checking = box_L is not None or box_W is not None
    if any_fixed and (box_L is None or box_W is None):
        raise ValueError("Measured knockout centers (positions_in) need the box's inside length and width too. Ask "
                         "for both.")
    if any_fixed:
        for e in entries:
            S = box_W if e["wall"] in ("west", "east") else box_L
            if e["fix"] is not None and not (e["r"] <= e["fix"] <= S - e["r"]):
                raise ValueError(f"{e['id']} is measured at {fmt(e['fix'])} in from the {FROM[e['wall']]} wall, which "
                                 f"puts {article(str(e['ts']))} inch pipe past the end of {article(fmt(S))} in wall. Read the "
                                 "measurement back and ask.")

    r = Result("pull-box", "Pull box size", inputs, {})
    r.use_table("conduit_od_in")
    r.use_table("pull_box_rule")
    flags = []   # (state, short words) for every FAIL and MARGINAL, so the picture can show each one

    if not rows_said and any(len(es) > 1 for es in by_wall.values()):
        r.step("Rows", "not given", "all the pipes on a wall taken as one row (the bigger answer)", "1 row")
    if splices is not None:
        r.step("Splices in the box", "spliced wires put the box on the 6 times rule (believed 314.28(A)(2))",
               {"yes": "yes, every wire spliced", "no": "no, every wire pulls straight through",
                "some": "some spliced, some through: both rules",
                "unsure": "not known yet: both ways worked"}[splices]
               + (" (you called it a splice box)" if splice_word else ""),
               {"yes": "6 times rule", "no": "8 times rule", "some": "both rules, larger governs",
                "unsure": "passes only at the larger, fails only under the smaller"}[splices]
               if straight_known else ("no change: an angle or U pull is on the 6 times rule already"
                                       if len(walls) <= 2 or given is not None else
                                       "no change: with the pairs not given, both rules are worked already"))

    # ---- the code distances, each axis. hi: what passes whatever the pairs are; lo: under this it fails every way.
    def row_rule(w, es, label):
        # every raceway in a row that holds a turned or spliced entry counts, straight ones too (believed 314.28(A)(2))
        in_rows = {e["row"] for e in es}
        rows = {}
        for e in by_wall[w]:
            if e["row"] in in_rows:
                rows.setdefault(e["row"], []).append(e["tn"])
        best = 0.0
        for row, nums in sorted(rows.items()):
            nums = sorted(nums, reverse=True)
            req = m_ang * nums[0] + sum(nums[1:])
            r.step(f"{label}: {w} wall entries to the {OPPOSITE[w]} wall" + (f", row {row}" if len(rows) > 1 else ""),
                   f"{fmt(m_ang)} x largest trade size + every other trade size in the same row, straight ones too",
                   f"{fmt(m_ang)} x {fmt(nums[0])}" + "".join(f" + {fmt(o)}" for o in nums[1:]), f"{fmt(req)} in")
            best = max(best, req)
        return best

    def straight_rule(wa, wb, es, label):
        big = max(e["tn"] for e in es)
        need_len = m_str * big
        r.step(f"{label}: {wa} wall to {wb} wall", f"{fmt(m_str)} x the largest trade size running straight across",
               f"{fmt(m_str)} x {fmt(big)}", f"{fmt(need_len)} in")
        return need_len

    code, code_why = {}, {}
    for axis, (wa, wb) in (("x", ("west", "east")), ("y", ("north", "south"))):
        here = [w for w in (wa, wb) if w in by_wall]
        if not here:
            code[axis] = None
            continue
        hi = lo = 0.0
        if given is not None or pull == "straight":
            # turned pipes always take the angle rule; pipes that run straight across take the 8 times rule unless
            # their wires are spliced, which puts them on the angle rule too
            ang, stra = {w: [] for w in here}, []
            for a, b, gap, kind in (given if given is not None else
                                    [(e, e, 0, "straight") for w in here for e in by_wall[w]]):
                for e in (a, b):
                    if e["wall"] not in here:
                        continue
                    if kind == "straight":
                        if e not in stra:
                            stra.append(e)
                    elif e not in ang[e["wall"]]:
                        ang[e["wall"]].append(e)
            turned = max([row_rule(w, ang[w], "Angle or U pull") for w in here if ang[w]] or [0.0])
            if not stra:
                hi = lo = turned
            else:
                if splices in ("yes", "some", "unsure"):
                    spliced = max([row_rule(w, ang[w] + [e for e in stra if e["wall"] == w],
                                            "Spliced wires, so the angle rule") for w in here] or [0.0])
                if splices in ("no", "some", "unsure"):
                    through = max(turned, straight_rule(wa, wb, stra, "Straight pull"))
                if splices == "yes":
                    hi = lo = spliced
                elif splices == "no":
                    hi = lo = through
                elif splices == "some":
                    hi = lo = max(spliced, through)
                else:
                    hi, lo = max(spliced, through), min(spliced, through)
                    code_why[axis] = (f"are any wires spliced in the box? Spliced, it needs {fmt(spliced)} in; pulled "
                                      f"straight through, {fmt(through)} in. Give splices yes, no, or some.")
        elif len(here) == 1 or pull == "u" or (pull == "angle" and len(walls) == 2):
            for w in here:
                hi = max(hi, row_rule(w, by_wall[w], "Angle or U pull"))
            lo = hi
        else:
            # pipes on both walls of this axis and on a third wall, pairs not given: any of them may or may not
            # run straight across. Pass on the heavier figure; fail only under 6 x the largest on either wall.
            for w in here:
                hi = max(hi, row_rule(w, by_wall[w], "Angle or U pull, if every pipe here turns"))
            hi = max(hi, straight_rule(wa, wb, by_wall[wa] + by_wall[wb], "If any pipe runs straight across"))
            lo = m_ang * max(e["tn"] for w in here for e in by_wall[w])
            r.step(f"Least it could be, {wa} to {wb}, whichever pipes pair", f"{fmt(m_ang)} x the largest trade size "
                   "on either wall: every pipe needs at least that, turned or straight",
                   f"{fmt(m_ang)} x {fmt(lo / m_ang)}", f"{fmt(lo)} in")
        code[axis] = (hi, lo) if hi > 0 else None
    code_L = code["x"][0] if code["x"] else None
    code_W = code["y"][0] if code["y"] else None

    # ---- room on each wall for the pipes with locknuts and bushings, row by row
    r.step("Room between pipes for locknuts and bushings", "clear space between pipe edges, and from a pipe to a wall",
           f"the pack's figure {fmt(CLEAR)} in" if typed_clear is None else
           (f"you gave {fmt(typed_clear)} in, under the pack's {fmt(CLEAR)} in: a pass is only earned at "
            f"{fmt(CLEAR)} in" if typed_clear < CLEAR else f"you gave {fmt(typed_clear)} in"),
           f"{fmt(c_pass)} in")

    def span(w, c):
        rows = {}
        for e in by_wall[w]:
            rows.setdefault(e["row"], []).append(e["od"])
        return max(sum(ods) + c * (len(ods) + 1) for ods in rows.values())

    for w, es in by_wall.items():
        rows = {}
        for e in es:
            rows.setdefault(e["row"], []).append(e["od"])
        for row, ods in sorted(rows.items()):
            r.step(f"Wall length the {w} entries take" + (f", row {row}" if len(rows) > 1 else ""),
                   "sum of pipe outside diameters + clear between and at the ends",
                   " + ".join(fmt(o, 3) for o in ods) + f" + {len(ods) + 1} x {fmt(c_pass)}",
                   f"{fmt(sum(ods) + c_pass * (len(ods) + 1))} in")
    lay_L = max([span(w, c_pass) for w in ("north", "south") if w in by_wall] or [0.0])
    lay_W = max([span(w, c_pass) for w in ("west", "east") if w in by_wall] or [0.0])

    # ---- which pairings to test
    mode, scenarios = "given", None
    if given is not None:
        scenarios = [given]
    elif pull == "straight" and len(walls) == 2:
        mode, scenarios = "all", [[]]   # opposite openings: the length rule covers their spacing
    elif len(walls) == 1:
        es = by_wall[list(walls)[0]]
        if len(es) % 2 == 0 and len(es) <= 8:
            mode, scenarios = "all", [[_pair(a, b, m_same) for a, b in m] for m in _matchings(es)]
        else:
            mode = "candidates"
    else:
        # an angle pull can carry a U turn too: two pipes on one wall may pair. Every pairing with at least one
        # pipe going to another wall is tested.
        if len(entries) % 2 == 0 and len(entries) <= 8:
            mode, scenarios = "all", [[_pair(a, b, m_same) for a, b in m] for m in _matchings(entries)
                                      if any(a["wall"] != b["wall"] for a, b in m)]
        else:
            mode = "candidates"
    if pull == "straight" and len(walls) == 2:
        cands = [_pair(a, b, m_same) for a, b in itertools.combinations(entries, 2) if a["wall"] != b["wall"]]
    else:
        cands = [_pair(a, b, m_same) for a, b in itertools.combinations(entries, 2)]
    if mode == "candidates":
        scenarios = [cands]
    # routing not given on a turn: one pipe can feed several, so every two pipes that could share wires are held
    # to the spacing at once. The pairings tried one at a time only decide a FAIL (none of them can work).
    open_routing = given is None and not (pull == "straight" and len(walls) == 2) and len(entries) > 2
    gaps = sorted({p[2] for sc in scenarios for p in sc if p[3] != "straight"})
    for g in gaps:
        r.step("Between two openings of the same conductor", f"{fmt(m_same)} x the larger trade size of the two, "
               "near edge to near edge", f"{fmt(m_same)} x {fmt(g / m_same)}", f"{fmt(g)} in")
    if mode == "given":
        r.step("Which pipes carry the same wires", "as you gave them", _say_pairs(given), f"{len(given)} pairs")
    elif open_routing:
        r.step("Which pipes carry the same wires", "not given; one pipe can feed several",
               "every two pipes in the box held to the spacing at once",
               "passes only if one layout gives every two pipes their spacing")
    elif mode == "candidates":
        r.step("Which pipes carry the same wires", "not given, and too many ways to list",
               "every pipe is held apart from every pipe it could pair with",
               "passes only if one layout works for all of them")

    # sizing works the pipes where they best go; measured centers only count in the check of the box the user has
    free = {w: [dict(e, fix=None) for e in es] for w, es in by_wall.items()}
    free_ids = {e["id"]: e for es in free.values() for e in es}

    def unfix(sc):
        return [(free_ids[a["id"]], free_ids[b["id"]], g, k) for a, b, g, k in sc]
    free_scen = [unfix(sc) for sc in scenarios]
    free_cands = unfix(cands)

    def judge(L, W, c):
        """Per pairing: yes, no, or unknown at this box and clear space."""
        box = Box(by_wall, L, W, c)
        return [box.test(sc) for sc in scenarios], box

    def all_yes(L, W):
        box = Box(free, L, W, c_pass)
        if not box.room():
            return False
        if open_routing:
            return box.test(free_cands)[0] == "yes"
        return all(box.test(sc)[0] == "yes" for sc in free_scen)

    def smallest(fix_L=None, fix_W=None, only=None):
        """Smallest box, in sixteenths, that passes the rule, the room, and every pairing at the pack's clear."""
        base_L = fix_L if fix_L is not None else max(code_L or 0.0, lay_L, 4.0)
        base_W = fix_W if fix_W is not None else max(code_W or 0.0, lay_W, 4.0)
        test = all_yes if only is None else (lambda L, W: Box(free, L, W, c_pass).room()
                                             and Box(free, L, W, c_pass).test(unfix(only))[0] == "yes")
        if test(base_L, base_W):
            return base_L, base_W
        free_L, free_W = fix_L is None, fix_W is None
        if not (free_L or free_W):
            return None

        def grown(t):
            return (base_L + t / 16 if free_L else base_L, base_W + t / 16 if free_W else base_W)
        top = max(int((240 - max(base_L if free_L else 0, base_W if free_W else 0)) * 16), 1)
        if not test(*grown(top)):
            return None
        lo_t, hi_t = 0, top
        while hi_t - lo_t > 1:
            mid = (lo_t + hi_t) // 2
            if test(*grown(mid)):
                hi_t = mid
            else:
                lo_t = mid
        L, W = grown(hi_t)
        if free_L and free_W:   # take back what one way does not need
            for which in ("L", "W"):
                a, b = -1, int(round(((L - base_L) if which == "L" else (W - base_W)) * 16))
                while b - a > 1:
                    mid = (a + b) // 2
                    if test(*((base_L + mid / 16, W) if which == "L" else (L, base_W + mid / 16))):
                        b = mid
                    else:
                        a = mid
                if which == "L":
                    L = base_L + b / 16
                else:
                    W = base_W + b / 16
        return L, W

    sized = smallest()
    min_L, min_W = sized if sized else (None, None)
    best = None
    if given is None and mode == "all" and 1 < len(scenarios) <= 24 and sized:
        for sc in scenarios:
            s = smallest(only=sc)
            if s and (best is None or s[0] * s[1] < best[0][0] * best[0][1] - 1e-9):
                best = (s, sc)
        if best and best[0][0] * best[0][1] >= min_L * min_W - 1e-9:
            best = None

    def step6(v):
        return float(math.ceil(v / 6.0 - 1e-9) * 6)

    if sized:
        r.step("Smallest box that meets the rule, lays out, and keeps every same-conductor spacing",
               "searched up in sixteenths from the larger of the code distance and the room, each way",
               f"length from {fmt(max(code_L or 0, lay_L))}, width from {fmt(max(code_W or 0, lay_W))}",
               f"{fmt(min_L)} x {fmt(min_W)} in")
        r.step("Rounded up to the next 6 inches", "a common stock step; check what the supply house carries",
               f"{fmt(min_L)} x {fmt(min_W)}", f"{fmt(step6(min_L))} x {fmt(step6(min_W))} in")

    # ---- the box the user has
    draw_L = box_L if box_L is not None else (min_L or max(code_L or 0, lay_L, 12))
    draw_W = box_W if box_W is not None else (min_W or max(code_W or 0, lay_W, 12))
    spacing_state, spacing_words, placement, show_pairs = None, "", None, None
    has_spacing = any(p[3] != "straight" for sc in scenarios for p in sc)
    stacked = any(len({e["row"] for e in entries_on_wall}) > 1 for entries_on_wall in by_wall.values())
    if checking:
        if box_L is None or box_W is None:
            miss = "width (north to south)" if box_W is None else "length (west to east)"
            other = smallest(fix_L=box_L, fix_W=box_W)
            need_txt = (f"With the {'length' if box_W is None else 'width'} you gave it needs at least "
                        f"{fmt(other[1] if box_W is None else other[0])} in." if other else
                        "No size up to 240 in makes it work with the side you gave.")
            if other:
                draw_L, draw_W = other
            r.check(f"Box {miss}", True, f"MARGINAL: give the box's inside {miss}. It was not given, so that way was "
                    f"not checked. {need_txt}")
            flags.append(("MARGINAL", f"Box {miss.split(' ')[0]} not given"))
        for axis, name, have in (("x", "length (west to east)", box_L), ("y", "width (north to south)", box_W)):
            if have is None or not code[axis]:
                continue
            hi, lo = code[axis]
            if have + 1e-9 >= hi:
                r.check(f"Box {name} {fmt(have)} in against the code distance {fmt(hi)} in", True, "Meets it.")
            elif have + 1e-9 < lo:
                r.check(f"Box {name} {fmt(have)} in against the code distance {fmt(lo)} in", False,
                        f"Short by {fmt(lo - have)} in" + (", whichever pipes pair up." if hi > lo else "."))
                flags.append(("FAIL", f"{name.split(' ')[0].capitalize()} short of the code distance"))
            else:
                why = code_why.get(axis) or (f"which pipes carry the same wires? It meets {fmt(lo)} in if no pipe "
                                             f"runs straight across, and is {fmt(hi - have)} in short of {fmt(hi)} in "
                                             "if one does. Give the pairs.")
                r.check(f"Box {name} {fmt(have)} in against the code distance {fmt(lo)} to {fmt(hi)} in", True,
                        "MARGINAL: " + why)
                flags.append(("MARGINAL", f"{name.split(' ')[0].capitalize()}: depends on the "
                              + ("splices" if axis in code_why else "pairs")))
        for w in by_wall:
            S = draw_W if w in ("west", "east") else draw_L
            if (w in ("west", "east") and box_W is None) or (w in ("north", "south") and box_L is None):
                continue
            okp = _solve(len(by_wall[w]), Box(by_wall, draw_L, draw_W, c_pass).base[w]) is not None
            okf = _solve(len(by_wall[w]), Box(by_wall, draw_L, draw_W, c_fail).base[w]) is not None
            name = f"Knockout room on the {w} wall, {fmt(S)} in"
            if okp:
                r.check(name, True, "The pipes fit with " + (f"{fmt(c_pass)} in clear." if not any(
                    e["fix"] is not None for e in by_wall[w]) else "the measured centers."))
            elif okf:
                r.check(name, True, f"MARGINAL: the {w} wall pipes fit only with the {fmt(c_fail)} in clear you "
                        f"gave, under the pack's {fmt(CLEAR)} in. Get the fitting maker's locknut and bushing "
                        "dimension.")
                flags.append(("MARGINAL", f"{w.capitalize()} wall fits only at {fmt(c_fail)} in clear"))
            else:
                r.check(name, False, (f"Short: the pipes need {fmt(span(w, c_fail))} in in a row." if not any(
                    e["fix"] is not None for e in by_wall[w]) else "The measured centers leave less than "
                    f"{fmt(c_fail)} in between pipes or to a wall."))
                flags.append(("FAIL", f"{w.capitalize()} wall too short for the pipes"))

        if stacked and box_L is not None and box_W is not None:
            state, centers = Box(by_wall, draw_L, draw_W, c_pass).test([])
            if row_sp is None and state == "yes":
                state = "unknown"
            if state == "no" and c_fail < c_pass and Box(by_wall, draw_L, draw_W, c_fail).test([])[0] != "no":
                state = "unknown"
            detail = {"yes": "Stacked openings clear one another at the modeled spacing.",
                      "no": "Stacked openings interfere or lack clearance. Check the row spacing and hole centers.",
                      "unknown": "MARGINAL: verify row_spacing_in, fitting clearances and the measured hole centers."}
            r.check("Physical clearance between rows", state != "no", detail[state])
            if state != "yes":
                flags.append(("FAIL" if state == "no" else "MARGINAL", "Check stacked opening clearance"))
            elif not has_spacing:
                placement = centers

        # the spacing between openings of the same conductor; with a side missing it is in the size that side needs
        if has_spacing and box_L is not None and box_W is not None:
            made.clear()
            res_p, box_p = judge(draw_L, draw_W, c_pass)
            if open_routing:
                common = box_p.test(cands)
                if common[0] != "yes" and c_fail < c_pass and \
                        Box(by_wall, draw_L, draw_W, c_fail).test(cands)[0] == "yes":
                    common = ("thin", None)
            else:
                common = ("no", None)
            states = []
            for i, (st, pos) in enumerate(res_p):
                if st != "yes" and c_fail < c_pass:
                    st2, _ = Box(by_wall, draw_L, draw_W, c_fail).test(scenarios[i])
                    st = "thin" if st2 == "yes" else st2
                states.append(st)
            name = f"Same-conductor spacing, {fmt(m_same)} x trade size between the openings"
            lone = []

            def stranded():
                """Routing not given: a FAIL only when some pipe cannot get its spacing to any pipe it could
                connect to, each pair worked alone in the best placement the box allows."""
                bx = Box(by_wall, draw_L, draw_W, c_fail)
                for e in entries:
                    mine = [p for p in cands if e is p[0] or e is p[1]]
                    if mine and all(bx.test([p])[0] == "no" for p in mine):
                        lone[:] = [e, min(p[2] for p in mine)]
                        return True
                return False
            if common[0] == "yes" or (not open_routing and all(s == "yes" for s in states)):
                spacing_state = "PASS"
                if common[0] == "yes":
                    placement = common[1]
                    spacing_words = ("Lays out with the spots below, whichever pipes pair up." if mode != "given"
                                     else "Lays out.")
                elif len(scenarios) == 1:
                    placement = res_p[0][1]
                    spacing_words = ("Lays out with the spots below, whichever pipes pair up." if mode == "candidates"
                                     else "Lays out with the spots below.")
                else:
                    spacing_words = ("Lays out whichever pipes pair up, but the spots depend on the pairs. Give the "
                                     "pairs to place the knockouts.")
                r.check(name, True, spacing_words)
            elif (stranded() if open_routing else (mode != "candidates" and all(s == "no" for s in states))):
                spacing_state = "FAIL"
                spacing_words = ("No placement of the knockouts gives every pair its spacing."
                                 if not open_routing else
                                 f"{lone[0]['id'].capitalize()} cannot get its {fmt(lone[1])} in from any pipe its "
                                 "wires could go to, whichever way the pipes are routed.")
                r.check(name, False, spacing_words)
                flags.append(("FAIL", "Same-conductor spacing: no layout works"))
            else:
                spacing_state = "MARGINAL"
                if (common[0] == "thin" if open_routing else
                        (mode == "given" and states[0] == "thin" or all(s in ("yes", "thin") for s in states))):
                    spacing_words = (f"MARGINAL: it lays out only with the {fmt(c_fail)} in clear you gave, under the "
                                     f"pack's {fmt(CLEAR)} in. Get the fitting maker's locknut and bushing dimension.")
                    flags.append(("MARGINAL", f"Spacing only at {fmt(c_fail)} in clear"))
                elif any(b.rows_doubt for b in made):
                    spacing_words = ("MARGINAL: how far apart are the rows, center to center (row_spacing_in)? Pipes "
                                     "of the same conductor in different rows are too close in plan, and the height "
                                     "between the rows may give them the room.")
                    flags.append(("MARGINAL", "Spacing: give the row spacing"))
                elif mode == "given":
                    spacing_words = ("MARGINAL: lay the knockouts out on the box by hand, or give the measured centers "
                                     "(positions_in). I could not find a layout that gives every pair its spacing, "
                                     "and could not rule one out.")
                    flags.append(("MARGINAL", "Spacing: lay it out by hand"))
                elif open_routing:
                    short, held = None, []
                    for pr in sorted(cands, key=lambda p: -p[2]):
                        if pr[3] == "straight":
                            continue
                        if Box(by_wall, draw_L, draw_W, c_pass).test(held + [pr])[0] != "yes":
                            short = pr
                            break
                        held.append(pr)
                    spacing_words = ("MARGINAL: which pipes carry the same wires? Give every pair, and a pipe that "
                                     "feeds more than one other pipe goes in a pair with each. One pipe can feed "
                                     "several, so unpaired every two pipes have to keep the spacing, and this box "
                                     "cannot give them all of it.")
                    if short:
                        spacing_words += (f" {short[0]['id'].capitalize()} and {short[1]['id']} fall short of "
                                          f"{fmt(short[2])} in if they carry the same wires.")
                    good = [scenarios[i] for i, s in enumerate(states) if s == "yes"] if mode == "all" else []
                    if good:
                        spacing_words += f" It lays out if {_say_pairs(good[0])}."
                    flags.append(("MARGINAL", "Spacing depends on the pairs"))
                else:
                    spacing_words = ("MARGINAL: which pipes carry the same wires? Give the pairs. Without them I could "
                                     "not find one layout that works for every way they could pair.")
                    flags.append(("MARGINAL", "Spacing depends on the pairs"))
                r.check(name, True, spacing_words)
            if mode == "given" or (mode == "all" and len(scenarios) == 1):
                show_pairs = scenarios[0]
    else:
        if mode == "given" or (mode == "all" and len(scenarios) == 1):
            show_pairs = scenarios[0]
        if sized and (has_spacing or stacked):
            bx = Box(by_wall, min_L, min_W, c_pass)
            if open_routing:
                st, pos = bx.test(cands)
                placement = pos if st == "yes" else None
            elif len(scenarios) == 1:
                st, pos = bx.test(scenarios[0])
                placement = pos if st == "yes" else None

    if stacked and row_sp is None:
        placement = None
        r.warn("Stacked rows need row_spacing_in to verify physical clearance. Plan dimensions alone do not establish it.")
    if placement is None:
        sp = Box(by_wall, draw_L, draw_W, c_pass).spread() or Box(by_wall, draw_L, draw_W, c_fail).spread()
        draw_pos = sp or {}
    else:
        draw_pos = placement
    if any_fixed:
        for e in entries:
            if e["fix"] is not None:
                draw_pos[e["id"]] = e["fix"]
    def center(e):
        x = placement[e["id"]]
        if x * 16 == round(x * 16):
            return inches(x)
        return f'{x:.10f}'.rstrip("0").rstrip(".") + '"'

    if placement:
        if any(abs(x * 16 - round(x * 16)) > 1e-9 for x in placement.values()):
            r.warn("Keep the decimal centers shown. Rounding to tape marks can lose spacing. Verify actual hole centers.")
        r.step("Where the pipes sit (centers)", "a placement that keeps every spacing; west and east walls measured "
               "from the north wall, north and south walls from the west wall",
               "; ".join(f"{e['id']} {center(e)}" for e in entries), "lays out")

    # ---- the answer
    ans = {}
    fails = [c for c in r.checks if c.state == "fail"]
    margs = [c for c in r.checks if c.state == "marginal"]
    if checking:
        head = f"{fmt(box_L) if box_L else '?'} x {fmt(box_W) if box_W else '?'} in: "
        if fails:
            ans["box"] = head + "too small. " + fails[0].name + ": " + fails[0].detail
        elif margs:
            why = margs[0].detail.replace("MARGINAL: ", "", 1)
            ans["box"] = head + "not proven. " + why[:1].upper() + why[1:]
        else:
            ans["box"] = head + "big enough"

    def rng(axis):
        if not code[axis]:
            return "no rule"
        hi, lo = code[axis]
        return fmt(hi) if hi <= lo + 1e-9 else f"{fmt(lo)} to {fmt(hi)}"
    ans["code minimum"] = f"{rng('x')} long x {rng('y')} wide (in)"
    if any(code[a] and code[a][0] > code[a][1] + 1e-9 for a in code):
        ans["code minimum"] += ("; the larger figure holds until you say whether the wires are spliced"
                                if code_why else "; the larger figure holds until you give which pipes carry the "
                                "same wires")
    if sized:
        ans["with room to lay out the entries"] = (f"{fmt(min_L)} x {fmt(min_W)} in"
                                                   + (", working for every way the pipes could pair"
                                                      if given is None and len(scenarios) > 1 or mode == "candidates"
                                                      and any(p[3] != "straight" for p in cands) else ""))
        ans["next 6 inch step"] = f"{fmt(step6(min_L))} x {fmt(step6(min_W))} in"
    else:
        ans["with room to lay out the entries"] = "no box up to 240 in lays out; lay it out by hand"
    if best:
        (bl, bw), sc = best
        ans["if you give the pairs"] = f"as small as {fmt(bl)} x {fmt(bw)} in if {_say_pairs(sc)}"
    if gaps:
        ans["between entries of the same conductor"] = " / ".join(f"{fmt(g)} in" for g in gaps) + " minimum"
    if placement:
        ans["where the pipes sit"] = "; ".join(
            f"{e['id']} center {center(e)} from the {FROM[e['wall']]} wall" for e in entries)
    elif checking and spacing_state == "PASS" and has_spacing:
        ans["where the pipes sit"] = "depends on which pipes carry the same wires; give the pairs to place them"
    ans["not checked"] = ("box depth and cover room; the real fittings (rigid outside diameters and "
                          f"{fmt(c_pass)} in clear stand in); the removable-cover exception and the bending-space "
                          "table (believed 314.28(A)(2) and Table 312.6(A)); listed boxes smaller than the rule "
                          "(believed 314.28(A)(3)); local amendments")
    r.answer = ans

    r.warn("This rule is for conductors 4 AWG and larger. Smaller wire is box fill.")
    r.warn("I measured the same-conductor spacing between the near edges of the two openings, the strict reading. "
           "If your inspector measures center to center, you have a little more room.")
    if pull == "straight" and not given:
        r.warn("A straight pull has no code width. The width here is only the room the pipes take with locknuts.")
    r.warn("The layout uses rigid conduit outside diameters and the clear space above. Grounding bushings and big "
           "locknuts take more. Lay the knockouts out on the real box before you punch.")
    r.warn("Depth is not checked here. Stacked rows need the depth for both rows of locknuts and bushings, and the "
           "wire has to make its turn without riding on the cover.")
    r.warn("Not covered: a box smaller than the rule under the removable-cover exception (believed 314.28(A)(2) "
           "with Table 312.6(A)) or a listed box sized by its maker (believed 314.28(A)(3)). Those take the "
           "maker's paper, not this calculator.")
    r.figure_svg = _figure(pull, by_wall, draw_pos, show_pairs, draw_L, draw_W, box_L, box_W, rng("x"), rng("y"),
                           lay_L, lay_W, checking, fails, margs, flags, m_str, m_ang, gaps, mode, given, bool(sized),
                           bool(placement) and not fails and not margs)
    return r


def _figure(pull, by_wall, pos, pairs, L, W, box_L, box_W, code_L, code_W, lay_L, lay_W, checking, fails, margs,
            flags, m_str, m_ang, gaps, mode, given, sized=True, layout_verified=False) -> str:
    name = {"straight": "Straight pull", "angle": "Angle pull", "u": "U pull"}[pull]
    c = svg.Canvas(900, 560, "Pull box", f"{name}, plan view, north at the top, drawn to scale")
    rx0, ry0, rw, rh = 150.0, 156.0, 360.0, 256.0
    s = svg.scale_to_fit(L, W, rw, rh)
    bw, bh = L * s, W * s
    x0, y0 = rx0 + (rw - bw) / 2, ry0 + (rh - bh) / 2
    x1, y1 = x0 + bw, y0 + bh
    unsure = checking and (box_L is None or box_W is None)
    c.rect(x0, y0, bw, bh, svg.ACCENT_TINT, svg.INK, 2.5, rx=2, dash="7 5" if unsure else "")

    def at(e):
        d = pos.get(e["id"], 0.0)
        w = e["wall"]
        if w == "west":
            return x0, y0 + d * s
        if w == "east":
            return x1, y0 + d * s
        if w == "north":
            return x0 + d * s, y0
        return x0 + d * s, y1

    # stubs and labels
    for w, es in by_wall.items():
        nx, ny = INWARD[w]
        for e in es:
            if e["id"] not in pos:
                continue
            px, py = at(e)
            half = max(e["od"] * s / 2, 3)
            stub = 34
            if w in ("west", "east"):
                xa = px - stub if w == "west" else px
                c.rect(xa, py - half, stub, 2 * half, svg.STEEL, svg.INK, 1)
                c.text(px - nx * (stub + 8), py + 4, f'{e["ts"]}"', 12, svg.INK, "end" if w == "west" else "start", "600")
            else:
                ya = py - stub if w == "north" else py
                c.rect(px - half, ya, 2 * half, stub, svg.STEEL, svg.INK, 1)
                c.text(px, py - ny * (stub + 8) + (12 if w == "south" else 0), f'{e["ts"]}"', 12, svg.INK, "middle", "600")

    # conductor paths, only where the pairs are known
    drawn = []
    for idx, (a, b, gap, kind) in enumerate(pairs or []):
        if a["id"] not in pos or b["id"] not in pos:
            continue
        pa, pb = at(a), at(b)
        if kind == "straight":
            c.line(pa[0], pa[1], pb[0], pb[1], svg.ACCENT, 3)
        elif kind == "angle":
            ctrl = (pb[0], pa[1]) if a["wall"] in ("west", "east") else (pa[0], pb[1])
            c.path(f"M {pa[0]:.1f} {pa[1]:.1f} Q {ctrl[0]:.1f} {ctrl[1]:.1f} {pb[0]:.1f} {pb[1]:.1f}", svg.ACCENT, 3)
        else:
            nx, ny = INWARD[a["wall"]]
            depth = (bw if a["wall"] in ("west", "east") else bh) * (0.35 + 0.45 * (idx + 1) / max(len(pairs), 1))
            c.path(f"M {pa[0]:.1f} {pa[1]:.1f} C {pa[0] + nx * depth:.1f} {pa[1] + ny * depth:.1f} "
                   f"{pb[0] + nx * depth:.1f} {pb[1] + ny * depth:.1f} {pb[0]:.1f} {pb[1]:.1f}", svg.ACCENT, 3)
        drawn.append((a, b, gap, kind))

    # the same-conductor spacing on the first turned pair drawn
    turned = [p for p in drawn if p[3] != "straight"]
    if turned:
        a, b, gap, kind = turned[0]

        def edge(e, toward_start):
            px, py = at(e)
            rr = e["od"] / 2 * s * (-1 if toward_start else 1)
            return (px, py + rr) if e["wall"] in ("west", "east") else (px + rr, py)
        if kind == "angle":
            ea = edge(a, _end(a["wall"], b["wall"]) == "start")
            eb = edge(b, _end(b["wall"], a["wall"]) == "start")
        else:
            ea, eb = edge(a, False), edge(b, True)
        c.line(ea[0], ea[1], eb[0], eb[1], svg.INK, 1.2, dash="4 3")
        mx, my = (ea[0] + eb[0]) / 2, (ea[1] + eb[1]) / 2
        if kind == "u":
            nx, ny = INWARD[a["wall"]]
            mx, my = mx + nx * 22, my + ny * 22
        c.tag(mx, my + 5, f'{fmt(gap)}" min', size=12)

    # dimensions on walls without pipes
    has = set(by_wall)
    lab_L = f'{fmt(L)}" long' if not (unsure and box_L is None) else f'{fmt(L)}" long? not given'
    lab_W = f'{fmt(W)}" wide' if not (unsure and box_W is None) else f'{fmt(W)}" wide? not given'
    if "south" not in has:
        c.dim(x0, y1, x1, y1, lab_L, 22)
    elif "north" not in has:
        c.dim(x1, y0, x0, y0, lab_L, 22)
    else:
        c.dim(x0, y1, x1, y1, lab_L, 70)
    if "east" not in has:
        c.dim(x1, y1, x1, y0, lab_W, 22)
    elif "west" not in has:
        c.dim(x0, y0, x0, y1, lab_W, 22)
    else:
        lab = max((len(e["ts"]) + 1 for e in by_wall.get("west", [])), default=2) * 12 * 0.56
        c.dim(x0, y0, x0, y1, lab_W, min(34 + 8 + lab + 14, x0 - 52))

    # panel
    px = 596
    head = f"box {fmt(box_L) if box_L else '?'} x {fmt(box_W) if box_W else '?'} in" if checking else \
        f"box {fmt(L)} x {fmt(W)} in"
    if checking and fails:
        c.verdict(px, 112, False, head)
    elif checking and margs:
        c.tag(px, 112, "MARGINAL  " + head, svg.BG, svg.SECONDARY, svg.INK, 14, anchor="start")
    elif checking:
        c.verdict(px, 112, True, head)
    elif sized:
        c.tag(px, 112, f"Smallest: {head}", anchor="start", size=14)
    else:
        c.tag(px, 112, "No box up to 240 in lays out", anchor="start", size=14)

    def q(v):
        return v if v == "no rule" else v + '"'
    lines = [(f"Code minimum: {q(code_L)} long x {q(code_W)} wide", svg.INK),
             ("Pipes in a row take: " + " and ".join(
                 t for t in ((f'{fmt(lay_L)}" long' if lay_L else ""), (f'{fmt(lay_W)}" wide' if lay_W else "")) if t),
              svg.INK)]
    if gaps:
        lines.append(("Same conductor: " + ", ".join(f'{fmt(g)}"' for g in gaps) + " min between openings", svg.INK))
    if any(p[3] != "straight" for p in (pairs or [])) or gaps:
        lines.append(("Pairs as given." if mode == "given" else "Pairs drawn: the only way they pair." if pairs
                      else "Pairs not given: no paths drawn.", svg.INK))
    for state, words in flags:
        lines.append((f"{state}: {words}", svg.RISK if state == "FAIL" else svg.INK))
    if not flags:
        lines.append(((f"Straight pull: {fmt(m_str)} x the largest pipe, wall to wall." if pull == "straight" else
                       f"Each wall: {fmt(m_ang)} x largest + the others in the row, to the far wall."), svg.INK))
    y = 158
    for ln, color in lines:
        for part in textwrap.wrap(ln, 40):
            c.text(px, y, part, 12.5, color, "start", "600" if color == svg.RISK else "400")
            y += 18
        y += 6
    legend = [(svg.STEEL, "raceway entry, rigid OD to scale")]
    if drawn:
        legend.append((svg.ACCENT, "conductor path"))
    c.legend(px, min(y + 10, c.bottom - 44), legend)
    c.caption("Dashed side was not given: drawn at the least it needs. Real fittings decide." if unsure else
              "Box and pipes to scale in plan. Knockout spots are one layout that works; real fittings decide."
              if layout_verified else "Plan view only. Do not use these knockout positions as a verified layout.")
    return c.render()
