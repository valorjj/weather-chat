#!/usr/bin/env python3
"""서울·경기 12개 시 지하철역 장소 표(stations.json) 생성 도구 (표준 라이브러리만, 결정적 출력). R15 ADR-114~117, R19 ADR-124~126.

입력: downloads/전체_도시철도역사정보_20260630.xlsx (공공데이터포털 '전국도시철도역사정보표준데이터', 커밋 안 함)
출력: server/app/regions/stations.json — 서울 안 + 경기 12개 시 안 역을 이름 기준 1곳으로 묶은 표(build_regions.py가 장소 목록에 올린다).
규칙 표·근거는 docs/10-regions.md §14·§19.

사용: python3 tools/build_stations.py [--check | --report]
  --check : 파일을 쓰지 않고 현재 파일과 같은지만 확인(다르면 1). 원본 xlsx가 없으면 건너뛴다(0).
  --report: stations.json만 읽어 구별 역 수·이름판 최악 값 목록을 출력(원본 불필요).
"""
from __future__ import annotations

import datetime
import json
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_regions import GYEONGGI, SEOUL  # noqa: E402  (구 slug·이름 표 재사용)

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "downloads" / "전체_도시철도역사정보_20260630.xlsx"
OUT = ROOT / "server" / "app" / "regions" / "stations.json"

# ── 노선 정규화 (원본 노선명 → 표시 노선 id. id는 client LINE_STYLES 키와 같다) ──────────────
LINE_NAMES = {  # id → 표시 이름
    **{str(n): f"{n}호선" for n in range(1, 10)},
    "신분당": "신분당선", "수인분당": "수인분당선", "공항철도": "공항철도", "경의중앙": "경의중앙선",
    "경춘": "경춘선", "서해": "서해선", "우이신설": "우이신설선", "신림": "신림선", "김포골드": "김포골드라인",
    "경강": "경강선", "용인에버라인": "용인에버라인",  # R19: 경기 12시 안에만 있는 노선(색은 client LINE_STYLES에 이미 있음)
}
LINE_RANK = list(LINE_NAMES)  # 대표 노선 순위 = 이 순서(번호 호선 우선 → 나머지)
SOURCE_LINE = {  # 원본 노선명(공백 정리 뒤) → id. 9호선은 '9호선' 포함 여부로 따로 처리
    "1호선": "1", "2호선": "2", "3호선": "3", "4호선": "4", "5호선": "5", "6호선": "6", "7호선": "7", "8호선": "8",
    "경부선": "1", "경인선": "1", "경원선": "1",  # 한국철도공사 선로명 → 1호선(아래 경원선 예외 있음)
    "신분당선": "신분당", "분당선": "수인분당", "경의중앙선": "경의중앙", "인천국제공항선": "공항철도",
    "경춘선": "경춘", "서해선": "서해", "수도권 경량도시철도 신림선": "신림", "우이신설선": "우이신설",
    "김포도시철도": "김포골드",
    # R19 경기: 안산과천선은 4호선 연장, 수인선은 수인분당선 구간, 도시철도 7호선은 부천 구간(번호 37xx)
    "안산과천선": "4", "수인선": "수인분당", "경강선": "경강", "에버라인": "용인에버라인", "도시철도 7호선": "7",
}
KORAIL_SOURCES = {"경부선", "경인선", "경원선", "경의중앙선", "경춘선", "분당선", "서해선", "안산과천선", "수인선", "경강선"}  # 4자리 일련번호(표지 번호 아님)
GYEONGWON_AS_GYEONGUI = range(1008, 1014)  # 경원선 행 중 이촌~왕십리(역번호 1008~1013)는 경의중앙선 구간


def line_of(row: dict) -> str | None:
    name = " ".join(row["노선명"].split())
    if "9호선" in name:
        return "9"
    if name == "경원선" and int(row["역번호"]) in GYEONGWON_AS_GYEONGUI:
        return "경의중앙"
    return SOURCE_LINE.get(name)


# ── 이름 정리 ──────────────────────────────────────────────────────────────
NAME_FIX = {"서울": "서울역", "총신대입구": "이수"}  # 접미 '역' 제거 뒤 고치는 이름 (공항철도 '서울', 같은 역 다른 이름)
DROP_PAREN = {"지하", "경의선", "분당"}  # 괄호가 위치·구간 표기라 별칭으로 쓰지 않는다
MAIN_LINE_FIX = {"이수": "7"}  # 표지 이름이 7호선 표기('이수')라 번호도 7호선(736)으로 맞춘다


def split_name(raw: str) -> tuple[str, str]:
    m = re.fullmatch(r"(.+?)\((.*)\)", raw.strip())
    return (m.group(1).strip(), m.group(2).strip()) if m else (raw.strip(), "")


def norm_name(row: dict) -> tuple[str, str, str]:
    """(표지 이름, 괄호 안 별칭, 합치기 전 이름). 코레일 선로 행의 접미 '역'은 뗀다."""
    base, paren = split_name(row["역사명"])
    if " ".join(row["노선명"].split()) in KORAIL_SOURCES | {"김포도시철도"} and base.endswith("역"):
        base = base[:-1]
    return NAME_FIX.get(base, base), paren, base


def clean_roman(e: str) -> str:
    e = re.sub(r"[‘’`]", "'", e)
    e = re.sub(r"\s*\([^)]*\)\s*$", "", e)  # 끝 괄호(관공서·대학 병기) 제거
    e = re.sub(r"(\d)\([a-z]+\)ga", r"\1-ga", e)  # Jongno 3(sam)ga → Jongno 3-ga
    return re.sub(r"\s+", " ", e).strip()


def slug_of(roman: str) -> str:
    s = re.sub(r"[']", "", roman.lower())
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


# ── 역 번호 (대표 노선 번호를 표지용으로 정리) ──────────────────────────────
def sign_number(line: str, row: dict) -> str | None:
    if " ".join(row["노선명"].split()) in KORAIL_SOURCES:
        return None  # 코레일 일련번호(1002 등)는 표지 번호가 아니라 비운다
    n = row["역번호"]
    if line == "9":
        return f"9{int(n) - 4100:02d}"  # 원본 4101~4138 → 표지 901~938
    if line == "7" and len(n) == 4 and n.startswith("3"):
        return str(int(n) - 3000)  # 부천 구간 원본 3753~3758 → 표지 753~758
    if line == "2" and n.isdigit() and len(n) == 4 and not n.startswith("0"):
        return f"{n[:3]}-{n[3:]}"  # 2호선 지선 2111 → 211-1
    if n.isdigit():
        return n.lstrip("0") or "0"
    if n[0] == "D":
        return f"D{int(n[1:]):02d}"  # 신분당선 D007 → D07
    return n


def num_key(n: str) -> float:
    d = re.sub(r"\D", "", n)
    return int(d[:2]) + int(d[2]) / 10 if n[:1] == "A" and len(d) == 3 else int(d)  # 공항철도 A042 = A04의 2번째


# ── 이웃 역 ────────────────────────────────────────────────────────────────
# 기본: 같은 노선 행을 역번호 순으로 이은 한 줄. 번호 순서가 실제 선로와 다른 노선만 아래에서 고친다.
# (사슬, 순환 여부). 2호선은 내선순환 진행 방향(번호 감소)이 이전→다음이라 기존 손 데이터(역삼: 이전 강남, 다음 선릉)와 같다.
ONE_LINE_1 = ["도봉산", "도봉", "방학", "창동", "녹천", "월계", "광운대", "석계", "신이문", "외대앞", "회기", "청량리",
              "제기동", "신설동", "동묘앞", "동대문", "종로5가", "종로3가", "종각", "시청", "서울역", "남영", "용산", "노량진",
              "대방", "신길", "영등포", "신도림", "구로"]


def chains_of(line: str, g: dict[str, list[str]]) -> list[tuple[list[str], bool]]:
    d = g.get("", [])
    if line == "1":  # 서울교통공사(청량리~서울역)·코레일(나머지) 번호 체계가 달라 직접 적는다. 가산·독산 순서, 경인선 구일 위치도 번호 순이 아님
        return [(["망월사"] + ONE_LINE_1, False),
                (["구로", "가산디지털단지", "독산", "금천구청", "석수", "관악", "안양", "명학", "금정", "군포", "당정", "의왕", "성균관대", "화서", "수원", "세류", "병점"], False),
                (["금천구청", "광명"], False),  # 광명셔틀
                (["구로", "구일", "개봉", "오류동", "온수", "역곡", "소사", "부천", "중동", "송내", "부개"], False)]
    if line == "4":  # 안산과천선 번호(1450~·1708~)가 4호선 서울 구간(0409~0434)과 섞이고 금정~수리산 순서도 번호와 다르다
        tail = ["남태령", "선바위", "경마공원", "대공원", "과천", "정부과천청사", "인덕원", "평촌", "범계", "금정", "산본", "수리산", "대야미",
                "반월", "상록수", "한대앞", "중앙", "고잔", "초지", "안산", "능길", "정왕", "오이도"]
        return [([n for n in d if n not in tail] + tail, False)]
    if line == "경강":  # 번호 1512가 성남역(판교 다음)이라 번호 순이 아니다
        return [(["판교", "성남", "이매", "삼동", "경기광주", "초월", "곤지암", "신둔도예촌", "이천", "부발", "세종대왕릉", "여주"], False)]
    if line == "2":  # 순환 + 성수지선·신정지선
        return [(g["S1102"][::-1], True), (["성수"] + g["S1121"] + ["신설동"], False), (["신도림"] + g["S1122"] + ["까치산"], False)]
    if line == "5":  # 마천지선은 강동에서 갈라진다(번호 P549~P555가 본선 번호와 섞이면 안 됨)
        return [(d, False), (["강동"] + g["P"], False)]
    if line == "6":  # 응암순환(응암·역촌·불광·독바위·연신내·구산)과 응암~새절 본선
        return [(d[: d.index("구산") + 1], True), (["응암"] + d[d.index("새절"):], False)]
    if line == "수인분당":  # 번호가 서울숲 1847~선정릉 1850 / 선릉 1023~복정 1031로 갈라져 있다
        return [(["왕십리", "서울숲", "압구정로데오", "강남구청", "선정릉", "선릉", "한티", "도곡", "구룡", "개포동", "대모산입구", "수서", "복정", "가천대",
                  "태평", "모란", "야탑", "이매", "서현", "수내", "정자", "미금", "오리", "죽전", "보정", "구성", "신갈", "기흥", "상갈", "청명", "영통", "망포",
                  "매탄권선", "수원시청", "매교", "수원", "고색", "오목천", "어천", "야목", "사리", "한대앞", "중앙", "고잔", "초지", "안산", "능길",
                  "정왕", "오이도", "달월", "월곶"], False)]
    if line == "경의중앙":  # 경의선·중앙선 번호가 섞여 있다
        return [(["한국항공대", "수색", "디지털미디어시티", "가좌", "홍대입구", "서강대", "공덕", "효창공원앞", "용산", "이촌", "서빙고", "한남",
                  "옥수", "응봉", "왕십리", "청량리", "회기", "중랑", "상봉", "망우", "양원", "구리"], False)]
    return [(names, False) for names in g.values()]


def neighbors(name: str, chains: list[tuple[list[str], bool]]) -> tuple[str | None, str | None]:
    prev = nxt = None
    for names, loop in chains:
        if name not in names:
            continue
        i, n = names.index(name), len(names)
        p = names[(i - 1) % n] if loop or i > 0 else None
        x = names[(i + 1) % n] if loop or i < n - 1 else None
        prev, nxt = prev or p, nxt or x
    return prev, nxt


# ── 구 고정 ────────────────────────────────────────────────────────────────
# 규칙: 노선별 주소의 구 중 가장 많은 노선이 가리키는 구. 동률이면 대표 노선 주소의 구. 아래는 그 규칙 결과를 뒤집는 예외.
GU_FIX = {"서울역": "용산구"}  # 서울역 소재지는 용산구(한강대로 405): 4호선·공항철도 주소가 용산구이고 1호선·경의선 행만 중구라 동률이 된다
GU_SLUG = {label: slug for slug, label, *_ in SEOUL}
CITY_SLUG = {label: slug for slug, label, *_ in GYEONGGI}
ADDR_FIX = {"시승시": "시흥시"}  # 원본 오타: 서해선 신현역 주소 '경기도 시승시'(시흥시 신현동)


def unit_of(row: dict) -> str | None:
    """주소로 정하는 소속: 서울 25구 이름 또는 경기 12시 이름. 그 밖(다른 시·도)은 None. 시 경계에 걸친 역도 주소 한 곳이 정한다."""
    addr = row["역사도로명주소"].split()
    if addr[0].startswith("서울"):
        return addr[1]
    if addr[0].startswith("경기") and ADDR_FIX.get(addr[1], addr[1]) in CITY_SLUG:
        return ADDR_FIX.get(addr[1], addr[1])
    return None


def region_code(unit: str) -> str:
    return f"SEOUL_{GU_SLUG[unit].upper()}" if unit in GU_SLUG else f"GG_{CITY_SLUG[unit].upper()}"


def date_of(v: str) -> str | None:
    if re.fullmatch(r"\d{8}", v):
        return f"{v[:4]}-{v[4:6]}-{v[6:]}"
    if re.fullmatch(r"\d{5}", v):  # 엑셀 일련번호
        return (datetime.date(1899, 12, 30) + datetime.timedelta(days=int(v))).isoformat()
    return v if re.fullmatch(r"20\d\d-\d\d-\d\d", v) else None


# ── xlsx 읽기 (zipfile + xml) ──────────────────────────────────────────────
def read_rows(path: Path) -> list[dict[str, str]]:
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    z = zipfile.ZipFile(path)
    shared = [
        "".join(t.text or "" for t in si.iter(ns + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(ns + "si")
    ]
    table: list[dict[str, str]] = []
    for r in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).iter(ns + "row"):
        cells: dict[str, str] = {}
        for c in r.iter(ns + "c"):
            v = c.find(ns + "v")
            if v is not None:
                cells[re.match(r"[A-Z]+", c.get("r")).group()] = shared[int(v.text)] if c.get("t") == "s" else v.text
            else:
                t = c.find(ns + "is")
                cells[re.match(r"[A-Z]+", c.get("r")).group()] = "".join(x.text or "" for x in t.iter(ns + "t")) if t is not None else ""
        table.append(cells)
    head = table[0]
    return [{head[k]: row.get(k, "") for k in head} for row in table[1:]]


def build(src: Path = SRC) -> dict:
    rows = read_rows(src)
    # 사슬(이웃 역 계산)용: 전국 행을 노선·묶음별로 번호 순으로 모은다
    groups: dict[str, dict[str, list[tuple[float, str]]]] = defaultdict(lambda: defaultdict(list))
    for r in rows:
        ln = line_of(r)
        if ln:
            tag = r["노선번호"] if ln == "2" else ("P" if r["역번호"].startswith("P") else "")
            groups[ln][tag].append((num_key(r["역번호"]), norm_name(r)[0]))
    chains = {}
    for ln, g in groups.items():
        chains[ln] = chains_of(ln, {t: list(dict.fromkeys(n for _, n in sorted(v))) for t, v in g.items()})
    all_names = {norm_name(r)[0] for r in rows}
    for ln, cs in chains.items():
        for names, _ in cs:
            if set(names) - all_names:
                raise SystemExit(f"{ln}호선 사슬에 원본에 없는 이름: {sorted(set(names) - all_names)}")

    seoul = [r for r in rows if r["역사도로명주소"].startswith("서울")]
    scope = [r for r in rows if unit_of(r)]  # 서울 + 경기 12시
    by_name: dict[str, list[dict]] = defaultdict(list)
    for r in scope:
        if not line_of(r):
            raise SystemExit(f"노선 매핑이 없는 서울·경기 행: {r['노선명']} {r['역사명']}")
        by_name[norm_name(r)[0]].append(r)

    stations = []
    for name, rs in by_name.items():
        by_line: dict[str, dict] = {}
        for r in sorted(rs, key=lambda r: " ".join(r["노선명"].split()) in KORAIL_SOURCES):  # 서울교통공사·민간 행 우선
            by_line.setdefault(line_of(r), r)
        lines = sorted(by_line, key=LINE_RANK.index)
        main = MAIN_LINE_FIX.get(name, lines[0])
        mrow = by_line[main]
        # 구·시: 노선 수가 많은 쪽, 동률이면 대표 노선 주소의 쪽
        gu_by_line = {ln: unit_of(r) for ln, r in by_line.items() if unit_of(r)}
        if len(gu_by_line) < len(by_line):
            raise SystemExit(f"{name}: 서울·경기 12시 밖 노선 행이 섞임(경계 역 확인 필요)")
        cnt = Counter(gu_by_line.values())
        top = max(cnt.values())
        gu = GU_FIX.get(name) or (gu_by_line[main] if cnt[gu_by_line[main]] == top else cnt.most_common(1)[0][0])
        aliases = {norm_name(r)[1] for r in rs} | {norm_name(r)[2] for r in rs}
        aliases -= {"", name} | DROP_PAREN
        prev, nxt = neighbors(name, chains[main])
        if main not in {ln for ln, cs in chains.items() if any(name in c for c, _ in cs)}:
            raise SystemExit(f"{name}: 대표 노선 {main}호선 사슬에 없음")
        roman = clean_roman(mrow["영문역사명"])
        numbers = {ln: sign_number(ln, r) for ln, r in by_line.items()}
        stations.append({
            "id": f"stn-{slug_of(roman)}",
            "kind": "station",
            "region": region_code(gu),
            "label": name,
            "aliases": sorted(aliases),
            "lat": round(float(mrow["역위도"]), 6),
            "lon": round(float(mrow["역경도"]), 6),
            "line_numbers": {ln: numbers[ln] for ln in lines},
            "sign": {
                "type": "station", "name": name, "roman": roman,
                "lines": [{"id": ln, "label": ln if ln.isdigit() else LINE_NAMES[ln]} for ln in lines],
                "main_line": main, "number": numbers[main], "prev": prev, "next": nxt,
            },
        })
    ids = Counter(s["id"] for s in stations)
    if dup := {k: v for k, v in ids.items() if v > 1}:
        raise SystemExit(f"station id 중복: {dup}")
    stations.sort(key=lambda s: s["id"])
    names = {s["label"] for s in stations}
    if len(names) != len(stations):  # 이름이 같은 다른 역이 생기면(예: 서울·경기 양평) 규칙을 정해야 한다(ADR-126)
        raise SystemExit(f"역 이름 중복: {[k for k, v in Counter(s['label'] for s in stations).items() if v > 1]}")
    for s in stations:  # 별칭이 다른 역의 이름과 같으면 뺀다(새절의 '신사')
        s["aliases"] = [a for a in s["aliases"] if a not in names]
    dates = sorted(d for r in scope if (d := date_of(r["데이터기준일자"])))
    return {
        "version": 1,
        "source": {"file": SRC.name, "seoul_rows": len(seoul), "gyeonggi_rows": len(scope) - len(seoul), "date_min": dates[0], "date_max": dates[-1]},
        "stations": stations,
    }


def render(src: Path = SRC) -> str:
    return json.dumps(build(src), ensure_ascii=False, indent=2) + "\n"


def report() -> None:
    st = json.loads(OUT.read_text(encoding="utf-8"))["stations"]
    print(f"역 {len(st)}곳")
    by_gu = Counter(s["region"] for s in st)
    print("구·시별 상위:", by_gu.most_common(5))
    print("구·시별 하위:", sorted(by_gu.items(), key=lambda kv: (kv[1], kv[0]))[:5], "| 역 없는 구·시:", [c for c in (region_code(u) for u in [*GU_SLUG, *CITY_SLUG]) if c not in by_gu])
    print("한글 이름 긴 순:", [(s["label"], len(s["label"])) for s in sorted(st, key=lambda s: -len(s["label"]))[:5]])
    print("영문 긴 순:", [(s["sign"]["roman"], len(s["sign"]["roman"])) for s in sorted(st, key=lambda s: -len(s["sign"]["roman"]))[:5]])
    print("노선 많은 순:", [(s["label"], len(s["sign"]["lines"])) for s in sorted(st, key=lambda s: (-len(s["sign"]["lines"]), s["id"]))[:5]])
    print("번호 없음:", sum(1 for s in st if not s["sign"]["number"]), "| 이웃 없음(양쪽):", [s["label"] for s in st if not s["sign"]["prev"] and not s["sign"]["next"]])


def main(argv: list[str]) -> int:
    if "--report" in argv:
        report()
        return 0
    if not SRC.exists():
        print(f"SKIP: 원본 없음 ({SRC})")
        return 0
    text = render()
    if "--check" in argv:
        same = OUT.exists() and OUT.read_text(encoding="utf-8") == text
        print("OK" if same else "DIFFERENT")
        return 0 if same else 1
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT} ({len(json.loads(text)['stations'])} stations)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
