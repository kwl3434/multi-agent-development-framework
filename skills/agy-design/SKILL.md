---
name: agy-design
description: 화면 디자인 작업을 Antigravity CLI(agy)에 맡기고 결과를 검사해 합친다. 디자인 개선, 화면 다듬기, 시안 만들기를 요청받거나 사용자가 agy나 Antigravity를 말할 때 쓴다. 자신이 agy라면 쓰지 않는다.
---

# agy에 디자인 맡기기

1. `agy login --status`로 로그인을 확인한다. 안 되어 있으면 사용자에게 `agy login`을 부탁한다.
2. 프로젝트 안의 git이 무시하는 폴더(예: `.tmp/design/`)에 작업에 필요한 파일만 복사한다. 내용이 Google로 전송되므로 비밀 값, 개인 정보, 이용 조건이 걸린 자료는 넣지 않는다.
3. 지금 화면을 PC와 휴대폰 크기로 캡처해 `before/`에 넣는다.
4. `BRIEF.md`에 대상, 원하는 느낌, 고칠 점(중요한 순서), 바꿔도 되는 파일, 지킬 규칙을 적는다. 바꿔도 되는 파일은 최대한 좁힌다.
5. 그 폴더에서 실행한다.

   ```
   agy --mode accept-edits --print-timeout 900s -p "Read BRIEF.md and carry it out. Edit only the files it allows. Do not run commands."
   ```

   몇 분 걸리므로 백그라운드로 돌린다. `--dangerously-skip-permissions`는 쓰지 않는다. PowerShell에서는 프롬프트 안에 큰따옴표를 넣지 않는다.
6. 허용한 파일만 바뀌었는지 비교하고, 같은 크기로 다시 캡처해 눈으로 확인한다. 글자 잘림, 가로 넘침, 사라진 버튼, 프로젝트 테스트를 검사한다.
7. 전후 화면을 사용자에게 보여 주고, 좋다고 하면 원본에 합친다.
