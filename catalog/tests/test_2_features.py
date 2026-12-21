"""문제 2 회원가 — 회귀 테스트(지킬 기능: 고치기 전후 모두 통과).

맞다고 보는 값은 업무 규칙(docs/rules-2.md P1~P4)으로 계산한 값이다. 데이터는 notes/keep-2.md의 정답 데이터셋이다.
정답 데이터셋 한 줄 = subTest 한 행(CLAUDE.md 「테스트 표준」). 「더함」은 데이터셋에 없어 규칙으로 계산해 더한 줄이다.
번호는 harness/CONTRACT-2.md 「지킬 기능」 표의 번호다.

정가 4,350원 골드의 장바구니 값(단가 · 줄 금액 · 합계)은 이번에 고칠 버그라 회귀 테스트에서 보지 않는다(재현 테스트 C1).
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier
from reservations.tests.flow import frozen_now, make_pickup_store

SELECTED_TIER = re.compile(r"<option[^>]*\bselected\b[^>]*>(.*?)</option>")
HEADER_CELLS = re.compile(r"<th[^>]*>(.*?)</th>")
PAGE_TITLE = re.compile(r"<h1>(.*?)</h1>", re.S)


class MemberPriceFeatureTest(TestCase):
    def setUp(self):
        self.category = make_category("식빵·하드빵", "bread", display_order=1)

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_tier_sees_list_price(self):
        for tier, price, quantity, expected in [
            ("basic", 4350, 1, {"list": "4,350원", "detail": "4,350원", "cart_unit": "4,350원", "order_unit": "4,350원"}),
            ("gold", 4350, 1, {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원"}),  # 대비: 3,915 → 3,910
            ("basic", 2995, 3, {"list": "2,995원", "detail": "2,995원", "cart_unit": "2,995원", "cart_line": "8,985원",
                                "order_unit": "2,995원", "order_total": "8,985원", "banner": ""}),  # 2,995 × 3, 끝자리 그대로
        ]:  # 정답 데이터셋 한 줄 = subTest 한 행
            with self.subTest(tier=tier, price=price, quantity=quantity):
                product = make_product(f"정가 {price}원", self.category, price=price)  # Given
                seen = screen_prices(self.client, product.slug, quantity=quantity, tier=tier)  # When
                self.assertEqual({key: seen[key] for key in expected}, expected)  # Then: 화면마다 보이는 금액 · 배너

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_drops_under_ten_won(self):
        for price, expected in [
            (4350, {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원"}),  # 4,350 × 90 ÷ 100 = 3,915 → 3,910
            (5000, {"list": "4,500원", "detail": "4,500원", "cart_unit": "4,500원", "order_unit": "4,500원"}),  # 버릴 것 없음
        ]:  # 정답 데이터셋 한 줄 = subTest 한 행
            with self.subTest(price=price):
                product = make_product(f"정가 {price}원", self.category, price=price)  # Given
                seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")  # When
                self.assertEqual({key: seen[key] for key in expected}, expected)  # Then: 화면마다 보이는 골드 회원가

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_total_and_sum(self):
        for items, expected in [
            ([(4350, 2)], {"order_lines": ["7,820원"]}),  # 3,910 × 2
            ([(4350, 2), (5000, 1)], {"order_lines": ["7,820원", "4,500원"], "order_total": "12,320원"}),  # 7,820 + 4,500
            ([(5000, 2), (2990, 1)], {"cart_lines": ["9,000원", "2,690원"], "cart_total": "11,690원",
                                      "order_lines": ["9,000원", "2,690원"], "order_total": "11,690원"}),  # 더함: 4,500 × 2 + 2,690
        ]:  # 정답 데이터셋 한 줄 = subTest 한 행
            with self.subTest(items=items):
                # Given
                products = [(make_product(f"정가 {price}원", self.category, price=price), quantity) for price, quantity in items]
                # When: 골드로 담고 장바구니를 본 뒤 주문한다
                set_tier(self.client, "gold")
                self.client.post("/cart/clear/")
                for product, quantity in products:
                    self.client.post(f"/cart/add/{product.slug}/", {"quantity": quantity})
                cart = self.client.get("/cart/").content.decode("utf-8")
                order = self.client.post("/order/", follow=True).content.decode("utf-8")
                # Then: 담은 순서대로의 줄 금액과 합계
                seen = {
                    "cart_lines": [row["line_total"] for row in _rows(cart, "data-line")],
                    "cart_total": _text(cart, "cart-total"),
                    "order_lines": [row["line_total"] for row in _rows(order, "data-line")],
                    "order_total": _text(order, "order-total"),
                }
                self.assertEqual({key: seen[key] for key in expected}, expected)

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_rate_matches_applied_rate(self):
        for tier, expected in [("gold", "골드 회원 10% 할인")]:  # 지금 설정 gold 10 → 「골드 회원 10% 할인」
            with self.subTest(tier=tier):
                product = make_product("정가 4350원", self.category, price=4350)  # Given
                # When: 홈 · 목록 · 상세 · 장바구니 · 주문 완료를 차례로 연다
                set_tier(self.client, tier)
                self.client.post(f"/cart/add/{product.slug}/", {"quantity": 1})
                pages = {
                    "홈": self.client.get("/"),
                    "목록": self.client.get("/products/"),
                    "상세": self.client.get(f"/products/{product.slug}/"),
                    "장바구니": self.client.get("/cart/"),
                    "주문 완료": self.client.post("/order/", follow=True),
                }
                seen = {name: _text(page.content.decode("utf-8"), "member-banner") for name, page in pages.items()}
                self.assertEqual(seen, {name: expected for name in pages})  # Then: 다섯 화면 머리글의 배너

    # 기능: 머리글의 등급 선택과 목록 · 장바구니의 등급 이름이 지금 고른 등급으로 보인다 (N1) · F-COMMON-001 · T-COMMON-001-FUNC-001
    def test_n1_tier_shown_in_header_list_cart(self):
        for tier, expected in [
            ("gold", {"선택": "골드", "회원가 칸 머리": ["골드 회원가"], "장바구니 제목": "장바구니 (골드 회원)"}),
            ("basic", {"선택": "일반", "회원가 칸 머리": [], "장바구니 제목": "장바구니 (일반 회원)"}),
        ]:  # 정답 데이터셋 한 줄 = subTest 한 행
            with self.subTest(tier=tier):
                make_product("정가 4350원", self.category, price=4350)  # Given
                set_tier(self.client, tier)  # When
                home = self.client.get("/").content.decode("utf-8")
                listing = self.client.get("/products/").content.decode("utf-8")
                cart = self.client.get("/cart/").content.decode("utf-8")
                seen = {  # Then: 머리글에서 고른 등급, 목록의 회원가 칸 머리, 장바구니 제목
                    "선택": SELECTED_TIER.search(home).group(1),
                    "회원가 칸 머리": [cell for cell in HEADER_CELLS.findall(listing) if "회원가" in cell],
                    "장바구니 제목": " ".join(re.sub(r"<[^>]+>", "", PAGE_TITLE.search(cart).group(1)).split()),
                }
                self.assertEqual(seen, expected)

    # 기능: 메뉴의 「장바구니 (N)」에 담은 수량의 합이 보인다 (N2) · F-COMMON-002 · T-COMMON-002-FUNC-001
    def test_n2_menu_cart_count_is_quantity_sum(self):
        for quantities, expected in [
            ([], "장바구니 (0)"),
            ([1], "장바구니 (1)"),
            ([2, 1], "장바구니 (3)"),  # 2 + 1 (상품 종류 수 2가 아니다)
        ]:  # 정답 데이터셋 한 줄 = subTest 한 행
            with self.subTest(quantities=quantities):
                products = [(make_product("정가 4350원", self.category, price=4350), q) for q in quantities]  # Given
                self.client.post("/cart/clear/")  # When
                for product, quantity in products:
                    self.client.post(f"/cart/add/{product.slug}/", {"quantity": quantity})
                home = self.client.get("/").content.decode("utf-8")
                self.assertEqual(_text(home, "nav-cart"), expected)  # Then: 메뉴에 보이는 장바구니 개수

    # 기능: 픽업 예약 접수 · 완료 화면 머리글에도 등급 선택과 골드 회원 배너가 보인다 (N3) · F-PRICING-008 · T-PRICING-008-FUNC-001
    def test_n3_reservation_pages_show_tier_and_banner(self):
        for tier, expected in [
            ("gold", {"선택": "골드", "배너": "골드 회원 10% 할인"}),
            ("basic", {"선택": "일반", "배너": ""}),
        ]:  # 정답 데이터셋 한 줄 = subTest 한 행
            with self.subTest(tier=tier):
                # Given: 08:00~20:00 매장, 모든 규칙에서 먼 예약(지금 12-01 14:00 → 12-02(수) 11:00, 2개)
                store = make_pickup_store(f"{tier} 매장", opens=8, closes=20, closed_weekday=0)
                product = make_product("정가 4350원", self.category, price=4350)
                # When: 등급을 고르고 접수 화면을 연 뒤 예약한다
                set_tier(self.client, tier)
                with frozen_now("2026-12-01 14:00"):
                    new = self.client.get("/reservations/new/").content.decode("utf-8")
                    done = self.client.post("/reservations/new/", {
                        "store": store.pk, "product": product.slug, "quantity": 2,
                        "pickup_date": "2026-12-02", "pickup_time": "11:00",
                    }).content.decode("utf-8")
                # Then: 완료 화면이 열리고, 두 화면 머리글의 등급 선택과 배너
                self.assertTrue(_text(done, "result-message").startswith("예약 완료"), _text(done, "result-message"))
                for name, html in [("접수", new), ("완료", done)]:
                    seen = {"선택": SELECTED_TIER.search(html).group(1), "배너": _text(html, "member-banner")}
                    self.assertEqual(seen, expected, f"{name} 화면")
