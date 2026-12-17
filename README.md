# AI Team Setup

[English](README.en.md) · [스킬 관리](MANAGER.md) · [설치 검증과 릴리스](SECURITY.md)

Claude Code, Codex, Antigravity에 공통 지침과 스킬 10개를 설치합니다. 아래 그림과 GIF는 협업 예시입니다. 실제 자동 실행 기록은 아닙니다.
```mermaid
flowchart LR
  User --> Lead["Active assistant"]
  Lead -->|Research| Codex
  Lead -->|Design| Antigravity
  Codex --> Review["Review + tests"]
  Antigravity --> Review
  Review --> User
  User -->|Approval| Publish
```

![Example setup and collaboration](docs/demo.gif)

## 설치

Git, Python 3.10 이상, Windows에서는 PowerShell 7을 권장합니다. 이미 저장소가 있다면 해당 폴더에서 시작하세요. 신뢰하는 커밋인지 확인하고 설치 코드를 검토하세요. 같은 이름의 스킬을 수정했다면 먼저 백업하세요.
```sh
git clone https://github.com/kwl3434/ai-team-setup.git
cd ai-team-setup
git log -1 --oneline
```

Windows PowerShell

```powershell
python -I verify.py
pwsh -File ./install.ps1
```

macOS or Linux

```bash
python3 -I verify.py
bash ./install.sh
```

검증에 실패하면 중단하세요. 기본 설치는 외부 프로그램을 내려받지 않습니다. 각 CLI는 별도로 설치하거나 [선택 설치](SECURITY.md)를 사용하세요. 도구별 로그인은 직접 진행합니다.

## 하는 일

1. 기존 도구와 로그인 상태를 확인합니다.
2. `AGENTS.md`의 공통 지침을 아래 파일에 넣습니다. 원래 있던 내용은 그대로 두고, 바꾸기 전 파일은 `.ai-setup.bak`으로 남깁니다.
   - Claude Code `~/.claude/CLAUDE.md`
   - Codex `~/.codex/AGENTS.md`
   - Antigravity `~/.gemini/AGENTS.md`
3. 스킬을 `~/.claude/skills`와 `~/.agents/skills`에 넣습니다.
   - `agy-design`: 디자인을 Antigravity에 맡기고 검사해서 합치기
   - `verified-research`: 반복 조사를 Codex에 맡기고 출처 확인하기 (예전 `codex-research`를 대신합니다)

## 하지 않는 일

- 비밀번호, 로그인 정보, API 키를 저장하거나 옮기지 않습니다.
- MCP와 커넥터를 설치하지 않습니다. 계정에 연결한 것은 같은 계정으로 로그인해서 확인하세요.
- Git을 설치하지 않습니다. 없으면 설치 명령을 알려 줍니다.

## 바꾸기

지침은 `AGENTS.md`, 스킬은 `skills/`에서 고친 뒤 변경 사항을 검토하고 python verify.py --write로 검증 목록을 갱신한 다음 재설치하세요. 이 저장소는 공개이므로 비밀 값과 개인 정보를 넣지 마세요.

## 지우기

위 세 지침 파일에서 `ai-setup:start`부터 `ai-setup:end`까지 지우고, 두 스킬 경로에서 아래 목록과 agy-design, 예전에 설치한 codex-research 폴더를 지우면 됩니다.

## 추가 스킬

| 이름 | 용도 |
|---|---|
| project-handoff | Git 상태 저장과 작업 인수인계 |
| ai-team | AI별 작업 분담과 결과 검토 |
| verified-research | 출처 원문과 인용문 대조 |
| safe-deploy | 배포 전 검사와 실제 페이지 비교 |
| design-review | 모바일과 PC 화면 검토 |
| data-license | 자료 이용 조건 조사 |
| simulation-test | 충돌과 대기 시간 검증 |
| feedback-apply | 리뷰 분류와 수정 확인 |
| web-walkthrough | 브라우저로 끝까지 써 보며 넘침·오류 찾기 |

기존 설치자는 설치 명령을 다시 실행하고, `~/.claude/skills`와 `~/.agents/skills`에 남은 `codex-research` 폴더를 지우세요. 같은 이름의 파일은 덮어쓰므로 직접 수정한 파일은 먼저 백업하세요.
보조 스크립트는 Python 3.10 이상을 권장합니다. web-walkthrough는 Node와 프로젝트에 설치된 Playwright를 씁니다. 설치만으로 다른 AI 호출이나 배포가 실행되지는 않습니다.
인수인계는 프로젝트에서 project-handoff를 요청하세요. 상태 파일은 로컬용이므로 .ai/를 Git 제외 목록에 추가하세요.

[프로젝트별 활성화, 중복 검사, 사용 통계와 복구](MANAGER.md)

## License

[MIT](LICENSE) © 2026 kwl3434

GitHub Actions용 [자동 검사 예제](docs/check.yml.example)는 별도 등록 후 실행됩니다.
