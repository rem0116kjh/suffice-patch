한국어 · [English](README.en.md)

# SufficePatch v5.8.3

**코드를 고치기 전에, 필요한 파일부터 모으세요.**

SufficePatch는 Codex와 Claude Code가 저장소를 수정할 때 필요한 코드·프로젝트 지침·
Git 변경 내역을 제한된 범위로 모아 주는 스킬입니다. 요청한 파일에서 로컬 의존성과
참조·테스트 후보를 찾아, 다음에 어떤 파일을 읽고 확인할지 판단하도록 돕습니다.

작은 버그 수정부터 모노레포의 패키지별 작업까지 사용할 수 있습니다. 수집기는 읽기
전용으로 동작하며, 코드 수정과 테스트 실행은 AI 에이전트가 프로젝트의 도구로 수행합니다.

[두 스킬 설치 ZIP](dist/suffice-patch-v5.8.3.zip) · [v5.8.3 릴리스](https://github.com/rem0116kjh/suffice-patch/releases/tag/v5.8.3) · [검증 기록](evals/V5_8_3_20261224.md) · [CLI·JSON 안내](references/cli.md) · [프로젝트 웹페이지](https://rem0116kjh.github.io/suffice-patch/)

**v5.8.3 저장소 검사 125개 통과.** 참조 검색 결과에서 코드 후보를 문서·설정보다 우선합니다.
검사 중인 저장소의 Git 설정에 적힌 명령이 실행될 수 있던 문제를 고친 보안 업데이트입니다.
v5.8.2의 공개 저장소 비교에서 출력량은 대체로 비슷했고 일부는 늘었습니다. 토큰과 소요 시간은 측정하지 않았습니다.

이전 v5.7의 190/190 결과는 저장소에서 재실행 가능한 107개 검사와 별도 로컬 QA 작업공간의 83개 검사 기록을 합산했습니다. 83개 검사의 실행 소스는 이 저장소에 포함되지 않습니다.
[이전 검사별 결과](evals/v5.7.0-checks.json) · [v5.0.0 실제 프로젝트 비교](evals/V5_EXTERNAL_20261015.md)

## 웹 보안 14개 항목 적용하기

설치 ZIP에는 코드 수집용 `suffice-patch`와 웹 보안 작업용 [`suffice-security`](skills/suffice-security/SKILL.md)가 함께 들어 있습니다.
보안 스킬을 호출하면 에이전트가 요청에 해당하는 지침을 읽고 프로젝트의 프레임워크에 맞춰 코드를 수정하고 테스트합니다.
설치만으로 실행 중인 서비스의 설정이 바뀌거나 요청이 차단되지는 않습니다.

| 적용 항목 | 구현 후 확인할 동작 |
|---|---|
| [쿠키 보안](skills/suffice-security/references/browser.md#cookies) | 로그인 쿠키의 `Secure`, `HttpOnly`, `SameSite`와 전송 범위 확인 |
| [SQL 인젝션 예방](skills/suffice-security/references/data.md#sql) | 입력값을 매개변수로 전달하고 허용된 정렬 기준만 선택 |
| [XSS 예방](skills/suffice-security/references/browser.md#xss) | 일반 텍스트는 문자 그대로 표시하고 서식이 필요한 영역은 허용한 HTML만 렌더링 |
| [CSRF 방어](skills/suffice-security/references/browser.md#csrf) | 서버에서 검증한 요청만 저장하고 거부 시 원본 유지 |
| [세션 관리](skills/suffice-security/references/browser.md#sessions) | 로그인 후 식별자 재생성과 이전 상태 무효화, 유휴·최대 만료, 로그아웃 처리 확인 |
| [API 접근 권한](skills/suffice-security/references/data.md#authorization) | 역할·소유자·조직에 따른 조회 및 변경 범위 확인 |
| [개인정보 보호](skills/suffice-security/references/data.md#privacy) | 응답·로그의 민감정보 제한, 기기 저장 실패 안내와 선택한 정보만 삭제되는지 확인 |
| [의존성 패치](skills/suffice-security/references/operations.md#dependencies) | 승인된 수정 버전, 잠금 파일, 실제 로드된 버전 대조 |
| [파일 업로드·미리보기](skills/suffice-security/references/operations.md#uploads) | 이미지 형식·크기와 미리보기 동작 확인, 업로드 시 서버 검증과 임시 파일 정리 |
| [요청 횟수 제한](skills/suffice-security/references/operations.md#limits) | 한도 초과 시 HTTP 429 응답과 제한 해제 후 정상 처리 확인 |
| [서버 외부 요청](skills/suffice-security/references/network.md#outbound-requests) | 허용된 목적지와 리다이렉트·이름 해석 정책을 적용하고 전송 전 거부 확인 |
| [응답 보안 헤더](skills/suffice-security/references/network.md#headers) | 응답 종류에 맞는 헤더, CSP 적용 단계, 이미지 출처와 HTTPS 범위 확인 |
| [CORS](skills/suffice-security/references/network.md#cors) | 허용한 웹 출처·메서드·헤더와 자격 증명 정책 확인 |
| [계정 복구·MFA](skills/suffice-security/references/identity.md#recovery-and-mfa) | 인증 제공자의 만료·단일 사용·재인증 정책과 복구 후 세션 처리 확인 |

```text
$suffice-security 로그인 세션 쿠키를 HTTPS 전용으로 설정하고 로그아웃 시 서버 세션도 종료해줘.
검색 쿼리는 입력값을 매개변수로 전달하고 정렬은 날짜와 금액만 허용해줘.
가상 데이터로 각 동작을 테스트하고 확인하지 못한 부분도 알려줘.
```

### 보안 수정에 필요한 파일만 읽기

먼저 `--paths-only`로 경로와 변경 상태를 확인합니다. 이후 `--exact-files`로 지정한 파일만
읽으면 관련 파일 탐색과 Git 출력이 생략됩니다. 일반 `--summary`는 파일을 읽어 해시를 계산합니다.
**파일 이름에도 개인정보가 있을 수 있고, 지정한 파일의 본문은 자동으로 가려지지 않습니다.**
실제 키, 사용자 기록, 운영 로그는 입력에서 제외하세요.

```sh
PATCH="$HOME/.agents/skills/suffice-patch"
python3 -B "$PATCH/scripts/collect_context.py" --paths-only --changed all --scope app
python3 -B "$PATCH/scripts/collect_context.py" --exact-files app/handler.py app/test_handler.py --scope app
```

## v5.5.0에서 Flutter 위젯의 관련 파일 찾기

Dart 파일 하나를 지정하면 상대 경로와 `package:` 경로를 통해 `import`, `export`, `part`로 연결된 로컬 파일을 찾습니다. `test/`와 `integration_test/`에서는 파일 이름과 코드 참조를 바탕으로 관련 테스트를 찾습니다.

검증에 사용한 예제에서 Flutter 앱 `shop/`은 같은 저장소의 `shared/` 패키지를 사용합니다. 저장소 루트에서 Codex에 이렇게 요청할 수 있습니다.

```text
$suffice-patch shop/lib/src/cart_badge.dart의 배지 문구를 만드는 코드와 shop/ 안의 관련 테스트를 찾아줘.
```

- `shared/lib/labels.dart`의 `itemLabel()`이 상품 수를 배지에 표시할 문구로 바꿉니다.
- `shop/test/cart_badge_test.dart`는 상품이 3개일 때 배지에 예상한 문구가 표시되는지 확인합니다.
- `shop/test/rendering_test.dart`는 `CartBadge` 위젯이 하나만 표시되는지 확인합니다.

수집기가 찾아낸 두 위젯 테스트는 `flutter test`로 실행해 모두 통과했습니다. [v5.5.0 릴리스](https://github.com/rem0116kjh/suffice-patch/releases/tag/v5.5.0)

## 어떤 작업에 유용한가요?

| 작업 | 시작 방법 | 얻는 정보 |
|---|---|---|
| 특정 함수나 파일의 버그 수정 | 파일 경로를 지정 | 소스, 로컬 의존성, 참조·테스트 후보 |
| 이미 수정한 코드 확인 | `--changed all` 또는 `--changed staged` | 변경 경로와 현재 소스, 스테이징 전후 diff |
| 큰 모노레포 탐색 | `--scope packages/web` | 선택한 패키지의 파일 지도와 참조 후보 |
| 경로만 확인 | `--paths-only` | 소스 분석과 해시 계산 없이 경로·변경 상태 확인 |
| 선택한 파일만 읽기 | `--exact-files` | 자동 탐색과 Git 출력 없이 지정한 현재 파일만 수집 |
| 파일 해시 비교 | `--summary` | 본문 없이 경로·해시·수집 한도와 누락 안내 |
| 다른 도구와 연결 | `--format json` | 스키마 버전이 있는 구조화된 결과 |

한 번의 수집으로 저장소 전체의 영향을 알아내지는 않습니다. 범위를 나누어 필요한
파일을 확인하고, 변경이 여러 패키지에 걸치면 마지막에 통합 검증을 수행합니다.

## 설치와 빠른 시작

실행에는 **Python 3.9 이상, Git, ripgrep(`rg`)**이 필요합니다. 대상 프로젝트가 Python일
필요는 없으며, 별도 Python 패키지나 프로젝트 의존성을 설치하지 않습니다.

[설치 ZIP](dist/suffice-patch-v5.8.3.zip)을 풀고 `suffice-patch` 폴더 안에서 아래 명령을
실행하면 Codex에 두 스킬이 나란히 설치됩니다. 기존 설치본의 같은 이름 파일은 교체됩니다.
ZIP은 임시 폴더에 풀고 아래 복사를 수행하세요. 압축을 개인 스킬 폴더에 푸는 것만으로는
안쪽의 `suffice-security`가 별도 스킬로 설치되지 않습니다.

```sh
SKILLS="$HOME/.agents/skills"
PATCH="$SKILLS/suffice-patch"
SECURITY="$SKILLS/suffice-security"
mkdir -p "$PATCH/scripts" "$PATCH/references" "$SECURITY/agents" "$SECURITY/references"
cp SKILL.md "$PATCH/"
cp scripts/collect_context.py scripts/context_git.py scripts/context_languages.py "$PATCH/scripts/"
cp references/cli.md "$PATCH/references/"
cp skills/suffice-security/SKILL.md "$SECURITY/"
cp skills/suffice-security/agents/openai.yaml "$SECURITY/agents/"
cp skills/suffice-security/references/*.md "$SECURITY/references/"
python3 -B "$PATCH/scripts/collect_context.py" --version
# SufficePatch 5.8.3
```

Claude Code에 설치할 때는 위 경로의 `.agents/skills`를 `.claude/skills`로 바꿉니다.
[SHA256 목록](dist/release.json)으로 ZIP과 파일을 확인할 수 있고,
[이전 v4 ZIP](dist/suffice-patch-v4.zip)도 보존합니다.

웹페이지나 배포 ZIP을 업데이트해도 PC에 복사한 스킬은 자동으로 교체되지 않습니다.
업데이트할 때 위 명령으로 두 폴더를 함께 갱신하고, `suffice-security/SKILL.md`의
버전과 `references/network.md`, `references/identity.md`가 설치됐는지 확인하세요.

수집기를 실행할 Python에서도 `rg` 실행 파일을 찾을 수 있어야 합니다.
`python3 -B -c 'import shutil; print(shutil.which("rg"))'`가 실제 경로를 출력하는지
확인하세요. 셸의 동명 함수만 있고 실행 파일이 없으면 디렉터리 검색을 사용할 수 없습니다.

설치 후 새 대화에서 수정할 파일·동작·대상 패키지를 설명하세요. Codex는 관련 요청에서
스킬을 자동 선택할 수 있으며, 명시적으로 지정할 수도 있습니다.

```text
$suffice-patch packages/web의 장바구니 계산 오류를 수정해줘.
기존 응답 형식은 유지하고, 관련 테스트도 확인해줘.
```

Claude Code에서는 `/suffice-patch` 또는 `/suffice-security`로 호출합니다. 자동 선택이 항상 일어난다는 보장은
없습니다. 현재 검증은 macOS Apple Silicon 환경이며, 다른 운영체제와 사용자 환경은
추가 검증이 필요합니다.

Codex CLI 0.176.0부터 기본 스킬 목록에는 이름과 경로가 포함되며 설명은 생략됩니다.
필요한 보안 점검을 확실히 지정하려면 `$suffice-security`를 요청에 적으세요.
호스트의 선택 동작은 [Codex 문서](https://learn.chatgpt.com/docs/build-skills)와
[Claude Code 문서](https://code.claude.com/docs/en/skills)를 참고하세요.

## v5 변경 파일 수집과 출력 최적화

- **변경 파일 자동 선택**: `--changed all|staged|worktree`로 Git 상태에서 시작한다. 삭제·이름 변경과 중첩 root를 처리하고, `--scope`로 대상 패키지를 제한한다.
- **요약·JSON 출력**: `--summary`는 본문과 diff를 생략하고 경로·해시를 제공한다. `--format json`은 스키마 버전이 있는 구조화된 결과를 반환한다.
- **반복 분석 감소**: 한 번의 실행 안에서 경로 확인·manifest 읽기·패키지 목록을 공유한다. 캐시는 실행 종료 시 폐기한다.
- **재현 가능한 검색**: 경로를 정렬한 뒤 검색 후보 한도를 적용한다. `--version`으로 실제 설치 버전을 확인한다.

```sh
python3 -B scripts/collect_context.py --changed all --scope packages/web
python3 -B scripts/collect_context.py --changed staged --summary
python3 -B scripts/collect_context.py --changed worktree --include-untracked --format json
python3 -B scripts/collect_context.py --version
```

Git 변경 목록에 미추적 파일을 넣으려면 all/worktree에서 `--include-untracked`를 지정한다.
직접 지정한 파일, import와 참조 후보에는 이 옵션과 관계없이 미추적 파일이 포함될 수 있다.
staged 모드에서도 소스 본문은 현재 작업 폴더 내용이다. 스테이징된 차이는
별도 diff로 구분한다. 요약 모드도 파일을 읽어 해시와 의존성을 구하므로 **출력량을 줄이는
기능**이다. 실제 수정 전에는 본문과 전체 diff를 확인한다.

## 다언어와 모노레포 지원

| 대상 | 수집 방식 |
|---|---|
| Python | AST 기반 로컬 import, src 레이아웃, 상대 import, 정의 심볼 |
| Flutter·Dart | 상대 경로와 저장소 안의 `package:` import, export·part, 단위·위젯·통합 테스트 후보 |
| JS/TS·JSX/TSX·Vue/Svelte | 상대 import·export·require·문자열 dynamic import, TS 확장자와 index 후보 |
| Go | go.mod 안의 로컬 패키지와 같은 패키지의 소스 후보 |
| Rust | mod 및 crate/self/super 경로의 로컬 모듈 후보 |
| C/C++ | 따옴표 include와 가까운 include 디렉터리 후보 |
| Java/Kotlin/C#/Swift/Ruby/PHP·Shell·HTML/CSS·SQL·설정·문서 | 텍스트와 심볼 참조 검색, 가까운 프로젝트 manifest |

언어별 탐색은 완전한 컴파일러 분석이 아니다. alias, workspace 간 package 이름,
동적 참조, 조건부 빌드와 생성 코드는 누락 안내를 보고 추가 확인해야 한다.
Vue/Svelte의 의존성 탐색은 inline script 범위다. 다른 언어의 테스트도 검색하지만
실행 명령은 프로젝트 manifest와 지침에서 확인한다.

```sh
# 모노레포의 한 패키지 안에서 후보 경로만 확인
python3 -B scripts/collect_context.py . --scope packages/web
# 실제 파일·의존성·참조·테스트 수집
python3 -B scripts/collect_context.py packages/web/src/cart.ts --scope packages/web
# Flutter 패키지의 lib와 test를 함께 탐색
python3 -B scripts/collect_context.py apps/shop/lib/src/cart.dart --scope apps/shop
# 연결된 두 패키지를 함께 검색하고 특정 심볼로 좁히기
python3 -B scripts/collect_context.py services/api/main.go --scope services/api --scope packages/shared --symbol Calculate
```

기본 한도는 소스 16개/40,000바이트, 검색 후보 200개, 검색당 5초다. `--scope`는
경로 목록과 참조 검색의 범위이며, 실제 연결된 로컬 import는 저장소 안의 다른 패키지도
읽을 수 있다. 폴더를 지정하면 내용을 자동으로 덤프하지 않고 파일 지도만 반환한다.
의존성·빌드 산출물은 검색에서 제외하고 검색/Git 출력도 크기와 시간을 제한한다.

v4는 회귀 검사 54/54와 JS/TS·Go·C·Java의 독립 API 검사 57/57을 통과했다.
2,000개 무관 파일 fixture의 수집 한도도 확인했다. Rust 실행·TS 정적 타입 검사는 미검증이다.
[v4 검증 기록](evals/MULTILANG_20261006.md)에 지원 깊이와 실행하지 못한 검사를 구분한다.
v4와 v5의 실제 수정 작업 비교는 다음 섹션에 정리했다. 페이지 하단의 v3 기록은
해당 버전의 별도 실험이며, 이번 v4/v5 비교와 합산하지 않는다.

## v5 실제 프로젝트 비교 (2026-10-15)

**v5는 공개 프로젝트의 실제 버그 수정에서 9/9회 성공했습니다. v4도 9/9회 성공했습니다.**
`python-dotenv`, `packaging`, `itsdangerous`의 고정된 과거 버그를 버전별 3회씩,
총 **18회** 비교했습니다. 같은 모델·프롬프트·초기 코드를 사용했고, 두 버전 모두
9/9회 스킬 자동 실행과 보호 파일 보존을 확인했습니다.

### 전체 사용량: 버전별 9회 합계

| 지표 | v4 | v5 | v5 변화 |
|---|---:|---:|---:|
| 버그 수정 성공 | 9/9 | 9/9 | 동일 |
| 총토큰: 입력 + 출력 | 1,467,232 | 1,360,626 | 7.27% 감소 |
| 캐시 제외 입력 토큰 | 267,365 | 231,154 | 13.54% 감소 |
| 에이전트 작업 시간 | 667.35초 | 608.37초 | 8.84% 감소 |

총토큰에는 캐시된 입력이 포함됩니다. 시간은 AI의 코드 탐색·수정·자체 테스트를
포함하고, 환경 준비와 사후 독립 채점은 제외합니다. 실제 청구 비용은 측정하지 않았습니다.

### 프로젝트별 결과: 각 3회 중앙값

| 프로젝트 | v4 총토큰 | v5 총토큰 | v4 시간 | v5 시간 |
|---|---:|---:|---:|---:|
| python-dotenv | 151,161 | 145,102 | 63.9초 | 73.4초 |
| packaging | 226,724 | 193,253 | 93.6초 | 80.5초 |
| itsdangerous | 124,943 | 125,527 | 45.0초 | 48.1초 |

세 프로젝트 모두 양쪽 버전에서 3/3회 통과했습니다. `packaging`은 토큰과 시간이
모두 줄었지만, 나머지 두 프로젝트에서는 중앙값 기준 v5의 작업 시간이 늘었습니다.

### 결과를 어떻게 해석해야 하나요?

사전에 정한 비교 방식은 같은 반복 번호의 v5/v4 비율 → 프로젝트별 중앙값 →
세 프로젝트 동일 비중의 기하평균입니다. 단순 합계나 위 중앙값을 직접 나눈 값과 다릅니다.

| 사전 지정 지표 | 프로젝트 균등 비교 | 참고용 bootstrap 95% 구간 | 개선 기준 |
|---|---:|---:|---|
| 총토큰 | 5.68% 감소 | −14.76% ~ +0.02% | 미충족 |
| 작업 시간 | 1.36% 감소 | −13.98% ~ +6.97% | 미충족 |

개선 판정에는 성공률 유지와 함께 토큰 10% 또는 시간 5% 이상 감소, 해당 구간 상한이
0% 미만이어야 한다는 조건을 두었습니다. 두 지표 모두 충족하지 못했습니다.
프로젝트가 3개뿐이므로 구간도 변동을 설명하는 참고치입니다.

**이번 과제에서 기능은 정상 작동했습니다. 일관된 토큰·시간 개선을 입증한 결과는 아닙니다.**
`itsdangerous` v4의 한 실행이 99.02초 걸려 합계 시간에 영향을 줬습니다.
공개된 과거 Python 버그 3개와 한 macOS 환경의 결과이며, 다른 언어·대형 저장소·
운영 환경에 일반화할 수 없습니다. 스킬 미사용 대조군은 포함하지 않았습니다.

조건은 `gpt-6-astra / low`, Codex CLI `0.162.1`, Python 3.12와 고정 의존성입니다.
성공 판정에는 숨겨진 버그 검증, 기존 테스트, 실제 import 경로와 보호 파일 보존을
모두 요구했습니다. macOS에서 실행할 수 없는 dotenv 테스트 1개는 양쪽에서 동일하게
제외했습니다. 실패·시간 초과·재시도 대체는 없었습니다.

[상세 보고서와 18회 기록](evals/V5_EXTERNAL_20261015.md) ·
[측정 데이터·환경·감사 결과](evals/v5-external-results.json) ·
[사전 평가 계획](evals/V5_EXTERNAL_PLAN_20261015.md) ·
[재현용 실행 코드](evals/version_compare.py)

## v5 수집기·설치 검증

**v5.0.0은 아래 기능 검증을 통과했습니다. 속도와 출력량은 측정한 범위 안에서만 설명합니다.**

| 검증 | 결과 | 의미 |
|---|---:|---|
| 전체 기능·회귀 검사 | 69/69 통과 | 기존 수집기 29개 + 새 기능 15개 + 평가 도구 25개 |
| Python 3.12 호환성 | 44/44 통과 | 수집기와 v5 기능 검사 |
| ZIP 압축 해제 후 실행 | 44/44 통과 | 배포 파일의 실행과 스킬 형식 확인 |
| Codex·Claude 설치 | 파일 해시 일치·실행 성공 | Codex 스킬 검색에서 새 설명과 활성 상태도 확인 |
| 요약 출력 | 61,706 → 7,833바이트 | 자체 소스 수집 1사례에서 출력량 87.3% 감소 |

요약 출력은 같은 파일과 해시를 유지하면서 본문과 diff를 생략합니다. 위 **87.3%는
출력 바이트 감소율**이며, 모델 토큰·비용 절감이나 작업 정확성 향상을 뜻하지 않습니다.
요약만으로 수정하지 말고 필요한 파일의 본문과 diff를 이어서 확인해야 합니다.

도우미만 실행한 v4/v5 비교는 각 조건을 1회 준비 실행 후 7회씩 측정했습니다.
아래는 중앙값이며, AI 모델이 실제 수정 작업을 마치는 시간을 측정한 결과는 아닙니다.

| 사례 | v4 | v5 | 관측 |
|---|---:|---:|---|
| 작은 Python 저장소 | 99.3ms | 99.0ms | 0.3% 빠름 |
| 반복 import | 101.8ms | 103.4ms | 1.6% 느림 |
| 참조 파일 2,000개 | 271.4ms | 293.9ms | 8.3% 느림 |
| 파일 한도 1개 | 88.7ms | 90.5ms | 2.1% 느림 |
| 같은 Go 패키지 12파일 | 107.3ms | 101.3ms | 5.6% 빠름 |

도우미 단독 측정에서는 개선과 회귀가 모두 관측됐습니다. 이 수치만으로
**전체 에이전트 속도 향상이나 토큰 절감을 설명할 수는 없습니다.**
첫 비교에서 발견한 후보 선택 불일치와 무효 pilot도 기록에 남겼습니다.
[검증 방법과 한계](evals/V5_20261015.md) · [원시 측정값](evals/v5-benchmark.json) ·
[요약 출력 비교](evals/v5-summary-output.json) · [설치 검증](evals/v5-installation.json)

## 도우미와 한계

Python 3.9 이상, `rg`, `git`을 사용한다. 소스 저장소 루트에서 수집기와 설치 ZIP을 확인할 수 있다.

```sh
python3 -B scripts/collect_context.py --exact-files scripts/context_git.py --summary
python3 -B -m unittest discover -s evals -p 'test_*.py'
python3 -B tools/build_release.py --check
```

도우미는 프로젝트 코드를 실행하지 않으며 저장소 밖 경로를 읽지 않는다.
기본 소스 한도는 16개 파일/40,000바이트다. 누락·한도·검색 실패를 표시한다.
검색 결과는 참조 후보이며 완전한 호출 그래프가 아니다. 보고된 빈틈을 추가 확인하고
필수 언어별 검사·통합 검사를 수행해야 한다. 수집 한도 준수는 대형 저장소에서의
성능 우위나 모든 변경 영향의 발견을 보장하지 않는다.

## 업데이트 기록

- **2026-12-24 · v5.8.3** — 보안 수정입니다. 악의적으로 만든 저장소에서 빠진 Git 객체를 가져오려다 저장소 설정에 적힌 명령이 실행될 수 있던 문제를 막았습니다. CLI 안내의 부정확한 설명도 바로잡았습니다. [검증 기록](evals/V5_8_3_20261224.md)

- **2026-12-23 · v5.8.2** — 대상에 코드가 하나라도 있으면 텍스트 검색으로만 찾은 문서·설정의 수와 경로를 최대 5개까지 알립니다. 직접 지정한 파일과 지침·프로젝트 설정·의존성은 계속 수집할 수 있습니다. Python 파서 오류, 삭제·이름 변경 경로 처리와 누락 안내를 수정하고 웹 보안 지침을 보완했습니다. [검증 기록](evals/V5_8_2_20261223.md)

- **2026-12-22 · v5.8.1** — 이미지 미리보기에 적용되는 CSP 확인, 기기 내 저장 실패 처리, 삭제 후 재확인 절차를 보완했습니다. CLI 안내서에 남은 옛 버전 표기를 제거했습니다. [검증 기록](evals/V5_8_1_20261222.md)

- **2026-12-22 · v5.8.0** — 서버 외부 요청, 응답 보안 헤더, CORS, 계정 복구·MFA 지침을 추가했습니다. 설치 파일에 두 참조 문서를 포함하고 문서 연결 검사를 14개 항목으로 확장했습니다. [검증 기록](evals/V5_8_20261222.md)

- **2026-12-22 · v5.7.0** — `suffice-security`에 웹 보안 10개 항목별 구현 지침과 검증 방법을 담았습니다. QA 예제에서 저장한 설정이 화면에 반영되도록 고쳤습니다. 테스트 모듈을 개별 실행할 때 발생하던 오류를 수정하고, 요청 한도를 넘겼을 때 429 응답이 유지되는지 확인하도록 보완했습니다. [릴리스](https://github.com/rem0116kjh/suffice-patch/releases/tag/v5.7.0) · [검증 기록](evals/V5_7_20261222.md)

- **2026-12-22 · v5.6.0** — `suffice-security`와 경로 전용·지정 파일 전용 모드를 추가했습니다. 참조 검색이 무시 규칙을 따르도록 고치고, 없는 파일을 같은 이름의 Python 파일로 잘못 선택하는 문제와 깊게 중첩된 `package.json` 처리 오류를 수정했습니다. [수집 모드 안내](references/cli.md) · [회귀 테스트](evals/test_v5.py)

- **2026-11-19 · v5.5.0** — Flutter·Dart의 로컬 의존성과 관련 테스트를 수집한다. `pubspec.yaml`로 현재 패키지를 식별하고, Dart 패키지 설정이 있으면 저장소 안의 경로 의존성도 따라간다. [사용법과 탐색 범위](references/cli.md)

- **2026-11-19 · v5.0.1** — 디렉터리와 `--scope`를 함께 지정하면 두 범위가 겹치는 폴더에서만 파일을 찾는다. 목록 한도도 이 범위 안에서 적용한다. [회귀 테스트](evals/test_v5.py)

- **2026-10-15 · v5 실제 프로젝트 비교** — 공개 프로젝트 3개에서 v4/v5를 총 18회 비교했다. 양쪽 9/9 성공, 합계 토큰 7.27%·시간 8.84% 감소와 사전 개선 기준 미충족을 함께 공개했다. [상세 결과·재현 방법](evals/V5_EXTERNAL_20261015.md)

- **2026-10-15 · v5 웹 문서** — 용도·설치·빠른 시작·검증 결과를 한국어와 영어로 정리하고, 출력량 감소와 속도 변화의 의미를 구분했습니다.

- **2026-10-15 · v5.0.0** — Git 변경 파일 자동 선택, 요약·JSON 출력, 실행 내 분석 캐시와 정렬 검색을 추가했다. 설치본·버전 ZIP을 갱신하고 개선·회귀 측정을 함께 기록했다. [검증 기록](evals/V5_20261015.md)

- **2026-10-06 · 문서 자동 동기화** — 한국어·영어 README에서 웹 본문을 생성하고, 언어 전환과 목차를 연결했다. 블루·블랙 디자인은 유지한다.
- **2026-10-06 · v4** — 여러 언어와 모노레포 탐색, 반복 `--scope`, `--symbol`, 파일 지도와 출력 한도를 추가했다. [기능 검증과 한계](evals/MULTILANG_20261006.md)
- **2026-10-06 · 문서 웹사이트** — 하나의 프로젝트 페이지에서 한국어·영어 README, 설치 방법, 누적 업데이트와 검증 보고서를 연결했다. [웹사이트 소스](index.html) · [English README](README.en.md)
- **2026-10-06 · 웹 디자인** — 프로젝트 페이지에 블루·블랙 색상과 문서 중심 레이아웃을 적용했다. [프로젝트 페이지](https://rem0116kjh.github.io/suffice-patch/)
- **2026-10-06 · v3 외부 저장소 평가** — 실제 과거 문제의 24회 비교와 원자료 감사를 완료하고, 새 경로의 평가 준비를 모델 재호출 없이 확인했다. [보고서](evals/GENERALIZATION_20261006.md) · [사전 계획](evals/GENERALIZATION_PLAN_20261006.md) · [전체 결과](evals/runs/generalization-20261006/RESULTS.md)
- **2026-10-06 · v3 최적화** — 수집기의 중복 작업과 한도 소진 후 검색을 줄이고, 도우미 단독 측정과 에이전트 재실행을 구분해 기록했다. [최적화 기록](evals/OPTIMIZATION_20261006.md)
- **2026-10-03 · v3 자동 선택** — 자동 선택 조건의 Python 과제 비교, 별도 workflow 비교와 실패한 후보를 함께 보존했다. [v3 측정 기록](evals/V3_RESULTS.md)
- **2026-10-03 · v2** — 양쪽 16/16 성공에도 토큰이 5.36% 늘어 연구를 중단한 결론을 보존했다. [상세 결과](evals/EVAL_RESULTS.md) · [당시 README](evals/README_V2.md)
- **초기 설계 · v1 (날짜 미기록)** — 의도 → 맥락 → 최소한의 해결 → 구현 → 검증 → 중단의 작업 흐름을 설계했다. [초기 초안](evals/prototype-v1.md) · [v1 기록](evals/v1.md)

## 이전 버전의 검증 기록

아래는 해당 버전에서 얻은 결과이며, 현재 v5의 성능 근거로 합산하지 않습니다.

### 이전 Python 전용 v3 외부 저장소 검증 (2026-10-06)

`python-dotenv`, `packaging`, `itsdangerous`의 실제 과거 버그 3개와 변경 불필요
과제 1개를 각 조건에서 3번씩 비교했다. 사전 계획을 고정한 **24회 실행**에서
스킬 사용·미사용 모두 12/12회 성공했다. 성공에는 독립 행동 검사, 기존 테스트,
무관한 파일 보존이 모두 필요하다. 자동 선택 조건의 12회 모두 도우미 실행을 확인했다.

| 사전 지정한 주지표 | 자동 선택 / 미사용 | 판정 |
|---|---:|---|
| 에이전트 실행 시간 | 0.753 (**24.7% 감소**) | 개선 기준 충족 |
| 총 토큰 | 1.204 (**20.4% 증가**) | 개선 기준 미충족 |
| 정확성 | 양쪽 12/12 성공 | 관측된 성공률 동일 |

비율은 반복쌍 → 과제별 중앙값 → 4과제 동일 가중 기하평균으로 계산했다.
시간 비율의 과제 bootstrap 95% 구간은 0.679–0.836, 토큰은 1.118–1.327이다.
원시 합계는 시간 756.9 → 611.2초, 총 토큰 1,176,381 → 1,450,245였다.
캐시 제외 입력도 239,243 → 326,592로 늘었으며 실제 청구 비용은 측정하지 않았다.

**이번 근거가 지지하는 장점은 제한된 Python 유지보수 과제에서의 시간 단축이다.**
토큰 절감이나 정확성 향상을 입증하지 않았다. 작은 공개 저장소 3개와 같은 macOS
호스트·Codex CLI 0.160.0·`gpt-6-astra`·`low`에서 얻은 결과이며, 다른 사용자·모델·언어·
대형 저장소에도 같은 효과가 난다는 보장은 아니다. 과거 공개 문제의 학습 오염 가능성도 있다.

[검증 보고서](evals/GENERALIZATION_20261006.md), [사전 계획](evals/GENERALIZATION_PLAN_20261006.md),
[24회 전체 결과](evals/runs/generalization-20261006/RESULTS.md),
[원자료 감사](evals/runs/generalization-20261006/audit.json)에 성공·사용량·한계와 재현 절차를 공개했다.
아래의 이전 합성 과제 결과와 합산하지 않는다.

### 이전 v3 코드 최적화와 재실행 (2026-10-06)

도우미의 중복 경로 탐색·AST 분석·대기 목록 처리를 줄이고, 한도 소진 후 검색을
생략했다. Git 필터와 ripgrep 전처리기 실행도 차단했다. 회귀 검사 12/12를 통과했고
Codex·Claude 설치본의 도우미에도 반영했다.

실제 Codex 재고 예약 수정 과제를 미사용/자동 선택 조건으로 각각 한 번 실행해
양쪽 모두 독립 검사 3/3을 통과했다. 총 토큰은 **54,549 → 42,875 (21.4% 감소)**,
시간은 **26.4초 → 29.5초**, 도구 이벤트는 4 → 4였다. 캐시 제외 입력 토큰은
오히려 5.0% 늘어 비용 절감으로 단정할 수 없다.

최종 도우미의 별도 실행 시간은 반복 import 사례에서 42.2%, 호출 후보 2,000개
사례에서 64.6% 줄었다. 작은 프로젝트에서는 약 10ms 늘었다. 이는 합성 사례의
관측이며 전체 에이전트 속도 향상을 뜻하지 않는다. 실행 버전과 후속 `.pyi` 수정의
구분, 원자료, 재현 명령은 [최적화 보고서](evals/OPTIMIZATION_20261006.md)에 있다.

### 기존 v3 측정 결과 (2026-10-03)

최종 버전을 Codex가 자동 선택하는 조건으로 두 Python 과제를 두 번씩 비교했다.

| 측정 | 스킬 비활성 | v3 자동 선택 |
|---|---:|---:|
| 과제 성공 | 4/4 | 4/4 |
| 총 토큰 | 218,696 | 172,548 (**21.1% 감소**) |
| 도구 이벤트 | 16 | 19 |
| 측정 시간 합계 | 228초 | 270초 |

**관측된 개선은 토큰 사용량이다. 더 빠르거나 호출 수가 적다고 주장하지 않는다.**
Codex CLI 0.160.0 / `gpt-6-astra` / `low`의 작은 합성 과제 결과이며,
청구 금액이나 실제 대형 저장소 전반의 절감을 보장하지 않는다.

별도 네 과제 × 두 반복의 workflow 비교도 두 조건 모두 8/8 통과했고,
토큰은 21.6% 줄었다. 그 비교에는 native 자동 선택 비용이 포함되지 않는다.
실패한 후보, 측정 오류로 제외한 pilot, 상세 수치와 원자료는
[검증 보고서](evals/V3_RESULTS.md)에 보존했다.

### 보존한 기록

v2는 성공률을 유지했지만 토큰이 5.36% 늘었다. 당시의 중단 결론을 덮어쓰지 않고
[v2 README](evals/README_V2.md)와 [v2 상세 결과](evals/EVAL_RESULTS.md)로 보존했다.
새 결과는 사용자 요청으로 재개한 별도 v3 실험이다. 이전 설치본도
[백업과 설치 기록](evals/installation-v3.json)에 남겼다.

## 문서와 웹페이지 업데이트

한국어 웹 본문은 `README.md`, 영어 웹 본문은 `README.en.md`에서 가져온다.
내용을 수정하고 `main`에 커밋·푸시하면 GitHub Pages가 두 문서를 정적 HTML로
변환해 배포한다. 반영 시점은 Pages 빌드와 배포가 끝난 뒤다.

`index.html`은 블루·블랙 디자인과 문서 연결을 담당하는 템플릿이다.
소개·지원 범위·수치·업데이트는 해당 언어의 README에서 수정하면 되고,
웹페이지 목차도 README 제목에서 만들어진다. 디자인을 바꿀 때만 템플릿을 수정한다.
