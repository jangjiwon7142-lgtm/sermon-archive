"""구글 캘린더 '서울동부교회일정'의 「주일말씀:」 일정 → docs/calendar.json (주일 강사). 토큰 0.

입력: data/calendar_events.json  [{"date":"YYYY-MM-DD","summary":"주일말씀:..."}]
      (클로드가 캘린더 커넥터로 받아 저장. 갱신 요청 시 다시 받아 덮어쓴다)
출력: docs/calendar.json  {"updated":..., "items":[{"date","preacher","church","note","raw"}]}
      화면(index.html)이 sermons.json과 날짜로 합친다. 설교문이 없는 주일은 '설교문 준비 중'으로 보인다.

규칙
- 본 교회 목사(HOME)의 이름 뒤 괄호가 교회명이면 타교회 설교 일정 → 제외.
  괄호가 하계·수련회·상담 등 행사면 본 교회 강단이 아니므로 역시 제외.
  괄호가 대전도집회·대집회면 본 교회 설교로 본다.
- 그 외 강사: 괄호 = 소속 교회('OO교회'의 '교회'는 뗀다).
- 약칭(이p·배p·진p·황보p)은 전체 이름으로 바꾼다.
- 'p'만 있는 빈칸, DVD 시청, 수양회 등 강사가 없는 일정은 건너뛴다.
- 기준일(오늘) 이후 일정은 넣지 않는다.
사용: python scripts/4_calendar.py [기준일 YYYY-MM-DD]
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = {"이준민", "배진덕", "진세영", "황보현주"}           # 서울동부교회 목사(전·현)
ALIAS = {"이": "이준민", "배": "배진덕", "진": "진세영", "황보": "황보현주"}
TITLE = {"p": "목사", "P": "목사", "목사": "목사", "e": "전도사", "E": "전도사", "장로": "장로",
         "전도사": "전도사", "선교사": "선교사"}
AT_HOME = re.compile(r"대전도집회|대집회")
EVENT = re.compile(r"집회|일차|하계|수련회|수양회|상담|성인|\d차|교육|외부|추후|온라인")
SKIP = re.compile(r"dvd|수양회|온라인|시청", re.I)
TOKEN = re.compile(r"^(황보|[가-힣]{1,4}?)\s*(목사|장로|전도사|선교사|[pPeE])\s*(외부설교)?\s*(?:\(([^)]*)\))?\s*[-_]?\s*(.*)$")


def parse(summary):
    body = re.sub(r"^주일\s*말씀\s*:\s*", "", summary).strip()
    out = []
    for tok in re.split(r"\s*[,，/]\s*", body):
        tok = tok.strip()
        if not tok or SKIP.search(tok):
            continue
        m = TOKEN.match(tok)
        if not m:
            continue
        name, ttl, away, par, tail = m.groups()
        name = ALIAS.get(name, name)
        par, tail = (par or "").strip(), (tail or "").strip()
        note = ""
        if par and (EVENT.search(par) or AT_HOME.search(par)):
            note, par = par, ""
        if tail:
            note = (note + " " + tail).strip()
        if name in HOME:
            if away or par or (note and not AT_HOME.search(note)):
                continue  # 타교회·행사 일정
            church = "서울동부"
        else:
            church = re.sub(r"\s+", "", par)
            church = re.sub(r"(.)교회$", r"\1", church)  # '평택교회' → '평택'
        out.append({"preacher": f"{name} {TITLE[ttl]}", "church": church, "note": note})
    return out


def main():
    today = sys.argv[1] if len(sys.argv) > 1 else dt.date.today().isoformat()
    events = json.loads((ROOT / "data" / "calendar_events.json").read_text(encoding="utf-8"))
    items, seen = [], set()
    for e in sorted(events, key=lambda e: e["date"]):
        if e["date"] > today:
            continue
        for p in parse(e["summary"]):
            k = (e["date"], p["preacher"])
            if k in seen:
                continue
            seen.add(k)
            items.append({"date": e["date"], **p, "raw": e["summary"]})
    (ROOT / "docs" / "calendar.json").write_text(
        json.dumps({"updated": today, "items": items}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"캘린더 강사: {len(items)}건 ({items[0]['date']} ~ {items[-1]['date']})")


if __name__ == "__main__":
    main()
