"""Box fill: is this box big enough for what goes in it, counted the way the box fill rule counts."""
from __future__ import annotations

import re

from . import chicago, svg, tables
from . import local_codes
from .core import edge_pct, Result, fmt, name_text, need, register, yes_no
from .display import never_zero

EXAMPLE = {
    "box": "4 sq x 1-1/2",
    "extra_volume_cuin": 0,
    "conductors": [{"size": "12", "count": 6}],
    "long_loops": 0,
    "grounds": [{"size": "12", "count": 2}],
    "isolated_grounds": 0,
    "internal_clamps": 0,
    "fixture_studs": 0,
    "hickeys": 0,
    "devices": [{"name": "duplex receptacle", "count": 1, "largest_conductor": "12"}],
}

TALK = [
    "What box: 4 square, 4-11/16, octagon, or a device box, and how deep in inches? Or the cubic inches stamped "
    "in it. If you give me both, they have to match. Is there a divider in it?",
    "Is there an extension ring or a second box on it? Marked with cubic inches, how many? Not marked, what size is it?",
    "The wires that count: every insulated wire that comes in and lands or splices in the box, size and how many.",
    "Any wire that passes through without a cut and leaves a loop of 12 inches or more? How many, and what size? "
    "I need to hear it, even if it is zero.",
    "Any #16 or #18 fixture wires? Do they come in from a domed fixture canopy and end in this box?",
    "How many grounds, and the biggest one? I need to hear it. Zero is fine if the pipe is the ground.",
    "Is there an isolated ground receptacle with its own second set of grounds? How many, and the biggest? I need "
    "to hear it, even if it is zero.",
    "Any cable clamps inside the box? I need to hear it, even if it is zero. Any fixture studs? Any hickeys?",
    "How many devices (switches, receptacles), and the biggest wire landing on each one? I need to hear it, even "
    "if it is zero. Is any of them wider than one gang, like a range or dryer receptacle? How many gangs?",
    "Are there any terminal block assemblies? Have the electrician check their allowance separately.",
    "What code edition is the job under: 2017, or 2020 and later? If you do not know, I work both.",
]

tables.TABLES.setdefault("box_yokes_max", {
    "basis": "product",
    "believed_to_match": "Not a code value: planning screen for the default cover or ring. RACO's 778H and "
                         "818HAMR illustrate two-device 4-inch and 4-11/16-inch square rings. One device in a "
                         "single-gang box and zero in an octagon luminaire box are screening assumptions. The "
                         "actual listed box and ring determine fit.",
    "values": {"device": 1, "4 sq": 2, "4-11/16 sq": 2, "4 oct": 0},
})

# The ground count is the one box fill rule that changed after 2017: believed 314.16(B)(5) in 2020 and later adds a
# quarter allowance for every ground past four. The run's edition (core: 2023 by default, 2017 in Chicago) or the
# nec_edition input picks the count; with neither, both counts are worked.
_LATER = "2020 and later"


def _yokes_max(box_name: str) -> int:
    vals = tables.TABLES["box_yokes_max"]["values"]
    for prefix in sorted(vals, key=len, reverse=True):
        if box_name.startswith(prefix + " ") or box_name.startswith(prefix + "x"):
            return int(vals[prefix])
    return 0


def _canon_box(name) -> str:
    """A box name reduced so the ways the user says it meet the table: '4 square 1 1/2 deep', '4" sq x 1-1/2',
    '4 SQ BY 1-1/2' all come to the same thing as the table's '4 sq x 1-1/2'."""
    t = str(name).strip().lower().replace('"', " ").replace("”", " ").replace("''", " ")
    t = re.sub(r"(\d)\s+(\d+/\d+)", r"\1-\2", t)          # 1 1/2 is 1-1/2
    t = re.sub(r"\bsquare\b", "sq", t)
    t = re.sub(r"\boctagon(al)?\b", "oct", t)
    t = re.sub(r"\bby\b", "x", t)
    t = re.sub(r"\b(inches|inch|in|deep|box|device|extension|ring|unmarked|not marked)\b", " ", t)
    return re.sub(r"[\sx]+", "", t)    # '4 sq 1-1/2' and '4 sq x 1-1/2' are the same box


def _std_lookup(name):
    """(table key, volume) for a standard box name, or (None, None)."""
    vals = tables.TABLES["box_volume_standard"]["values"]
    want = _canon_box(name)
    for k, v in vals.items():
        if _canon_box(k) == want:
            return k, float(v)
    return None, None


_NOT_ONE_SPACE = re.compile(r"divider|divided|barrier|partition")
_NOT_A_BOX_NAME = re.compile(r"extension|\bring\b|raised cover|plaster|mud")
_WIDE_WORDS = re.compile(r"\b(two|2|double|three|3|four|4|multi)[\s-]*gang|\bwide\b|\brange\b|\bdryer\b")


def _cuin(inputs, key, default=None, **rng):
    """Cubic inches, with the unit the user may have written on it ('6 cu in', '6 cubic inches') taken off first."""
    raw = inputs.get(key)
    if isinstance(raw, str):
        t = raw.strip().lower()
        for unit in ("cubic inches", "cubic inch", "cu. in.", "cu in.", "cu in", "cuin", "in3", "ci"):
            if t.endswith(unit):
                t = t[: -len(unit)].strip()
                break
        return need({key: t}, key, float, default, **rng)
    return need(inputs, key, float, default, **rng)


def _allowance(r: Result, size: str) -> float:
    vals = tables.TABLES["box_volume_allowance"]["values"]
    size = str(size).strip()
    if size not in vals:
        raise ValueError(f"No box fill allowance for size {size}. The box fill table has #18, #16, #14, #12, #10, "
                         "#8, and #6. For #4 and larger, size it as a pull box (run pull-box).")
    return float(vals[size])


def _count(row, key: str, where: str, default=None, ask="Ask how many. Do not guess.", maximum=100) -> int:
    """A whole count of 0 or more. A row with a count of 0 is real (no grounds when EMT is the ground) and adds
    nothing. A fraction is a typo, and cutting it down would hide one."""
    name = f"{where}.{key}" if where else key
    if not hasattr(row, "get"):
        raise ValueError(f"Input '{where}' is not shaped like a row: {row!r}. Each row is a size and a count, like "
                         "{\"size\": \"12\", \"count\": 2}. Ask the user and write it that way.")
    raw = row.get(key)
    if raw in (None, ""):
        if default is None:
            raise ValueError(f"Missing input: {name}. {ask}")
        return default
    try:
        v = float(str(raw).replace(",", "")) if not isinstance(raw, bool) else None
    except ValueError:
        v = None
    if v is None or v != int(v) or v < 0:
        raise ValueError(f"Input '{name}' is {raw!r}. A count is a whole number, 0 or more. Ask the user.")
    if v > maximum:
        raise ValueError(f"Input '{name}' is {raw!r}, more than {maximum} in one box. Read it back and ask.")
    return int(v)


_MUST_ASK = {
    "grounds": "Ask how many grounds land in the box and the biggest one. If the pipe is the ground and there are "
               "none, say 0. Every ground counts, so I do not guess at none.",
    "isolated_grounds": "Ask if there is an isolated ground receptacle with its own second set of grounds, how many "
                        "and the biggest. If none, say 0. A second set counts on its own, so I do not guess at none.",
    "long_loops": "Ask if any wire passes through the box without a cut and leaves a loop of 12 inches or more, how "
                  "many and what size. If none, say 0. Each one counts twice, so I do not guess at none.",
    "devices": "Ask how many devices (switches, receptacles) go in the box and the biggest wire on each. If none, "
               "say 0.",
}


def _rows(inputs, key: str) -> list:
    """The rows for one list. grounds, isolated grounds, long loops and devices are must-haves: the user says the rows,
    or 0 for none."""
    raw = inputs.get(key)
    if raw in (None, ""):
        if key in _MUST_ASK:
            raise ValueError(f"Missing input: {key}. {_MUST_ASK[key]}")
        return []
    if not isinstance(raw, list) and str(raw).strip().lower() in ("0", "0.0", "none", "no"):
        return []
    if not isinstance(raw, list):
        raise ValueError(f"Input '{key}' should be a list of rows like [{{\"size\": \"12\", \"count\": 2}}], or 0 for "
                         "none. Ask the user.")
    for i, row in enumerate(raw):
        if not isinstance(row, dict):
            raise ValueError(f"Input '{key}[{i}]' is {row!r}, not a row. Each row is a set of named values like "
                             "{\"size\": \"12\", \"count\": 2}. Compare it to: python3 -m ohmni_calc example box-fill")
    return raw


def _largest(sizes):
    """Largest wire by area (smallest gauge number). Sizes are 18 through 6."""
    order = ["18", "16", "14", "12", "10", "8", "6"]
    return max(sizes, key=lambda s: order.index(str(s)))


def _edition(raw):
    """'2017', 'later', or None when the user did not say. A word it cannot place is refused."""
    if raw in (None, ""):
        return None
    if isinstance(raw, bool):
        raise ValueError(f"Input 'nec_edition' is {raw!r}. Give the year of the code the job is under: 2017, 2020, "
                         "2023 or 2026. Leave it off if nobody knows, and both counts are worked.")
    t = str(raw).strip().lower()
    if "chicago" in t:
        return "2017"
    m = re.search(r"(20\d\d)", t) or re.fullmatch(r"(?:nec\s*)?'?(\d\d)(?:\.0)?", t)
    year = None
    if m:
        y = int(m.group(1))
        year = y if y >= 2000 else 2000 + y
    if year == 2017:
        return "2017"
    if year in (2020, 2023, 2026):
        return "later"
    raise ValueError(f"Input 'nec_edition' is {raw!r}. This calculator knows the 2017 ground count and the 2020 "
                     "and later count. Give 2017, 2020, 2023 or 2026, or Chicago (its code is built on 2017). Leave "
                     "it off if nobody knows, and both counts are worked.")


@register("box-fill", "Is this box big enough for the wires, grounds, clamps, and devices in it.", EXAMPLE, TALK)
def box_fill(inputs: dict) -> Result:
    existing_box_only = inputs.get("existing_box_only", False)
    if not isinstance(existing_box_only, bool):
        raise ValueError("Input 'existing_box_only' must be true or false.")
    terminal_blocks = inputs.get("terminal_blocks")
    if terminal_blocks not in (None, "", 0, [], "0"):
        raise ValueError("This box-fill worksheet does not count terminal block assemblies. Check the box under "
                         "the adopted code before relying on a fill verdict. The 2023 NEC covers this in 314.16(B)(6).")
    conductors = _rows(inputs, "conductors")
    if not conductors:
        raise ValueError("Missing input: conductors. Ask for each wire size and how many land or splice in the box. Do not guess.")
    box_name = inputs.get("box")
    if box_name not in (None, ""):
        low = str(box_name).lower()
        if _NOT_ONE_SPACE.search(low):
            raise ValueError(f"Box '{box_name}' has a divider. Each side of a divided box is its own box, with its own "
                             "volume and its own wires. Nothing was counted. Ask the cubic inches of each side and "
                             "what lands on each side, and run each side by itself.")
        if _NOT_A_BOX_NAME.search(low):
            raise ValueError(f"Box '{box_name}' names a ring or extension in with the box. Nothing was counted. Give "
                             "the box alone in 'box', a ring marked with cubic inches in 'extra_volume_cuin', and an "
                             "unmarked extension or second box by its size in 'extension'.")
    named_key, named_vol = _std_lookup(box_name) if box_name not in (None, "") else (None, None)
    if inputs.get("box_volume_cuin") not in (None, ""):
        box_vol = _cuin(inputs, "box_volume_cuin", positive=True, maximum=2000)
        box_label = f"{fmt(box_vol)} cu in box" if not box_name else str(box_name)
        from_table = False
        if named_vol is not None and abs(named_vol - box_vol) > 0.05:
            raise ValueError(f"The box was given two ways that do not agree: '{box_name}' is {fmt(named_vol)} cu in "
                             f"in the box table, but box_volume_cuin says {fmt(box_vol)} cu in. Nothing was "
                             "counted. Ask the user which is right: the box name, or the cubic inches stamped in "
                             "the box. Then give only that one.")
    elif box_name not in (None, ""):
        if named_key is None:
            vals = tables.TABLES["box_volume_standard"]["values"]
            raise ValueError(f"Box '{box_name}' is not in the box table. Known: {', '.join(vals)}. "
                             "Or ask for the cubic inches stamped in the box.")
        box_vol = named_vol
        box_label = named_key
        from_table = True
    else:
        raise ValueError("Missing input: box or box_volume_cuin. Ask what box it is or the cubic inches stamped in it. Do not guess.")
    edition = _edition(inputs.get("nec_edition"))
    in_chicago = chicago.on()
    if in_chicago:
        # Chicago adopts one edition (14E-1-010), so the edition is settled and not asked. 314.16 is unchanged there.
        city_ed = str(tables.TABLES["chicago_adoption"]["values"]["edition"])
        if edition is not None and edition != _edition(city_ed):
            raise ValueError(f"nec_edition is {inputs.get('nec_edition')!r}, but the job is in the City of Chicago, "
                             f"which adopts the {city_ed} NEC (14E-1-010). Nothing was counted. Ask the user which is "
                             "right: a job in the city, or a job under that other edition somewhere else.")
        edition = _edition(city_ed)

    r = Result("box-fill", "Box fill", inputs, {})
    r.use_table("box_volume_allowance")
    if in_chicago:
        r.use_table("chicago_adoption")
        r.step("Code edition, City of Chicago", "Chicago adopts one NEC edition (14E-1-010); box fill, 314.16, is "
               "adopted without change", "the 2017 ground count: all grounds once at the largest, an isolated "
               "ground second set once more", "2017")
    if from_table:
        r.use_table("box_volume_standard")
        r.step("Box volume from the box table", "look up the box by size and depth", box_label, f"{fmt(box_vol)} cu in")
    elif named_vol is not None:
        r.use_table("box_volume_standard")
        r.step("Box volume, given two ways", "the box table volume for the name, and the cubic inches you gave; "
               "they have to agree", f"{box_label}: table {fmt(named_vol)} cu in, given {fmt(box_vol)} cu in",
               f"they agree: {fmt(box_vol)} cu in")
    else:
        r.step("Box volume as marked", "the cubic inches stamped in the box", box_label, f"{fmt(box_vol)} cu in")
    marked = _cuin(inputs, "extra_volume_cuin", 0.0, minimum=0, maximum=200)
    if marked:
        r.step("Add the ring or extension marked volume", "box + marked volume",
               f"{fmt(box_vol)} + {fmt(marked)}", f"{fmt(box_vol + marked)} cu in")
    else:
        r.step("Marked ring or extension volume", "counts what is marked on it", "none given, counted as 0",
               f"{fmt(box_vol)} cu in")

    # An unmarked extension ring or second box of a standard size takes the table volume (believed 314.16(A)).
    ext_raw = inputs.get("extension")
    ext_names = [] if ext_raw in (None, "") else (ext_raw if isinstance(ext_raw, list) else [ext_raw])
    unmarked_zero = []
    ext_vol = 0.0
    for i, en in enumerate(ext_names):
        if str(en).strip().lower() in ("0", "none", "no"):
            continue
        if _NOT_ONE_SPACE.search(str(en).lower()):
            raise ValueError(f"Extension '{en}' has a divider. Each side is its own box. Run each side by itself.")
        key, v = _std_lookup(en)
        if key is None:
            unmarked_zero.append(str(en))
            r.step(f"Extension '{en}'", "unmarked and not a standard size in the box table counts 0", "not in the table",
                   "0 cu in")
            continue
        r.use_table("box_volume_standard")
        ext_vol += v
        r.step(f"Unmarked extension, a standard size: {key}", "same volume as that box in the box table",
               f"{key}", f"+{fmt(v)} cu in")
    extra = marked + ext_vol
    total_vol = box_vol + extra
    if ext_vol:
        r.step("Total box volume", "box + marked volume + standard extension",
               f"{fmt(box_vol)} + {fmt(marked)} + {fmt(ext_vol)}", f"{fmt(total_vol)} cu in")

    # ---- conductors. #16 and #18 from a domed fixture canopy may be left out (believed 314.16(B)(1) Exception).
    fixed = []          # (category, detail, cu in) counted in every case
    small = []          # (size, count, allowance, said) for #16 and #18 rows: said is True, False, or None
    all_sizes = []
    by_size = {}
    for i, c in enumerate(conductors):
        count = _count(c, "count", f"conductors[{i}]")
        size = str(need(c, "size", str)).strip()
        local_codes.uses(size=size, where="the box")
        a = _allowance(r, size)
        canopy_raw = c.get("from_fixture_canopy")
        canopy = None if canopy_raw in (None, "") else yes_no(canopy_raw, f"conductors[{i}].from_fixture_canopy")
        if count == 0:
            r.step(f"#{size} conductors", "a row with a count of 0", "0 counted", "0 cu in")
            continue
        all_sizes.append(size)
        by_size[size] = by_size.get(size, 0) + count
        v = a * count
        if size in ("16", "18") and canopy is not False:
            small.append((size, count, a, canopy))
            said = "yes" if canopy else "not said"
            r.step(f"#{size} fixture wires, from a fixture canopy: {said}", "count x allowance, unless the canopy "
                   "exception lets them off", f"{count} x {fmt(a)}", f"{fmt(v)} cu in if counted")
            continue
        if canopy and size not in ("16", "18"):
            r.step(f"#{size} from a fixture canopy", "the canopy exception is only for wires smaller than #14",
                   "counted anyway", "")
        r.step(f"#{size} conductors, each counts once", "count x allowance", f"{count} x {fmt(a)}", f"{fmt(v)} cu in")
        fixed.append(("conductors", f"{count} x #{size} conductors, once each: {count} x {fmt(a)}", v))
    if not all_sizes:
        raise ValueError("Every conductor row has a count of 0. A box with no wires in it has nothing to count. Ask "
                         "the user what lands or splices in the box.")

    def small_counted(k: int):
        """(cu in counted for #16 and #18, wires left out), with k of the wires whose origin was not said taken as
        from the canopy, the biggest first. The exception covers four fixture wires in all: when the wires from the
        canopy come to more than four, it does not apply and every one counts (the reading that leans safe)."""
        out_n = {id(s): s[1] for s in small if s[3]}
        room = k
        for s in sorted((s for s in small if s[3] is None), key=lambda s: -s[2]):
            take = min(room, s[1])
            if take:
                out_n[id(s)] = take
            room -= take
        if sum(out_n.values()) > 4:
            out_n = {}
        counted = sum((s[1] - out_n.get(id(s), 0)) * s[2] for s in small)
        return counted, sum(out_n.values())

    unknown_canopy = any(s[3] is None for s in small)
    said_canopy = sum(s[1] for s in small if s[3])
    if said_canopy > 4:
        r.step("Canopy exception", "up to four fixture wires smaller than #14 from a canopy are left out",
               f"{said_canopy} said to come from a canopy, more than four", "the exception does not apply: all count")

    # ---- long loops: an uncut wire with a loop of 12 in or more counts twice (believed 314.16(B)(1) with 300.14)
    loop_rows = _rows(inputs, "long_loops")
    loops_by_size = {}
    for i, lr in enumerate(loop_rows):
        n = _count(lr, "count", f"long_loops[{i}]")
        lsize = str(need(lr, "size", str)).strip()
        a = _allowance(r, lsize)
        if n == 0:
            r.step(f"#{lsize} long loops", "a row with a count of 0", "0 counted", "0 cu in")
            continue
        loops_by_size[lsize] = loops_by_size.get(lsize, 0) + n
        if loops_by_size[lsize] > by_size.get(lsize, 0):
            raise ValueError(f"long_loops says {loops_by_size[lsize]} #{lsize} wires loop through, but the conductors "
                             f"list has {by_size.get(lsize, 0)} #{lsize}. A loop is one of the wires in the box, so it "
                             "is listed in conductors too. Read both back and ask.")
        r.step(f"#{lsize} wires looped through uncut, 12 in or more: each counts once more",
               "count x allowance, on top of its count in conductors", f"{n} x {fmt(a)}", f"{fmt(n * a)} cu in")
        fixed.append(("conductors", f"{n} x #{lsize} long loops, once more each: {n} x {fmt(a)}", n * a))
    if not loops_by_size:
        r.step("Long loops", "an uncut wire with a loop of 12 in or more counts twice", "you said none, so 0", "0 cu in")

    # ---- grounds. 2017: all grounds once at the largest, and an isolated ground second set once more at its own
    # largest. 2020 and later: every ground that enters, isolated ones included, together: one allowance for up to
    # four and a quarter for each one past four (believed 314.16(B)(5)). A ground that enters from a domed fixture
    # canopy and ends in the box is not counted (believed 314.16(B)(1) Exception).
    def ground_rows(key: str, word: str):
        rows = []
        for i, g in enumerate(_rows(inputs, key)):
            gsize = str(need(g, "size", str)).strip()
            n = _count(g, "count", f"{key}[{i}]", ask="Ask how many grounds of that size. Do not guess.")
            _allowance(r, gsize)
            canopy = None
            if key == "grounds":
                raw = g.get("from_fixture_canopy")
                canopy = None if raw in (None, "") else yes_no(raw, f"{key}[{i}].from_fixture_canopy")
            if n == 0:
                r.step(f"#{gsize} {word}", "a row with a count of 0", "0 counted", "0 cu in")
                continue
            if canopy:
                r.step(f"#{gsize} {word} from a fixture canopy", "a ground that enters from a domed canopy and ends "
                       "in the box is not counted", f"{n} left out", "0 cu in")
            rows.append((gsize, n, canopy))
        return rows

    g_rows = ground_rows("grounds", "grounds")
    iso_rows = ground_rows("isolated_grounds", "isolated grounds")
    g_sizes = [g[0] for g in g_rows]
    iso_sizes = [g[0] for g in iso_rows]
    editions = [edition] if edition else ["2017", "later"]
    unknown_small = any(s[3] is None for s in small)

    def one_set(rows, later):
        """(cu in, how) for one set of (size, count) rows."""
        rows = [x for x in rows if x[1] > 0]
        if not rows:
            return 0.0, ""
        n = sum(x[1] for x in rows)
        gmax = _largest([x[0] for x in rows])
        a = _allowance(r, gmax)
        over = max(0, n - 4) if later else 0
        how = f"{n} at #{gmax}: 1 x {fmt(a)}" + (f" + {over} x 0.25 x {fmt(a)}" if over else "")
        return a + 0.25 * a * over, how

    def ground_parts(later: bool, gnd_off: bool):
        """The ground lines for one count. gnd_off: one ground whose origin was not said is taken as the fixture's
        own from a canopy, the lightest such choice."""
        main = [(x[0], x[1], x[2]) for x in g_rows if not x[2]]
        options = [main]
        if gnd_off:
            options = []
            for j, x in enumerate(main):
                if x[2] is None:
                    options.append(main[:j] + [(x[0], x[1] - 1, None)] + main[j + 1:])
        iso = [(x[0], x[1]) for x in iso_rows]
        best = None
        for m in options:
            m = [(x[0], x[1]) for x in m]
            if later:
                v, how = one_set(m + iso, True)
                parts = [("grounds", f"all grounds, isolated included, {_LATER}: {how}", v)] if how else []
            else:
                v1, h1 = one_set(m, False)
                v2, h2 = one_set(iso, False)
                parts = (([("grounds", f"grounds, 2017: {h1}", v1)] if h1 else [])
                         + ([("isolated grounds", f"isolated grounds, a second set, 2017: {h2}", v2)] if h2 else []))
            total = sum(p[2] for p in parts)
            if best is None or total < best[0] - 1e-12:
                best = (total, parts)
        return best[1]

    for later_name in editions:
        later = later_name == "later"
        tag = "2017" if not later else _LATER
        rule = ("all grounds once at the largest; an isolated ground second set once more at its largest"
                if not later else "every ground that enters, isolated ones included: 1 x allowance of the largest, "
                                  "+ 0.25 x that allowance for each one past four")
        for cat, how, v in ground_parts(later, False):
            r.step(f"Grounds, {tag} count", rule, how, f"{fmt(v)} cu in")
    if not g_sizes:
        r.step("Grounds", "all grounds together count once at the largest",
               "rows given with a count of 0, so 0 counted" if _rows(inputs, "grounds") else "you said none, so 0",
               "0 cu in")
    if not iso_sizes:
        r.step("Isolated grounds", "a second set for isolated ground receptacles",
               "you said none, so 0", "0 cu in")

    # ---- clamps, studs, hickeys at the largest wire in the box, device wires included (believed 314.16(B)(2))
    devices = _rows(inputs, "devices")
    dev_rows = []
    for i, d in enumerate(devices):
        n_d = _count(d, "count", f"devices[{i}]", ask="Ask how many of that device. Do not guess.", maximum=20)
        name = str(name_text(d.get("name"), f"devices[{i}].name") or "device")
        if n_d and re.search(r"\bterminal[ -]+block\b", name, flags=re.IGNORECASE):
            raise ValueError("A terminal block assembly needs a separate box-fill check under the adopted code. "
                             "The 2023 NEC counts these under 314.16(B)(6).")
        dsize = str(d.get("largest_conductor") or "").strip()
        gangs_given = d.get("gangs") not in (None, "")
        gangs = _count(d, "gangs", f"devices[{i}]", default=1, maximum=6)
        if gangs < 1:
            raise ValueError(f"Input 'devices[{i}].gangs' is 0. A device fills at least one gang. Ask the user.")
        if n_d == 0:
            if dsize:
                _allowance(r, dsize)
            r.step(f"{name}", "a row with a count of 0", "0 counted", "0 cu in")
            continue
        if not dsize:
            raise ValueError(f"Missing input: largest_conductor for device '{name}'. "
                             "Ask the biggest wire landing on it. Do not guess.")
        if not gangs_given and _WIDE_WORDS.search(name.lower()):
            raise ValueError(f"Device '{name}' sounds wider than one gang, and devices[{i}].gangs was not given. A "
                             "device that fills two gangs counts four wires. Ask how many gangs it fills, and give "
                             "it as gangs.")
        dev_rows.append((name, n_d, dsize, gangs, gangs_given))

    biggest = _largest(all_sizes + g_sizes + iso_sizes + [d[2] for d in dev_rows])
    big_a = _allowance(r, biggest)
    clamps = _count(inputs, "internal_clamps", "", ask="Ask if there are any cable clamps inside the box. If none, "
                    "say 0. Do not guess.", maximum=20)
    if clamps > 0:
        r.step("Internal cable clamps count once, at the largest wire in the box, device wires included",
               "1 x allowance of the largest wire", f"{clamps} clamp(s), largest #{biggest}: 1 x {fmt(big_a)}",
               f"{fmt(big_a)} cu in")
        fixed.append(("clamps", f"{clamps} internal clamp(s), once at #{biggest}: 1 x {fmt(big_a)}", big_a))
    else:
        r.step("Internal cable clamps", "one or more count once at the largest wire", "you said none, so 0",
               "0 cu in")

    hardware = {}
    for key, word, cat in (("fixture_studs", "fixture stud", "studs"), ("hickeys", "hickey", "hickeys")):
        cnt = _count(inputs, key, "", ask=f"Ask if there is a {word} in the box. If none, say 0. One counts as a "
                     "wire. Do not guess.", maximum=20)
        hardware[key] = cnt
        if cnt > 0:
            r.step(f"{word.capitalize()}s count once for the type, however many, at the largest wire",
                   "1 x allowance of the largest wire", f"{cnt} {word}(s), largest #{biggest}: 1 x {fmt(big_a)}",
                   f"{fmt(big_a)} cu in")
            fixed.append((cat, f"{cnt} {word}(s), once for the type at #{biggest}: 1 x {fmt(big_a)}", big_a))
        else:
            r.step(f"{word.capitalize()}s", "one or more count once for the type at the largest wire",
                   "you said none, so 0", "0 cu in")

    # ---- devices: two allowances for each gang the device fills (believed 314.16(B)(4))
    yokes = 0
    for name, n_d, dsize, gangs, gangs_given in dev_rows:
        a = _allowance(r, dsize)
        v = 2 * gangs * a * n_d
        yokes += n_d * gangs
        if gangs == 1:
            r.step(f"{name}: each yoke counts twice, at the largest wire on it",
                   "count x 2 x allowance", f"{n_d} x 2 x {fmt(a)}" + ("" if gangs_given else ", one gang"),
                   f"{fmt(v)} cu in")
            fixed.append(("devices", f"{n_d} {name}, twice each at #{dsize}: {n_d} x 2 x {fmt(a)}", v))
        else:
            r.step(f"{name}: {gangs} gangs, twice for each gang, at the largest wire on it",
                   "count x 2 x gangs x allowance", f"{n_d} x 2 x {gangs} x {fmt(a)}", f"{fmt(v)} cu in")
            fixed.append(("devices", f"{n_d} {name}, {gangs} gangs, twice per gang at #{dsize}: "
                                     f"{n_d} x 2 x {gangs} x {fmt(a)}", v))
    if not dev_rows:
        r.step("Devices", "each yoke counts twice at the largest wire on it", "you said none, so 0", "0 cu in")

    # ---- every count that could apply, from what the user did not say
    # How many of the fixture wires whose origin was not said came from the canopy: anywhere from none to all.
    n_unknown_small = sum(s[1] for s in small if s[3] is None)
    canopy_cases = list(range(n_unknown_small + 1))
    # A ground whose origin was not said may be the fixture's own, but only where something says a fixture is
    # there: fixture-size wires, a fixture stud, or a hickey. Otherwise it is counted and no question is asked.
    fixture_hint = bool(small) or hardware.get("fixture_studs", 0) > 0 or hardware.get("hickeys", 0) > 0
    gnd_cases = [False, True] if fixture_hint and any(x[2] is None for x in g_rows) else [False]
    cases = []
    for ed in editions:
        for uc in canopy_cases:
            for go in gnd_cases:
                parts = list(fixed)
                sv, left_out = small_counted(uc)
                if small:
                    n_small = sum(s[1] for s in small)
                    if left_out:
                        if sv:
                            parts.append(("conductors", f"{n_small - left_out} counted, {left_out} canopy fixture "
                                                        "wires left out", sv))
                    else:
                        parts.append(("conductors", f"{n_small} #16 or #18 fixture wires, once each", sv))
                parts += ground_parts(ed == "later", go)
                used = sum(p[2] for p in parts)
                cases.append({"ed": ed, "canopy": uc, "gnd": go, "parts": parts, "used": used,
                              "ok": used <= total_vol + 1e-9, "left_out": left_out})

    # The canopy ground is only a question when it is the difference: the box fails with every ground counted and
    # fits with the fixture's ground left out. Otherwise the counted ground stands and the lighter count is not shown.
    if len(gnd_cases) > 1 and (all(c["ok"] for c in cases if not c["gnd"])
                               or not any(c["ok"] for c in cases if c["gnd"])):
        cases = [c for c in cases if not c["gnd"]]
        gnd_cases = [False]

    def label(cs):
        bits = []
        if len(editions) > 1:
            bits.append("2017" if cs["ed"] == "2017" else _LATER)
        if unknown_canopy:
            bits.append(f"{cs['canopy']} of the {n_unknown_small} unsaid fixture wires from a canopy")
        if len(gnd_cases) > 1:
            bits.append("a ground from the canopy" if cs["gnd"] else "every ground counted")
        return ", ".join(bits)

    for cs in cases:
        lab = label(cs)
        r.step("Total volume needed" + (f", {lab}" if lab else ""), "sum of every allowance",
               " + ".join(fmt(p[2]) for p in cs["parts"]), f"{fmt(cs['used'])} cu in")
        r.step("How full" + (f", {lab}" if lab else ""), "needed / box volume x 100",
               f"{fmt(cs['used'])} / {fmt(total_vol)} x 100", f"{edge_pct(cs['used'] / total_vol * 100, (100.0,))}%")

    heavy = max(cases, key=lambda c: c["used"])
    light = min(cases, key=lambda c: c["used"])
    all_ok = all(c["ok"] for c in cases)
    all_fail = not any(c["ok"] for c in cases)

    def matters(field, values):
        """Does this unknown alone change the verdict, with the others held?"""
        if len(values) < 2:
            return False
        for other in cases:
            for flip in cases:
                same_rest = all(other[k] == flip[k] for k in ("ed", "canopy", "gnd") if k != field)
                if same_rest and other[field] != flip[field] and other["ok"] != flip["ok"]:
                    return True
        return False

    questions = []
    if matters("ed", editions):
        e17 = max(c["used"] for c in cases if c["ed"] == "2017")
        e20 = max(c["used"] for c in cases if c["ed"] == "later")
        questions.append(f"Which code edition is the job under? Counted the 2017 way it needs {fmt(e17)} cu in; "
                         f"the {_LATER} way, every ground together with a quarter for each past four, it needs {fmt(e20)}.")
    if matters("canopy", canopy_cases):
        c_hi = max(c["used"] for c in cases if c["canopy"] == 0)
        c_top = max(c["used"] for c in cases if c["canopy"] == n_unknown_small)
        which = "wire" if n_unknown_small == 1 else "wires"
        questions.append(f"How many of the {n_unknown_small} #16 or #18 fixture {which} whose origin was not said come "
                         "in from a domed fixture canopy and end in this box? Split the rows and say "
                         f"from_fixture_canopy on each. None of them from a canopy, it needs {fmt(c_hi)} cu in; all "
                         f"of them, {fmt(c_top)}. The exception lets off four fixture wires in all and none when "
                         "more than four come from the canopy.")
    if matters("gnd", gnd_cases):
        g_on = max(c["used"] for c in cases if not c["gnd"])
        g_off = min(c["used"] for c in cases if c["gnd"])
        questions.append("Does the ground come in from a domed fixture canopy and end in this box? Say "
                         f"from_fixture_canopy on its row. Counted it needs {fmt(g_on)} cu in; left out, {fmt(g_off)}.")

    vol_s = fmt(total_vol)
    pct_h = heavy["used"] / total_vol * 100
    pct_l = light["used"] / total_vol * 100
    if abs(heavy["used"] - light["used"]) < 1e-9:
        headline = f"{fmt(heavy['used'])} of {vol_s} cu in ({edge_pct(pct_h, (100.0,))}%)"
    else:
        headline = (f"{fmt(light['used'])} to {fmt(heavy['used'])} of {vol_s} cu in ({edge_pct(pct_l, (100.0,))}% to "
                    f"{edge_pct(pct_h, (100.0,))}%), by the counts that could apply")
    check_name = (f"{fmt(heavy['used'])} cu in needed against {vol_s} cu in in the box"
                  if heavy is light or abs(heavy["used"] - light["used"]) < 1e-9 else
                  f"{fmt(light['used'])} to {fmt(heavy['used'])} cu in needed against {vol_s} cu in in the box")
    if all_ok:
        left = total_vol - heavy["used"]
        r.check(check_name, True, f"Room left: {fmt(left)} cu in" + (", counted the heaviest way that could apply."
                                                                    if len(cases) > 1 else "."))
        state = "pass"
    elif all_fail:
        r.check(check_name, False, f"Over by {never_zero(light['used'] - total_vol, fmt(light['used'] - total_vol))} cu in"
                + (", even counted the lightest way that could apply." if len(cases) > 1 else "."))
        state = "fail"
    else:
        ok_c = [c for c in cases if c["ok"]]
        bad_c = [c for c in cases if not c["ok"]]
        r.check(check_name, True, "MARGINAL. " + " ".join(questions) + f" It fits counted as {label(ok_c[0])} and is "
                f"over by {never_zero(bad_c[-1]['used'] - total_vol, fmt(bad_c[-1]['used'] - total_vol))} cu in counted as {label(bad_c[-1])}.")
        state = "marginal"

    answer = {"box fill": headline}
    if state == "pass":
        left = total_vol - heavy["used"]
        answer["big enough"] = "yes"
        answer["room left"] = f"{fmt(left)} cu in"
        if not existing_box_only:
            room_in = int(left // big_a)
            answer["room left"] += (f", room for {room_in} more #{biggest}" if room_in else
                                    f", not enough for one more #{biggest}")
    elif state == "fail":
        answer["big enough"] = "no"
        answer["room left"] = f"over by {never_zero(light['used'] - total_vol, fmt(light['used'] - total_vol))} cu in"
    else:
        answer["big enough"] = "MARGINAL. " + " ".join(questions)
        answer["room left"] = (f"{fmt(total_vol - light['used'])} cu in left counted the light way, over by "
                               f"{never_zero(heavy['used'] - total_vol, fmt(heavy['used'] - total_vol))} cu in "
                               "counted the heavy way")
    if edition:
        answer["code edition"] = ("2017 ground count" if edition == "2017" else f"{_LATER} ground count") + (
            ", the edition Chicago adopts (14E-1-010)" if in_chicago else "")
    elif any(c["ed"] == "later" and c["used"] != next(d["used"] for d in cases if d["ed"] == "2017"
                                                       and d["canopy"] == c["canopy"] and d["gnd"] == c["gnd"]) for c in cases):
        answer["code edition"] = ("not given. The 2017 and the 2020 and later ground counts differ here and both were "
                                  "worked" + ("; the verdict depends on which." if matters("ed", editions) else
                                              "; the edition alone does not change the verdict."))
    else:
        answer["code edition"] = ("not given. The 2017 and the 2020 and later ground counts come out the same "
                                  "here.")
    if small:
        n_small = sum(s[1] for s in small)
        if unknown_canopy:
            answer["fixture wires"] = (f"{n_small} fixture wires #16 or #18, where they come from not said. Worked with every number of them from a canopy"
                                       + ("; the verdict depends on which." if matters("canopy", canopy_cases)
                                          else "; same verdict either way."))
        elif heavy["left_out"]:
            answer["fixture wires"] = f"{heavy['left_out']} from a fixture canopy, left out by the canopy exception"
        else:
            answer["fixture wires"] = f"{n_small} fixture wires #16 or #18, counted"
    if unmarked_zero:
        answer["extension"] = ("; ".join(unmarked_zero) + ": not a standard size in the box table and not marked, so "
                               "it counts 0. Give its marked cubic inches if it has them.")
    if not existing_box_only:
        # Find a standard box that holds the heaviest count and takes the devices.
        std = tables.TABLES["box_volume_standard"]["values"]
        r.use_table("box_volume_standard")
        r.use_table("box_yokes_max")
        most_yokes = max(int(v) for v in tables.TABLES["box_yokes_max"]["values"].values())
        need_h = heavy["used"]
        candidates = sorted(((v, k) for k, v in std.items() if _yokes_max(k) >= yokes), key=lambda t: t[0])
        smallest = next((k for v, k in candidates if v + marked >= need_h - 1e-9), None)   # an extension fits only the user's box
        if yokes > most_yokes:
            why_none = (f"none in the table takes {yokes} gangs of devices. The most any box here takes is {most_yokes}. "
                        "Gang boxes are not in this pack: use the cubic inches stamped in the gang box.")
        else:
            why_none = "none in the table. Go to a bigger box or a pull box."
        r.step("Smallest box in the table that holds it" + (f" and takes {yokes} gang{'s' if yokes != 1 else ''} of "
                                                           "devices" if yokes else ""),
               "first box whose volume (plus your marked ring, not an extension made for your box) covers the heaviest count"
               + (", with room for that many yokes" if yokes else ""),
               f"{fmt(need_h)} cu in needed, marked ring {fmt(marked)} cu in" + (f", {yokes} gangs" if yokes else ""),
               f"{smallest} ({fmt(std[smallest])} cu in)" if smallest else why_none)
        answer["smallest box in the table that works"] = smallest or why_none
    answer["not checked"] = ("Pigtails that start and end in the box are not counted. Box and ring fit and local "
                             "amendments are not checked. This result assumes no terminal block assemblies.")
    r.answer = answer

    r.warn("Pigtails and jumpers that start and end in the box do not count. A ground that comes in from a domed "
           "fixture canopy and ends in the box is left out only when you say so on its row.")
    r.warn("A mud ring or extension adds volume when its cubic inches are marked on it, or when it is a standard size "
           "in the box table. Unmarked and not a standard size, it counts zero.")
    if in_chicago:
        r.warn("In the City of Chicago the 2017 ground count is used: Chicago adopts the 2017 NEC (14E-1-010) and "
               "leaves box fill, 314.16, as it is. All grounds count once at the largest, and an isolated ground "
               "second set once more.")
    else:
        counted = ("the 2017 count is used here" if edition == "2017" else
                   "the 2020 and later count is used here" if edition == "later" else
                   "both counts are worked here because the edition was not given")
        r.warn("The ground count changed in 2020: a quarter allowance for every ground past four, with isolated "
               "grounds counted in the same group. Under 2017 an isolated ground second set counts on its own. "
               f"Here {counted}.")
    if state == "fail":
        warning = "Too full is a real problem: crowded splices get nicked, devices get forced in, and heat builds."
        if not existing_box_only:
            warning += " Go deeper, go to 4-11/16, or add an extension."
        r.warn(warning)
    r.warn("Conductors 4 AWG and larger are not box fill. Size that box as a pull box.")
    if total_vol > 100:
        r.warn(f"A box this size, {fmt(total_vol)} cu in, is usually a pull box or a junction box. If it holds #4 or "
               "larger, it is sized as a pull box by its length and width, not by cubic inches. Run pull-box.")
    r.figure_svg = _figure(box_label, total_vol, extra, heavy["parts"], heavy["used"], light["used"], state)
    return r


_COLORS = {"conductors": svg.ACCENT, "grounds": svg.OK, "isolated grounds": svg.OK, "clamps": svg.SECONDARY,
           "studs": svg.MUTED, "hickeys": svg.MUTED, "devices": svg.INK}


def _figure(box_label, vol, extra, parts, used, light_used, state) -> str:
    sub = f"{box_label}" + (f" plus {fmt(extra)} cu in of ring or extension" if extra else "") \
        + ", counted volume against the box"
    c = svg.Canvas(900, 560, "Box fill", sub)
    span = (f"{fmt(used)} cu in needed" if abs(used - light_used) < 1e-9 else
            f"{fmt(light_used)} to {fmt(used)} cu in needed")
    head = f"{span}, {fmt(vol)} cu in in the box ({edge_pct(used / vol * 100, (100.0,))}%)"
    if state == "marginal":
        c.tag(60, 112, "MARGINAL  " + head, svg.BG, svg.SECONDARY, svg.INK, 14, anchor="start")
    else:
        c.verdict(60, 112, state == "pass", head)

    x0, bw, by, bh = 60.0, 760.0, 160.0, 56.0
    full = max(vol, used)
    s = bw / full
    # the box outline: its volume. The bar is the heaviest count that could apply.
    c.rect(x0, by, vol * s, bh, svg.BG, svg.INK, 1.5, rx=3)
    x = x0
    for cat, _, v in parts:
        w = v * s
        c.rect(x, by + 4, w, bh - 8, _COLORS.get(cat, svg.ACCENT), svg.WHITE, 1, opacity=0.95)
        if w > 46:
            c.text(x + w / 2, by + bh / 2 + 5, fmt(v), 12, svg.WHITE, "middle", "600")
        x += w
    if used > vol + 1e-9:
        color = svg.RISK if state == "fail" else svg.SECONDARY
        c.rect(x0 + vol * s, by - 4, (used - vol) * s, bh + 8, "none", color, 2.5, rx=2)
        words = (f"over by {never_zero(used - vol, fmt(used - vol))} cu in" if state == "fail" else
                 f"over by {never_zero(used - vol, fmt(used - vol))} cu in counted the heavy way")
        c.text(x0 + used * s, by - 12, words, 12, color, "end", "600")
    else:
        c.text(x0 + vol * s, by - 12, f"room left {fmt(vol - used)} cu in", 12, svg.SECONDARY, "end", "600")
    c.line(x0 + vol * s, by - 6, x0 + vol * s, by + bh + 6, svg.INK, 3)
    c.dim(x0, by + bh, x0 + vol * s, by + bh, f"box volume {fmt(vol)} cu in", 22)

    y = 300
    c.text(x0, y, "What counts" + (", the heaviest way that could apply" if state != "pass" or
                                   abs(used - light_used) > 1e-9 else ""), 15, svg.INK, "start", "700")
    for i, (cat, detail, v) in enumerate(parts[:7]):
        yy = y + 28 + i * 26
        c.rect(x0, yy - 11, 14, 14, _COLORS.get(cat, svg.ACCENT), "none", 0, rx=3)
        c.text(x0 + 24, yy, detail if len(detail) <= 64 else detail[:61] + "...", 13, svg.INK)
        c.text(x0 + 600, yy, f"{fmt(v)} cu in", 13, svg.INK, "end", "600")
    if len(parts) > 7:
        c.text(x0 + 24, y + 28 + 7 * 26, f"and {len(parts) - 7} more lines on the worksheet", 12, svg.SECONDARY)
    c.caption("Volume to scale as a bar. It is the count the rule makes, not where the wires sit.")
    return c.render()
