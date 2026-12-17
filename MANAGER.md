# 프로젝트별 스킬 관리

Python 3.9 이상과 Git이 필요합니다. `madf skills 명령`으로도 같은 기능을 쓸 수 있습니다. 설치 후 해당 프로젝트의 최상위 폴더에서 실행하세요.
Windows PowerShell 예시입니다. macOS와 Linux에서는 python 대신 python3를 쓰고 첫 줄을 m="$HOME/.ai-setup/manage.py"로 바꾸세요.

```powershell
$m = "$HOME/.ai-setup/manage.py"
python "$m" list
python "$m" audit
python "$m" stats --days 30
```

- list는 ai-setup 스킬 10개의 공통 및 현재 프로젝트 설치 상태를 보여줍니다.
- audit는 각 도구의 사용자·프로젝트 폴더에서 같은 이름을 찾아 SKILL.md 본문을 비교합니다. 앱 동기화 파일도 읽지만 변경하지 않습니다. 별도 플러그인 저장소는 검사하지 않습니다.
- stats는 AI가 used 명령으로 보고한 사용량입니다. 보고가 누락될 수 있습니다. 사용자 홈의 .ai-setup/counts.db에 날짜, 이름, 횟수만 저장합니다. 수동 기록 예시는 `python "$m" used ai-team design-review`입니다. 중복 기록에 주의하세요.

## 프로젝트에서만 활성화

```powershell
python "$m" disable simulation-test
python "$m" add simulation-test
```

disable은 공통 스킬을 홈의 .ai-setup/disabled로 옮깁니다. add는 지정한 프로젝트의 .agents/skills와 .claude/skills에 복사합니다. 다른 프로젝트에도 필요하면 그 위치에서 add만 실행하세요. 새 세션을 해당 폴더에서 열면 도구의 기본 탐색 기능이 적용됩니다. 프로젝트를 바꿀 때 전역 설정을 다시 쓸 필요가 없습니다.

## 공통으로 복구

```powershell
python "$m" remove simulation-test
python "$m" enable simulation-test
```

remove는 이 관리자가 만든 현재 프로젝트 사본을 홈의 .ai-setup/removed- 폴더로 이동합니다. 등록한 각 프로젝트에서 remove 후 enable을 한 번 실행하세요. enable은 원래 공통 파일을 복구합니다. 프로젝트에서 직접 편집한 내용은 별도로 보존됩니다.

프로젝트별 경로는 Git의 로컬 info/exclude에 등록되며 remove 후에도 제외 규칙은 남습니다. 같은 저장소의 작업 트리들은 제외 규칙을 공유합니다. 설치를 다시 실행해도 비활성화한 스킬과 프로젝트 사본은 자동 갱신되지 않습니다. 갱신하려면 공통으로 복구한 다음 재설치하고 다시 등록하세요.
