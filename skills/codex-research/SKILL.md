---
name: codex-research
description: 같은 방식의 조사를 여러 번 반복하는 일을 Codex CLI에 맡기고 출처를 검사한다. 많은 항목의 자료를 웹에서 모으거나 사용자가 Codex에게 맡기라고 할 때 쓴다. 자신이 Codex라면 쓰지 않는다.
---

# Codex에 반복 조사 맡기기

1. `codex login status`로 로그인을 확인한다. 안 되어 있으면 사용자에게 `codex login`을 부탁한다.
2. 모을 항목과 값을 정하고 JSON 스키마를 만든다. 값마다 출처 주소와 근거 문구를 받게 하고, 못 찾으면 비워 두게 한다.
3. 2~3개로 먼저 시험한 뒤 나머지를 돌린다. 끝난 항목은 건너뛰게 해서 이어서 할 수 있게 한다.

   ```
   codex --search exec --skip-git-repo-check -s read-only -c model_reasoning_effort=low --output-schema schema.json -o result.json "조사 요청"
   ```

4. 출처 페이지에 근거 문구가 실제로 있는지 스크립트로 확인하고, 확인된 값만 쓴다.
5. 자동 수집을 금지한 사이트는 쓰지 않는다. 비밀 값과 개인 정보는 요청에 넣지 않는다.
