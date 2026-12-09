"""Reliable date/time selection for YouTube Studio's schedule picker.

YouTube ignores synthetic JS ``element.click()`` on calendar days, so the day must be
picked with a real mouse click (or typed into the picker's input). Every attempt is
read back from the UI; callers must refuse to press Schedule unless ``ok`` is True.

DOM notes (Studio, Dec 2026):
- ``#datepicker-trigger`` (inside ``ytcp-datetime-picker``) shows e.g. ``"13 thg 12, 2026"``.
- Opening it appends ``ytcp-date-picker`` to <body> (outside the dialog): a virtualized
  ``ytcp-scrollable-calendar`` of ``.calendar-month`` blocks labelled ``"THG 12 2026"``,
  ``span.calendar-day`` cells, plus a text input holding the same label as the trigger.
- While it is open an overlay backdrop intercepts clicks on the dialog.
"""

from __future__ import annotations

import logging
import re
import time
from datetime import datetime
from typing import Any, Callable, NamedTuple

logger = logging.getLogger("uploader.youtube")

_EN_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
_EN_MONTHS_FULL = ["January", "February", "March", "April", "May", "June", "July",
                   "August", "September", "October", "November", "December"]


class ScheduleCheck(NamedTuple):
    ok: bool
    date_label: str
    time_value: str


def normalize_label(text: str) -> str:
    return " ".join((text or "").replace("\xa0", " ").split())


def expected_date_labels(dt: datetime) -> set[str]:
    """Trigger labels YouTube shows for ``dt`` (Vietnamese and English UI)."""
    return {
        f"{dt.day} thg {dt.month}, {dt.year}",
        f"{_EN_MONTHS[dt.month - 1]} {dt.day}, {dt.year}",
    }


def date_label_matches(label: str, dt: datetime) -> bool:
    """Exact match (a substring test would accept '11 thg 12' for the 1st)."""
    return normalize_label(label) in expected_date_labels(dt)


def typed_date_label(dt: datetime, sample_label: str) -> str:
    """Label to type into the picker input, in the same language as the UI."""
    sample = normalize_label(sample_label).lower()
    if not sample or "thg" in sample:
        return f"{dt.day} thg {dt.month}, {dt.year}"
    return f"{_EN_MONTHS[dt.month - 1]} {dt.day}, {dt.year}"


def month_header_matches(header: str, dt: datetime) -> bool:
    """Calendar block header, e.g. 'THG 12 2026' / 'DEC 2026' / 'December 2026'."""
    h = normalize_label(header).upper()
    return h in {
        f"THG {dt.month} {dt.year}",
        f"{_EN_MONTHS[dt.month - 1].upper()} {dt.year}",
        f"{_EN_MONTHS_FULL[dt.month - 1].upper()} {dt.year}",
    }


def time_value_matches(value: str, dt: datetime) -> bool:
    """Accept '11:30', '9:05', '11:30 AM', '9:05 SA' style values for dt's hour/minute."""
    v = normalize_label(value).upper()
    m = re.fullmatch(r"(\d{1,2}):(\d{2})(?:\s*(AM|PM|SA|CH))?", v)
    if not m:
        return False
    hour, minute, suffix = int(m.group(1)), int(m.group(2)), m.group(3)
    if suffix:
        if not 1 <= hour <= 12:
            return False
        hour = hour % 12 + (12 if suffix in ("PM", "CH") else 0)
    return (hour, minute) == (dt.hour, dt.minute)


# --------------------------------------------------------------------------- Playwright

def time_input_selector(scope: str) -> str:
    """Time-of-day input inside ``scope``: ``ytcp-datetime-picker #time-of-day-container input``
    (older builds used ``ytcp-time-of-day-picker``)."""
    return f"{scope} #time-of-day-container input, {scope} ytcp-time-of-day-picker input"


_FIND_DAY_JS = """([day, headers]) => {
    const months = Array.from(document.querySelectorAll('ytcp-date-picker .calendar-month'))
        .filter(m => m.offsetParent !== null);
    for (const m of months) {
        const head = ((m.innerText || '').trim().split('\\n')[0] || '').replace(/\\s+/g, ' ').trim().toUpperCase();
        if (!headers.includes(head)) continue;
        const cell = Array.from(m.querySelectorAll('.calendar-day'))
            .find(d => (d.innerText || '').trim() === String(day) && !d.classList.contains('disabled'));
        if (!cell) return {found: false, reason: 'day not selectable in ' + head};
        cell.scrollIntoView({block: 'center'});
        const r = cell.getBoundingClientRect();
        return {found: true, x: r.left + r.width / 2, y: r.top + r.height / 2, header: head};
    }
    return {found: false, reason: 'month not rendered'};
}"""


def _month_headers(dt: datetime) -> list[str]:
    return [f"THG {dt.month} {dt.year}", f"{_EN_MONTHS[dt.month - 1].upper()} {dt.year}",
            f"{_EN_MONTHS_FULL[dt.month - 1].upper()} {dt.year}"]


def _picker_input(page: Any):
    return page.locator("ytcp-date-picker input:visible").first


def _picker_open(page: Any) -> bool:
    try:
        return page.locator("ytcp-date-picker input:visible").count() > 0
    except Exception:
        return False


def set_schedule_datetime(
    page: Any,
    trigger: Any,
    time_input: Any,
    dt: datetime,
    sleep: Callable[[float], None] = time.sleep,
) -> ScheduleCheck:
    """Set the schedule date and time, then read both back from the UI.

    ``trigger`` is the ``#datepicker-trigger`` locator and ``time_input`` the time-of-day
    input, both scoped to the dialog being edited. Returns what the UI shows afterwards.
    """
    time_str = dt.strftime("%H:%M")

    # The schedule section must actually be open; otherwise the dialog's final button
    # may be Save/Publish rather than Schedule.
    try:
        if not trigger.is_visible():
            return ScheduleCheck(ok=False, date_label="(mục Lên lịch chưa mở)", time_value="")
    except Exception:
        return ScheduleCheck(ok=False, date_label="(không tìm thấy ô ngày)", time_value="")

    # 1. Time
    try:
        if time_input.is_visible():
            if not time_value_matches(time_input.input_value(), dt):
                time_input.click()
                time_input.press("Control+A")
                time_input.fill(time_str)
                time_input.press("Enter")
                sleep(1)
    except Exception as e:
        logger.warning(f"Lỗi nhập giờ phát YouTube: {e}")

    # 2. Date
    def read_date() -> str:
        try:
            return normalize_label(trigger.inner_text())
        except Exception:
            return ""

    label = read_date()
    if label and not date_label_matches(label, dt):
        sample = label
        # 2a. Real mouse click on the day inside the matching month block
        try:
            trigger.click()
            sleep(1.5)
            hit = page.evaluate(_FIND_DAY_JS, [dt.day, _month_headers(dt)])
            if hit and hit.get("found"):
                page.mouse.click(hit["x"], hit["y"])
                sleep(1.5)
            else:
                logger.info(f"Không click được ngày trên lịch ({(hit or {}).get('reason')}), chuyển sang gõ ngày.")
        except Exception as e:
            logger.warning(f"Lỗi click ngày trên lịch YouTube: {e}")
        label = read_date()

        # 2b. Fallback: type the label into the picker's input
        if not date_label_matches(label, dt):
            try:
                if not _picker_open(page):
                    trigger.click()
                    sleep(1.5)
                inp = _picker_input(page)
                inp.click()
                inp.press("Control+A")
                inp.type(typed_date_label(dt, sample), delay=30)
                inp.press("Enter")
                sleep(1.5)
            except Exception as e:
                logger.warning(f"Lỗi gõ ngày vào lịch YouTube: {e}")
            label = read_date()

        # Close the picker overlay if it is still the topmost layer
        if _picker_open(page):
            page.keyboard.press("Escape")
            sleep(1)
            label = read_date()

    try:
        t_val = normalize_label(time_input.input_value())
    except Exception:
        t_val = ""
    ok = date_label_matches(label, dt) and time_value_matches(t_val, dt)
    return ScheduleCheck(ok=ok, date_label=label, time_value=t_val)
