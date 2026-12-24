"""PV string voltage: the highest a string can reach on the coldest morning and the lowest it works at on the
hottest afternoon, against the inverter, the module and the code's voltage limit. Built from
contracts/pv-string-voltage.md."""
from __future__ import annotations

import math

from . import chicago, pv_common, svg, tables
from .core import Result, fmt, need, register, yes_no, article
from .display import side_by_side

EXAMPLE = {
    "voc_volts": 49.5,
    "vmp_volts": 41.6,
    "voc_coeff_pct_per_c": 0.27,
    "pmax_coeff_pct_per_c": 0.34,
    "modules_in_series": 10,
    "coldest": {"ambient_c": -23},
    "hottest": {"ambient_c": 35},
    "inverter_max_dc_volts": 600,
    "mppt_min_volts": 250,
    "mppt_max_volts": 550,
    "mounted_on": "one- or two-family dwelling",
    "module_max_system_volts": 1000,
}

TALK = [
    "Read me the module's open-circuit voltage (Voc) and its maximum-power voltage (Vmp) off the data sheet.",
    "What's the Voc temperature coefficient? It's printed like -0.27 %/C or -134 mV/C. Give me the number without "
    "the minus sign and tell me which unit.",
    "And the Vmp coefficient, or if the sheet only has it, the Pmax (power) coefficient. Again without the minus.",
    "How many modules in series on one string?",
    "What's the coldest design temperature for the site? The code's note points at the ASHRAE extreme annual mean "
    "minimum for the nearest weather station. Look up your own site. I won't assume one.",
    "And the hot design temperature: the ASHRAE 2 percent design dry bulb is the usual pick.",
    "How are the modules mounted? I add 35 C of cell heat over the air unless you have a better figure for an open "
    "rack.",
    "The inverter's maximum DC input voltage, and its MPPT voltage window, low end and high end.",
    "Is the array on a one- or two-family dwelling, on another building, or on the ground?",
    "Any optimizers or microinverters? Plain strings and rapid shutdown units that pass module voltage straight "
    "through are what this works.",
]

_ELECTRONICS = {"none": "none", "no": "none", "plain": "none", "plain string": "none", "string": "none",
                "rapid shutdown": "rsd", "rapid shutdown units": "rsd", "rapid shutdown switches": "rsd",
                "rapid shutdown devices": "rsd", "rsd": "rsd", "mlpe switches": "rsd",
                "optimizers": "optimizers", "optimizer": "optimizers", "dc optimizers": "optimizers",
                "power optimizers": "optimizers", "microinverters": "micro", "microinverter": "micro",
                "micros": "micro", "ac modules": "micro"}
_CRYSTALLINE = {"mono", "monocrystalline", "poly", "polycrystalline", "multi", "multicrystalline", "crystalline",
                "crystalline silicon", "silicon", "perc", "mono perc", "topcon", "n type", "p type", "hjt",
                "heterojunction", "ibc", "half cut", "half cell"}
_THIN = {"thin film", "cdte", "cadmium telluride", "cigs", "amorphous", "a si", "first solar"}


def _electronics(raw) -> str:
    word = " ".join(str(raw).strip().lower().replace("-", " ").replace("_", " ").split())
    if word not in _ELECTRONICS:
        raise ValueError(f"Input 'string_electronics' is {raw!r}. Say none, rapid shutdown units, optimizers, or "
                         "microinverters.")
    return _ELECTRONICS[word]


def _module_type(raw) -> str:
    word = " ".join(str(raw).strip().lower().replace("-", " ").replace("_", " ").split())
    if word in _CRYSTALLINE:
        return "crystalline"
    if word in _THIN:
        return "thin film"
    raise ValueError(f"Input 'module_type' is {raw!r}. Say crystalline silicon (mono, poly, PERC, TOPCon, HJT) or "
                     "thin film (CdTe, CIGS, amorphous). Read it off the data sheet.")


def _voc_coefficient(inputs: dict, voc: float):
    """(percent per C as a magnitude, how it was given), or None when no coefficient was given."""
    given = [k for k in ("voc_coeff_pct_per_c", "voc_coeff_mv_per_c", "voc_coeff_v_per_c")
             if inputs.get(k) not in (None, "")]
    if len(given) > 1:
        raise ValueError("Give the Voc temperature coefficient once, in one unit: " + ", ".join(given) + " were "
                         "all given.")
    if not given:
        return None
    key = given[0]
    if key == "voc_coeff_pct_per_c":
        pct = need(inputs, key, minimum=0.01, maximum=5)
        if pct > 0.6 or pct < 0.1:
            raise ValueError(f"A Voc coefficient of {pct:g} %/C is outside what silicon and thin-film modules print "
                             "(about 0.1 to 0.6 %/C). Is it in mV/C or V/C? Read it back off the data sheet.")
        return pct, f"{pct:g} %/C"
    if key == "voc_coeff_mv_per_c":
        mv = need(inputs, key, minimum=1, maximum=2000)
        pct = mv / 1000 / voc * 100
        if pct > 0.6 or pct < 0.1:
            raise ValueError(f"{mv:g} mV/C on {article(format(voc, 'g'))} V module is {pct:.3f} %/C, outside what modules print "
                             "(about 0.1 to 0.6 %/C). Is it per module or per cell, or in another unit? Read it back.")
        return pct, f"{mv:g} mV/C ({pct:.3f} %/C on {voc:g} V)"
    v = need(inputs, key, minimum=0.001, maximum=2000)
    pct = v / voc * 100
    if pct > 0.6:
        raise ValueError(f"{v:g} V/C on {article(format(voc, 'g'))} V module would be {pct:.1f} %/C. That is millivolts: "
                         f"{v:g} mV/C is {v / 1000:g} V/C. Give it as voc_coeff_mv_per_c, or read it back.")
    if pct < 0.1:
        raise ValueError(f"{v:g} V/C on {article(format(voc, 'g'))} V module is {pct:.3f} %/C, under what modules print. Read it back.")
    return pct, f"{v:g} V/C ({pct:.3f} %/C on {voc:g} V)"


def _of(volts: float, limit: float) -> str:
    """'559.2 V of 600 V'. A string over its limit never prints at it: 600.004 V of 600.000 V, not 600.0 V of 600 V."""
    shown, lim = f"{volts:.1f}", f"{limit:g}"
    if volts > limit + 1e-9:
        shown, lim = side_by_side(volts, limit, shown, lim)
    return f"{shown} V of {lim} V"


def _table_factor(t_c: float):
    """(factor, row) from the code's table, None below its last row. A temperature between two rows takes the colder
    row (the higher factor); 25 C and warmer takes no correction."""
    if t_c >= 25:
        return 1.0, "25 C or warmer, no correction"
    rows = tables.TABLES["pv_voltage_temperature_factors"]["values"]
    for name, (warm, cold, factor) in rows.items():
        if t_c >= cold:
            return factor, name
    return None, None


@register("pv-string-voltage", "Highest PV string voltage on the coldest morning and lowest working voltage on the "
          "hottest afternoon, against the inverter, the module and the code limit, with the string lengths that work.",
          EXAMPLE, TALK, contract=True)
def pv_string_voltage(inputs: dict) -> Result:
    r = Result("pv-string-voltage", "PV string voltage, coldest and hottest", inputs, {})
    ed = pv_common.edition()
    for t in ("pv_voltage_temperature_factors", "pv_max_system_voltage", "pv_design_figures"):
        r.use_table(t)

    electronics = "none"
    if inputs.get("string_electronics") not in (None, ""):
        electronics = _electronics(inputs["string_electronics"])
    if electronics == "optimizers":
        raise ValueError("With DC optimizers the string voltage is set by the optimizers, not the modules, and the "
                         "optimizer maker publishes its own string-length rules. This calculator works plain strings "
                         "only. Use the maker's designer tool and data sheet.")
    if electronics == "micro":
        raise ValueError("Microinverters and AC modules have no DC string: each module feeds its own inverter. "
                         "There is no string voltage to work. Check the microinverter's DC input range against one "
                         "module instead, from the data sheets.")

    voc = need(inputs, "voc_volts", minimum=5, maximum=300)
    vmp = need(inputs, "vmp_volts", minimum=3, maximum=300)
    if vmp >= voc:
        raise ValueError(f"Vmp ({vmp:g} V) has to be lower than Voc ({voc:g} V). The two are probably swapped. "
                         "Read them back off the data sheet.")
    if vmp < 0.6 * voc:
        raise ValueError(f"Vmp ({vmp:g} V) is under 60 percent of Voc ({voc:g} V). Modules run about 75 to 88 "
                         "percent. Is one of them for a different module, or a string total? Read them back.")
    n = need(inputs, "modules_in_series", int, minimum=1, maximum=80)
    t_cold, cold_said = pv_common.temperature_c(inputs, "coldest", -60, 30)
    t_hot, hot_said = pv_common.temperature_c(inputs, "hottest", 5, 55)
    if t_hot <= t_cold:
        raise ValueError(f"The hot design temperature ({hot_said}) has to be above the cold one ({cold_said}). Are "
                         "they swapped?")
    inv_max = need(inputs, "inverter_max_dc_volts", minimum=50, maximum=1600)
    mppt_lo = need(inputs, "mppt_min_volts", minimum=20, maximum=1600)
    mppt_hi = need(inputs, "mppt_max_volts", default=0.0, minimum=0, maximum=1600) or None
    if mppt_lo >= inv_max:
        raise ValueError(f"The MPPT low end ({mppt_lo:g} V) has to be under the inverter's maximum input "
                         f"({inv_max:g} V). Read the inverter data sheet again.")
    if mppt_hi is not None and not mppt_lo < mppt_hi <= inv_max:
        raise ValueError(f"The MPPT window {mppt_lo:g} to {mppt_hi:g} V has to sit under the maximum input "
                         f"({inv_max:g} V), low end first. Read the inverter data sheet again.")
    where = pv_common.location_word(need(inputs, "mounted_on", str))
    mod_max = need(inputs, "module_max_system_volts", default=0.0, minimum=0, maximum=1600) or None
    if mod_max is not None and mod_max not in (600, 1000, 1500):
        raise ValueError(f"Module maximum system voltage {mod_max:g} V: modules are listed for 600, 1000 or 1500 V. "
                         "Read it back off the module label or data sheet.")
    rise_default = pv_common.figure("cell rise over air C")
    rise_given = inputs.get("cell_rise_c") not in (None, "")
    rise = need(inputs, "cell_rise_c", default=rise_default, minimum=10, maximum=50)

    # ---- the coldest morning: open-circuit voltage
    coeff = _voc_coefficient(inputs, voc)
    module_type = None
    if inputs.get("module_type") not in (None, ""):
        module_type = _module_type(inputs["module_type"])
    if electronics == "rsd":
        r.step("String electronics", "rapid shutdown units that pass each module's voltage straight through",
               "the string adds up module by module, as a plain string does")
    else:
        r.step("String electronics", "none given", "worked as a plain series string")
    t_factor, t_row = _table_factor(t_cold)
    if coeff is not None:
        pct, how = coeff
        factor = 1 + (25 - t_cold) * pct / 100
        floored = factor < 1
        factor = max(factor, 1.0)
        voc_cold = voc * factor
        method = "coefficient"
        r.step("Voc per module on the coldest morning (the maker's coefficient method)",
               "Voc x (1 + (25 - coldest C) x coefficient / 100); cells sit at the air temperature before sunrise",
               f"{voc:g} x (1 + (25 - ({t_cold:.1f})) x {pct:.4g} / 100)" + (
                   "; the site never gets colder than 25 C, so no lower than the rated Voc" if floored else ""),
               f"{voc_cold:.2f} V")
        r.step("Where the coefficient comes from", how, "the module's own data sheet")
        if t_factor is not None:
            r.step("For comparison, the code's table method (crystalline silicon only)",
                   f"Voc x the table factor for {t_row} C", f"{voc:g} x {t_factor:.2f}",
                   f"{voc * t_factor:.2f} V per module, {voc * t_factor * n:.1f} V for {n} in series")
    else:
        if module_type is None:
            raise ValueError("Missing input: voc_coeff_pct_per_c. Read the Voc temperature coefficient off the data "
                             "sheet (or give voc_coeff_mv_per_c). If the sheet has none, give module_type: the code's "
                             "table works only for crystalline silicon.")
        if module_type == "thin film":
            raise ValueError("A thin-film module has no table in the code: its voltage has to be corrected with the "
                             "maker's coefficient. Read voc_coeff_pct_per_c off the data sheet.")
        if t_factor is None:
            raise ValueError(f"{cold_said} is colder than the code's table goes (-40 C). Use the maker's coefficient: "
                             "give voc_coeff_pct_per_c.")
        factor = t_factor
        voc_cold = voc * factor
        method = "table"
        r.step("Voc per module on the coldest morning (the code's table method, crystalline silicon)",
               f"Voc x the table factor for {t_row} C; between two rows the colder row is used",
               f"{voc:g} x {factor:.2f}", f"{voc_cold:.2f} V")
    if module_type == "thin film" and coeff is not None:
        r.warn("Thin film: the maker's coefficient governs, and some thin-film modules run above their rated Voc for "
               "weeks after install. Check the data sheet for a first-weeks voltage.")
    string_max = voc_cold * n
    r.step("Highest string voltage", "Voc per module on the coldest morning x modules in series",
           f"{voc_cold:.2f} x {n}", f"{string_max:.1f} V")

    limits = pv_common.rule("pv_max_system_voltage", str(ed))
    code_limit = float(limits[where])
    r.step("Code limit for where the array sits", f"maximum PV system voltage on {pv_common.LOCATION_WORDS[where]}",
           f"NEC {ed} (believed to match 690.7)", f"{code_limit:g} V")
    governing = [("the inverter's maximum input", inv_max), ("the code limit", code_limit)]
    # NEC 2017 still had Part IX of Article 690 for systems over 1000 V, which this calculator does not work
    part_ix = ed == 2017 and string_max > 1000 + 1e-9
    if mod_max is not None:
        governing.append(("the module's maximum system voltage", mod_max))
    limit_name, limit = min(governing, key=lambda g: g[1])
    r.step("Limit the string has to stay under", "the lowest of " + ", ".join(f"{n_} {v:g} V" for n_, v in governing),
           "", f"{limit:g} V, {limit_name}")
    max_n = math.floor(limit / voc_cold + 1e-9)
    r.step("Most modules per string", "limit / Voc per module on the coldest morning, rounded down",
           f"{limit:g} / {voc_cold:.2f} = {limit / voc_cold:.3f}", str(max_n))

    r.check(f"Highest string voltage against the inverter's maximum input: {_of(string_max, inv_max)}",
            string_max <= inv_max + 1e-9,
            f"{n} modules x {voc_cold:.2f} V on a {cold_said} morning. Over the inverter's maximum input, the "
            "inverter can be damaged and its listing no longer covers it." if string_max > inv_max + 1e-9 else
            f"{n} modules x {voc_cold:.2f} V on a {cold_said} morning.")
    if part_ix and string_max <= code_limit + 1e-9:
        # held, not failed: NEC 2017 allows it off a building, under Part IX, which this calculator does not work
        r.check(f"Code voltage limit: {_of(string_max, code_limit)} on {pv_common.LOCATION_WORDS[where]}",
                True, "MARGINAL. Over 1000 V in NEC 2017 also takes Part IX of Article 690 (believed to match 690.7 "
                "and Part IX), which this calculator does not work. Have the engineer of record confirm the over-1000 V "
                "design.")
    else:
        r.check(f"Code voltage limit: {_of(string_max, code_limit)} on {pv_common.LOCATION_WORDS[where]}",
                string_max <= code_limit + 1e-9,
                f"Believed to match 690.7 in NEC {ed}; check your book."
                + (" NEC 2023 also has 690.31(G) for dc circuits over 1000 V on the outside of a building other than "
                   "a dwelling, only with no habitable rooms in it and under 10 ft above grade (believed to match; "
                   "check your book). This calculator does not work it; have the engineer of record confirm."
                   if ed == 2023 and where == "building" and string_max > code_limit + 1e-9 else ""))
    if mod_max is not None:
        r.check(f"Module maximum system voltage: {_of(string_max, mod_max)}", string_max <= mod_max + 1e-9,
                "The module's listing sets the most voltage it may sit in.")
    else:
        r.warn("The module's own maximum system voltage (600, 1000 or 1500 V on its label) was not given. Check the "
               "string against it too.")

    # ---- the hottest afternoon: working voltage
    vmp_pct = need(inputs, "vmp_coeff_pct_per_c", default=0.0, minimum=0, maximum=5) or None
    pmax_pct = need(inputs, "pmax_coeff_pct_per_c", default=0.0, minimum=0, maximum=5) or None
    for name, val in (("vmp_coeff_pct_per_c", vmp_pct), ("pmax_coeff_pct_per_c", pmax_pct)):
        if val is not None and not 0.1 <= val <= 0.7:
            raise ValueError(f"Input '{name}' is {val:g} %/C, outside 0.1 to 0.7, the range modules print. Is it "
                             "in another unit? Read it back.")
    if vmp_pct is None and pmax_pct is None:
        raise ValueError("Missing input: vmp_coeff_pct_per_c. Read the Vmp temperature coefficient off the data "
                         "sheet, or the Pmax (power) coefficient as pmax_coeff_pct_per_c. Without one the hot-day "
                         "working voltage cannot be worked.")
    allowance = pv_common.figure("current coefficient allowance pct per C")
    if vmp_pct is not None:
        light_pct, heavy_pct = vmp_pct, vmp_pct
        r.step("Working voltage coefficient", "the Vmp coefficient off the data sheet", "", f"{vmp_pct:g} %/C")
        if pmax_pct is not None:
            r.step("Power coefficient given too", "not needed: the Vmp coefficient is used", "", f"{pmax_pct:g} %/C")
    else:
        light_pct, heavy_pct = pmax_pct, pmax_pct + allowance
        r.step("Working voltage coefficient, from the power coefficient (worked both ends)",
               "light end: the Pmax coefficient; heavy end: Pmax coefficient + the pack's 0.06 %/C for the part the "
               "current takes", f"{pmax_pct:g} and {pmax_pct:g} + {allowance:g}",
               f"{light_pct:g} %/C to {heavy_pct:g} %/C")
    heavy_rise = max(rise, rise_default)
    if rise_given:
        r.step("Cell heat over the air", "the figure given", f"{rise:g} C" + (
            f"; the pack's {rise_default:g} C is kept as the heavy end" if rise < rise_default else ""),
               f"{rise:g} C")
    else:
        r.step("Cell heat over the air", f"the pack's default, the heavy end for modules close to a roof",
               "", f"{rise:g} C")
    t_cell_light, t_cell_heavy = t_hot + rise, t_hot + heavy_rise
    vmp_light = vmp * (1 - (t_cell_light - 25) * light_pct / 100)
    vmp_heavy = vmp * (1 - (t_cell_heavy - 25) * heavy_pct / 100)
    r.step("Vmp per module on the hottest afternoon",
           "Vmp x (1 - (air C + cell rise - 25) x coefficient / 100)",
           f"{vmp:g} x (1 - ({t_hot:.1f} + {rise:g} - 25) x {light_pct:g} / 100)" + (
               "" if (vmp_light == vmp_heavy) else
               f"; heavy end {vmp:g} x (1 - ({t_hot:.1f} + {heavy_rise:g} - 25) x {heavy_pct:g} / 100)"),
           f"{vmp_light:.2f} V" + ("" if vmp_light == vmp_heavy else f" to {vmp_heavy:.2f} V"))
    low_light, low_heavy = vmp_light * n, vmp_heavy * n
    r.step("Lowest working string voltage", "Vmp per module on the hottest afternoon x modules in series",
           f"{vmp_light:.2f} x {n}" + ("" if low_light == low_heavy else f" and {vmp_heavy:.2f} x {n}"),
           f"{low_light:.1f} V" + ("" if low_light == low_heavy else f" to {low_heavy:.1f} V"))
    min_n = math.ceil(mppt_lo / vmp_heavy - 1e-9)
    min_n_light = math.ceil(mppt_lo / vmp_light - 1e-9)
    # the fewest in words: the heavy-end count, with the light end's beside it when the two differ
    fewest = str(min_n) if min_n_light == min_n else f"{min_n} ({min_n_light} at the light end)"
    r.step("Fewest modules per string", "MPPT low end / Vmp per module on the hottest afternoon, rounded up "
           "(at the heavy end)", f"{mppt_lo:g} / {vmp_heavy:.2f} = {mppt_lo / vmp_heavy:.3f}" + (
               "" if min_n_light == min_n else f"; light end {mppt_lo:g} / {vmp_light:.2f} = "
               f"{mppt_lo / vmp_light:.3f}"), fewest)
    need_what = []
    if vmp_pct is None:
        need_what.append("the Vmp coefficient off the data sheet (the power coefficient was used)")
    if heavy_rise > rise:
        need_what.append(f"the maker's cell temperature data for this mounting (the {rise:g} C given is under "
                         f"the pack's {rise_default:g} C)")
    settle = " and ".join(need_what)
    if low_heavy >= mppt_lo - 1e-9:
        r.check(f"Lowest working voltage against the MPPT low end: {low_heavy:.1f} V, low end {mppt_lo:g} V", True,
                f"On a {hot_said} afternoon with {heavy_rise:g} C of cell heat.")
    elif low_light < mppt_lo - 1e-9:
        r.check(f"Lowest working voltage against the MPPT low end: "
                + (f"{low_heavy:.1f} V" if low_light == low_heavy else f"{low_heavy:.1f} to {low_light:.1f} V")
                + f", low end {mppt_lo:g} V", False,
                f"On a {hot_said} afternoon the string drops under the inverter's tracking window and loses "
                "harvest, or drops off line. This is a design check, not a code limit.")
    else:
        r.check(f"Lowest working voltage against the MPPT low end: {low_heavy:.1f} to {low_light:.1f} V, low end "
                f"{mppt_lo:g} V", True,
                "MARGINAL. Over the low end at the light end and under it at the heavy end. To settle it: "
                + settle + ".")
    # the length works clean only from the heavy-end fewest; between the light and heavy fewest it is MARGINAL,
    # for the same reason the working voltage is
    if min_n_light > max_n:
        length_name = f"String length: no length works, at least {fewest} needed and at most {max_n} allowed"
        length_ok, length_detail = False, ("The hottest-day voltage needs more modules than the coldest-day voltage "
                                           "allows. Pick an inverter with a wider window or a higher input voltage.")
        works = f"no length works: at least {fewest} for the MPPT window, at most {max_n} for the voltage limit"
    else:
        span = (f"{min_n} to {max_n} work" if min_n <= max_n else
                f"{min_n_light} to {max_n} work at the light end only")
        if min_n_light <= n < min_n <= max_n:
            span += f"; {n} works at the light end only"
        length_name = f"String length: {n} modules, where {span}"
        works = f"{span}; you have {n}"
        if n > max_n:
            length_ok, length_detail = False, f"{n} is over the most allowed."
        elif n >= min_n:
            length_ok, length_detail = True, ""
        elif n >= min_n_light:
            length_ok, length_detail = True, (f"MARGINAL. {n} modules clear the MPPT low end at the light end and not "
                                              f"at the heavy end. To settle it: {settle}.")
        else:
            length_ok, length_detail = False, f"{n} is under the fewest the MPPT window needs."
    r.check(length_name, length_ok, length_detail)
    if mppt_hi is not None:
        # the bound takes the heavy-end coefficient: from the power coefficient the working-voltage coefficient
        # can be up to the pack's allowance larger, and a larger one raises the cold voltage
        vmp_cold = vmp * (1 + (25 - t_cold) * heavy_pct / 100) * n
        r.step("Working voltage on the coldest morning, a bound", "Vmp x (1 + (25 - coldest C) x coefficient / 100) "
               "x modules; cells in sun run warmer than the air, so the real figure is lower",
               f"{vmp:g} x (1 + (25 - ({t_cold:.1f})) x {heavy_pct:g} / 100) x {n}", f"{vmp_cold:.1f} V")
        if vmp_cold > mppt_hi + 1e-9:
            r.warn(f"On a cold, bright morning the string's working voltage can reach about {vmp_cold:.0f} V, over the "
                   f"MPPT high end of {mppt_hi:g} V. The inverter works above its window and gives up some harvest "
                   "for those hours. That costs energy, not safety.")

    # ---- the answer, edition words left out so a held job compares like for like
    failed = [c.name for c in r.checks if c.state == "fail"]
    marg = [c for c in r.checks if c.state == "marginal"]
    if failed:
        r.answer["FAILED"] = "; ".join(failed)
    if marg:
        r.answer["MARGINAL"] = "; ".join(c.name for c in marg) + ". " + marg[0].detail.replace("MARGINAL. ", "")
    r.answer["highest string voltage"] = f"{string_max:.1f} V ({n} x {voc_cold:.2f} V on a {cold_said} morning)"
    r.answer["has to stay under"] = f"{limit:g} V, {limit_name}"
    r.answer["modules per string"] = works
    r.answer["lowest working voltage"] = (f"{low_heavy:.1f} V on a {hot_said} afternoon" if low_light == low_heavy else
                                          f"{low_heavy:.1f} to {low_light:.1f} V on a {hot_said} afternoon")
    r.answer["method"] = ("the module maker's temperature coefficient" if method == "coefficient" else
                          "the code's temperature table (crystalline silicon)")

    # ---- what a veteran says out loud
    r.warn("The cold design temperature is the site's, not a guess: the code's note points at the ASHRAE extreme "
           "annual mean minimum design dry bulb temperature for the nearest weather station. Look up your own site.")
    r.warn("At 100 kW or greater, the code also allows a documented, stamped engineering method for the voltage "
           "(believed to match 690.7(A)(3)). This calculator works the coefficient and table methods only.")
    if min_n_light != min_n:
        r.warn(f"At the light end {min_n_light} modules would clear the MPPT low end; {min_n} is the figure that "
               "clears it at the heavy end.")
    if chicago.on():
        r.warn("City of Chicago: the city's amendments to Articles 690 and 705 are not keyed in this pack. Check "
               "Title 14E and the city's solar permit rules.")
    r.warn("Which code applies: " + " ".join(pv_common.edition_lines([
        ("Voltage correction methods", "690.7(A)(1) the maker's coefficient, 690.7(A)(2) Table 690.7(A) for "
         "crystalline silicon, 690.7(A)(3) engineering at 100 kW or greater", "the same numbers", "the same numbers"),
        ("Voltage limits", "600 V dwellings, 1000 V other buildings, 1500 V off buildings; over 1000 V also takes "
         "Part IX",
         "600 V dwellings, 1000 V other buildings, 1500 V off buildings",
         "600 V dwellings, 1000 V other buildings, 1500 V off buildings; new 690.31(G) lets dc circuits over 1000 V "
         "on the outside of a building other than a dwelling under conditions, not worked here"),
    ])) + " " + pv_common.EDITION_NOTE + " Your city or state may amend it; check your local rules.")
    r.warn("This works one string's voltage. Current, wire and fuses are pv-circuit; where the solar ties in is "
           "pv-interconnection.")

    r.figure_svg = _figure(n, voc_cold, string_max, low_light, low_heavy, inv_max, code_limit, mod_max, mppt_lo,
                           mppt_hi, cold_said, hot_said, limit, max_n, min_n, r)
    return r


def _figure(n, voc_cold, string_max, low_light, low_heavy, inv_max, code_limit, mod_max, mppt_lo, mppt_hi,
            cold_said, hot_said, limit, max_n, min_n, r) -> str:
    c = svg.Canvas(900, 560, "PV string voltage", f"{n} modules in series, coldest morning and hottest afternoon")
    # the string of modules across the top
    box_w = min(56, (844 - 4 * (n - 1)) / max(n, 1))
    x0 = 28
    for i in range(n):
        c.rect(x0 + i * (box_w + 4), 92, box_w, 34, svg.ACCENT_TINT, svg.ACCENT, 1.2, rx=2)
    c.text(x0, 146, f"{n} modules in series, {voc_cold:.2f} V each on the coldest morning", 13, svg.SECONDARY)
    # voltage scale, left to right
    top = max(string_max, inv_max, code_limit or 0, mod_max or 0, mppt_hi or 0) * 1.08
    sx, sw = 60, 760

    def px(v):
        return sx + sw * v / top

    y = 300
    c.rect(sx, y - 14, sw, 28, svg.BG, svg.BORDER, 1, rx=4)
    if mppt_hi:
        c.rect(px(mppt_lo), y - 14, px(mppt_hi) - px(mppt_lo), 28, svg.OK_TINT, "none", 0)
        c.text((px(mppt_lo) + px(mppt_hi)) / 2, y + 5, "MPPT window", 12, svg.OK, "middle", "600")
    for v in range(0, int(top) + 1, 100 if top <= 1200 else 200):
        c.line(px(v), y + 14, px(v), y + 20, svg.MUTED, 1)
        c.text(px(v), y + 34, f"{v}", 11, svg.SECONDARY, "middle")
    c.text(sx, y + 52, "volts", 11, svg.SECONDARY)
    # limit lines
    marks = {}
    for v, label in ((inv_max, "inverter max"), (code_limit, "code limit"), (mod_max, "module rating")):
        if v:
            marks.setdefault(v, []).append(label)
    for i, v in enumerate(sorted(marks)):
        c.line(px(v), y - 70, px(v), y + 14, svg.INK, 2)
        c.text(px(v), y - 76 - 16 * i, " and ".join(marks[v]) + f" {v:g} V", 12, svg.INK, "middle", "600")
    over = string_max > limit + 1e-9
    c.line(px(string_max), y - 14, px(string_max), y + 70, svg.RISK if over else svg.ACCENT, 3)
    c.text(px(string_max), y + 88, f"cold {string_max:.1f} V", 13, svg.RISK if over else svg.ACCENT, "middle", "700")
    under = low_light < mppt_lo - 1e-9
    c.line(px(low_heavy), y - 14, px(low_heavy), y + 70, svg.RISK if under else svg.ACCENT, 3)
    hot_label = f"hot {low_heavy:.1f} V" if low_light == low_heavy else f"hot {low_heavy:.0f} to {low_light:.0f} V"
    c.text(px(low_heavy), y + 108, hot_label, 13, svg.RISK if under else svg.ACCENT, "middle", "700")
    c.line(px(mppt_lo), y - 14, px(mppt_lo), y + 14, svg.OK, 2)
    # verdict
    bad = [ch for ch in r.checks if ch.state == "fail"]
    held = [ch for ch in r.checks if ch.state in ("marginal", "hold")]
    vy = 464
    if bad:
        c.verdict(28, vy, False, f"{bad[0].name.split(':')[0]}")
    elif held:
        c.tag(28, vy, "MARGINAL  see the worksheet for what settles it", svg.ACCENT_TINT, svg.ACCENT, svg.INK, 13,
              anchor="start")
    else:
        c.verdict(28, vy, True, f"{n} modules: {string_max:.1f} V cold, {low_heavy:.1f} V hot. {min_n} to {max_n} work")
    c.text(28, 440, f"Coldest morning {cold_said}. Hottest afternoon {hot_said}.", 13, svg.SECONDARY)
    c.caption("String voltage against the inverter and code limits. Not current, wire size, fuses or the tie-in.")
    return c.render()
