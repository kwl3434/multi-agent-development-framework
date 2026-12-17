#!/usr/bin/env bash
# ai-setup: Claude Code, Codex, Antigravity(agy) 설치와 공통 지침·스킬 연결 (macOS, Linux)
# 실행: curl -fsSL https://raw.githubusercontent.com/kwl3434/ai-setup/main/install.sh | bash
# 여러 번 실행해도 된다. 기존 지침은 지우지 않고 ai-setup 구역만 바꾼다.
set -euo pipefail
main() {
  base="${AI_SETUP_SOURCE:-https://raw.githubusercontent.com/kwl3434/ai-setup/main}"
  root="${AI_SETUP_HOME:-$HOME}"
  export PATH="$PATH:$HOME/.local/bin"
  work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT
  get() { case "$base" in https://*) curl -fsSL "$base/$1" ;; *) cat "$base/$1" ;; esac; }
  has() { command -v "$1" >/dev/null 2>&1; }

  printf '\n[1/3] 프로그램 설치\n'
  while read -r cmd url shell name; do
    if has "$cmd"; then echo "  있음  $name"
    elif [ -n "${AI_SETUP_SKIP_INSTALL:-}" ]; then echo "  건너뜀  $name"
    else echo "  설치 중  $name ($url)"
      { curl -fsSL "$url" -o "$work/$cmd.sh" && "$shell" "$work/$cmd.sh" </dev/null; } || echo "  실패  $name"
    fi
  done <<'TOOLS'
claude https://claude.ai/install.sh bash Claude Code
codex https://chatgpt.com/codex/install.sh sh Codex
agy https://antigravity.google/cli/install.sh bash Antigravity
TOOLS
  hash -r

  printf '\n[2/3] 공통 지침과 스킬 연결\n'
  start='<!-- ai-setup:start -->'; end='<!-- ai-setup:end -->'
  get AGENTS.md > "$work/agents"
  { echo "$start"; cat "$work/agents"; echo "$end"; } > "$work/block"
  for rel in .claude/CLAUDE.md .codex/AGENTS.md .gemini/AGENTS.md; do
    path="$root/$rel"; mkdir -p "$(dirname "$path")"; touch "$path"
    if grep -qF "$start" "$path" && grep -qF "$end" "$path"; then
      awk -v s="$start" -v e="$end" -v f="$work/block" '
        index($0,s){while((getline l < f)>0)print l;skip=1}
        !skip{print}
        index($0,e){skip=0}' "$path" > "$work/new"
    elif [ -s "$path" ]; then { cat "$path"; echo; cat "$work/block"; } > "$work/new"
    else cp "$work/block" "$work/new"; fi
    if ! cmp -s "$work/new" "$path"; then
      [ ! -s "$path" ] || cp "$path" "$path.ai-setup.bak"
      cat "$work/new" > "$path"
    fi
    echo "  지침  $path"
  done
  # Claude는 .claude/skills, Codex와 agy는 .agents/skills를 읽는다
  mkdir -p "$root/.ai-setup"
  get manage.py > "$work/manage.py"
  cp "$work/manage.py" "$root/.ai-setup/manage.py"
  for file in agy-design/SKILL.md ai-team/SKILL.md data-license/SKILL.md design-review/SKILL.md feedback-apply/SKILL.md project-handoff/SKILL.md project-handoff/scripts/snapshot.py safe-deploy/SKILL.md safe-deploy/scripts/compare_live.py simulation-test/SKILL.md verified-research/SKILL.md verified-research/scripts/check_quotes.py web-walkthrough/SKILL.md web-walkthrough/scripts/walk.mjs; do
    get "skills/$file" > "$work/skill"
    for dir in .claude/skills .agents/skills; do
      if [ -d "$root/.ai-setup/disabled/${dir%%/*}/${file%%/*}" ]; then continue; fi
      mkdir -p "$root/$dir/$(dirname "$file")"; cp "$work/skill" "$root/$dir/$file"
    done
    echo "  스킬  $file"
  done

  printf '\n[3/3] 연결 확인\n'
  check() { label="$1"; todo="$2"; shift 2; if has "$1" && "$@" >/dev/null 2>&1 </dev/null; then echo "  [연결됨] $label"; else echo "  [필요함] $label  ->  $todo"; fi; }
  check 'Git' 'git을 설치하세요' git --version
  check 'Claude Code 설치' '새 터미널에서 이 설치를 다시 실행' claude --version
  check 'Claude 로그인' 'claude 실행 후 로그인' claude auth status
  check 'Codex 로그인' 'codex login' codex login status
  check 'Antigravity 로그인' 'agy login' agy login --status
  printf '\n[필요함]이 있으면 화살표 오른쪽 명령을 입력하세요. 로그인은 직접 해야 합니다.\n'
  printf 'MCP와 커넥터는 각 계정이나 앱에서 연결합니다. 크롬 조작은 Claude in Chrome 확장 프로그램이 따로 필요합니다.\n\n'
}
main "$@"
