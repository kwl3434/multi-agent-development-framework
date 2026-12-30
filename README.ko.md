<img src="assets/logo.svg" width="96" height="96" alt="MADF">

# Multi-Agent Development Framework (MADF)

[English](README.md) · **한국어** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

MADF는 내 컴퓨터에서 Claude Code, Codex, Antigravity를 한 팀처럼 움직이는 도구입니다. 작업마다 알맞은 에이전트를 고르고, 서로 독립된 작업은 동시에 돌리고, 결과를 다음 작업에 넘깁니다. 실패하면 다시 하거나 다른 에이전트로 바꾸고, 결과는 다른 에이전트가 검토합니다. 토큰, 비용, 시간도 기록합니다.

이미 설치하고 로그인한 CLI를 그대로 씁니다. 서버가 없고, Python 말고 더 설치할 것도 없습니다.

<img src="assets/run.ko.gif" width="800" alt="MADF">

20분 걸린 실제 실행을 빨리 감은 영상입니다. 세 AI가 여러 나라의 회의 시간을 잡는 웹 화면을 만들었습니다. Claude Code가 테스트를, Codex가 시간 계산을, Antigravity가 화면을 맡았습니다. 테스트 39개는 모두 통과했습니다. 그런데 Claude Code가 검토하다가, Ctrl+C를 누르면 복사는 안 되고 골라 둔 회의 시간이 바뀌는 문제를 찾았습니다. 화면은 Antigravity에게 돌아가 고쳐졌습니다. 영상 속 검토 글은 줄여서 번역했습니다. [전체 과정, 계획, 결과물](examples/meeting-planner) (영어)

MADF는 토큰을 아끼는 도구가 아닙니다. 이 계획은 AI 하나보다 토큰을 약 두 배 쓰고 더 오래 걸립니다. 검토가 모든 문제를 잡는 것도 아닙니다. 완성된 화면에서도 21:45처럼 15분 단위에 걸친 공통 시간은 고를 수 없습니다. [측정 비교](examples/meeting-planner/COMPARISON.md) (영어)

```mermaid
flowchart LR
  Plan["계획 또는 작업 하나"] --> Approve{"사용자 승인"}
  Approve --> Engine["MADF 엔진"]
  Engine --> Claude["Claude Code"]
  Engine --> Codex
  Engine --> Agy["Antigravity"]
  Claude --> Check["검사 + 다른 에이전트의 검토"]
  Codex --> Check
  Agy --> Check
  Check -->|반려 또는 실패| Engine
  Check -->|통과| Result["결과 + 통계"]
```

## 1분 만에 엔진 써 보기

```sh
git clone https://github.com/kwl3434/multi-agent-development-framework.git
cd multi-agent-development-framework
python -m madf demo     # macOS, Linux: python3
```

계정도 API 키도 필요 없고, Git과 Python만 있으면 됩니다. 아주 작은 예제와 미리 준비한 AI 답변을 쓰며, 임시 폴더에서만 작업하고 아무것도 전송하지 않습니다.

> 예전 이름은 **AI Team Setup**입니다. 이전 링크, `~/.ai-setup` 폴더, `AI_SETUP_*` 환경 변수, `manage.py` 명령은 그대로 쓸 수 있습니다.

## 설치

Git, Python 3.9 이상, 그리고 로그인한 CLI가 하나 이상 필요합니다.

```sh
git clone https://github.com/kwl3434/multi-agent-development-framework.git
cd multi-agent-development-framework
```

| 운영체제 | 명령 |
|---|---|
| Windows | `powershell -ExecutionPolicy Bypass -File ./install.ps1` |
| macOS, Linux | `bash ./install.sh` |

설치기는 파일이 바뀌지 않았는지 확인한 뒤 세 도구에 공통 지침과 스킬 19개를 넣고, MADF를 `~/.ai-setup/madf`에 복사합니다. 지침 파일에 직접 쓴 내용은 남고 `.ai-setup.bak` 백업이 생깁니다. 이름이 같은 스킬은 덮어쓰므로 직접 고친 것이 있으면 먼저 백업하세요.

이미 설치했다면 `git pull`을 한 뒤 설치 명령을 다시 실행하세요. 꺼 둔 스킬과 사용 통계는 그대로 남습니다.

엔진만 쓰려면 받은 폴더에서 `pip install .`을 실행하고 `madf` 명령을 쓰면 됩니다. pip 없이 쓸 때는 아래의 `madf`를 `python ~/.ai-setup/madf`로 바꾸세요.

## Claude Code에서 말로 시키기

설치한 뒤 평소처럼 Claude Code와 대화하면서 `/madf`로 시작하면 됩니다.

```
/madf 보고서 화면에 CSV 내보내기를 추가해줘
```

Claude가 총괄을 맡아 일의 크기에 맞는 방식을 고릅니다.

| 일 | 방식 |
|---|---|
| 몇 군데 수정 | Claude가 직접 합니다 |
| 보통 일 | AI 하나가 만들고(코드는 Codex, 디자인은 Antigravity) Claude가 검토합니다 |
| 조사(`research`) | 화면·사용 흐름 등 UI/UX 사례는 Antigravity에, 그 밖의 조사는 Codex에 먼저 맡깁니다. 한 번에 AI 하나만 조사합니다. |
| 틀리면 안 되는 일 | 계획 방식: 한 AI가 틀리기 쉬운 경우를 찾고, 다른 AI가 테스트를 먼저 쓰고, Codex가 구현하고, 또 다른 AI가 그 경우로 교차 검토합니다 |

계획 방식은 위 영상의 실행과 같은 순서입니다. 같은 회의 시간 플래너를 10가지 방식으로 18번 만들어 비교했습니다. 어려운 함정 3개를 모두 잡은 것은 이 방식의 1회차뿐이었습니다. 대신 Claude 혼자보다 토큰은 약 2배, 시간은 약 2.7배 들었고, 2회차와 3회차는 함정 일부를 놓쳤습니다. AI 하나, 둘, 셋과 공유 기억(knowledge-mcp)을 비교한 결과는 [측정 비교](examples/meeting-planner/COMPARISON.md)(영어)에 있습니다.

측정으로 알게 된 점은 다음과 같습니다.

- 작은 일은 AI 하나가 가장 싸고 빠릅니다. 세 AI가 나눠 만들면 토큰이 4~10배 들었고, 기본 품질은 같았습니다.
- 여러 AI의 검토는 까다로운 함정을 더 자주 잡았지만, 매번 잡지는 못했습니다.
- 총괄은 명령을 실행해 결과를 직접 확인할 수 있는 AI가 맡아야 합니다. Antigravity는 명령을 실행하지 못합니다.
- Codex에 구현을 맡기면 Claude 사용량은 약 57% 줄었지만, 전체 토큰은 늘었습니다.

아래 명령들은 스크립트나 큰 계획을 돌릴 때 씁니다.

## 사용

```sh
madf doctor                                    # 쓸 수 있는 에이전트 확인
madf ask "src/login.py의 버그를 검토해줘"          # 작업 하나, 에이전트 자동 선택
madf ask "로그인 화면을 다듬어줘" --type design --write --files "src/*" --review
madf plan "다크 모드 추가" -o plan.json          # 에이전트가 계획만 작성, 실행은 안 함
madf run plan.json --dry-run                   # 맡을 에이전트, 권한, 명령 미리 보기
madf run plan.json --approve write,run --max-tokens 500000
madf resume 실행번호                             # 끝나지 않은 작업만 다시
madf status 실행번호 --output
madf stats --days 30
```

**구독 한도가 다 찼을 때:** 한도에 걸린 에이전트는 그 실행에서 다시 부르지 않고, 다음 에이전트가 바로 이어받습니다. 맡을 에이전트가 없으면 그 작업은 실패하고 그 결과가 필요한 작업은 건너뜁니다. 끝난 작업은 남습니다. 멈춘 작업이 파일을 고치다 말았을 수 있으니 `madf status 실행번호`와 `git diff`를 먼저 보세요. 그다음 `madf resume 실행번호`를 실행하면 끝나지 않은 작업만 다시 돕니다. 검토만 못 했다면 끝난 작업을 보관해 두었다가, 이어 할 때 작업을 다시 하지 않고 검사와 검토만 합니다. `--max-tokens`는 캐시에서 읽은 것을 뺀 새 토큰만 셉니다.

언어는 시스템 설정을 따릅니다. `--lang`이나 `MADF_LANG`으로 바꿀 수 있습니다: `en`, `ko`, `zh-CN`, `ja`

## 계획 파일

예시: [examples/review-and-fix.json](examples/review-and-fix.json)

| 작업 항목 | 뜻 | 기본값 |
|---|---|---|
| `id`, `prompt` | 이름과 지시 내용 | 필수 |
| `type` | `research` `implement` `design` `plan` `review` `test` `docs` `general`. `auto`는 지시 내용을 보고 판단 | `auto` |
| `agent`, `fallback` | 먼저 쓸 에이전트, 실패하면 다른 에이전트로 바꿀지 | 유형별 순서, `true` |
| `access`, `files` | `read`(읽기) 또는 `write`(수정), 바꿔도 되는 파일(`*`는 하위 폴더 포함) | `read`, 모든 파일 |
| `scratch` | 빌드 임시 파일이 남아도 되는 폴더. 예: `[".cache/*"]`. Git이 무시하는 파일만 해당 | 없음 |
| `depends_on` | 먼저 끝나야 할 작업. 그 결과가 지시에 함께 들어감 | 없음 |
| `verify` | 검사 명령. 예: `[["npm", "test"]]` | 없음 |
| `expect` | 결과에 있어야 할 `contains`(문구), `json`, `files` | 없음 |
| `review` | 다른 에이전트의 승인이 필요함. Antigravity는 명령을 실행하지 못해 빠지며, `routes.review`에 적으면 맡김 | `false` |
| `retries`, `timeout` | 에이전트별 추가 시도 횟수, 호출당 제한 시간(초) | `1`, `900` |

맨 위의 `goal`과 `context`는 모든 작업이 공유합니다. 읽기 작업은 동시에 돌고, 수정 작업은 혼자 돕니다. 그래서 어떤 작업이 무엇을 바꿨는지 알 수 있습니다.

## 설정

`~/.madf/config.json`은 없어도 됩니다. 프로젝트 폴더의 설정은 읽지 않으므로 남의 저장소를 받아도 설정이 바뀌지 않습니다. 예시: [examples/config.json](examples/config.json)

| 항목 | 용도 |
|---|---|
| `routes` | 작업 유형별 에이전트 순서 |
| `agents.이름` | `enabled`, `model`, `command`, `price`(`input`, `cached`, `output`, 100만 토큰당 달러) |
| `policy` | `max_access`(최대 권한), `allow_verify`(허용할 명령의 앞부분) |
| `jobs`, `backoff` | 동시에 돌릴 에이전트 수, 사용 한도에 걸렸을 때 기다릴 시간(초) |

## 안전

- 파일 수정과 검사 명령은 실행할 때마다 승인이 필요합니다. 계획 파일이 스스로 승인할 수 없습니다.
- `--dangerously-...`처럼 권한 확인을 끄는 옵션은 거부합니다. Claude에는 명령 실행 도구를 주지 않고, Codex는 샌드박스 안에서, Antigravity는 계획 또는 편집 허용 모드로 돕니다.
- `files` 밖의 파일이나 Git 훅이 바뀌면 작업을 멈춥니다.
- 비밀 값으로 보이는 환경 변수는 해당 회사 것만 빼고 에이전트에 넘기지 않습니다. 키처럼 보이는 내용이 든 지시는 보내지 않고, 저장하는 글에서는 가립니다. 다만 모든 비밀 값을 찾아내지는 못합니다.
- 커밋, 푸시, 배포는 하지 않습니다. 지시문과 에이전트가 읽은 파일은 해당 회사로 전송됩니다.

자세한 내용은 [SECURITY.md](SECURITY.md)에 있습니다.

## 되는 것과 아직 안 되는 것

| 동작하고 테스트로 확인함 | 아직 없음 |
|---|---|
| 세 CLI 공통 인터페이스 | 작업 폴더를 나눠 동시에 수정하기 |
| 작업 유형별 자동 분배(4개 언어) | 지난 결과를 학습하는 분배 |
| 병렬·순차 실행, 컨텍스트와 상태 공유 | 에이전트 출력 실시간 보기, 웹 화면 |
| 재시도, 한도가 차면 바로 교체, 시간 제한, 취소, 이어 하기 | 한 폴더에서 MADF 두 개가 도는 것을 막는 잠금 |
| 검사, 교차 검토, 변경 파일 추적 | 에이전트가 직접 명령 실행하기 |
| 토큰·비용·시간 통계와 한도 | 자동 커밋·병합·배포(의도적으로 제외) |
| 스킬 설치와 관리 | PyPI 패키지 |

알아 둘 한계: 비용은 Claude만 알려 줍니다. 나머지는 단가를 설정하지 않으면 "알 수 없음"으로 나옵니다. 한도는 호출 전에 확인하므로 이미 시작한 호출은 한도를 넘을 수 있습니다. 읽기 전용은 각 CLI의 제한 기능에 기댑니다. 자동 검사는 가짜 CLI로 하며, 실제 CLI는 Windows에서만 확인했습니다. 마지막 확인은 2026년 12월 27일이고 버전은 Claude Code 2.1.358, Codex 0.177.4, Antigravity 1.6.4입니다.

## 스킬

```sh
madf skills list
madf skills disable simulation-test    # 전체에서 끄기
madf skills add simulation-test        # 지금 Git 프로젝트에서만 켜기
madf skills remove simulation-test     # 되돌리기
madf skills enable simulation-test
madf skills audit
```

자세한 설명은 [MANAGER.md](MANAGER.md)에 있습니다.

| 이름 | 용도 |
|---|---|
| agy-design | 디자인을 Antigravity에 맡기고 검사 |
| android-emulator | 가상 휴대폰에서 앱을 눌러 보고 화면 모으기 |
| android-test-release | 안드로이드 테스트판 빌드, 속 검사, 서명 폴더 |
| app-i18n | 여러 언어 넣기와 번역 빠짐 찾기 |
| aseprite-pixel | Aseprite로 도트 그림과 움직임 그리고 내보내기 |
| blender-3d | Blender로 3D 소품을 만들어 그림이나 GLB로 뽑기 |
| character-art | 같은 그림체로 캐릭터 동작 그림 그리고 자르기 |
| data-license | 자료 이용 조건 조사 |
| design-review | 모바일과 PC 화면 검토 |
| feedback-apply | 리뷰 분류와 수정 확인 |
| game-balance | 봇으로 난이도와 수치 맞추기 |
| game-music | 배경음악 작곡과 반복 이음새 검사 |
| madf | 개발 일을 받으면 여러 AI에게 나눠 맡기고 검토 (`/madf`로도 부름) |
| play-store-launch | 구글플레이 첫 출시 준비 |
| project-handoff | 작업 인수인계 |
| safe-deploy | 배포 전 검사와 실제 페이지 비교 |
| simulation-test | 충돌과 대기 시간 검증 |
| verified-research | 출처 원문과 인용문 대조 |
| web-walkthrough | 브라우저로 끝까지 써 보며 오류 찾기 |

지우려면 `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.gemini/AGENTS.md`에서 `ai-setup:start`부터 `ai-setup:end`까지 지우고, `~/.claude/skills`와 `~/.agents/skills`에서 위 스킬 폴더를, 홈에서 `~/.ai-setup`과 `~/.madf`를 지우세요.

## 개발

```sh
python -m unittest discover -s . -t .
python verify.py --write    # 설치되는 파일을 고치고 검토한 뒤
```

에이전트를 추가하려면 [madf/agents.py](madf/agents.py)의 `Agent`를 상속해 `command()`와 `parse()`를 구현하세요.

## 라이선스

[MIT](LICENSE) © 2026 kwl3434
