"""문제 1 상품 목록 — 회귀 테스트(지킬 기능: 고치기 전후 모두 통과).

맞다고 보는 값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 데이터는 notes/keep-1.md의 정답 데이터셋이다.
번호는 harness/CONTRACT-1.md 「지킬 기능」 표의 번호다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

LIST_URL = "/products/"
DETAIL_RATING = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)
DETAIL_NAME = re.compile(r'<h1 id="product-name">(.*?)</h1>', re.S)
ROW_COUNT = re.compile(r'<span[^>]*id="row-count"[^>]*>(.*?)</span>', re.S)


def text(html_bytes, pattern):
    """화면 HTML에서 pattern이 잡은 글자(공백 정리). 없으면 None."""
    found = pattern.search(html_bytes.decode("utf-8"))
    return " ".join(found.group(1).split()) if found else None


class ProductListFeatureTest(TestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake", display_order=1)
        self.open1 = make_store("본점")
        self.open2 = make_store("강남점")
        self.closed = make_store("수원점", is_open=False)

    def rows(self, url=LIST_URL):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, f"{url} 응답 코드")
        return read_rows(response.content)

    def row_of(self, product_name, url=LIST_URL):
        rows = by_name(self.rows(url))
        self.assertIn(product_name, rows, f"목록에 「{product_name}」 줄이 없다")
        return rows[product_name]

    # ---- 판매 중인 상품만 목록에 보인다 ----

    # 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products_listed(self):
        for i in range(1, 6):
            make_product(f"판매 상품 {i}", self.cake)
        make_product("판매 중지 상품", self.cake, is_active=False)
        listed = names(self.rows())
        self.assertEqual(len(listed), 5, f"판매 중 5개 + 판매 중지 1개 → {len(listed)}줄(정답 5줄)")
        self.assertNotIn("판매 중지 상품", listed, "판매 중지 상품이 목록에 보인다")

    # ---- 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 ----

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_order_then_name(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("호두 롤", self.cake)
        make_product("녹차 롤", self.cake)
        make_product("우유 식빵", bread)
        self.assertEqual(names(self.rows()), ["녹차 롤", "호두 롤", "우유 식빵"],
                         "케이크(1) 호두 롤 · 녹차 롤, 식빵(2) 우유 식빵 → 녹차 롤, 호두 롤, 우유 식빵")

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_display_order_not_creation_order(self):
        bread = make_category("식빵", "bread", display_order=2)
        roll = make_category("롤케이크", "roll", display_order=0)  # 표시 순서가 가장 앞인 종류를 가장 나중에 만든다
        make_product("우유 식빵", bread)
        make_product("호두 롤", roll)
        make_product("녹차 롤", roll)
        self.assertEqual(names(self.rows()), ["녹차 롤", "호두 롤", "우유 식빵"],
                         "롤케이크(0)를 나중에 만들어도 표시 순서대로 → 녹차 롤, 호두 롤, 우유 식빵")

    # ---- 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 ----

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_exactly_three_shown_in_full(self):
        make_product("재료 3개", self.cake, ingredients=["호두", "버터", "밀가루"])
        self.assertEqual(self.row_of("재료 3개")["ingredients"], "밀가루, 버터, 호두", "재료 딱 3개 → 3개 모두(「외 0개」 없음)")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_four_shortened(self):
        make_product("재료 4개", self.cake, ingredients=["호두", "버터", "밀가루", "달걀"])
        self.assertEqual(self.row_of("재료 4개")["ingredients"], "달걀, 밀가루, 버터 외 1개", "재료 4개 → 3개 + 「외 1개」")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_sorted_by_name(self):
        make_product("재료 순서", self.cake, ingredients=["호두", "버터", "밀가루"])
        self.assertEqual(self.row_of("재료 순서")["ingredients"], "밀가루, 버터, 호두", "넣은 순서(호두, 버터, 밀가루)가 아니라 가나다순")

    # ---- 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 ----

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_zero_stock_is_soldout(self):
        make_product("재고 0", self.cake, stocks=[(self.open1, 0)])
        self.assertEqual(self.row_of("재고 0")["stock"], "품절", "영업 매장 재고 0개 → 「품절」")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_one_stock_is_shown(self):
        make_product("재고 1", self.cake, stocks=[(self.open1, 1)])
        self.assertEqual(self.row_of("재고 1")["stock"], "1개", "영업 매장 재고 1개 → 「1개」")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_only_open_stores_summed(self):
        make_product(
            "재고 합", self.cake,
            stocks=[(self.open1, 3), (self.open2, 4), (self.closed, 10)],
            reviews=[4, 5],  # 리뷰가 있어도 재고 합은 리뷰 수와 무관해야 한다
        )
        self.assertEqual(self.row_of("재고 합")["stock"], "7개", "영업 3개 + 4개 + 휴업 10개(리뷰 2개) → 「7개」")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_closed_store_only_is_soldout(self):
        make_product("휴업 재고만", self.cake, stocks=[(self.closed, 5)])
        self.assertEqual(self.row_of("휴업 재고만")["stock"], "품절", "휴업 매장에만 재고 5개 → 「품절」")

    # ---- 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 ----

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_half_up_rounding(self):
        make_product("별점 4.25", self.cake, reviews=[4, 4, 5, 4, (1, True)])
        self.assertEqual(self.row_of("별점 4.25")["rating"], "4.3 (4)", "보이는 리뷰 4·4·5·4점 + 숨김 1점 → 평균 4.25 → 「4.3 (4)」")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_below_half_rounds_down(self):
        make_product("별점 4.24", self.cake, reviews=[5] * 6 + [4] * 19)
        self.assertEqual(self.row_of("별점 4.24")["rating"], "4.2 (25)", "5점 6개 + 4점 19개 → 평균 4.24 → 「4.2 (25)」")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_no_reviews(self):
        make_product("리뷰 0개", self.cake)
        self.assertEqual(self.row_of("리뷰 0개")["rating"], "리뷰 없음", "리뷰 0개 → 「리뷰 없음」")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_one_review(self):
        make_product("리뷰 1개", self.cake, reviews=[5])
        self.assertEqual(self.row_of("리뷰 1개")["rating"], "5.0 (1)", "리뷰 1개(5점) → 「5.0 (1)」")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_hidden_only_is_no_reviews(self):
        make_product("숨김 리뷰만", self.cake, reviews=[(5, True)])
        self.assertEqual(self.row_of("숨김 리뷰만")["rating"], "리뷰 없음", "숨김 리뷰만 1개 → 「리뷰 없음」")

    # ---- 상품명을 누르면 그 상품의 상세 화면으로 간다 ----

    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        make_product("호두 파운드", self.cake, slug="cake-001")
        href = self.row_of("호두 파운드")["href"]
        self.assertEqual(href, "/products/cake-001/", "slug cake-001 → 링크 /products/cake-001/")
        detail = self.client.get(href)
        self.assertEqual(detail.status_code, 200, f"{href} 응답 코드")
        self.assertEqual(text(detail.content, DETAIL_NAME), "호두 파운드", "링크를 따라간 상세 화면의 상품명")

    # ---- 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 ----

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_change_shows_next_request(self):
        product = make_product("재고 변경", self.cake, stocks=[(self.open1, 3), (self.open2, 4)])
        self.assertEqual(self.row_of("재고 변경")["stock"], "7개", "본점 3개 + 강남점 4개 → 「7개」")
        Stock.objects.filter(product=product, store=self.open1).update(quantity=8)
        self.assertEqual(self.row_of("재고 변경")["stock"], "12개", "본점을 8개로 바꾼 뒤 → 「12개」(8 + 4)")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_review_change_shows_next_request(self):
        product = make_product("리뷰 변경", self.cake, reviews=[5])
        self.assertEqual(self.row_of("리뷰 변경")["rating"], "5.0 (1)", "5점 1개 → 「5.0 (1)」")
        Review.objects.create(product=product, rating=1)
        self.assertEqual(self.row_of("리뷰 변경")["rating"], "3.0 (2)", "1점 리뷰를 더한 뒤 → 「3.0 (2)」((5 + 1) ÷ 2)")

    # ---- 상품 상세의 별점도 목록과 같게 보인다 ----

    # 상품 상세의 별점도 목록과 같게 보인다
    def test_n1_detail_rating_matches_rule(self):
        product = make_product("상세 별점", self.cake, reviews=[4, 4, 5, 4, (1, True)])
        detail = self.client.get(f"/products/{product.slug}/")
        self.assertEqual(text(detail.content, DETAIL_RATING), "4.3 (4)", "상세: 보이는 리뷰 4·4·5·4점 + 숨김 1점 → 「4.3 (4)」")
        self.assertEqual(self.row_of("상세 별점")["rating"], "4.3 (4)", "같은 상품의 목록 별점")

    # 상품 상세의 별점도 목록과 같게 보인다
    def test_n1_detail_no_reviews(self):
        product = make_product("상세 리뷰 없음", self.cake)
        detail = self.client.get(f"/products/{product.slug}/")
        self.assertEqual(text(detail.content, DETAIL_RATING), "리뷰 없음", "상세: 리뷰 0개 → 「리뷰 없음」")

    # ---- 목록의 종류 칸에 그 상품의 종류 이름이 보인다 ----

    # 목록의 종류 칸에 그 상품의 종류 이름이 보인다
    def test_n2_category_column(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("치즈 케이크", self.cake)
        make_product("우유 식빵", bread)
        rows = by_name(self.rows())
        self.assertEqual(rows["치즈 케이크"]["category"], "케이크", "케이크 종류 상품의 종류 칸")
        self.assertEqual(rows["우유 식빵"]["category"], "식빵", "식빵 종류 상품의 종류 칸")

    # ---- 종류를 고르면 그 종류의 판매 중인 상품만 보인다 ----

    def make_filter_data(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("녹차 케이크", self.cake)
        make_product("치즈 케이크", self.cake)
        make_product("판매 중지 케이크", self.cake, is_active=False)
        make_product("우유 식빵", bread)

    # 종류를 고르면 그 종류의 판매 중인 상품만 보인다
    def test_n3_category_filter(self):
        self.make_filter_data()
        listed = names(self.rows(f"{LIST_URL}?category=cake"))
        self.assertEqual(listed, ["녹차 케이크", "치즈 케이크"], "케이크 판매 중 2 + 판매 중지 1 + 식빵 1, 케이크 고름 → 케이크 2줄")

    # ---- 제목 옆 상품 수가 목록에 보이는 줄 수와 같다 ----

    # 제목 옆 상품 수가 목록에 보이는 줄 수와 같다
    def test_n4_row_count_all(self):
        for i in range(1, 6):
            make_product(f"판매 상품 {i}", self.cake)
        make_product("판매 중지 상품", self.cake, is_active=False)
        self.assertEqual(text(self.client.get(LIST_URL).content, ROW_COUNT), "5개", "판매 중 5 + 판매 중지 1, 전체 → 「5개」")

    # 제목 옆 상품 수가 목록에 보이는 줄 수와 같다
    def test_n4_row_count_filtered(self):
        self.make_filter_data()
        shown = text(self.client.get(f"{LIST_URL}?category=cake").content, ROW_COUNT)
        self.assertEqual(shown, "2개", "케이크를 고름 → 「2개」")
