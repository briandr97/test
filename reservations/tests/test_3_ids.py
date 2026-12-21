"""문제 3 ID 검사: 매핑(notes/FEATURE_MAP.md)과 테스트 주석의 기능 ID · 테스트 ID가 규칙대로이고 서로 맞는가.

형식 · 중복은 매핑 전체와 모든 테스트 주석을 본다. 매핑 ↔ 주석 대조는 문제 3 테스트 파일(reservations/tests/test_3_*.py)만 본다.
공통 로직은 catalog/tests/ids.py에 있다.
"""

from django.test import SimpleTestCase

from catalog.tests import ids

PROBLEM_TESTS = "reservations/tests/test_3_*.py"


class Problem3IdTest(SimpleTestCase):
    def setUp(self):
        if not ids.MAP_FILE.exists():
            self.skipTest("매핑 파일(notes/FEATURE_MAP.md)이 없다")

    # ID 검사: 기능 ID · 테스트 ID 형식이 이름 규칙과 맞는다
    def test_ids_format(self):
        self.assertEqual([], ids.format_errors())

    # ID 검사: 같은 ID를 두 번 쓰지 않는다
    def test_ids_unique(self):
        self.assertEqual([], ids.duplicate_errors())

    # ID 검사: 문제 3 테스트의 주석과 매핑이 서로 맞는다
    def test_ids_match_comments(self):
        self.assertEqual([], ids.comment_errors(PROBLEM_TESTS))
