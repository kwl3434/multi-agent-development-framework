---
name: project-handoff
description: 새 대화나 다른 AI에 작업을 넘길 때 진행 상황을 로컬에 기록하고 복구한다.
---

# project-handoff

1. Git 프로젝트에서 python "<스킬 폴더>/scripts/snapshot.py"를 실행해 .ai/STATUS.json에 현재 브랜치, 커밋, 변경 경로를 저장한다.
2. .ai/HANDOFF.md에 목표, 결정 근거, 마지막 검사와 결과, 승인 범위, 다음 행동을 15줄 이내로 기록한다. 다른 작업자 메모는 보존한다. 비밀 값과 대화 원문은 제외하고 .ai/는 커밋하지 않는다.
3. 재개 시 두 파일을 먼저 읽고 현재 HEAD와 변경 목록을 대조한다. 달라진 파일을 확인하고 이전 검사나 예약 작업은 다시 확인한다.
