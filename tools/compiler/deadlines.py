"""Explicit civil-date policies. No system calendar, network or inferred holidays."""
from calendar import monthrange
from datetime import date, timedelta
import re


def civil(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("YYYY-MM-DD 날짜 필요")
    return date.fromisoformat(value)


def calendar_data(parts):
    version, start, end, weekends, holidays = parts
    if weekends.text not in ("토일", "없음"):
        weekends.fail("주말은 토일 또는 없음")
    days = [] if holidays.text == "-" else holidays.text.split(",")
    for token, values in ((start, [start.text]), (end, [end.text]), (holidays, days)):
        try:
            for value in values:
                civil(value)
        except ValueError:
            token.fail("유효한 달력 날짜 필요")
    if start.text > end.text or any(not start.text <= day <= end.text for day in days):
        end.fail("달력 범위 오류")
    if len(days) != len(set(days)):
        holidays.fail("중복 휴일")
    return dict(version=version.text, start=start.text, end=end.text,
                weekends=weekends.text, holidays=days)


def deadline_data(parts, calendars):
    amount, unit, first, month, roll, version, calendar = parts
    if not re.fullmatch(r"[1-9][0-9]{0,6}", amount.text):
        amount.fail("기간은 1~9999999 필요")
    for token, options in ((unit, ("일", "개월", "년")), (first, ("포함", "제외", "-")),
                           (month, ("말일", "보류", "-")), (roll, ("다음", "그대로", "-"))):
        if token.text not in options:
            token.fail("허용값 " + ", ".join(options))
    if calendar.text != "-" and calendar.text not in calendars:
        calendar.fail("미선언 달력")
    return dict(period=dict(amount=int(amount.text), unit=unit.text),
                policy=dict(first=first.text, monthEnd=month.text, roll=roll.text,
                            version=version.text, calendar=calendar.text))


def compute(spec, start, calendars):
    policy, period = spec["policy"], spec["period"]
    cal = calendars.get(policy["calendar"])
    missed = [k for k in ("version", "first", "monthEnd", "roll") if policy[k] == "-"]
    if policy["roll"] == "다음" and (not cal or cal["version"] == "-"):
        missed.append("calendar")
    if missed:
        return dict(status="UNKNOWN", reason="필수 정책 미지정", missing=missed)
    if start is None:
        return dict(status="UNKNOWN", reason="기산일 미상")
    origin = civil(start)
    n, unit = period["amount"], period["unit"]
    try:
        if unit == "일":
            due = origin + timedelta(days=n - int(policy["first"] == "포함"))
        else:
            months = n * (12 if unit == "년" else 1)
            year, month = divmod(origin.year*12 + origin.month-1 + months, 12)
            last = monthrange(year, month+1)[1]
            if origin.day > last and policy["monthEnd"] == "보류":
                return dict(status="UNKNOWN", reason="대응일 없음")
            due = date(year, month+1, min(last, origin.day))
            if policy["first"] == "포함":
                due -= timedelta(days=1)
        raw = due.isoformat()
        if policy["roll"] == "다음":
            holidays = set(cal["holidays"])
            while True:
                day = due.isoformat()
                if not cal["start"] <= day <= cal["end"]:
                    return dict(status="UNKNOWN", reason="달력 범위 밖", raw=raw)
                if day not in holidays and not (cal["weekends"] == "토일" and due.weekday() >= 5):
                    break
                due += timedelta(days=1)
    except (ValueError, OverflowError):
        return dict(status="UNKNOWN", reason="날짜 표현 범위 밖")
    return dict(status="CALCULATED", raw=raw, due=due.isoformat())


def calculate(ir, case):
    calendars = {c["id"]: c for c in ir.get("calendars", [])}
    return {d["id"]: compute(d, case.get(ir["facts"][d["start"]]["name"]), calendars)
            for d in ir.get("deadlines", [])}
