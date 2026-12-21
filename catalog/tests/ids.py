"""기능 ID · 테스트 ID 검사의 공통 로직(test_2_ids · test_3_ids가 쓴다).

매핑(notes/FEATURE_MAP.md)의 「기능」 표와 테스트 바로 위 주석에 적힌 ID를 읽어 세 가지를 본다.

    format_errors()                 ID 형식(CLAUDE.md 「이름 규칙」의 기능 ID · 테스트 ID)
    duplicate_errors()              같은 ID가 두 번 쓰인 곳(매핑 안, 테스트 주석 안)
    comment_errors(test_glob)       매핑과 테스트 주석이 어긋나는 곳 — test_glob에 맞는 테스트 파일만 본다

- 테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 대조하지 않는다.
- 문제 1 테스트(test_1_*.py)는 ID 규칙 전에 베이스라인을 커밋해 주석에 ID가 없다. 그래서 대조는 문제마다 그 문제의 테스트 파일로 범위를 잡는다.
- 돌려주는 값은 사람이 읽을 오류 문장의 목록이다. 비어 있으면 통과다.
"""

import re
from pathlib import Path

from django.conf import settings

APP = Path(settings.BASE_DIR)
MAP_FILE = APP / "notes" / "FEATURE_MAP.md"
DOMAINS = ("CATALOG", "PRICING", "PICKUP", "COMMON")
TYPES = ("FUNC", "REG", "INT", "PERF")

_DOMAIN = "|".join(DOMAINS)
_TYPE = "|".join(TYPES)
FEATURE_ID = re.compile(rf"F-({_DOMAIN})-(\d{{3}})")
TEST_ID = re.compile(rf"T-({_DOMAIN})-(\d{{3}})-({_TYPE})-(\d{{3}})")
# ID처럼 보이는 글자(형식이 틀린 것까지 잡으려고 느슨하게 찾는다)
ID_LIKE = re.compile(r"(?<![\w-])[FT]-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*")
TEST_ENTRY = re.compile(r"`?([^`\s]+)`?\s*→\s*`?([\w.]+)`?")
DEF_LINE = re.compile(r"^\s*def (test_\w+)\(")
COLUMNS = 5


def map_rows():
    """매핑 「기능」 표의 행 → [{"line", "feature", "name", "code", "tests": [(테스트 ID, 라벨)], "contract"}]."""
    rows, in_table = [], False
    for number, line in enumerate(MAP_FILE.read_text(encoding="utf-8").splitlines(), 1):
        if line.startswith("| 기능 ID |"):
            in_table = True
            continue
        if not in_table:
            continue
        if not line.startswith("|"):
            if rows or line.strip():
                break
            continue
        if set(line.replace("|", "").strip()) <= {"-", " "}:
            continue  # 머리줄 아래 구분선
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        rows.append({
            "line": number,
            "cells": len(cells),
            "feature": cells[0].strip("`"),
            "name": cells[1] if len(cells) > 1 else "",
            "tests": TEST_ENTRY.findall(cells[3]) if len(cells) > 3 else [],
            "test_cell": cells[3] if len(cells) > 3 else "",
        })
    return rows


def test_comments():
    """모든 테스트 파일에서 테스트 바로 위 주석의 ID → [{"file", "line", "test", "ids", "comment"}]."""
    found = []
    for file in sorted(APP.glob("*/tests/test_*.py")):
        lines = file.read_text(encoding="utf-8").splitlines()
        for index, line in enumerate(lines):
            match = DEF_LINE.match(line)
            if not match or index == 0:
                continue
            above = lines[index - 1].strip()
            if not above.startswith("#"):
                continue
            ids = ID_LIKE.findall(above)
            if ids:
                found.append({"file": file.relative_to(APP).as_posix(), "line": index, "test": match.group(1),
                              "ids": ids, "comment": above})
    return found


def _where(row):
    return f"FEATURE_MAP.md:{row['line']}"


def format_errors():
    errors = []
    for row in map_rows():
        if row["cells"] != COLUMNS:
            errors.append(f"{_where(row)} 칸 수가 {row['cells']}개다(기능 ID | 기능 | 코드 | 테스트 | 검증 기준 번호, {COLUMNS}칸)")
        feature = FEATURE_ID.fullmatch(row["feature"])
        if not feature:
            errors.append(f"{_where(row)} 기능 ID 형식이 틀렸다: {row['feature']} (F-{{DOMAIN}}-{{NNN}})")
        elif feature.group(2) == "000":
            errors.append(f"{_where(row)} 기능 번호는 001부터다: {row['feature']}")
        written = len(ID_LIKE.findall(row["test_cell"]))
        if written != len(row["tests"]):
            errors.append(f"{_where(row)} 테스트 칸을 「테스트 ID → 라벨」 꼴로 읽지 못한 것이 있다: {row['test_cell'][:80]}")
        for test_id, label in row["tests"]:
            test = TEST_ID.fullmatch(test_id)
            if not test:
                errors.append(f"{_where(row)} 테스트 ID 형식이 틀렸다: {test_id} (T-{{DOMAIN}}-{{NNN}}-{{TYPE}}-{{NNN}})")
                continue
            if "000" in (test.group(2), test.group(4)):
                errors.append(f"{_where(row)} 테스트 ID 번호는 001부터다: {test_id}")
            if feature and (test.group(1), test.group(2)) != (feature.group(1), feature.group(2)):
                errors.append(f"{_where(row)} 테스트 ID {test_id}의 도메인 · 기능 번호가 기능 ID {row['feature']}와 다르다")
            if not label.split(".")[-1].startswith("test_"):
                errors.append(f"{_where(row)} {test_id}의 라벨이 테스트 이름으로 끝나지 않는다: {label}")
    for item in test_comments():
        for written in item["ids"]:
            if not (FEATURE_ID.fullmatch(written) or TEST_ID.fullmatch(written)):
                errors.append(f"{item['file']}:{item['line']} 주석의 ID 형식이 틀렸다: {written}")
    return errors


def duplicate_errors():
    errors, features, tests = [], {}, {}
    for row in map_rows():
        if row["feature"] in features:
            errors.append(f"{_where(row)} 기능 ID {row['feature']}가 {features[row['feature']]}에도 있다")
        features.setdefault(row["feature"], _where(row))
        for test_id, _ in row["tests"]:
            if test_id in tests:
                errors.append(f"{_where(row)} 테스트 ID {test_id}가 {tests[test_id]}에도 있다")
            tests.setdefault(test_id, _where(row))
    seen = {}
    for item in test_comments():
        for test_id in (x for x in item["ids"] if x.startswith("T-")):
            place = f"{item['file']}:{item['line']} {item['test']}"
            if test_id in seen:
                errors.append(f"테스트 ID {test_id}가 테스트 주석 두 곳에 있다: {seen[test_id]} · {place}")
            seen.setdefault(test_id, place)
    return errors


def comment_errors(test_glob):
    """test_glob(예: "catalog/tests/test_2_*.py")에 맞는 테스트 파일에서 매핑과 주석이 어긋나는 곳."""
    files = {file.relative_to(APP).as_posix() for file in APP.glob(test_glob)}
    modules = {f[:-3].replace("/", "."): f for f in files}
    comments = {(item["file"], item["test"]): item for item in test_comments() if item["file"] in files}
    errors, mapped = [], set()
    for row in map_rows():
        for test_id, label in row["tests"]:
            module = next((m for m in modules if label.startswith(m + ".")), None)
            if module is None:
                continue  # 다른 문제의 테스트
            file, test = modules[module], label.split(".")[-1]
            mapped.add((file, test))
            item = comments.get((file, test))
            if item is None:
                defined = any(DEF_LINE.match(line) and DEF_LINE.match(line).group(1) == test
                              for line in (APP / file).read_text(encoding="utf-8").splitlines())
                why = "바로 위 주석에 ID가 없다" if defined else "테스트가 없다"
                errors.append(f"{_where(row)} {test_id} → {label}: {why}")
                continue
            if not item["comment"].endswith(f"{row['feature']} · {test_id}"):
                errors.append(f"{file}:{item['line']} {test} 주석 끝이 매핑과 다르다 — 매핑: {row['feature']} · {test_id} / "
                              f"주석: {' · '.join(item['ids'])}")
    for (file, test), item in sorted(comments.items()):
        if (file, test) not in mapped:
            errors.append(f"{file}:{item['line']} {test} 주석에 ID({' · '.join(item['ids'])})가 있지만 매핑 테스트 칸에 없다")
    return errors
