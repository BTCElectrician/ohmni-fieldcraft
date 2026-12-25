"""How figures print for people (src/ohmni_calc/display.py)."""
from ohmni_calc.display import at_most, gap, half_up, never_zero, pair


def test_a_half_rounds_up_even_when_binary_arithmetic_leaves_it_a_hair_under():
    assert half_up(356.25) == "356.3"
    assert half_up(125 * 1.25 + 20 - 1e-12) == "176.3"
    assert half_up(1234.55) == "1,234.6"
    assert half_up(-0.04) == "0.0"


def test_two_different_figures_never_print_the_same():
    assert pair(84, 83.98436) == ("84.00", "83.98")
    assert pair(800.0003, 800) == ("800.0003", "800.0000")
    assert pair(700.1, 760) == ("700.1", "760.0")


def test_a_difference_that_is_not_zero_never_prints_as_zero():
    assert gap(0.04) == "0.04"
    assert gap(33.5) == "33.5"
    assert never_zero(0.04, "0") == "0.04"
    assert never_zero(12.0, "12") == "12"


def test_a_ceiling_is_cut_down_never_rounded_up():
    assert at_most(147.958) == "147.9"
    assert at_most(19.958) == "19.9"


def test_huge_figures_print_and_noise_past_the_ninth_decimal_prints_equal():
    assert half_up(1e20) == "100,000,000,000,000,000,000.0"
    assert pair(84.0000000001, 84) == ("84.0", "84.0")


def test_a_negative_ceiling_is_cut_down_too():
    assert at_most(-1.55) == "-1.6"


def test_a_tape_reading_never_prints_minus_zero():
    from ohmni_calc.core import feet_inches, inches
    # -0.01 in is 0 to the sixteenth; it printed -0" (and -1'-12" through feet_inches before the carry fix)
    assert inches(-0.01) == '0"'
    assert feet_inches(-0.01) == '0"'
    assert inches(-0.5) == '-1/2"'
    assert inches(0.0) == '0"'
