# 문제 2 수정 리뷰 (review-diff · baseline-2 기준)

문제 2 수정 리뷰 결과: 필수 수정 0개, 참고 3개입니다. 파일은 하나도 고치지 않았습니다. 이 결과를 `notes/review-2.md`에 저장하는 일은 부른 쪽이 합니다.

## 확인 결과

| 구분 | 항목 | 결과 | 근거(파일:줄 또는 명령 출력) |
|---|---|---|---|
| 범위 | baseline-2 뒤 바뀐 앱 파일이 「수정 파일」 5개 안에만 있다 | 통과 | `git status --short`: M `catalog/context_processors.py` · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html`, ?? `catalog/pricing.py`. 이 밖의 변경은 `notes/FEATURE_MAP.md` 하나이고, `notes/`라서 범위 위반이 아니다. `[범위] 통과 — baseline-2 뒤 수정 파일 5개 중 5개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로` |
| 범위 | 테스트 · 검증 도구 · 제공 테스트 도구 · seed · `bakery/settings.py` · `bakery/diagnostics.py`가 그대로다 | 통과 | 이 경로들에 `git status --short`를 돌려 출력이 비어 있음. 설정은 그대로 `bakery/settings.py:69` `{"basic": 0, "gold": 10}` (제약 3) |
| 기능 | 영향 범위 표에 테스트가 없는 기능이 없다 | 통과 | `[영향 범위] 바꿀 코드 9곳 → 영향을 받는 기능 10개 · 그중 테스트가 없는 기능 0개` |
| 기능 | 회귀 테스트(P1 · P2 · P3 · P4 · N1 · N2 · N3) | 통과 | `[회귀 테스트] 7개 중 7개 통과` · `★ = 이번 수정의 영향을 받는 기능(검증 기준 「영향 범위」 표) — 7개 중 7개 통과` |
| 기능 | `catalog/pricing.py:member_price`의 일반 등급 길 | 규칙과 같다 | `catalog/pricing.py:21-22`: 할인율이 0이면 정가를 그대로 돌려준다. 그래서 2,995원이 2,990원으로 잘리지 않는다(P1). 테스트 P1의 2,995원 × 3 행이 이 길을 지난다 |
| 기능 | 골드 계산식 | 규칙과 같다 | `catalog/pricing.py:23-24`의 `price * (100 - rate) // 100`에서 10원 미만을 버린다. 4,350원(10%)은 3,910원, 4,350원(15%)은 3,697을 거쳐 3,690원이 되어 규칙 P2와 「용어 · 참고」의 값과 맞는다 |
| 기능 | 설정에 없는 등급 · 컨텍스트 프로세서의 예외 | 안전 | `catalog/pricing.py:12`는 `.get(tier, 0)`을 쓴다. `catalog/context_processors.py:13`은 모든 요청에서 이 함수를 부르지만 KeyError가 나지 않는다(분석의 함정 「모든 화면이 열리지 않는다」를 피함). 세션 등급은 `shop_views.py:30`이 `TIERS`로 제한한다 |
| 기능 | 할인율을 요청마다 읽는다 | 통과 | 모듈 상수가 아니라 함수 안에서 `settings`를 읽는다(`pricing.py:12`). G1 재현 테스트가 5/5로 통과한다 |
| 기능 | 공용 코드의 다른 사용처 | 빠진 곳 없음 | `grep MEMBER_DISCOUNT_RATES\|member_price\|0\.9\|10%`(테스트 제외)로 찾은 사용처는 `pricing.py` · `shop_views.py:17,63,82` · `member.py:17` · `context_processors.py:13` · `header_extra.html:11` · `product_list.html:22`뿐이다. `order_complete`는 저장된 `unit_price` · `line_total`을 보여 주기만 해서 다시 계산하지 않는다(`shop_views.py:92-94`) |
| 기능 | 테스트 데이터에 맞춘 분기나 상수가 없다 | 없음 | diff의 앱 코드에 4,350 · 3,910 같은 데이터 값이나 등급 이름별 분기가 없다. 분기는 `rate == 0` 하나뿐이다 |
| 기능 | 제약 2(화면 코드에 숫자 · 문구 · 끝자리 규칙을 적지 않는다) | 통과 | 뷰 · 템플릿에서 `0.9` · `10%` · `ROUND_HALF_UP`이 없어졌다(diff). 끝자리 규칙은 화면 코드가 아닌 `pricing.py:24`에만 있다. `설정 참조 1곳: ['catalog/pricing.py:12']` · `하드코딩 0곳: []` |
| 기능 | 제약 4(표시 형식 · 화면 구성) | 통과 | 배너 마크업과 `id`는 그대로이고 숫자만 변수로 바뀌었다(`header_extra.html:11`). 측정에서도 `헤더 배너 문구 「골드 회원 10% 할인」` |
| 완료 조건 | 골드 회원 금액이 모든 화면에서 P1~P4대로 같다 | 충족 | `[재현 테스트] 3개 중 3개 통과` · `통과 장바구니 단가도 상세 화면의 회원가와 같다 (C1 · 테스트 1개) — 장바구니 단가 3,910원 · 상세 회원가 3,910원`. 측정 값: 목록 3,910원 · 상세 3,910원 · 장바구니 3,910원 / 7,820원 · 주문 7,820원 |
| 완료 조건 | 설정 한 곳만 바꾸면 다섯 화면이 모두 따라간다 | 충족 | `통과 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1 · 테스트 1개) — 설정 반영 화면 5/5`, `15%로 바꿀 곳: 1곳` |
| 완료 조건 | `[비교]` 전후 | 개선 | `장바구니 단가 3,920 → 3,910` · `설정 반영 화면 2 → 5` · `설정 참조 2 → 1` · `하드코딩 3 → 0` · `15%로 바꿀 곳 4 → 1` · `[조건] 데이터 해시·측정 도구·Python 버전이 같습니다.` |
| 완료 조건 | `[화면]` 줄 | 확인 못 함 | 이번 출력에는 `[화면]` 줄이 없었다. 대신 `[측정]`의 화면별 값을 근거로 썼다 |
| 완료 조건 | 그 밖의 테스트 | 통과 | `[그 밖의 테스트] test_2_ids.py — 3개 중 3개 통과` |
| 완료 조건 | `check.py all` | 확인 못 함 | 스킬 절차대로 검사는 `check.py 2 --label after` 한 번만 돌렸다. `check.py all`의 숫자는 고친 쪽이 적은 설명이고 이 리뷰에서 다시 돌리지 않았다 |

## 지적

필수 수정: 없음

| 등급 | 파일:줄 | 무엇이 문제인가 | 근거 | 고칠 방법 |
|---|---|---|---|---|
| 참고 | `catalog/pricing.py:23-24` | 할인율을 정수가 아닌 값(예: 12.5)으로 설정하면 `price * (100 - rate) // 100`의 결과가 float이 된다. 그러면 화면에 「3,800.0원」처럼 보이거나 주문 저장 값이 float이 될 수 있다(추측: `won` 필터를 열어 보지 않았다). 지금 설정은 정수 10이고, 규칙의 예시(10 · 15)도 정수라서 테스트가 지나지 않는 길이다 | `bakery/settings.py:69`, rules-2 「할인율의 단위는 %다」 | 운영팀에 할인율은 정수 %로 정한다고 확인받는다. 필요하면 다음 요청에서 `int`로 고정할지 정한다. 이번 수정에서는 바꾸지 않아도 된다 |
| 참고 | `templates/partials/header_extra.html:11` | 골드 할인율을 0으로 설정하면 배너가 「골드 회원 0% 할인」으로 보인다. P4(배너의 할인율 = 실제 적용 할인율)는 글자 그대로 지키지만, 운영 의도와 맞는지는 업무 문서에 적혀 있지 않다 | `pricing.py:12` · `header_extra.html:11`은 `member_tier == "gold"`만 조건으로 본다 | 사람이 판단한다. 0%일 때 배너를 숨기려면 업무 규칙부터 정해야 한다 |
| 참고 | `catalog/pricing.py:12` | 예전에는 `product_detail`에 설정에 없는 등급이 오면 KeyError가 났다. 이제는 조용히 할인율 0(정가)으로 처리한다. 세션 등급은 `set_tier`가 `TIERS`로 제한하므로 지금 화면에서는 이 길에 들어가지 않는다 | `shop_views.py:30`, diff에서 지운 `settings.MEMBER_DISCOUNT_RATES[tier]` | 동작이 바뀐 것만 알아 둔다. 고칠 것은 없다 |

---

# 두 번째 리뷰 (code-review · baseline-2..fixed-2)

문제 2의 두 번째 리뷰(code-review, baseline-2..fixed-2) 결과 필수 수정은 0개, 참고는 7개입니다(Standards 3 · Spec 4).

**고정점 확인**
- `git rev-parse`로 두 태그가 모두 풀렸습니다. baseline-2 = f3ce0f9, fixed-2 = b2cb0b4입니다.
- `git log baseline-2..fixed-2 --oneline`에는 `b2cb0b4 문제 2 수정` 커밋 하나만 있습니다.
- diff는 비어 있지 않습니다. 7개 파일이 바뀌었고 그중 앱 파일 5개는 `catalog/pricing.py`(새 파일) · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`입니다. 나머지 둘은 `notes/FEATURE_MAP.md` · `notes/review-2.md`입니다.
- 앱 파일 5개는 CONTRACT-2.md:45 「수정 파일」 목록과 정확히 같습니다. `bakery/settings.py` · `harness/` · 테스트 · `docs/`는 diff에 없습니다.
- 작업 트리의 `catalog/` · `templates/`는 fixed-2와 같습니다(`git diff fixed-2 --stat -- catalog templates` 출력 없음). 그래서 아래 검사 출력은 fixed-2 기준으로 봐도 됩니다.
- `.venv/bin/python harness/check.py 2` 출력:
  - `[영향 범위] 바꿀 코드 9곳 → 영향을 받는 기능 10개 · 그중 테스트가 없는 기능 0개`
  - `[회귀 테스트] 7개 중 7개 통과`
  - `[재현 테스트] 3개 중 3개 통과`
  - `[그 밖의 테스트] test_2_ids.py — 3개 중 3개 통과`
- `--label after`는 결과 파일을 쓰므로 돌리지 않았습니다. 그래서 `[범위]` 줄은 이번에 직접 확인하지 못했고, 범위는 git diff로만 확인했습니다.

## Standards

- 표준 출처: `CLAUDE.md`(공통 규칙 · 이름 규칙 · 테스트 표준 · 매핑 유지 규칙)와 스킬의 smell baseline입니다.
- 문서로 정한 규칙을 어긴 곳은 찾지 못했습니다.
  - 수정 파일 밖의 앱 파일은 바뀌지 않았습니다.
  - 테스트 · 검증 도구 · seed · settings도 그대로입니다.
  - 바꾼 파일은 매핑에 반영되어 있습니다. `catalog/pricing.py`는 F-PRICING-001~007 코드 칸에 있고, 「공용 코드」 표에는 `catalog/pricing.py:discount_rate`가 추가되었습니다.

| 등급 | 파일:줄 | 무엇이 문제인가 | 근거 | 고칠 방법 |
|---|---|---|---|---|
| 참고 | `catalog/templatetags/member.py:14-17` | Middle Man일 수 있습니다. 필터가 `pricing.member_price`를 그대로 넘겨 주기만 합니다. 다만 `product_list.html`은 건드리지 않을 파일이라 필터 이름(`member_price`)은 남아야 하므로, 지금 모양도 정당합니다. | diff `+    return pricing.member_price(price, tier)` · CONTRACT-2.md:46 「건드리지 않을 파일: … templates/catalog/product_list.html」 | 원하면 `register.filter("member_price", pricing.member_price)`로 감싸는 함수 없이 등록합니다. 그대로 두어도 됩니다. |
| 참고 | `catalog/pricing.py:21` ↔ `catalog/context_processors.py:14` · `catalog/shop_views.py:18` | Repeated Switches일 수 있습니다. 「이 등급에 회원가가 있는가」를 두 기준으로 따로 정합니다. 계산은 `rate == 0`으로, 회원가 칸 표시는 `tier != "basic"`으로 정합니다. 설정이 바뀌면 둘이 어긋날 수 있습니다. 예를 들어 골드 0%면 회원가 칸에 정가가 나옵니다. 칸 표시 줄(14 · 18)은 diff에서 바뀌지 않은 앞뒤 줄입니다. | diff `+    if rate == 0:` / 기존 `"show_member_price": tier != "basic",` | 한 기준(예: `discount_rate(tier) > 0`)을 두 곳이 함께 쓰게 할지 다음 수정 때 판단합니다. 이번 범위에서는 고치지 않아도 됩니다. |
| 참고 | `notes/FEATURE_MAP.md` F-PRICING-008 · F-COMMON-001 · F-COMMON-002 행 | `catalog/context_processors.py:member`가 이제 모든 요청에서 `discount_rate`를 부릅니다(`context_processors.py:13`). 그런데 이 세 기능의 코드 칸에는 `catalog/pricing.py`가 없습니다. 「공용 코드」 표에 `pricing.py:discount_rate`가 「공용」으로 있어서 선별 규칙(공용이면 전부 실행)은 지켜지므로 실제 누락은 아닙니다. | CLAUDE.md 「매핑 유지 규칙: 바꾼 파일(새 파일 포함)은 매핑의 코드 칸에 고쳐 적는다」 · diff `+| catalog/pricing.py:discount_rate | 공용 |` | 다음 매핑 갱신 때 세 행의 코드 칸에 `catalog/pricing.py:discount_rate`를 더할지 메인이 판단합니다. |

## Spec

- 명세: `docs/request-2.md` · `docs/rules-2.md` · `harness/CONTRACT-2.md`입니다.
- 빠진 요구사항은 없습니다.
  - 완료 조건 「골드 회원 금액이 모든 화면에서 P1~P4대로 같다」: C1 통과로 확인했습니다.
  - 완료 조건 「설정 한 곳만 바꾸면 다섯 화면이 모두 따라간다」: G1 통과로 확인했습니다.
- 계산식 `price * (100 - rate) // 100` → `- % 10`을 손으로 확인했습니다. 4,350원은 10%에서 3,910원, 15%에서 3,690원이 되어 rules-2의 P2와 「용어 · 참고」 값과 같습니다.
- 제약 1~4를 지킵니다. 설정 참조는 `pricing.py:12` 한 곳뿐이고, 뷰 · 템플릿에 `0.9` · `10%` · `ROUND_HALF_UP`이 없습니다(`git grep`). 설정값은 그대로이고 표시 형식도 그대로입니다.

| 등급 | 파일:줄 | 무엇이 문제인가 | 근거 | 고칠 방법 |
|---|---|---|---|---|
| 참고 | `catalog/pricing.py:21-22` | P1(일반 = 정가)을 「등급」이 아니라 「설정값 0」으로 구현했습니다. 그래서 두 가지 가장자리 경우가 생깁니다. ① 운영팀이 basic에 0이 아닌 값을 넣으면 일반 등급도 상세 · 장바구니 · 주문에서 할인됩니다(P1 위반). ② 골드를 0%로 두면 10원 미만을 버리지 않고 정가가 나옵니다. P2 식을 그대로 따르면 2,995원은 2,990원이어야 합니다. 지금 설정(basic 0 · gold 10)에서는 이 길을 지나지 않습니다. | rules-2 P1 「일반 등급은 모든 화면에서 정가를 쓴다」 · P2 「정가 × (100 − 할인율) ÷ 100, 10원 미만 버림」 · diff `+    if rate == 0:` `+        return price` | 사람이 판단합니다. 「basic은 늘 0」, 「골드 0%는 쓰지 않는다」를 운영 규칙으로 확인하거나, 다음 요청에서 등급 기준으로 정가를 돌려줄지 정합니다. |
| 참고 | `templates/partials/header_extra.html:11` | 골드 할인율이 0이면 배너가 「골드 회원 0% 할인」이 됩니다. P4 글자는 지키지만 운영 의도와 맞는지는 명세에 없습니다. **첫 리뷰와 같음** | rules-2 P4 「헤더 배너에 적는 할인율 = 실제로 적용하는 할인율」 · diff `+… 골드 회원 {{ member_discount_rate }}% 할인 …` | 0%일 때 배너를 숨길지는 업무 규칙부터 정해야 합니다. |
| 참고 | `catalog/pricing.py:23-24` | 할인율이 정수가 아니면(예: 12.5) 결과가 float이 됩니다. 화면 금액은 `won` 필터가 `int(value)`로 바꿔서 「3,800원」으로 바르게 보입니다(`bakery_format.py:12`에서 직접 확인). 배너는 「12.5%」로 보입니다. 주문 저장 값이 int로 저장되는지는 모델을 보지 않았습니다(추측). 명세에는 「할인율의 단위는 %다」만 있고 정수라는 말은 없습니다. **첫 리뷰와 같음**(이번에 일부 확인) | rules-2 「할인율의 단위는 %다」 · `bakery/settings.py`의 값은 정수 10 | 할인율을 정수 %로 쓴다고 운영팀에 확인합니다. 이번에는 고치지 않습니다. |
| 참고 | `catalog/pricing.py:12` | 요청하지 않은 동작이 바뀌었습니다(작은 범위 확장). 설정에 없는 등급이 오면 KeyError 대신 0%(정가)가 됩니다. 컨텍스트 프로세서가 모든 요청에서 이 함수를 부르므로, 이렇게 해야 모든 화면이 함께 깨지는 일을 막습니다. 그래서 정당합니다. 세션 등급은 `shop_views.py:30`이 `TIERS`로 제한합니다. **첫 리뷰와 같음** | diff `-    rate = settings.MEMBER_DISCOUNT_RATES[tier]` → `+    return settings.MEMBER_DISCOUNT_RATES.get(tier, 0)` · CONTRACT-2.md:44 「컨텍스트 프로세서에서 예외가 나면 … 모든 화면이 열리지 않는다」 | 동작이 바뀐 것만 알아 둡니다. 고칠 것은 없습니다. |

Standards 3개(필수 0 · 참고 3) — 가장 큰 문제: 회원가 여부를 `rate == 0`과 `tier != "basic"` 두 기준으로 따로 정하는 점(Repeated Switches 가능성) / Spec 4개(필수 0 · 참고 4) — 가장 큰 문제: P1 · P2를 등급이 아니라 설정값 0으로 가르는 점(basic ≠ 0이거나 gold = 0일 때 규칙과 어긋남)
