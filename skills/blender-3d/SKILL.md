---
name: blender-3d
description: Blender로 3D 모델, 소품, 장면을 만들고 그림(PNG)이나 게임용 GLB로 내보내며, 3D를 도트 그림의 밑그림으로도 쓴다. Blender, 3D 모델링, 렌더링, .blend·.glb 파일 작업을 요청받을 때 쓴다. 평면 도트 그림은 aseprite-pixel을 쓴다.
---

# Blender로 3D 만들기

## 1. 길 고르기

| 상황 | 방법 |
|---|---|
| 사용자가 Blender를 켜 놓고 함께 본다, 열린 장면을 고친다 | Blender MCP 도구 |
| 새로 만들어 파일만 뽑는다, 여러 개를 한꺼번에 뽑는다 | 창 없이 스크립트 실행 |

Blender 실행 파일은 PATH, 환경 변수 `BLENDER_PATH`, MCP 설정에 적힌 `BLENDER_PATH` 순서로 찾는다. 없으면 설치할지 먼저 묻는다. MCP 도구가 보이지 않으면 `claude mcp list`, `codex mcp list`, `agy mcp list` 가운데 쓰는 것으로 확인한다. MCP가 없어도 창 없이 만드는 길은 쓸 수 있다.

## 2. 켜 놓은 Blender에서

1. `get_objects_summary`로 지금 장면을 먼저 본다. 이미 있는 물체를 묻지 않고 지우거나 바꾸지 않는다.
2. 크게 바꾸기 전에는 다른 이름으로 저장해 둔다.
3. `execute_blender_code`로 조금씩 만든다. 답은 `print`가 아니라 `result = {...}`(dict)로 돌려준다.
4. 단계마다 `get_screenshot_of_window_as_image`나 `render_thumbnail_to_path`로 직접 본다. 썸네일은 적어 준 자리가 아니라 Blender 임시 폴더에 저장될 수 있으니, 답에 나온 `filepath`를 연다.
5. 함수나 값 이름은 추측하지 말고 `search_api_docs`, `get_python_api_docs`에서 찾는다.

연결이 안 되면 Blender가 켜져 있는지부터 본다. 이름이 `_for_cli`로 끝나는 도구는 Blender를 켜지 않아도 되지만 저장된 `.blend` 파일이 있어야 한다.

## 3. 창 없이

```
blender --background --factory-startup --python-exit-code 1 --python 만들기.py -- 출력폴더
```

- `<스킬 폴더>/scripts/prop_example.py`는 컵 하나를 만들어 큰 그림, 작은 그림, `.blend`, `.glb`를 뽑는 예다. 복사해서 모양 부분만 바꾼다. Blender 5.3에서 확인했다.
- `--python-exit-code 1`은 `--python`보다 앞에 쓴다. 없으면 스크립트가 틀려도 성공으로 끝난다.
- `--factory-startup`은 사용자의 설정과 애드온을 쓰지 않아 어디서나 결과가 같다.
- 다른 프로그램 안에서 부를 때는 표준 입력을 비운다(`</dev/null`, Python은 `stdin=subprocess.DEVNULL`). 안 그러면 멈출 수 있다.
- Blender 5의 렌더러 이름은 `BLENDER_EEVEE`다. 4.2~4.5 예제의 `BLENDER_EEVEE_NEXT`는 쓰지 않는다.

끝나면 나온 그림을 직접 열어 본다. 명령이 성공했다는 것만으로 완성이라고 하지 않는다.

## 4. 게임에 넣을 때

- 웹 게임(three.js)에는 GLB로 내보낸다. `export_apply=True`가 있어야 모디파이어가 모양에 반영된다.
- 내보내기 전에 크기(1 = 1미터), 원점(바닥 가운데), 이름, 면 수를 확인한다.
- 투명 배경은 `film_transparent=True`와 RGBA PNG, 고른 색 그대로는 `view_transform="Standard"`.

## 5. 도트 그림의 밑그림으로

1. 직교 카메라로 512px 투명 PNG를 뽑는다.
2. Aseprite MCP의 `pixelate_image`로 줄이고 색 수를 정한다. 처음부터 작게 렌더링하면 가장자리에 검은 점이 남기 쉽다.
3. `aseprite-pixel` 스킬대로 외곽선과 뭉개진 곳을 손본다.

여러 방향이나 여러 동작을 같은 비율로 뽑을 때 특히 쓸모 있다.

## 조심할 것

- MCP로 보낸 코드는 막는 장치 없이 컴퓨터에서 그대로 실행된다. 파일을 지우거나 인터넷으로 보내는 코드를 넣지 않는다. 출처를 모르는 `.blend` 파일은 `--disable-autoexec`로 연다.
- 내려받은 모델이나 재질은 이용 조건을 확인한다(`data-license`).
- 직접 켠 Blender만 닫는다. 사용자가 켠 것은 닫지 않는다.
- Codex나 agy에 사람 없이 맡기면 MCP 도구가 권한 확인에서 거절될 수 있다. 전체 허용 대신 그 일에 필요한 도구만 그 실행에서 연다.

## MCP 설치

사용자가 원할 때만 한다. 공식 [Blender Lab MCP](https://projects.blender.org/lab/blender_mcp)는 Blender 5.1 이상과 Python 3.10 이상이 필요하다.

1. 저장소를 받아 새 가상 환경에 `pip install ./blender_mcp/mcp`.
2. `blender --command extension build --source-dir blender_mcp/addon/blender_mcp_addon --output-dir .`으로 묶고, `blender --command extension install-file -r user_default -e mcp-<버전>.zip`으로 넣는다.
3. 애드온은 Blender 설정의 온라인 접속 허용이 켜져 있어야 움직인다. 켜기 전에 사용자에게 알린다.
4. 가상 환경의 `blender-mcp`를 각 도구의 `mcp add`로 등록하고 환경 변수 `BLENDER_PATH`에 실행 파일 경로를 넣는다.
5. 창을 켜고 한 번, `_for_cli` 도구로 한 번 확인한다. Windows에서 `_for_cli`만 120초 뒤 실패하면 `blmcp/tools_helpers/blender_cli.py`의 `subprocess.run`에 `stdin=subprocess.DEVNULL`을 넣는다(1.0.2에서 확인).
