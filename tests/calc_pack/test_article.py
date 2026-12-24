"""core.article: 'a' or 'an' in front of a figure, by how it is read aloud. Words only."""
import unittest

import ohmni_calc
from ohmni_calc.core import article


class Article(unittest.TestCase):
    def test_figures_read_with_a_vowel_sound_take_an(self):
        for said in ("8", "11", "18", "80", "83.5", "800", "8,000", "8000", "11,000", "18,500", '8-1/2"'):
            self.assertEqual(article(said), f"an {said}", said)

    def test_other_figures_and_sizes_take_a(self):
        for said in ("1", "60", "100", "110", "118", "180", "1,100", "1/0", "0.8", "#8", '1-1/4"'):
            self.assertEqual(article(said), f"a {said}", said)

    def test_capital_at_the_start_of_a_sentence(self):
        self.assertEqual(article("80", cap=True), "An 80")
        self.assertEqual(article("60", cap=True), "A 60")

    def test_the_wire_derating_answer_reads_an_80_a_device(self):
        r = ohmni_calc.run("wire-derating", {"material": "cu", "size": "3", "insulation": "THHN", "ambient_c": 40,
                                             "ccc": 6, "nipple": "no", "rooftop_in_sun": "no", "wet_location": "no",
                                             "terminals_marked_75c": "yes", "continuous_amps": 0,
                                             "noncontinuous_amps": 80})
        self.assertEqual(r.answer["the load"], "carries it on an 80 A device")


if __name__ == "__main__":
    unittest.main()
