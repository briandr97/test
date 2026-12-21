# 문제 3 수정 리뷰 (review-diff · fixed-2 기준)

필수 수정은 없고 참고는 4개입니다.

`check.py 3 --label after --base fixed-2`는 한 번 돌렸고, 고친 쪽이 적은 문제 3 결과와 같게 나왔습니다. `check.py all`은 스킬의 「한 번 실행」 원칙에 따라 돌리지 않았습니다. 그래서 그 결과(문제 1·2 포함)는 고친 쪽이 적은 값일 뿐이고 직접 확인하지 못했습니다. 위임받은 `fixed-2` 태그는 저장소에 있고 커밋 `b2cb0b4`(문제 2 수정)를 가리킵니다. 문제 3 변경은 아직 커밋되지 않았습니다.

## 확인 결과

| 구분 | 항목 | 결과 | 근거(파일:줄 또는 명령 출력) |
|---|---|---|---|
| 범위 | `fixed-2` 뒤 바뀐 앱 파일이 「수정 파일」 안에만 있음 | 지킴 | `git status --short`: ` M reservations/views.py`만 있고 새 파일(`??`) 없음. `git diff fixed-2 --stat`: `reservations/views.py \| 9 +++++++--`. 「수정 파일」은 `harness/CONTRACT-3.md:49`의 `reservations/views.py` |
| 범위 | 테스트 · 검증 도구 · 제공 테스트 도구 · seed · `bakery/diagnostics.py` 그대로 | 지킴 | `git diff fixed-2 --stat -- reservations/tests catalog/tests harness reservations/seeding.py catalog/seeding.py bakery/diagnostics.py`는 출력 없음. `baseline-3` 뒤 바뀐 것은 앱 파일 5개(문제 2의 catalog 4개와 views.py)뿐이고 tests · harness는 0 |
| 범위 | `[범위]` | 통과 | `[범위] 통과 — fixed-2 뒤 수정 파일 1개 중 1개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로` |
| 기능 | `[영향 범위]` | 빠진 테스트 없음 | `[영향 범위] 바꿀 코드 7곳 → 영향을 받는 기능 10개 · 그중 테스트가 없는 기능 0개` |
| 기능 | `[회귀 테스트]` (★ 8개 모두) | 통과 | `[회귀 테스트] 8개 중 8개 통과`. 규칙을 모두 지킨 예약 저장 · 영업시간 · 2시간 · 7일 · 1~10개 · 같은 시각 한도 · 우선순위 · 「예약 현황」 표가 모두 「통과」 |
| 기능 | `[그 밖의 테스트]` | 통과 | `[그 밖의 테스트] test_3_ids.py — 3개 중 3개 통과` |
| 기능 | 51줄 휴무 판단 | 규칙과 같음 | `views.py:51`의 `pickup_date.weekday()`(0=월)를 `models.py:14`의 `closed_weekday`("0=월 ... 6=일")와 비교한다. `status.py`가 요일 이름을 내는 방식(`pickup_date.weekday()`)과도 같다. 매장 · 요일 상수 분기가 없어 어느 매장 · 요일에도 맞다 |
| 기능 | 51줄의 자리 · 문구 (제약 1 · 3) | 그대로 | diff는 51줄 조건식만 바꿨다. 52줄 문구와 47~61줄 elif 사슬은 바뀌지 않았다 |
| 기능 | 66줄 근처 하루 합계 (RP6) | 규칙과 같음 | `views.py:66-71`이 서울 시각 0시 이상 ~ 다음 날 0시 미만으로 자른다(`make_aware`, 기본 시간대 `Asia/Seoul` — `settings.py:59,61`). 같은 시각 예약도 이 범위에 들어가니 같은 시각 한도(RP6)도 그대로 센다. 다른 날은 빠진다. 한도 비교 `>`와 「남은 수량」 식(`views.py:74-75`)은 바뀌지 않았다 |
| 기능 | 테스트가 지나지 않는 길 | 규칙에 어긋나는 값 없음 | 0시 · 24시 경계: 반열린 구간이라 한 예약이 두 날에 들어가지 않는다. 서울은 일광 절약 시간이 없어 하루가 24시간으로 같다. 한도 행이 없는 상품은 64줄의 기본값 20을 그대로 쓴다. 다른 매장 · 상품은 `store` · `product` 필터로 빠진다 |
| 기능 | 테스트 데이터에 맞춘 분기 · 상수 | 없음 | diff 9줄 안에 날짜 · 시각 · 수량 상수나 매장 이름 분기가 없다 |
| 완료 조건 | 휴무 요일(RP1) · 하루 한도(RP6)가 규칙과 같음 | 채움 | `[재현 테스트] 2개 중 2개 통과`. 측정 `규칙과 같은 경우 5/5`. `[비교]` 규칙과 같은 경우 2 → 5, 휴무 요일 경우 중 맞음 0 → 2, 하루 한도 경우 중 맞음 2 → 3 |
| 완료 조건 | RP2~RP5 · 문구 · 우선순위 · 저장과 알림 그대로 | 채움 | 회귀의 영업시간 · 2시간 · 7일 · 1~10개 · 우선순위 · 저장(OK)이 모두 「통과」. 저장 · 알림 코드(`views.py:77-89`)는 diff에 없다 |
| 완료 조건 | `[화면]` | 출력에 없음 | 이번 `check.py 3 --label after` 출력에 `[화면]` 줄이 나오지 않았다 |
| 완료 조건 | `check.py all` | 확인 못 함 | 직접 돌리지 않았다. 고친 쪽이 적은 값(문제 1 회귀 11/11 … 문제 3 재현 2/2)만 있다 |

## 지적

필수 수정: 없음

| 등급 | 파일:줄 | 무엇이 문제인가 | 근거 | 고칠 방법 |
|---|---|---|---|---|
| 참고 | `reservations/views.py:51,66-71` | 문제 3 변경이 아직 커밋되지 않았고, after 측정이 커밋 전 상태에서 됐다 | `git status`: ` M reservations/views.py`. 출력: `[알림] after 측정은 커밋하지 않은 변경이 있는 상태에서 했습니다(fixed-2-dirty)` | 참여자가 커밋한 뒤 `check.py 3 --label after --base fixed-2`로 after만 다시 잰다. before는 다시 재지 않는다(출력의 안내대로) |
| 참고 | `harness/results/3/measure-after.json` (before 기록) | before 측정이 문제 2를 고치기 전 커밋에서 됐다 | 출력: `before (baseline-1-1-g0168def-dirty) -> after (fixed-2-dirty)` · `[조건] 데이터 해시·측정 도구·Python 버전이 같습니다.` | 바꿀 것 없음. 문제 2의 변경은 `catalog/`뿐이라 픽업 지표에 닿지 않는다고 봤고(추측), 도구도 「비교는 유효합니다」라고 한다 |
| 참고 | (명령) `check.py all` | 다른 문제의 회귀를 이번 리뷰에서 직접 보지 못했다 | 이 리뷰는 검사 명령을 한 번만 돌렸다 | 커밋 전후에 참여자나 메인 대화가 `.venv/bin/python harness/check.py all`을 한 번 돌려 요약 줄을 확인한다 |
| 참고 | `reservations/views.py:66-75` | 동시에 들어온 두 예약이 같은 합계를 읽고 둘 다 받아질 수 있다(조회와 저장 사이에 잠금이 없음) | 코드 구조상 그렇다. 고치기 전 `pickup_at=` 조회와 같은 위험이라 이번 변경이 새로 만든 것은 아니다. 실습 범위 밖이고 재현해 보지 않았다(추측) | 이번 문제에서는 고치지 않는다. 필요하면 별도 요청으로 다룬다 |

이번 리뷰가 새로 만든 파일은 검사 명령이 저장한 `harness/results/3/measure-after.json` 하나뿐입니다. 그 밖에는 아무 파일도 고치지 않았습니다.

---

# 두 번째 리뷰 (code-review · `git diff fixed-2` 작업 트리 기준)

결론: 필수 수정 0개 · 참고 4개(Standards 2 · Spec 2). 문제 3 수정은 규칙 · 명세와 맞고, 판단이 필요한 정리거리만 남았다.

리뷰 기준(code-review 절차 1~5, 하위 에이전트 없이 직접 리뷰)
- 고정점: `fixed-2` = `b2cb0b4` = 지금 HEAD. 사람이 「작업 트리와 비교」를 골라 `git diff fixed-2`로 봤다. diff는 비어 있지 않다: `reservations/views.py | 9 +++++++--`, 앞쪽 51줄에 1줄, 뒤쪽 65~72줄에 7줄. 아직 커밋하지 않아 커밋 목록은 없다. `notes/review-3.md`는 추적하지 않는 새 파일이고 앱 코드가 아니다.
- 명세: `docs/request-3.md` · `docs/rules-3.md` · `harness/CONTRACT-3.md`. 표준: `CLAUDE.md`(공통 규칙 · 폴더 · 이름 규칙 · 매핑 유지 규칙)와 스킬의 smell baseline. 저장소에는 lint 설정(pyproject · setup.cfg · ruff · flake8)이 없다.
- 직접 돌린 검사 명령
  - `.venv/bin/python harness/check.py 3`: `[영향 범위] 바꿀 코드 7곳 → 영향을 받는 기능 10개 · 그중 테스트가 없는 기능 0개` / `[회귀 테스트] 8개 중 8개 통과` / `[재현 테스트] 2개 중 2개 통과` / `[그 밖의 테스트] test_3_ids.py — 3개 중 3개 통과`
  - `.venv/bin/python harness/mutate.py 3`: `=> 문제 3 — 6개 중 6개 잡았다`. 뮤테이션이 찾는 줄 모양이 고친 뒤에도 모두 있어서 「적용할 수 없음」이 0개다.
  - `check.py all`은 돌리지 않았다. 문제 1 · 2의 결과는 확인하지 못했다.

## Standards

| 등급 | 파일:줄 | 무엇이 문제인가 | 근거 | 고칠 방법 |
|---|---|---|---|---|
| 참고 | `reservations/views.py:66-67` | Duplicated Code일 수 있다(smell). 「날짜 + 시각 → 서울 시각」을 만드는 같은 꼴이 두 번 새로 생겼고, 이미 있는 42줄 `pickup_at`과 합치면 세 번이다. 67줄은 129자로 길어 읽기 어렵다(길이 규칙이 문서에 없으니 위반은 아니다) | diff `+ day_start = timezone.make_aware(datetime.datetime.combine(pickup_date, datetime.time.min))` · `+ day_end = timezone.make_aware(datetime.datetime.combine(pickup_date + datetime.timedelta(days=1), datetime.time.min))` | `day_end = day_start + datetime.timedelta(days=1)`로 줄인다. 서울은 일광 절약 시간이 없어 결과가 같다. 판단의 문제라 그대로 두어도 된다 |
| 참고 | `reservations/views.py:65-72` ↔ `reservations/status.py:25` | Duplicated Code일 수 있다(개념 수준 smell). 「서울 날짜로 본 그날」을 뷰는 반열린 구간 `[0시, 다음 날 0시)`로, 「예약 현황」 표는 `timezone.localtime(...).date()`로 따로 정한다. 지금은 두 정의가 같은 결과를 낸다(N1 · C2 통과) | diff `+ Reservation.objects.filter(store=store, product=product, pickup_at__gte=day_start, pickup_at__lt=day_end)`. `CONTRACT-3.md:46`은 이 둘을 한 곳에 모으는 방법 B를 두고, 파일 수 · 영향 범위 때문에 방법 A를 골랐다 | 이번 문제에서는 고치지 않는다(추천안 방법 A와 `CLAUDE.md` 공통 규칙 「원인에 직접 관련된 코드만」). 「하루」 규칙이 또 바뀌면 그때 공용 함수로 모으는 것을 생각한다 |

규칙 위반이 없음을 확인한 항목
- 수정 파일만 고쳤다: 바뀐 앱 파일은 `reservations/views.py` 하나이고 `CONTRACT-3.md:49`의 「수정 파일」과 같다.
- 고치지 않는 파일은 그대로다: 테스트 · `harness/` · seed · `bakery/diagnostics.py`는 diff에 없다.
- 일반적인 코드다: 테스트 데이터에 맞춘 상수나 매장 · 요일 분기가 없다.
- 매핑을 고칠 필요가 없다: 바뀐 것은 함수 안쪽이고, `notes/FEATURE_MAP.md:37-46`이 이미 `reservations/views.py:reservation_new`를 F-PICKUP-001~010에 적어 두었다.
- 주석: 51줄의 `# 둘 다 0 = 월요일 … 6 = 일요일`과 65줄 주석은 이유를 적은 주석이라 문제없다.

## Spec

| 등급 | 파일:줄 | 무엇이 문제인가 | 근거 | 고칠 방법 |
|---|---|---|---|---|
| 참고 (첫 리뷰와 같음) | `reservations/views.py:68-75` | 동시에 들어온 두 예약이 같은 합계를 읽으면 둘 다 받아져 하루 한도를 넘을 수 있다. 조회와 저장 사이에 잠금이 없다. 이번 변경이 새로 만든 위험은 아니고(고치기 전 `pickup_at=` 조회도 같다), 재현해 보지 않았다(추측) | rules-3 RP6 「**그날 하루** 같은 매장 · 상품의 예약 합계 + 이번 수량 ≤ 하루 한도」 | 이번 문제에서는 고치지 않는다(요청서 완료 조건 밖). 필요하면 별도 요청으로 다룬다 |
| 참고 | `harness/CONTRACT-3.md:93-95` (영향 범위 표의 줄 번호) | 고친 뒤 줄이 밀렸다. 표가 가리키는 `views.py:66,69-70`(합계 · 비교 · 문구)은 지금 `68-75`이고, `72-84`(저장 · 알림)는 지금 `77-89`다. 기능 · 함수 이름이 맞아서 읽는 데 큰 지장은 없다 | diff로 65~67줄에 3줄이 늘었다. `CLAUDE.md` 공통 규칙: 베이스라인 뒤에는 「문제 기록」 절만 고칠 수 있다 | 영향 범위 표는 베이스라인 뒤에 고칠 수 없으니 그대로 둔다. 원한다면 「문제 기록」의 원인 분석 추천안(`CONTRACT-3.md:38-48`)의 줄 번호만 고쳐 적어도 된다 |

명세대로 됐음을 확인한 항목
- RP1 「매장 휴무 요일에는 픽업할 수 없다 … (휴무 요일, 0 = 월요일 … 6 = 일요일)」: diff `- int(pickup_date.strftime("%w")) == …` → `+ pickup_date.weekday() == setting.closed_weekday`. `weekday()`는 0 = 월요일이라 `models.py:9,14`와 같은 관례다. 월요일은 거절, 일요일은 받는다(C1 통과).
- RP6과 「그날 이미 예약」은 「픽업 날짜가 같은 예약의 수량 합계」다: 서울 0시 이상 ~ 다음 날 0시 미만으로 자른다. `make_aware`는 기본 시간대를 쓰고, 그 값은 `settings.py:59,61`의 `Asia/Seoul`이다. 앱 코드에 `timezone.activate`가 없음을 grep으로 확인했다. 08:00 서울 예약(UTC로는 전날)도 같은 날로 센다(C2 통과). 같은 시각 예약도 이 범위에 들어가 RP6 회귀가 그대로다.
- 제약 1 · 2 · 3은 그대로다: elif 사슬의 순서, 52줄 · 75줄 문구, `>` 비교, 저장 · 알림 코드는 diff에 없다. 회귀 8/8과 뮤테이션 6/6이 이를 뒷받침한다.
- 범위를 넘은 동작은 없다.
- 요청서 「화면에서 직접 보기」 세 경우는 화면에서 직접 보지 않았다. 테스트 결과로만 확인했다(추측 아님, 테스트 근거).

Standards 2개 — 가장 큰 문제: 「서울 날짜로 본 그날」 정의가 뷰와 `status.py`에 따로 있다(Duplicated Code일 수 있음, 참고). / Spec 2개 — 가장 큰 문제: 동시 예약이 한도를 넘을 수 있다(조회와 저장 사이에 잠금 없음, 이번 변경 전부터 있었음, 참고 · 추측).
