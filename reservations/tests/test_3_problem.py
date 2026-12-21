"""문제 3 픽업 예약 — 재현 테스트(1단계의 문제: 고치기 전에는 실패가 정상, 고친 뒤 통과).

맞다고 보는 결과는 업무 규칙(docs/rules-3.md RP1 · RP6)으로 정한 결과다. 지금 화면 결과(월요일 예약 완료 ·
한도를 넘긴 예약 완료)를 정답으로 옮겨 적지 않는다. 번호는 harness/CONTRACT-3.md 「재현 테스트」 표의 번호다.
- 데이터는 검증 기준 「문제 기록 › 재현」의 경우이고, 「더함」은 경계의 다른 쪽을 업무 규칙으로 계산해 더한 줄이다.
- 지금 = 2026-12-01(화) 14:00 서울 시각으로 고정한다(frozen_now).
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일
DONE = "예약 완료"
MSG_OVER_2 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


def shown(result):
    """화면 결과 문구. 접수는 확인 번호가 붙으므로 형식(P + 다섯 자리)만 보고 「예약 완료」로 줄인다."""
    return DONE if re.fullmatch(r"예약 완료: 확인 번호 P\d{5}", result["message"]) else result["message"]


class PickupProblemTest(TestCase):
    def setUp(self):
        self.main = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)  # 월요일 휴무
        self.gangnam = make_pickup_store("강남점", opens=9, closes=21, closed_weekday=6)  # 일요일 휴무
        self.walnut = make_product("호두 깜빠뉴", make_category("빵", "bread"), slug="walnut-campagne")
        DailyCapacity.objects.create(store=self.main, product=self.walnut, daily_limit=12)

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_rejected_other_days_accepted(self):
        for store_name, date, time, expected in [
            ("본점", "2026-12-07", "11:00", "선택한 날(월요일)은 본점 휴무일입니다."),  # 월요일 = 본점 휴무
            ("본점", "2026-12-06", "11:00", DONE),  # 일요일 = 본점 휴무 아님
            ("본점", "2026-12-08", "11:00", DONE),  # 더함: 화요일(휴무 다음 날)
            ("강남점", "2026-12-06", "11:00", "선택한 날(일요일)은 강남점 휴무일입니다."),  # 더함: 일요일 = 강남점 휴무
            ("강남점", "2026-12-05", "11:00", DONE),  # 더함: 토요일(강남점 휴무 앞날)
            ("본점", "2026-12-07", "07:59", "선택한 날(월요일)은 본점 휴무일입니다."),  # 더함: 휴무 · 영업시간을 함께 어김 → 휴무가 앞(제약 1)
        ]:
            with self.subTest(store=store_name, pickup=f"{date} {time}"):
                Reservation.objects.all().delete()  # Given: 빈 예약, 2개
                store = self.main if store_name == "본점" else self.gangnam
                before = saved_counts()["reservations"]
                with frozen_now(NOW):
                    result = reserve(self.client, store, "walnut-campagne", 2, date, time)  # When
                added = 1 if expected == DONE else 0
                # Then: 화면 문구와 늘어난 예약 수(거절이면 0건)
                self.assertEqual(
                    (shown(result), saved_counts()["reservations"] - before),
                    (expected, added),
                    f"{store_name} {date} {time} 2개 → 「{expected}」 · 예약 +{added}건",
                )

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_counts_whole_day(self):
        for already_at, quantity, expected in [
            ("2026-12-02 11:00", 3, MSG_OVER_2),  # 같은 날 다른 시각: 10 + 3 = 13 > 12, 남은 2
            ("2026-12-02 11:00", 2, DONE),  # 같은 날 다른 시각: 10 + 2 = 12 ≤ 12
            ("2026-12-03 11:00", 10, DONE),  # 다른 날은 세지 않는다: 0 + 10 ≤ 12
            ("2026-12-02 08:00", 3, MSG_OVER_2),  # 더함: 서울 08:00(UTC로는 12-01 23:00)도 그날: 10 + 3 > 12
            ("2026-12-03 08:00", 3, DONE),  # 더함: 다음 날 서울 08:00(UTC로는 12-02 23:00)은 세지 않는다: 0 + 3 ≤ 12
        ]:
            with self.subTest(already_at=already_at, quantity=quantity):
                Reservation.objects.all().delete()  # Given: 한도 12, 먼저 있던 예약 10개
                Reservation.objects.create(store=self.main, product=self.walnut, quantity=10, pickup_at=at(already_at), created_at=at(NOW))
                before = saved_counts()["reservations"]
                with frozen_now(NOW):
                    result = reserve(self.client, self.main, "walnut-campagne", quantity, "2026-12-02", "12:00")  # When
                added = 1 if expected == DONE else 0
                # Then: 화면 문구와 늘어난 예약 수(거절이면 0건)
                self.assertEqual(
                    (shown(result), saved_counts()["reservations"] - before),
                    (expected, added),
                    f"{already_at}에 10개, 12-02 12:00 {quantity}개 → 「{expected}」 · 예약 +{added}건",
                )
