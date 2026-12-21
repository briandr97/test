# 문제 2 원인 분석 — 골드 회원 금액이 화면마다 다르다

- 근거: `docs/request-2.md` · `docs/rules-2.md`(P1~P4 · 제약 1~4) · `notes/problems.md` 「요청 2」 · `harness/CONTRACT-2.md` 「문제 기록 › 재현」(사람이 승인한 숫자) · 측정 `harness/results/2/measure-repro.json`(`measure.py 2 --label repro`) · 코드는 HEAD(0168def) 기준 줄 번호
- 추천 기준: 사람이 따로 주지 않았다. 개선 요청서 완료 조건(모든 화면 P1~P4대로 같음, 설정 한 곳으로 다섯 화면이 따라감)과 업무 규칙 제약 1~4를 기준으로 삼았다.
- 결론: 골드 회원가 계산이 네 곳에 따로 있고, 장바구니(`catalog/shop_views.py:70`)만 10원 단위를 **반올림**해 3,915 → 3,920원이 된다. 장바구니 · 주문 · 배너는 할인율을 `0.9` · 「10%」로 직접 적어 설정을 따르지 않는다. 그래서 15%로 바꾸려면 지금은 4곳을 고쳐야 한다. 추천은 새 모듈 `catalog/pricing.py` 한 곳에서 할인율을 읽고 회원가를 계산하게 하는 방법 A(수정 파일 5개)다.

## 1 코드 따라가기

URL 시작: `bakery/urls.py:4` → `catalog/urls.py`

| 화면 | 요청 주소 → 뷰 | 회원가 계산 | 할인율 | 끝자리 | 템플릿 |
|---|---|---|---|---|---|
| 목록 | `/products/` → `catalog/urls.py:9` `catalog/views.py:27 product_list` (뷰는 계산 안 함) | 템플릿 필터 `catalog/templatetags/member.py:14-18 member_price` — 반복문 안에서 상품마다 1번 | `settings.MEMBER_DISCOUNT_RATES[tier]` (`member.py:16`) | 버림 `discounted - discounted % 10` (`:18`) | `templates/catalog/product_list.html:22` |
| 상세 | `/products/<slug>/` → `catalog/urls.py:10` `catalog/shop_views.py:14 product_detail` | 뷰가 직접 계산(요청마다 1번) | `settings.MEMBER_DISCOUNT_RATES[tier]` (`shop_views.py:17`) | 버림 (`:18-19`) | `templates/catalog/product_detail.html:9` |
| 장바구니 | `/cart/` → `catalog/urls.py:12` `shop_views.py:59 cart_view` | 장바구니 줄마다 1번(`:64-73`) | `0.9` 고정 (`:70`, 주석 `:69` 「골드 회원 10% 할인」) | **반올림** `Decimal(...).quantize(Decimal("1E1"), ROUND_HALF_UP)` (`:70`) | `templates/catalog/cart.html:13,15,20` |
| 주문 | `POST /order/` → `catalog/urls.py:15` `shop_views.py:79 order_create` → 저장 → `/order/<id>/` `shop_views.py:104 order_complete` | 장바구니 줄마다 1번(`:87-97`), 단가 · 줄 금액을 `OrderLine`에 저장(`catalog/models.py:115-116`) | `0.9` 고정 (`:92`) | 버림 `int(...)//10*10` (`:92`) | `templates/catalog/order_complete.html:12,14,19` (저장된 값만 읽음) |
| 헤더 배너 | 모든 화면 `templates/base.html:57` include → `templates/partials/header_extra.html` | — | 「골드 회원 10% 할인」 문구 고정 (`header_extra.html:11`) | — | 등급은 컨텍스트 프로세서 `catalog/context_processors.py:6-13` (`bakery/settings.py:43`, 모든 요청) |

- 일반 등급: 상세는 `show_member_price=False`라 정가 칸만 보이고(`product_detail.html:8-9`), 장바구니 · 주문은 `product.price`를 그대로 쓴다(`shop_views.py:72,94`). 목록은 회원가 칸이 없다(`product_list.html:14,22`, `context_processors.py:11`).
- 측정 도구(`harness/problems/p2_member_price.py`, `catalog/tests/pricing_flow.py`)
  - 흐름: 세션 쿠키로 등급을 고르고(`POST /member/tier/`) → 장바구니 비우기 → 상세 → 목록(그 상품의 종류) → 담기 2개 → 장바구니 → 주문 순서로 따라간다.
  - 배너는 **상세 화면**에서만 읽고, 문자열이 「골드 회원 15% 할인」과 정확히 같아야 「따름」이다.
  - 15%는 `override_settings`로 덮어쓰므로, 요청마다 설정을 읽는 코드만 따라간다.
  - 흐름이 만든 주문은 트랜잭션을 되돌려 화면용 DB를 바꾸지 않는다.

## 2 계산과 측정 대조

호두 깜빠뉴 정가 4,350원, 골드 10%, 2개

| 화면 | 코드의 식 | 코드로 계산한 값 | 재현 표(측정) | 규칙 값(P2 · P3) | 맞나 |
|---|---|---|---|---|---|
| 목록 | 4,350 × 90 // 100 = 3,915 → 3,915 − 5 | 3,910원 | 3,910원 | 3,910원 | 같다 |
| 상세 | 같은 식 | 3,910원 | 3,910원 | 3,910원 | 같다 |
| 장바구니 단가 / 합계 | `Decimal(4350*0.9)` = 3,915 → 10원 단위 반올림 3,920 · × 2 | 3,920원 / 7,840원 | 3,920원 / 7,840원 | 3,910원 / 7,820원 | **다르다** |
| 주문 완료 | `int(4350*0.9)` = 3,915 → //10*10 = 3,910 · × 2 | 7,820원 | 7,820원 | 7,820원 | 같다 |
| 헤더 배너 | 고정 문구 | 「골드 회원 10% 할인」 | 같음 | 「골드 회원 10% 할인」(P4) | 같다 |

할인율 15%로 덮어썼을 때(측정 `screens_15`, 규칙 값 4,350 × 85 // 100 = 3,697 → 3,690원)

| 화면 | 코드로 계산한 값 | 측정 | 따르나 |
|---|---|---|---|
| 목록 · 상세 | 3,690원(설정을 읽음) | 3,690원 | 따른다 |
| 장바구니 | `0.9` 그대로 → 3,920원 | 3,920원 | 안 따른다 |
| 주문 | `0.9` 그대로 → 3,910원 | 3,910원 | 안 따른다 |
| 배너 | 「10%」 그대로 | 「골드 회원 10% 할인」 | 안 따른다 |

- 설정 반영 2/5이다. 설정 참조 2곳은 `catalog/shop_views.py:17` · `catalog/templatetags/member.py:16`, 하드코딩 3곳은 `catalog/shop_views.py:70` · `catalog/shop_views.py:92` · `templates/partials/header_extra.html:11`로, 측정과 정확히 같다.
- 이 상품만의 문제가 아니다. 할인가의 일의 자리가 5 이상이면 장바구니 단가가 상세보다 10원 크다(반올림 대 버림).
- 직접 확인한 것
  - seed 상품 615개의 정가는 모두 10원 단위다(`db.sqlite3` 읽기 조회: 10원 단위 아님 0개).
  - 10원 단위 정가 10~20,000원에서 `int(p*0.9)`와 `p*90//100`은 모두 같다(`python -c`). 그 밖의 범위에서 실수 오차가 없는지는 추측이다.

### 15%로 바꿀 때 고칠 곳 — 지금 코드로 4곳

1. `bakery/settings.py:69` `MEMBER_DISCOUNT_RATES = {"basic": 0, "gold": 10}` — 설정(제약 3에 따라 운영팀이 바꾼다)
2. `catalog/shop_views.py:70` 장바구니 `0.9`
   - `0.85`로만 바꿔도 4,350 × 0.85 = 3,697.5 → 반올림 3,700원이라 규칙 값 3,690원과 다르다. 반올림도 함께 고쳐야 한다.
3. `catalog/shop_views.py:92` 주문 `0.9`
4. `templates/partials/header_extra.html:11` 배너 「10%」

- 목록 · 상세(`member.py:16`, `shop_views.py:17`)는 설정을 읽으므로 고칠 필요가 없다.
- 낡는 주석 2곳(동작에는 영향 없음, 세지 않음): `catalog/shop_views.py:69` 「골드 회원 10% 할인」, `catalog/shop_views.py:92`의 주석 「골드 10% 할인」.

## 3 방법 두 가지 비교와 추천

쓸 수 없는 방법(먼저 지운다)
- 상수 · 문구만 고치기(`0.9` → 다른 숫자, 「10%」 → 「15%」): 할인율을 화면 코드에 적는 방법이다(제약 2). 개발이 값을 바꾸게 된다(제약 3).
- 뷰마다 설정을 읽고 끝자리를 처리하기: 설정 참조가 여러 곳이 되고(G2: 1곳이어야 함), 끝자리 규칙이 뷰에 남는다(제약 2).

| 기준 | 방법 A — 새 모듈 `catalog/pricing.py` | 방법 B — 기존 필터 `catalog/templatetags/member.py`를 한 곳으로 |
|---|---|---|
| 무엇을 어디서 | `pricing.py`에 할인율 읽기 · 회원가 계산(10원 미만 버림, 일반은 정가) 함수를 둔다. 상세 · 장바구니 · 주문 뷰, `member_price` 필터, 컨텍스트 프로세서(배너용 할인율)가 이것을 부른다. 배너는 그 값으로 「골드 회원 N% 할인」을 적는다 | `member.py`에 할인율 함수를 더한다. 뷰 · 컨텍스트 프로세서가 `member.py`를 import해 쓴다. 배너는 A와 같다 |
| 바꾸는 파일 수 | 5개(`catalog/pricing.py` 새 파일 · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`) | 4개(`catalog/templatetags/member.py` · `catalog/shop_views.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`) |
| 화면 값이 그대로인가 | 목록 · 상세 · 주문 · 배너는 그대로다(식이 같음). 장바구니만 3,920 → 3,910원으로 규칙 값이 된다. 금액 형식과 화면 구성은 그대로다(제약 4) | A와 같다 |
| 고친 뒤 재현 지표(추측) | 장바구니 단가 = 상세 3,910원, 설정 반영 5/5, 설정 참조 1곳, 하드코딩 0곳, 15%로 바꿀 곳 1곳 | A와 같다 |
| 규칙 계산 코드 개수 | 1곳(`pricing.py`) | 1곳(`member.py`) |
| 원인 코드를 직접 고치나 | 고친다. 반올림 · 고정값 계산을 지우고 한 함수로 모은다 | 고친다 |
| 함께 영향받는 화면 | 모든 화면 머리글(홈 · 픽업 예약 포함) — 컨텍스트 프로세서 · `header_extra.html` | 같다 |
| 약점 | 파일이 하나 늘어난다 | 끝자리 규칙이 템플릿 계층 코드(템플릿 필터)에 남아 제약 2(「화면 코드(뷰·템플릿)에 끝자리 처리 규칙을 직접 적지 않는다」)와 어긋날 여지가 있다. 뷰가 템플릿 태그 모듈에 기댄다 |

- 추천: 방법 A
  - 두 방법 모두 완료 조건과 G1 · G2 숫자를 채운다. 그러나 A만 끝자리 규칙과 설정 읽기를 화면 코드(뷰 · 템플릿 · 템플릿 필터) 밖 한 곳에 둬서 제약 2를 해석의 여지 없이 지킨다.
  - 참고: 검증 도구의 문제 2 앱 파일 목록(`harness/problems/p2_member_price.py:26-27` `APP_CODE`)에 `catalog/pricing.py`가 이미 들어 있어, 「고쳤는가」 판단(`harness/mutate.py:83`)도 이 파일을 본다.
- 파일 수를 가장 무겁게 보면 B가 된다(4개). 그때도 설정 참조 1 · 하드코딩 0은 같다.
- 함정
  - 할인율을 모듈 import 때 상수로 읽으면 `override_settings`나 설정 변경을 따라가지 않는다. 요청마다 읽어야 한다.
  - `source_report`는 `.py`의 `#` 주석만 뺀다. docstring이나 HTML 주석에 적으면 다음처럼 센다.
    - `0.9` · `10%`를 적으면 하드코딩으로 센다.
    - `settings.MEMBER_DISCOUNT_RATES`를 적으면 설정 참조로 센다(→ 2곳이 되어 G2 실패).
  - 일반 등급(할인율 0)은 끝자리를 버리지 않고 정가 그대로여야 한다(P1). 지금 seed는 모두 10원 단위라 드러나지 않는다.
  - 주문 계산은 지금 값이 맞지만 `0.9` 고정이라 함께 고쳐야 한다. 「맞으니 둔다」고 하면 G1이 4/5에 머문다.
  - 배너 숫자를 템플릿에 다시 적지 말고 컨텍스트 값으로 그린다. `{{ 할인율 }}%`처럼 쓰면 「10%」 글자는 남지 않는다.
  - 컨텍스트 프로세서에서 예외가 나면(설정에 없는 등급 키 등) 픽업 예약까지 모든 화면이 500이 된다.
  - 이미 만든 주문은 저장된 단가(`OrderLine.unit_price`)를 보이므로 고쳐도 바뀌지 않는다.
  - `shop_views.py`의 `Decimal` · `ROUND_HALF_UP` import는 다른 곳에서 쓰지 않으므로, 쓰지 않게 되면 지운다.

## 4 영향 범위(추천 방법 A 기준)

| 바꿀 코드 | 영향을 받는 기능 | 근거(쓰는 곳) |
|---|---|---|
| `catalog/pricing.py` (새 파일) | 설정만 바꾸면 다섯 화면이 따라감 (G1) · 설정 한 곳에서만 읽고 숫자를 적지 않음 (G2) | 지금 계산 · 참조하는 곳을 대신한다: `member.py:16-18` · `shop_views.py:17-19,70,92` · `header_extra.html:11`, 설정 `bakery/settings.py:69` |
| `catalog/templatetags/member.py:member_price` | 상품 목록의 골드 회원가 칸 (P2) | `templates/catalog/product_list.html:22` (다른 사용처 없음 — grep) |
| `catalog/shop_views.py:product_detail` | 상세의 골드 회원가 (P2) · 일반 등급 상세 정가 (P1) | `catalog/urls.py:10` → `shop_views.py:16-23` → `product_detail.html:8-9` |
| `catalog/shop_views.py:cart_view` | 장바구니 단가 = 상세 회원가 (C1) · 골드 단가 (P2) · 줄 금액 · 합계 (P3) · 일반 등급 정가 (P1) | `catalog/urls.py:12` → `shop_views.py:68-74` → `cart.html:13,15,20` |
| `catalog/shop_views.py:order_create` | 주문 완료의 골드 단가 (P2) · 줄 금액 · 주문 금액 (P3) · 일반 등급 정가 (P1) · 장바구니 합계 = 주문 금액 (C1) | `catalog/urls.py:15` → `shop_views.py:91-98` 저장(`models.py:115-116`) → `shop_views.py:104-106` → `order_complete.html:12,14,19` |
| `catalog/context_processors.py:member` | 머리글 배너의 할인율 (P4) | `bakery/settings.py:43` → `header_extra.html:11` |
| `catalog/context_processors.py:member` | 모든 화면 머리글의 등급 선택 · 메뉴 「장바구니 (N)」 · 목록 「골드 회원가」 칸 머리 · 장바구니 「(골드 회원)」 (새 기능) | `header_extra.html:6-7` · `nav_extra.html:1` · `product_list.html:14,22` · `cart.html:5` |
| `templates/partials/header_extra.html` | 홈 · 목록 · 상세 · 장바구니 · 주문 완료 머리글 배너 (P4) | `templates/base.html:57` ← `templates/catalog/*.html:1` |
| `templates/partials/header_extra.html` · `catalog/context_processors.py:member` | 픽업 예약 접수 · 완료 화면 머리글의 등급 선택 · 배너 (새 기능 — 문제 3의 화면) | `templates/reservations/new.html:1` · `done.html:1` → `base.html:57`, `reservations/views.py:27,39,75,84` render |

- 영향받지 않는 곳과 그 까닭
  - `catalog/views.py`(목록 · 홈 뷰): 회원가를 계산하지 않고, 필터는 템플릿이 부른다.
  - `catalog/models.py`: 바꾸지 않는다. `OrderLine`은 값을 저장만 한다.
  - `catalog/templatetags/bakery_format.py:won`: 금액 형식은 그대로다(제약 4).
  - 템플릿 `product_list.html` · `product_detail.html` · `cart.html` · `order_complete.html`: 넘겨받는 이름이 같으면 고칠 필요가 없다.
  - `reservations/`의 예약 규칙: 할인과 무관하다. 다만 머리글은 위 마지막 행처럼 함께 실행된다.
- 건드리지 않을 파일
  - `bakery/settings.py`(제약 3)
  - `templates/base.html` · 위 네 화면 템플릿 · `templates/partials/nav_extra.html`
  - `catalog/views.py` · `catalog/models.py` · `catalog/urls.py` · `catalog/templatetags/bakery_format.py`
  - `reservations/` 전부, 「폴더」 표의 고치지 않는 파일

## 5 체크리스트에 없는 기능

`notes/keep-2.md`에는 지금 P1(F-PRICING-001)만 있다. 다음 기능이 없다.
- P2 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다(목록 · 상세 · 장바구니 · 주문)
- P3 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다(장바구니 · 주문 완료)
- P4 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다
- 새 기능: 모든 화면 머리글의 등급 선택 표시 · 메뉴의 「장바구니 (N)」 개수 · 목록의 「골드 회원가」 칸 머리 · 장바구니 제목의 「(골드 회원)」
- 새 기능: 픽업 예약 접수 · 완료 화면 머리글의 등급 선택과 회원 배너
