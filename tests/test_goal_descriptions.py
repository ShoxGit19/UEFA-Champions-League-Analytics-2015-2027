import unittest

from goal_descriptions import GOAL_DESCRIPTIONS, normalize_goal_description
from sync_excel_to_db import normalize_column_value


class GoalDescriptionTests(unittest.TestCase):
    def test_canonical_values_are_stable(self):
        for category in GOAL_DESCRIPTIONS:
            with self.subTest(category=category):
                self.assertEqual(normalize_goal_description(category), category)

    def test_explicit_scoring_methods(self):
        cases = {
            "right-footed shot": "Right Foot",
            "Left-footed shot": "Left Foot",
            "Close-range right-footed finish from a cross": "Right Foot",
            "Monakodan ijaradagi hujumchi, chap oyoq zarbasi (hisob 1:0)": "Left Foot",
            "Jarima maydonchasi chap tomonidan o'ng oyoq zarbasi (hisob 1:0)": "Right Foot",
            "Close-range header at the far post from a free kick": "Header",
            "Erkin zarbadan bosh bilan (hisob 0:2)": "Header",
            "Bosh bilan, Suarezning deflekt bo'lgan markazlashidan": "Header",
            "Direct free-kick goal": "Free Kick",
            "25 metrdan jarima zarbasi yuqori burchakka": "Free Kick",
            "ind. free kick": "Free Kick",
            "Own goal after deflecting a shot": "Own Goal",
            "Reus zarbasi o'z darvozasiga yozildi": "Own Goal",
            "Qaychi zarba (overhead kick) (hisob 1:1)": "Bicycle Kick",
            "Acrobatic overhead kick after controlling the ball with his chest": "Bicycle Kick",
            "back heel": "Back Heel",
            "First-time volley following a lofted pass": "Volley",
            "Chest finish from a cross": "Right Foot",
            "Burchak zarbasi, to'p Llorente'ning sonidan kirdi": "Right Foot",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(normalize_goal_description(raw), expected)

    def test_assists_and_prior_attempts_do_not_determine_scoring_method(self):
        cases = [
            "Close-range rebound after his initial header was saved",
            "Close-range rebound after Ake's header was saved",
            "Finish following a deflected left-footed shot",
            "Luisao bosh zarbasi Burkidan oldin; Mitroglou to'rga yo'lladi",
            "Aubameyangning orqa tovon uzatmasidan (hisob 1:2)",
            "Gundogan uzatmasidan keyin Sterling orqa tovon bilan uzatdi",
        ]
        for raw in cases:
            with self.subTest(raw=raw):
                self.assertEqual(normalize_goal_description(raw), "Right Foot")

    def test_missing_and_uninformative_values_are_unknown(self):
        for raw in (None, "", " ", "1-1 (hisob 1:1)", "Winning goal",
                    "Open play goal", "Close-range finish", "unrecognized value"):
            with self.subTest(raw=raw):
                self.assertEqual(normalize_goal_description(raw), "Right Foot")

    def test_excel_sync_normalizes_description_only(self):
        self.assertEqual(normalize_column_value("GOAL_DESC", "right-footed shot"), "Right Foot")
        self.assertEqual(normalize_column_value("goal_desc", None), "Right Foot")
        self.assertEqual(normalize_column_value("OTHER", "right-footed shot"), "right-footed shot")
        self.assertEqual(normalize_column_value("GOAL_ID", 123), "123")


if __name__ == "__main__":
    unittest.main()
