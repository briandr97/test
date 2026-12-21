"""회원가 계산 — 할인율 설정을 읽고 회원가를 계산하는 유일한 곳.

상세 · 장바구니 · 주문 뷰, 목록의 회원가 필터, 머리글 배너가 모두 이 함수들을 쓴다.
할인율은 요청마다 설정에서 읽는다(설정을 바꾸면 모든 화면이 함께 따라간다).
"""

from django.conf import settings


def discount_rate(tier):
    """회원 등급의 할인율(%)을 설정에서 읽는다. 설정에 없는 등급은 할인하지 않는다."""
    return settings.MEMBER_DISCOUNT_RATES.get(tier, 0)


def member_price(price, tier):
    """정가와 회원 등급으로 화면에 보일 단가(원)를 계산한다.

    할인이 없는 등급은 정가 그대로다. 할인이 있으면 할인율만큼 깎고 10원 미만을 버린다.
    """
    rate = discount_rate(tier)
    if rate == 0:
        return price
    discounted = price * (100 - rate) // 100
    return discounted - discounted % 10
