# 설치 검증 · Installation integrity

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
3. Run `python -I verify.py` and `python -m unittest -v test_install test_manage`. Confirm the CI matrix passes.
4. After approval, tag the reviewed commit, build a ZIP using `git archive --format=zip --output=ai-setup.zip HEAD` and publish its raw SHA-256 separately. CI does not publish releases.

민감한 정보나 인증 값은 공개 이슈에 올리지 마세요. GitHub의 비공개 취약점 신고 기능이 활성화된 경우 해당 기능을 사용하세요.

The workflow is provided as docs/check.yml.example. To activate it, review it and add it as .github/workflows/check.yml with workflow write permission.
