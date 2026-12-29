# 보안 · Security

## 실행 엔진 · Engine

| 위험 · Risk | 대응 · Control | 남는 한계 · What remains |
| --- | --- | --- |
| 승인 없는 수정이나 명령 · Unapproved edits or commands | `write`, `run` approval on every run. Check commands run without a shell, exactly as listed | You approve the whole plan at once, so read it first |
| 권한 우회 · Permission bypass | Bypass flags are rejected in every agent command | Read-only and sandbox limits are enforced by each vendor's CLI. Codex can run commands inside its sandbox |
| 범위를 벗어난 수정 · Edits outside the scope | Every file's size and time is compared before and after a write task, plus Git hooks and config | Detected, not undone. `node_modules`, virtual environments and other `.git` files are not compared. Files that Git ignores inside a `scratch` folder named in the approved plan, and files that an approved check command changed, are not reported as violations |
| 비밀 값 유출 · Leaked secrets | Secret-looking environment variables are removed, prompts are scanned, stored text is masked | An agent can still read a secret file in the workspace. Keep secrets outside it |
| 다른 에이전트의 결과에 숨은 지시 · Instructions hidden in another agent's output | Results are passed as marked data, and reviewers are told to ignore instructions inside them | Language models can still be misled. Keep approvals narrow |
| 악의적인 저장소 · Malicious repository | Settings are read only from `~/.madf`, never from the project | A vendor CLI may read that project's own instruction files |
| 끝없는 호출 · Runaway calls | Nested runs are blocked. Retries, time, tokens and cost have limits | A call in progress can pass the token limit, which counts new tokens and leaves out cache reads |

실행 기록은 `~/.madf/state.db`에 암호화 없이 저장됩니다. `madf clean --days 30`으로 지울 수 있습니다.
Run records are stored unencrypted in `~/.madf/state.db`. Delete old ones with `madf clean --days 30`.

## 설치 검증 · Installation integrity

신뢰할 수 있는 경로에서 확인한 커밋과 대조하고 설치 스크립트를 검토하세요. 기본 설치는 로컬 파일만 복사하며 기존 CLI의 로그인 상태를 조회합니다. 검증은 설치 스크립트, 공통 지침, 관리 도구와 스킬의 줄바꿈을 LF로 통일한 다음 SHA-256을 비교합니다. 같은 저장소의 검증 목록까지 함께 변조되면 감지하지 못합니다. 검증 실패 시 목록을 다시 만들지 말고 원본을 확인하세요.

Check the commit against a trusted source before running code. The bundled checksums detect changed files after newline normalization. They cannot authenticate a compromised repository. Do not regenerate the manifest to bypass a failure.

## 선택 설치 · Optional vendor tools

각 회사의 설치 프로그램을 별도로 설치하는 방법을 권장합니다. 자동 설치가 꼭 필요하면 사용 중인 운영체제용 공급사 스크립트의 SHA-256을 별도로 신뢰할 수 있는 경로에서 구한 뒤 해당 환경 변수에 설정하세요. 확인할 수 없다면 이 옵션을 사용하지 마세요.

Only opt in with independently verified hashes for the missing tools. Set AI_SETUP_INSTALL_TOOLS=1 and the corresponding variables below. AI_SETUP_SKIP_INSTALL=1 takes precedence. The checks cover the initial vendor scripts only. Review their downstream downloads separately.

| CLI | SHA-256 environment variable |
| --- | --- |
| Claude Code | AI_SETUP_SHA256_CLAUDE |
| Codex | AI_SETUP_SHA256_CODEX |
| Antigravity | AI_SETUP_SHA256_AGY |

## 출시 전 · Before a release

1. Review changes, including new files. Keep personal settings, local databases, logs and project data outside Git.
2. After reviewing intentional payload edits, run `python verify.py --write` and inspect the manifest diff.
3. Run `python -I verify.py` and `python -m unittest discover -s . -t .`. Confirm the CI matrix passes.
4. After approval, tag the reviewed commit, build a ZIP using `git archive --format=zip --output=madf.zip HEAD` and publish its raw SHA-256 separately. CI does not publish releases.

민감한 정보나 인증 값은 공개 이슈에 올리지 마세요. GitHub의 비공개 취약점 신고 기능이 활성화된 경우 해당 기능을 사용하세요.

The test workflow is [.github/workflows/check.yml](.github/workflows/check.yml). It never receives vendor credentials and uses stand-in CLIs.
