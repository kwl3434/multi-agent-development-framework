---
name: aseprite-pixel
description: Aseprite로 도트 그림과 도트 애니메이션을 그리고, 색을 맞추고, 확인한 뒤 PNG·GIF·스프라이트 시트로 내보낸다. 도트, 픽셀 아트, .aseprite 파일, 타일, 스프라이트 시트 작업을 요청받을 때 쓴다. 이미지 생성 AI로 캐릭터 동작 시트를 그리는 일은 character-art를 쓴다.
---

# Aseprite로 도트 그리기

Aseprite MCP([diivi/aseprite-mcp](https://github.com/diivi/aseprite-mcp)) 도구를 쓴다. 창을 띄우지 않고 파일을 바로 고친다. 사용자가 같은 파일을 Aseprite에서 열어 두었다면 먼저 저장하게 하고, 끝나면 다시 열라고 알린다.

## 1. 규칙

- 파일은 절대 경로로 쓴다. 프레임은 1부터, 좌표는 왼쪽 위 (0, 0)부터 센다.
- `create_if_missing`은 레이어를 만들어 주지 않는다. `add_layer`를 먼저 부르지 않으면 `Layer not found`가 난다.
- 실패도 글로만 돌아올 수 있으니 답을 읽는다. "Failed"나 "not found"가 있으면 그려지지 않은 것이다.
- 이미 있는 파일을 고치기 전에 `create_snapshot`으로 되돌릴 곳을 남긴다.

## 2. 그리기

1. **정하기**: 크기, 색 수, 빛 방향, 외곽선 방식을 먼저 정한다. 게임에 넣을 그림이면 이미 있는 그림의 크기와 팔레트(`get_palette`, `extract_palette`)를 따른다.
2. **팔레트**: `apply_palette_preset`이나 `set_palette`를 쓴다. 명암 색은 `generate_color_ramp`로 만든다.
3. **그리기**: `create_canvas` → `add_layer` → `draw_rows`. `draw_rows`는 글자 줄로 점을 찍어 작은 그림에 정확하다. 바탕, 명암, 소품을 레이어로 나눈다.
4. **보기**: 단계마다 `view_sprite`로 직접 본다. 눈금과 좌표가 함께 나온다. 보지 않고 이어 그리지 않는다.
5. **점검**: `lint_sprite`로 떨어진 점을 찾는다. 눈의 반짝임처럼 일부러 찍은 점도 잡히니 가려서 고친다.
6. **실제 크기로 보기**: 게임에서 보일 크기와 배경에서도 본다. 확대했을 때 좋은 그림이 작으면 뭉개지기도 한다.

고른 시안은 크기, 자리, 색을 그대로 옮긴다. 바꾸고 싶은 점이 있으면 먼저 말한다.

## 3. 움직임

- 시작하기 전에 `animation_workflow_guide`(`character`, `idle`, `environment`)를 읽는다.
- 주요 자세를 프레임마다 다시 그린다. `tween_*`, `oscillate_*`는 단단한 물건이나 머리카락 같은 곁들임에만 쓴다.
- `set_tag`로 구간 이름을 붙이고 `animation_contact_sheet`, `check_loop_continuity`, `check_foot_sliding`으로 확인한다. GIF는 움직임을 한눈에 확인하기 어려우니 마지막 결과로만 뽑는다.

## 4. 내보내기

- 한 장은 `export_frame`(정수 배 확대), 움직임은 `export_animation`, 게임용은 `export_spritesheet`. `data_filename`을 주면 JSON도 나온다.
- 원본 `.aseprite`는 항상 함께 남긴다.

## 5. 사진이나 3D를 도트로

`pixelate_image`로 크기와 색 수를 정해 줄인 뒤 외곽선, 눈, 손처럼 뭉개진 곳을 다시 그린다. 줄이기만 한 것을 완성이라고 하지 않는다. 3D 밑그림은 `blender-3d` 스킬로 만든다.

## 조심할 것

- `run_lua_script`는 막는 장치 없이 컴퓨터에서 그대로 실행된다. 전용 도구로 안 되는 것에만 쓴다.
- 소스로 직접 만든 Aseprite 프로그램은 남에게 주거나 올리지 않는다. 그린 그림은 팔아도 된다.
- Codex나 agy에 사람 없이 맡기면 MCP 도구가 권한 확인에서 거절될 수 있다. 전체 허용 대신 그 일에 필요한 도구만 그 실행에서 연다.
  - Codex: `-c 'mcp_servers.aseprite.tools.create_canvas.approval_mode="approve"'`
  - agy: `--settings '{"permissions":{"allow":["mcp(aseprite/create_canvas)"]}}'`

## MCP가 없을 때

- `aseprite -b --script-param 이름=값 --script 그리기.lua`로 직접 그릴 수 있다. 실행 파일은 PATH, 환경 변수 `ASEPRITE_PATH`, MCP 설정에 적힌 `ASEPRITE_PATH` 순서로 찾는다.
- 사용자가 설치를 원하면 저장소를 받아 `uv sync --locked`(Python 3.13)를 실행한다. 가상 환경의 `python -m aseprite_mcp`를 각 도구의 `mcp add`로 등록하고, 환경 변수 `ASEPRITE_PATH`에 실행 파일 경로를, `PYTHONPATH`에 저장소 폴더를 넣는다.
