"""문제 3 픽업 예약 — 회귀 테스트(지킬 기능: 고치기 전후 모두 통과).

맞다고 보는 결과는 업무 규칙(docs/rules-3.md)으로 정한 결과다. 데이터는 notes/keep-3.md의 정답 데이터셋이고,
「더함」은 경계의 다른 쪽을 업무 규칙으로 계산해 더한 줄이다. 번호는 harness/CONTRACT-3.md 「지킬 기능」 표의 번호다.
- 지금 = 2026-12-01(화) 14:00 서울 시각으로 고정한다(frozen_now).
- 픽업 날짜는 화~토요일만 쓴다 — 월요일 · 일요일은 이번에 고칠 휴무 요일 판단(재현 C1)이 걸려 있다.
  예외: RP4의 어제(11-30, 월)는 날짜 범위 판단이 휴무 판단보다 앞이라(제약 1) 고치기 전후 결과가 같다.
- 예약 판단 테스트의 먼저 있던 예약은 픽업 시각이 같은 것만 쓴다 — 다른 시각의 그날 합계는 재현 C2가 맡는다.
  (N1 「예약 현황」 표는 판단을 하지 않고 저장된 예약을 더하므로 다른 시각을 써도 고치기 전후 같다.)
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일
DONE = "예약 완료"
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_OVER_2 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."
STATUS_TABLE = re.compile(r'<table[^>]*id="reservation-status"[^>]*>(.*?)</table>', re.S)
STATUS_CELL = re.compile(r'<td[^>]*data-col="(\w+)"[^>]*>(.*?)</td>', re.S)


def shown(result):
    """화면 결과 문구. 접수는 확인 번호가 붙으므로 형식(P + 다섯 자리)만 보고 「예약 완료」로 줄인다."""
    return DONE if re.fullmatch(r"예약 완료: 확인 번호 P\d{5}", result["message"]) else result["message"]


def status_rows(html):
    """「예약 현황」 표의 행 → [{"date", "store", "product", "total", "limit", "state"}] (화면 글자 그대로).

    제공 도구 pages.read_rows는 상품 목록 표(data-product 행)만 읽어서 이 표는 여기서 읽는다.
    """
    table = STATUS_TABLE.search(html.decode("utf-8")).group(1)
    rows = []
    for tr in re.findall(r"<tr>(.*?)</tr>", table, re.S):
        cells = {col: " ".join(re.sub(r"<[^>]+>", "", value).split()) for col, value in STATUS_CELL.findall(tr)}
        if cells:
            rows.append(cells)
    return rows


class PickupFeatureTest(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)  # 08:00~20:00, 월요일 휴무
        bread = make_category("빵", "bread")
        self.walnut = make_product("호두 깜빠뉴", bread, slug="walnut-campagne")
        self.plain = make_product("우유 식빵", bread, slug="plain-loaf")  # 한도 행이 없는 상품(기본 20)
        DailyCapacity.objects.create(store=self.store, product=self.walnut, daily_limit=12)

    def put(self, product, pickup, quantity):
        """먼저 있던 예약(화면을 거치지 않고 저장해 둔 것)."""
        Reservation.objects.create(store=self.store, product=product, quantity=quantity, pickup_at=at(pickup), created_at=at(NOW))

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_accepted_saves_one_reservation_and_one_notification(self):
        for date, time, quantity, expected, added in [
            ("2026-12-02", "11:00", 2, DONE, 1),  # 정답 데이터셋: 수요일 11:00, 2개
            ("2026-12-02", "11:00", 11, MSG_QUANTITY, 0),  # 더함: 거절하면 아무것도 저장하지 않는다(제약 2)
        ]:
            with self.subTest(pickup=f"{date} {time}", quantity=quantity):
                Reservation.objects.all().delete()  # Given: 빈 예약
                before = saved_counts()
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, "walnut-campagne", quantity, date, time)  # When
                after = saved_counts()
                # Then: 화면 문구와 늘어난 예약 · 알림 수
                self.assertEqual(
                    (shown(result), after["reservations"] - before["reservations"], after["notifications"] - before["notifications"]),
                    (expected, added, added),
                    f"{date} {time} {quantity}개 → 「{expected}」 · 예약 +{added}건 · 알림 +{added}건",
                )

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_hours_until_30_minutes_before_close(self):
        for time, expected in [("19:30", DONE), ("19:31", MSG_HOURS), ("08:00", DONE), ("07:59", MSG_HOURS)]:
            with self.subTest(time=time):
                Reservation.objects.all().delete()  # Given: 빈 예약, 12-02(수) 2개
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, "walnut-campagne", 2, "2026-12-02", time)  # When
                self.assertEqual(shown(result), expected, f"12-02 {time} 2개 → 「{expected}」")  # Then

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_pickup_from_two_hours_after_now(self):
        for time, expected in [("16:00", DONE), ("15:59", MSG_LEAD)]:
            with self.subTest(time=time):
                Reservation.objects.all().delete()  # Given: 빈 예약, 지금 12-01 14:00
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, "walnut-campagne", 2, "2026-12-01", time)  # When
                self.assertEqual(shown(result), expected, f"지금 14:00, 12-01 {time} 2개 → 「{expected}」")  # Then

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_pickup_date_within_seven_days(self):
        for date, time, expected in [
            ("2026-12-08", "11:00", DONE),  # 7일째(화)
            ("2026-12-09", "11:00", MSG_DAYS),  # 8일째(수)
            ("2026-12-01", "17:00", DONE),  # 더함: 오늘(화) — 2시간 규칙에 걸리지 않게 17:00
            ("2026-11-30", "11:00", MSG_DAYS),  # 더함: 어제(월) — 날짜 범위가 휴무보다 앞이라 고치기 전후 같다
        ]:
            with self.subTest(date=date):
                Reservation.objects.all().delete()  # Given: 빈 예약, 2개
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, "walnut-campagne", 2, date, time)  # When
                self.assertEqual(shown(result), expected, f"지금 12-01, {date} {time} 2개 → 「{expected}」")  # Then

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten(self):
        for quantity, expected in [(1, DONE), (10, DONE), (0, MSG_QUANTITY), (11, MSG_QUANTITY)]:
            with self.subTest(quantity=quantity):
                Reservation.objects.all().delete()  # Given: 빈 예약, 12-02(수) 11:00
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, "walnut-campagne", quantity, "2026-12-02", "11:00")  # When
                self.assertEqual(shown(result), expected, f"12-02 11:00 {quantity}개 → 「{expected}」")  # Then

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_over_daily_limit_shows_remaining(self):
        for slug, already, quantity, expected in [
            ("walnut-campagne", 10, 2, DONE),  # 한도 12: 10 + 2 = 12
            ("walnut-campagne", 10, 3, MSG_OVER_2),  # 한도 12: 10 + 3 = 13 > 12, 남은 2
            ("plain-loaf", 18, 2, DONE),  # 더함: 한도 행 없음(기본 20): 18 + 2 = 20
            ("plain-loaf", 18, 3, MSG_OVER_2),  # 더함: 기본 20: 18 + 3 = 21 > 20, 남은 2
        ]:
            with self.subTest(product=slug, already=already, quantity=quantity):
                Reservation.objects.all().delete()  # Given: 같은 시각 12-02 11:00에 먼저 있던 예약
                self.put(self.walnut if slug == "walnut-campagne" else self.plain, "2026-12-02 11:00", already)
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, slug, quantity, "2026-12-02", "11:00")  # When
                self.assertEqual(shown(result), expected, f"{slug} 11:00에 {already}개 + {quantity}개 → 「{expected}」")  # Then

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_only_highest_priority_message(self):
        for date, time, quantity, already, expected in [
            ("2026-12-09", "07:59", 11, 0, MSG_QUANTITY),  # 수량 · 날짜 범위 · 영업시간 → 수량
            ("2026-12-09", "07:59", 2, 0, MSG_DAYS),  # 더함: 날짜 범위 · 영업시간 → 날짜 범위
            ("2026-12-01", "07:59", 2, 0, MSG_HOURS),  # 더함: 영업시간 · 2시간 → 영업시간
            ("2026-12-01", "15:59", 2, 12, MSG_LEAD),  # 더함: 2시간 · 한도(같은 시각 12개) → 2시간
        ]:
            with self.subTest(pickup=f"{date} {time}", quantity=quantity, already=already):
                Reservation.objects.all().delete()  # Given: 같은 시각에 먼저 있던 예약
                if already:
                    self.put(self.walnut, f"{date} {time}", already)
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, "walnut-campagne", quantity, date, time)  # When
                self.assertEqual(shown(result), expected, f"{date} {time} {quantity}개 → 안내 하나 「{expected}」")  # Then

    # 기능: 픽업 예약 화면 아래 「예약 현황」 표에 날짜별 예약 합계와 하루 한도가 보이고, 합계가 한도를 넘으면 「한도 초과」로 보인다 (N1) · F-PICKUP-010 · T-PICKUP-010-FUNC-001
    def test_n1_status_table_daily_total_and_over_limit(self):
        for saved, total, state in [
            ([("2026-12-02 11:00", 2)], "2개", "정상"),
            ([("2026-12-02 11:00", 10), ("2026-12-02 15:00", 2)], "12개", "정상"),  # 같은 날 10 + 2 = 12 ≤ 12
            ([("2026-12-02 11:00", 10), ("2026-12-02 15:00", 3)], "13개", "한도 초과"),  # 10 + 3 = 13 > 12
            ([("2026-12-02 08:00", 2)], "2개", "정상"),  # 서울 08:00(UTC로는 12-01 23:00)도 12-02 행
        ]:
            with self.subTest(saved=saved):
                Reservation.objects.all().delete()  # Given: 저장된 예약
                for pickup, quantity in saved:
                    self.put(self.walnut, pickup, quantity)
                with frozen_now(NOW):
                    response = self.client.get("/reservations/new/")  # When
                # Then: 표에 보이는 한 행
                self.assertEqual(
                    status_rows(response.content),
                    [{"date": "12-02(수)", "store": "본점 (08:00~20:00, 월요일 휴무)", "product": "호두 깜빠뉴",
                      "total": total, "limit": "12개", "state": state}],
                    f"12-02 저장 합계 → 한 행 {total} · 12개 · {state}",
                )

    # 기능: 픽업 예약 화면 아래 「예약 현황」 표에 날짜별 예약 합계와 하루 한도가 보이고, 합계가 한도를 넘으면 「한도 초과」로 보인다 (N1) · F-PICKUP-010 · T-PICKUP-010-FUNC-002
    def test_n1_status_table_after_reservation_post(self):
        # reserve()는 결과 문구만 돌려주므로, 예약을 보낸 뒤 화면(완료 · 거절)의 표는 응답 HTML에서 읽는다
        for quantity, total in [(2, "12개"), (3, "10개")]:  # 접수(완료 화면) 10 + 2 = 12 / 거절(예약 화면) 10 + 3 > 12라 10 그대로
            with self.subTest(quantity=quantity):
                Reservation.objects.all().delete()  # Given: 같은 시각 12-02 11:00에 10개
                self.put(self.walnut, "2026-12-02 11:00", 10)
                with frozen_now(NOW):  # When: 같은 시각에 예약을 보낸다
                    response = self.client.post("/reservations/new/", {"store": self.store.pk, "product": "walnut-campagne",
                                                                     "quantity": quantity, "pickup_date": "2026-12-02", "pickup_time": "11:00"})
                # Then: 결과 화면 아래 표에 보이는 한 행
                self.assertEqual(
                    status_rows(response.content),
                    [{"date": "12-02(수)", "store": "본점 (08:00~20:00, 월요일 휴무)", "product": "호두 깜빠뉴",
                      "total": total, "limit": "12개", "state": "정상"}],
                    f"11:00에 10개 + {quantity}개 보낸 뒤 표 → {total} · 12개 · 정상",
                )
