"""문제 2 회원가 — 재현 테스트(고치기 전에는 실패가 정상, 고친 뒤 통과).

맞다고 보는 값은 업무 규칙(docs/rules-2.md P2 · P3 · 제약 1 · 2)으로 계산한 값이다. 지금 화면 값을 정답으로 옮기지 않는다.
「더함」은 경계의 다른 쪽을 규칙으로 계산해 더한 줄이다. 번호는 harness/CONTRACT-2.md 「재현 테스트」 표의 번호다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import follow_report, source_report


class MemberPriceProblemTest(TestCase):
    def setUp(self):
        self.category = make_category("식빵·하드빵", "bread", display_order=1)

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_matches_detail(self):
        for price, unit, total in [
            (4350, "3,910원", "7,820원"),  # 4,350 × 90 ÷ 100 = 3,915 → 3,910, × 2 = 7,820 (끝자리 5: 반올림이면 3,920)
            (4260, "3,830원", "7,660원"),  # 더함: 4,260 × 90 ÷ 100 = 3,834 → 3,830, × 2 = 7,660 (끝자리 4: 한 칸 아래)
        ]:  # 정답 데이터셋 한 줄 = subTest 한 행
            with self.subTest(price=price):
                product = make_product(f"정가 {price}원", self.category, price=price)  # Given
                seen = screen_prices(self.client, product.slug, quantity=2, tier="gold")  # When
                self.assertEqual(  # Then: 장바구니 단가 = 상세 회원가, 장바구니 합계 = 주문 금액
                    {key: seen[key] for key in ("detail", "cart_unit", "cart_total", "order_total")},
                    {"detail": unit, "cart_unit": unit, "cart_total": total, "order_total": total},
                    f"정가 {price:,}원 골드 2개, 장바구니 단가 {seen['cart_unit']} · 상세 {seen['detail']} (규칙 {unit}), "
                    f"장바구니 합계 {seen['cart_total']} · 주문 {seen['order_total']} (규칙 {total})",
                )

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_all_screens_follow_rate_setting(self):
        for rates in [{"basic": 0, "gold": 15}]:  # 4,350 × 85 ÷ 100 = 3,697.5 → 3,690원, 「골드 회원 15% 할인」
            with self.subTest(rates=rates):
                product = make_product("정가 4350원", self.category, price=4350)  # Given
                with override_settings(MEMBER_DISCOUNT_RATES=rates):  # When: 테스트 안에서만 15%로 덮어쓴다
                    report = follow_report(screen_prices(self.client, product.slug, quantity=2, tier="gold"))
                not_following = {name: value for name, (ok, value) in report.items() if not ok}
                self.assertEqual(  # Then: 다섯 화면 모두 규칙 값
                    not_following, {},
                    f"설정 반영 {len(report) - len(not_following)}/{len(report)}, 따르지 않는 화면 {not_following} "
                    f"(규칙 3,690원 · 「골드 회원 15% 할인」)",
                )

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_rate_read_in_one_place(self):
        found = source_report()  # Given · When: 앱 코드(catalog/*.py · templates/*.html)를 센다
        seen = {"설정 참조": len(found["setting_reads"]), "하드코딩": len(found["literals"])}
        self.assertEqual(  # Then
            seen, {"설정 참조": 1, "하드코딩": 0},
            f"설정 참조 {seen['설정 참조']}곳 · 하드코딩 {seen['하드코딩']}곳 (규칙 1곳 · 0곳), "
            f"{found['setting_reads']} / {found['literals']}",
        )
