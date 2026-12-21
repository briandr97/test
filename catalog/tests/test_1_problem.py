"""문제 1 상품 목록 — 재현 테스트(고치기 전에는 실패가 정상, 고친 뒤 통과).

번호는 harness/CONTRACT-1.md 「재현 테스트」 표의 번호다.
"""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_category, make_products, make_store

MAX_QUERIES = 8


class ProductListQueryCountTest(TestCase):
    def setUp(self):
        self.category = make_category("대량", "bulk", display_order=1)
        self.stores = [make_store(), make_store(), make_store(is_open=False)]

    def count_queries(self, url):
        self.client.get(url)  # 한 번만 나가는 준비 쿼리가 섞이지 않게 먼저 한 번 연다
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get(url)
        self.assertEqual(response.status_code, 200, f"{url} 응답 코드")
        return len(captured.captured_queries)

    def assert_independent(self, url):
        make_products(5, category=self.category, stores=self.stores)
        small = self.count_queries(url)
        make_products(20, category=self.category, stores=self.stores)
        large = self.count_queries(url)
        message = f"{url}: 상품 5개 → 쿼리 {small}개, 상품 25개 → 쿼리 {large}개({large - small}개 증가)"
        self.assertEqual(large, small, message)
        self.assertLessEqual(large, MAX_QUERIES, f"{message}, 한도 {MAX_QUERIES}개")

    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_independent_of_products(self):
        self.assert_independent("/products/")

    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_category_query_count_independent(self):
        self.assert_independent("/products/?category=bulk")
