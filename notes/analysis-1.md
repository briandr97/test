# 원인 분석 — 문제 1 상품 목록이 점점 느려진다

- 근거: `docs/request-1.md` · `docs/rules-1.md` · `notes/problems.md` · `harness/CONTRACT-1.md` 「문제 기록 › 재현」
- 이 분석에서는 코드를 고치지 않았다. 줄 번호는 분석 당시(커밋 `cb166b2`) 기준이다.

## 결론

상품 목록은 상품 한 줄을 그릴 때마다 DB에 쿼리를 **5번** 따로 보낸다(N+1 쿼리).
- 템플릿이 한 줄마다 종류 이름을 읽고, 모델 속성 세 개를 부른다.
- 그중 별점 속성은 같은 줄에서 두 번 불린다.
- 이 다섯 번이 상품 수만큼 되풀이되어 쿼리 수가 「5 × 상품 수 + 2~3」이 된다. 측정값 103 · 603 · 3,002와 정확히 맞는다.

## 1. 코드 따라가기 — 요청 주소 → 뷰 → 템플릿 → 모델

| 순서 | 위치 | 하는 일 |
|---|---|---|
| 주소 | `bakery/urls.py:4` → `catalog/urls.py:9` | `/products/` → `views.product_list` |
| 뷰 | `catalog/views.py:29` | `Product.objects.filter(is_active=True).order_by("category__display_order", "name")`. 상품 한 쿼리만 만든다. 종류 · 재료 · 재고 · 리뷰는 미리 가져오지 않는다(`select_related` · `prefetch_related` · `annotate` 없음) |
| 뷰 | `catalog/views.py:31-34` | `?category=`가 있으면 `get_object_or_404(Category, slug=…)`로 종류를 한 번 찾고 상품을 거른다 |
| 뷰 | `catalog/views.py:37` → `:9-13` | `category_nav()`: 종류 필터와 종류별 판매 중 상품 수를 한 쿼리로 가져온다 |
| 템플릿 | `templates/catalog/product_list.html:5` | `{{ products\|length }}`가 상품 쿼리를 한 번 실행한다. 아래 `{% for %}`(`:17`)는 그 결과를 다시 쓴다(쿼리 추가 없음) |
| 템플릿 | `product_list.html:20` | `product.category.name`: 상품마다 종류를 따로 읽는다 |
| 템플릿 | `product_list.html:23` → `catalog/models.py:54` | `ingredient_names`: `self.ingredients.order_by("name")` |
| 템플릿 | `product_list.html:24` → `models.py:62` | `stock_total`: `self.stocks.filter(store__is_open=True).aggregate(Sum)` (`{% with %}`로 한 번만 부른다) |
| 템플릿 | `product_list.html:27` → `models.py:68` | `rating_summary`: `self.reviews.filter(is_hidden=False).aggregate(Sum, Count)`. `{% if … == '리뷰 없음' %}` 안에서 한 번, 값 출력에서 또 한 번, **두 번** 불린다. `@property`라 결과를 기억하지 않는다 |

- 측정 도구(`harness/problems/p1_product_list.py:45`)는 세션 쿠키 없는 `Client()`로 요청한다. 그래서 회원 등급 세션을 읽는 쿼리는 측정에 들어가지 않는다.

## 2. 쿼리 수 계산과 측정값 맞추기

상품 한 줄마다 나가는 쿼리:

| 쿼리 | 위치 | 횟수 |
|---|---|---|
| 종류 이름 | `product_list.html:20` | 1 |
| 주요 재료 | `product_list.html:23` → `models.py:54` | 1 |
| 재고 합 | `product_list.html:24` → `models.py:62` | 1 |
| 별점(조건 검사) | `product_list.html:27` `{% if %}` → `models.py:68` | 1 |
| 별점(값 출력) | `product_list.html:27` `{{ }}` → `models.py:68` | 1 |
| **한 줄 합계** | | **5** |

상품 수와 무관하게 나가는 쿼리:

| 쿼리 | 위치 | 전체 | 종류 선택 |
|---|---|---|---|
| 상품 목록 | `views.py:29` (`product_list.html:5`에서 실행) | 1 | 1 |
| 종류 필터 | `views.py:37` → `:11` | 1 | 1 |
| 고른 종류 찾기 | `views.py:33` | — | 1 |
| **합계** | | **2** | **3** |

| 화면 | 계산 | 측정(`measure.py 1 --label repro`) | 맞나 |
|---|---|---|---|
| 케이크 20개 | 5 × 20 + 3 = 103 | 103 | 맞다 |
| 식빵·하드빵 120개 | 5 × 120 + 3 = 603 | 603 | 맞다 |
| 전체 600개 | 5 × 600 + 2 = 3,002 | 3,002 | 맞다 |

- 「종류 선택은 +3, 전체는 +2」인 차이도 `views.py:33`의 종류 찾기 한 번으로 설명된다.
- 시간도 상품 수에 거의 비례한다(20.6 → 111.4 → 589.2ms). 쿼리 한 번에 약 0.2ms이고, 쿼리 수가 시간을 좌우한다.

## 3. 고칠 방법 두 가지

방법을 고르기 전에 쓸 수 없는 것부터 정리한다.
- 페이지 나누기는 제약 1 때문에 쓸 수 없다.
- 화면 결과 캐시는 제약 2와 R7 때문에 쓸 수 없다.
- 그래서 「같은 값을 적은 쿼리로 가져오기」만 남는다.

빠지기 쉬운 함정이 둘 있다.
- 뷰에 `prefetch_related`만 더하면 거의 줄지 않는다. 모델 속성이 `.order_by()` · `.filter()` · `.aggregate()`를 부르기 때문이다. 이런 호출은 미리 가져온 것(prefetch 캐시)을 쓰지 않고 다시 DB에 묻는다. 뷰만 고쳐서 사라지는 것은 종류 이름 쿼리(`select_related`)뿐이다.
- 재고 합과 리뷰 합 · 수를 한 `annotate`에서 JOIN으로 같이 구하면 행이 곱해져 값이 부풀려진다(재고 × 리뷰 수). R4 · R5가 깨진다.
  - 그래서 각각을 Subquery(상품마다 따로 계산한 값을 한 쿼리 안에 넣는 방식)로 구해야 한다.
  - DB의 `Avg`는 실수(float)를 돌려준다. 그 값으로 반올림하면 R5의 「5 이상 올림」(4.25 → 4.3)과 어긋날 수 있다. 합과 개수를 정수로 가져와 지금처럼 `Decimal` + `ROUND_HALF_UP`으로 계산해야 한다.

### 방법 A — 뷰가 한 번에 모아 오고, 모델 속성은 모아 온 값을 쓴다 (`views.py` + `models.py`, 2개)

- 뷰(`catalog/views.py:product_list`)가 상품 쿼리에 세 가지를 더한다.
  - `select_related("category")`
  - 이름순으로 정렬한 재료 `Prefetch`
  - 「영업 매장 재고 합」 · 「보이는 리뷰 수」 · 「보이는 별점 합」을 구하는 Subquery `annotate`
- 모델 속성 세 개(`ingredient_names` · `stock_total` · `rating_summary`)는 모아 온 값이 있으면 그것을 쓴다. 없으면 지금처럼 DB에 묻는다.
- R3 자르기(「외 N개」)와 R5 반올림 · 형식은 **모델 한 곳에 그대로 남는다.**
- 템플릿은 고치지 않는다. 화면 글자 · `data-col` · 「리뷰 없음」 회색 표시가 그대로다.
- 고친 뒤 쿼리(코드에서 센 값): 상품 1(종류 · 재고 · 리뷰 Subquery 포함) + 재료 prefetch 1 + 종류 필터 1 = **3개**, 종류를 고르면 **4개**. 상품 수와 무관하다.
  - G1 통과 조건 「상품 5개일 때와 25개일 때 쿼리 수가 같고 8개 이하」를 만족한다(추측: 고친 뒤 실측은 아직 없음).
- 상품 상세는 미리 모은 값 없이 `rating_summary`를 부른다(`shop_views.py:15`, `product_detail.html:21`). 그래서 지금처럼 DB에 묻는 길을 탄다. 값은 같지만 같은 코드를 지나므로 함께 영향받는다.

### 방법 B — 뷰가 화면 값을 직접 계산해 넘긴다 (가장 작게는 `views.py` 1개)

- 뷰가 같은 Subquery · Prefetch로 값을 모은다.
- 그다음 R3 자르기와 R5 반올림 · 형식을 **뷰 안에 새로 써서** 문자열을 만든다.
- 템플릿이 읽는 이름(`ingredient_names` · `stock_total` · `rating_summary` · `category.name`)과 똑같은 이름으로 줄을 만들어 넘긴다. 이렇게 하면 템플릿과 모델을 그대로 두고 `views.py` 1개만 바꿀 수 있다.
  - 템플릿 이름을 바꾸면 `product_list.html`까지 2개가 된다.
- 쿼리 수는 방법 A와 같다(3 / 4개).
- 약점이 셋이다.
  1. R3 · R5 계산이 모델(상세 화면이 씀)과 뷰(목록이 씀) **두 곳**에 생긴다. 지금은 같은 값을 내도, 한쪽만 고치면 목록과 상세의 별점이 갈라진다. 요청 2(「화면마다 금액이 다르다」)와 같은 꼴의 버그가 생길 자리다.
  2. 원인 코드(모델 속성의 줄마다 쿼리)는 그대로 두고 비켜 간다.
  3. 템플릿이 받는 것이 `Product`가 아니라 흉내 낸 줄이다. 그래서 템플릿에 새 칸을 더하면 다시 깨지기 쉽다.

### 비교와 추천

| 기준 | 방법 A | 방법 B |
|---|---|---|
| 바꾸는 파일 | 2개 (`views.py` · `models.py`) | 1개 (`views.py`) |
| 화면 글자 | 그대로(템플릿 안 바꿈, 계산 코드 그대로) | 그대로(계산을 뷰에 똑같이 다시 써야 함) |
| 고친 뒤 쿼리 | 3개(종류 선택 4개) | 3개(종류 선택 4개) |
| 규칙 계산(R3 · R5)이 있는 곳 | 모델 한 곳 | 모델 + 뷰 두 곳 |
| 원인 코드 | 고친다 | 그대로 두고 비켜 간다 |
| 함께 영향받는 화면 | 상품 상세(별점 계산 코드를 같이 씀) | 없음(상세는 안 바뀜) |

**추천: 방법 A.**
- 파일 수만 보면 B가 1개 적다.
- 하지만 B는 화면 값을 지키는 계산을 두 벌로 만든다. 그래서 「화면에 보이는 값은 그대로」가 지금만 맞고 나중에 깨질 수 있다.
- A는 파일 1개를 더 바꾸는 대신 다음을 얻는다.
  - 규칙 계산이 한 곳에 남는다.
  - 템플릿을 건드리지 않는다.
  - 원인(모델 속성의 줄마다 쿼리)을 직접 고친다(CLAUDE.md 「공통 규칙」: 원인에 직접 관련된 코드만 고친다).
- 「바꾸는 파일 수가 가장 적은 쪽」을 더 무겁게 본다면 B다. 고를 사람은 참여자다.

## 4. 고치면 어디까지 영향이 가나 (방법 A 기준)

### 바꿀 코드를 쓰는 곳 (검색: `grep ingredient_names|stock_total|rating_summary|product_list|category.name`)

| 바꿀 코드 | 쓰는 곳 | 영향을 받는 기능 |
|---|---|---|
| `catalog/views.py:product_list` | `catalog/urls.py:9` (`/products/`), `product_list.html:5,17,19-20` | 상품 목록에 판매 중인 상품만 보이는 것(R1). 종류 순서 · 상품명 순서(R2). 종류 칸 글자(새 기능). `?category=`로 고른 종류만 보이는 것(새 기능). 제목 옆 상품 수 「N개」(새 기능) |
| `catalog/models.py:Product.ingredient_names` | `product_list.html:23` (다른 곳 없음) | 목록의 주요 재료 칸(R3) |
| `catalog/models.py:Product.stock_total` | `product_list.html:24-25` (다른 곳 없음) | 목록의 재고 칸과 「품절」(R4). 재고를 바꾸면 다음 요청에 바로 보이는 것(R7) |
| `catalog/models.py:Product.rating_summary` | `product_list.html:27` | 목록의 별점 칸과 「리뷰 없음」 회색 표시(R5). 리뷰를 바꾸면 다음 요청에 바로 보이는 것(R7) |
| `catalog/models.py:Product.rating_summary` | `templates/catalog/product_detail.html:21` (`shop_views.py:14-28`의 상품 상세) | **상품 상세 화면** 리뷰 제목의 평균 별점(새 기능) |

### 함께 영향받는 화면

- 상품 상세 `/products/<slug>/`: 리뷰 제목의 평균 별점(`product_detail.html:21`)이 목록과 같은 `Product.rating_summary`를 쓴다.
  - 측정 도구도 이 때문에 케이크 상품 상세의 별점을 「상세 별점 표 해시」로 함께 잰다(`p1_product_list.py:24,72-77`).

### 영향받지 않는 곳 (확인함)

| 곳 | 이유 |
|---|---|
| 홈 `/` | `category_nav()`(`views.py:9-13`)를 같이 쓰지만 이 함수는 바꾸지 않는다 |
| 같은 표의 회원가 칸 | `templatetags/member.py`. 요청 2의 범위이고, 바꾸지 않는다 |
| 머리글 등급 선택 | `context_processors.py`. 바꾸지 않는다 |
| 장바구니 · 주문 · 픽업 예약 | 바꿀 뷰와 모델 속성을 쓰지 않는다 |

### 건드리지 않을 파일

- `templates/catalog/product_list.html`: 화면 글자를 지키려고 손대지 않는다.
- `templates/catalog/product_detail.html` · `catalog/shop_views.py`: 상세 화면.
- `catalog/templatetags/member.py` · `catalog/templatetags/bakery_format.py` · `catalog/context_processors.py`: 회원가 · 형식. 요청 2와 공용이다.
- `catalog/urls.py` · `bakery/settings.py`
- `reservations/` 전부(요청 3)
- 고치지 않는 파일(CLAUDE.md 「폴더」): `docs/` · `harness/*.py` · 제공 테스트 도구 · seed · `bakery/diagnostics.py`

## 5. 지킬 기능 체크리스트(`notes/keep-1.md`)에 없는 기능

지금 `notes/keep-1.md`에는 예시 한 줄(「재고가 없으면 품절」)만 있다. 위 영향 범위의 기능은 거의 다 아직 없다. 아래 기능들도 테스트로 지켜야 한다.
- R1 판매 중 상품만 · R2 순서 · R3 재료 줄이기 · R4 재고 합(휴업 매장 제외) · R5 별점(숨김 리뷰 제외, 5 이상 올림, 「리뷰 없음」) · R7 바로 반영
- 새 기능: 상품 상세의 평균 별점 · 목록의 종류 칸 · 종류 선택 필터 · 제목의 상품 수

## 6. 참고 — 같은 꼴처럼 보이지만 문제없는 곳

- `templates/reservations/new.html:15`도 상품마다 `product.category.name`을 읽는다.
  - 하지만 그 뷰가 `select_related("category")`로 미리 가져온다(`reservations/views.py:21`). 그래서 줄마다 쿼리가 나가지 않는다.
  - 이번 수정과 무관하다.
