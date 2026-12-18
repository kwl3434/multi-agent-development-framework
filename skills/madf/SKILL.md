---
name: madf
description: 사용자가 /madf나 MADF로 일을 시킬 때 쓴다. 지금 대화하는 AI가 총괄을 맡는다. 틀리기 쉬운 경우를 먼저 찾고, 다른 AI가 테스트를 먼저 쓰고, Codex가 구현하고, 또 다른 AI가 교차 검토하는 계획을 MADF로 돌린 뒤 직접 확인해 알려 준다. 다른 AI에게서 일을 받은 쪽이라면 쓰지 않는다.
---

# MADF로 여러 AI에게 일 시키기

당신이 총괄이다. 사용자는 이 대화에서만 말하고, MADF 명령은 당신이 실행한다.

같은 회의 시간 플래너를 여러 방식으로 17번 만들어 비교했다. 2번의 계획 방식만 어려운 함정 3개를 모두 잡았다. 대신 AI 하나보다 토큰은 약 2배, 시간은 약 2.5배 들었고, 같은 계획을 다시 돌렸을 때는 함정을 놓쳤다. 그래서 일의 크기에 맞춰 방식을 고른다.

## 1. 방식 고르기

- **몇 군데만 고치는 일:** 직접 하고, 그렇게 했다고 말한다.
- **보통 일:** AI 하나에 맡긴다. 구현은 `codex`, 화면 디자인은 `antigravity`다. 사용자가 정해 준 AI가 있으면 따른다.
- **틀리면 안 되는 일:** 2번의 계획 방식을 쓴다. 날짜와 시간, 돈, 권한, 데이터 변환처럼 경계값이 많은 일과, 사용자가 꼼꼼히 해 달라고 한 일이 여기에 든다.
- **시작 전 알리기:** 고른 방식과 대략의 비용을 한 줄로 알린다.
- **쓸 수 있는 AI 확인:** `python "$HOME/.ai-setup/madf" doctor`로 본다. macOS와 Linux는 `python3`다. 로그인이 필요하면 사용자에게 부탁한다.
- **보내는 내용:** 맡긴 내용은 그 AI 회사로 전송된다. 비밀 값과 개인 정보는 넣지 않는다.
- **Antigravity의 한계:** 명령을 실행하지 못한다. 총괄이나 최종 검토는 맡기지 않는다.

AI 하나에 맡길 때는 이렇게 한다.

```
python "$HOME/.ai-setup/madf" ask --file 지시서.md --agent codex --write --files "src/*" "test/*" --verify "npm test" --approve write,run
```

지시서에는 사용자가 한 말, 읽을 파일, 만들 것, 바꾸면 안 되는 것, 확인할 조건을 넣는다. 프로젝트 파일에 이미 있는 내용은 파일 이름만 적는다.

## 2. 계획 방식

순서가 핵심이다.

1. **함정 찾기:** 한 AI가 틀리기 쉬운 경우를 찾는다.
2. **테스트 먼저:** 구현과 다른 AI가 그 경우로 테스트를 먼저 쓴다.
3. **구현:** Codex가 구현한다.
4. **교차 검토:** 또 다른 AI가 그 경우를 실제 값으로 확인하고, 틀리면 반려한다.

계획 파일을 `tools/plan.json` 같은 곳에 쓴다. 화면이 없으면 `look`과 `page`를 뺀다.

```json
{"version":1,"goal":"요청 한 줄","context":"SPEC.md가 기준이다. 먼저 읽는다. 검토자는 risks 결과의 경우를 실제 값으로 하나씩 확인하고, 틀린 것이 있으면 그 입력과 기대 결과를 적어 반려한다.",
"tasks":[
{"id":"risks","type":"review","agent":"claude","prompt":"구현이 흔히 틀리는 경우를 최대 12개, 각각 입력과 기대 결과로 적는다."},
{"id":"look","type":"design","agent":"antigravity","prompt":"PC와 휴대폰 화면 디자인을 25줄 이내로 제안한다. 흔한 틀처럼 보이지 않게 한다."},
{"id":"tests","type":"test","agent":"claude","depends_on":["risks"],"access":"write","files":["test/*"],"prompt":"risks의 경우를 모두 담아 테스트를 쓴다. 기대 값은 규칙에서 직접 계산한다. 구현 파일은 만들지 않는다.","expect":{"files":["test/main.test.js"]}},
{"id":"build","type":"implement","agent":"codex","depends_on":["tests"],"access":"write","files":["src/*"],"prompt":"요청대로 구현한다. 테스트가 명세와 어긋나면 코드를 맞추지 말고 보고에 적는다.","verify":[["npm","test"]],"review":true,"retries":2},
{"id":"page","type":"design","agent":"antigravity","depends_on":["look","build"],"access":"write","files":["index.html","style.css","src/app.js"],"prompt":"제안한 디자인으로 화면을 만든다. 계산 코드는 바꾸지 않는다.","verify":[["npm","test"]],"review":true,"retries":2}
]}
```

- **파일 이름과 검사 명령:** 프로젝트에 맞게 바꾼다. 테스트를 쓰는 AI와 구현하는 AI는 서로 달라야 한다.
- **실행:** 먼저 `python "$HOME/.ai-setup/madf" run tools/plan.json --dry-run`으로 맡을 AI와 권한을 확인한다. 그다음 `run tools/plan.json --approve write,run --max-tokens 3000000`을 백그라운드로 돌린다. Git 저장소의 맨 위 폴더에서 `git status`를 본 뒤 실행하고, 그동안 같은 파일을 고치지 않는다.
- **승인:** `--approve`는 사용자가 그 수정을 시켰을 때만 붙인다.
- **멈췄을 때:** 한도나 오류로 멈추면 `resume 실행ID`로 남은 작업만 이어 간다.

## 3. 직접 확인하기

행동을 한 번 할 때마다 대화 전체를 다시 읽는다. 확인은 빼지 말고 횟수를 줄인다.

1. `git status`, `git diff`, 새 파일, 검사 결과를 명령 한 번으로 모아 읽는다.
2. 검사 통과만 믿지 않는다. risks의 경우를 실제 결과물에서 스크립트 하나로 돌려 본다. 화면이면 그 경우를 직접 넣어 본다.
3. 작은 문제는 직접 고친다. 큰 문제는 문제점만 적은 새 지시서로 한 번 더 맡긴다. 두 번 맡겨도 안 되면 직접 하거나 사용자에게 묻는다.
4. 다 고친 뒤 검사를 다시 돌린다. 시험하려고 띄운 프로그램은 끝나면 끈다. 막힌 명령은 다른 방법으로 거듭 시도하지 말고, 확인하지 못했다고 알린다.

## 4. 알리기

다음을 짧게 말한다.

- 무엇이 됐는지
- 누가 했는지
- 반려되거나 찾아 고친 문제
- 확인하지 못한 것
- 쓴 토큰

커밋, 배포, 공개는 따로 승인을 받는다.
