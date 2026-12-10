#!/usr/bin/env python3
"""기상청 '동네예보지점좌표' xlsx에서 서울·경기 2단계(구·시) 행만 CSV로 잘라낸다.

사용: python3 -I tools/extract_kma_grid.py <xlsx 경로>
표준 라이브러리만 사용. 원본 xlsx는 저장소에 복사하지 않는다.
"""
import csv
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
OUT = Path(__file__).resolve().parent / "third_party" / "kma_grid" / "grid_seoul_gyeonggi_260930.csv"


def col(ref: str) -> int:
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group():
        n = n * 26 + ord(ch) - 64
    return n - 1


def read_rows(path: str):
    with zipfile.ZipFile(path) as z:
        ss = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS):
                ss.append("".join(t.text or "" for t in si.iter(f"{{{NS['m']}}}t")))
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        for row in sheet.iter(f"{{{NS['m']}}}row"):
            cells = {}
            for c in row.findall("m:c", NS):
                v = c.find("m:v", NS)
                if v is None:
                    is_ = c.find("m:is", NS)
                    val = "".join(t.text or "" for t in is_.iter(f"{{{NS['m']}}}t")) if is_ is not None else ""
                else:
                    val = ss[int(v.text)] if c.get("t") == "s" else v.text
                cells[col(c.get("r"))] = val
            yield [cells.get(i, "") for i in range(max(cells) + 1)] if cells else []


def main() -> int:
    rows = list(read_rows(sys.argv[1]))
    print("header:", rows[0])
    out = []
    for r in rows[1:]:
        r = r + [""] * 8
        if r[2] in ("서울특별시", "경기도") and r[3] and not r[4]:
            out.append([r[1], r[2], r[3], r[5], r[6]])
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["admin_code", "level1", "level2", "nx", "ny"])
        w.writerows(out)
    print(len(out), "rows ->", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
