"""Unit tests for YouTube schedule label matching (uploaders/youtube_schedule.py)."""

from datetime import datetime
import unittest

from uploaders.youtube_schedule import (
    date_label_matches,
    month_header_matches,
    set_schedule_datetime,
    time_value_matches,
    typed_date_label,
)


class TestDateLabels(unittest.TestCase):
    def test_exact_vi_and_en(self):
        dt = datetime(2026, 12, 11, 11, 30)
        self.assertTrue(date_label_matches("11 thg 12, 2026", dt))
        self.assertTrue(date_label_matches("Dec 11, 2026", dt))
        self.assertTrue(date_label_matches("11\xa0thg 12,  2026", dt))

    def test_rejects_default_next_day(self):
        # The 2026-12-09 bug: Shorts for 11/12/13 kept the default 10/12.
        for day in (11, 12, 13):
            self.assertFalse(date_label_matches("10 thg 12, 2026", datetime(2026, 12, day, 11, 30)))

    def test_no_substring_false_positive(self):
        # Old check `"1 thg 12" in "11 thg 12, 2026"` wrongly accepted Dec 1.
        self.assertFalse(date_label_matches("11 thg 12, 2026", datetime(2026, 12, 1, 11, 30)))
        self.assertFalse(date_label_matches("1 thg 12, 2027", datetime(2026, 12, 1, 11, 30)))

    def test_typed_label_follows_ui_language(self):
        dt = datetime(2027, 1, 5, 11, 30)
        self.assertEqual(typed_date_label(dt, "13 thg 12, 2026"), "5 thg 1, 2027")
        self.assertEqual(typed_date_label(dt, "Dec 13, 2026"), "Jan 5, 2027")
        self.assertEqual(typed_date_label(dt, ""), "5 thg 1, 2027")

    def test_month_header(self):
        dt = datetime(2027, 1, 5)
        self.assertTrue(month_header_matches("THG 1 2027", dt))
        self.assertTrue(month_header_matches("Jan 2027", dt))
        self.assertTrue(month_header_matches("January 2027", dt))
        self.assertFalse(month_header_matches("THG 12 2026", dt))
        self.assertFalse(month_header_matches("THG 11 2027", dt))


class TestTimeValues(unittest.TestCase):
    def test_24h_and_12h(self):
        dt = datetime(2026, 12, 9, 11, 30)
        self.assertTrue(time_value_matches("11:30", dt))
        self.assertTrue(time_value_matches("11:30 AM", dt))
        self.assertTrue(time_value_matches("11:30 SA", dt))
        self.assertFalse(time_value_matches("11:30 PM", dt))
        self.assertFalse(time_value_matches("12:00", dt))
        self.assertFalse(time_value_matches("", dt))

    def test_evening(self):
        dt = datetime(2026, 12, 9, 18, 30)
        self.assertTrue(time_value_matches("18:30", dt))
        self.assertTrue(time_value_matches("6:30 PM", dt))
        self.assertTrue(time_value_matches("6:30 CH", dt))
        self.assertFalse(time_value_matches("6:30", dt))


class _FakeLocator:
    def __init__(self, visible=True, text="", value=""):
        self._visible, self._text, self._value = visible, text, value

    def is_visible(self):
        return self._visible

    def inner_text(self):
        return self._text

    def input_value(self):
        return self._value


class TestSetScheduleGuards(unittest.TestCase):
    def test_hidden_schedule_section_is_not_ok(self):
        res = set_schedule_datetime(None, _FakeLocator(visible=False, text="9 thg 12, 2026"),
                                    _FakeLocator(value="11:30"), datetime(2026, 12, 9, 11, 30),
                                    sleep=lambda s: None)
        self.assertFalse(res.ok)

    def test_already_correct_needs_no_clicks(self):
        res = set_schedule_datetime(None, _FakeLocator(text="9 thg 12, 2026"),
                                    _FakeLocator(value="11:30"), datetime(2026, 12, 9, 11, 30),
                                    sleep=lambda s: None)
        self.assertTrue(res.ok)
        self.assertEqual(res.date_label, "9 thg 12, 2026")


if __name__ == "__main__":
    unittest.main()
