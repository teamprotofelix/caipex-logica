import unittest
if __package__:
    from .scorecard import summarize, template
else:
    from scorecard import summarize, template


class Scorecard(unittest.TestCase):
    def test_no_transfer_between_routes(self):
        rows = template()
        rows[0].update(result="PASS", first=False, edits=1, scope="가상 표본",
                       environment="시험", evidence="기록 1", review="검토 완료", differences="누락 수정")
        counts = summarize(rows)
        self.assertEqual(counts["URL"]["PASS"], 1)
        self.assertEqual(counts["URL"]["first_success"], 0)
        self.assertEqual(counts["TXT"]["PASS"], 0)
        self.assertEqual(counts["ZIP"]["PASS"], 0)

    def test_no_invented_pass(self):
        rows = template()
        for invalid in [rows[1:], rows + rows[:1], [dict(rows[0], result="PASS")] + rows[1:],
                        [dict(rows[0], case="A10")] + rows[1:]]:
            with self.assertRaises(ValueError):
                summarize(invalid)
