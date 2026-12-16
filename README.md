# ai-setup

새 컴퓨터에서 Claude Code, Codex, Antigravity(`agy`)를 한 번에 설치하고, 세 도구가 같은 지침과 협업 스킬을 쓰게 연결합니다.

## 설치

**Windows** (PowerShell)

```powershell
irm https://raw.githubusercontent.com/kwl3434/ai-setup/main/install.ps1 | iex
```

**Mac, Linux** (터미널)

```bash
curl -fsSL https://raw.githubusercontent.com/kwl3434/ai-setup/main/install.sh | bash
```

끝나면 연결 상태가 `[연결됨]`과 `[필요함]`으로 나옵니다. `[필요함]` 옆에 나온 명령을 입력해 로그인하세요. 로그인은 도구마다 한 번씩 직접 해야 합니다. 다시 실행하면 최신 지침과 스킬로 바뀝니다.

## 하는 일

1. 없는 도구만 각 회사의 공식 설치 파일로 설치합니다.
2. `AGENTS.md`의 공통 지침을 아래 파일에 넣습니다. 원래 있던 내용은 그대로 두고, 바꾸기 전 파일은 `.ai-setup.bak`으로 남깁니다.
   - Claude Code `~/.claude/CLAUDE.md`
   - Codex `~/.codex/AGENTS.md`
   - Antigravity `~/.gemini/AGENTS.md`
3. 스킬을 `~/.claude/skills`와 `~/.agents/skills`에 넣습니다.
   - `agy-design`: 디자인을 Antigravity에 맡기고 검사해서 합치기
   - `codex-research`: 반복 조사를 Codex에 맡기고 출처 확인하기

## 하지 않는 일

- 비밀번호, 로그인 정보, API 키를 저장하거나 옮기지 않습니다.
- MCP와 커넥터를 설치하지 않습니다. 계정에 연결한 것은 같은 계정으로 로그인해서 확인하세요.
- Git을 설치하지 않습니다. 없으면 설치 명령을 알려 줍니다.

## 바꾸기

지침은 `AGENTS.md`, 스킬은 `skills/`에서 고친 뒤 설치 명령을 다시 실행하세요. 이 저장소는 공개이므로 비밀 값과 개인 정보를 넣지 마세요.

## 지우기

위 세 지침 파일에서 `ai-setup:start`부터 `ai-setup:end`까지 지우고, 두 스킬 폴더에서 `agy-design`과 `codex-research`를 지우면 됩니다.
