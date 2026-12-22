# 어젯밤의 다리 — 챕터 1

1인칭 저해상도 공포게임. 제작 중.

[고도 4.7](https://godotengine.org)로 `project.godot`을 열고 F5. 윈도우라면 `godot_path.txt`에 고도 실행 파일 경로를 적고 `play.bat`을 실행해도 된다.

> 갑작스러운 큰 소리, 깜빡이는 화면, 유혈 묘사가 있습니다.

| 바꾸고 싶은 것 | 파일 |
|---|---|
| 대사, 진행 순서, 귀신 속도 | `scripts/game.gd` |
| 방 배치, 소품, 조명 | `scripts/level.gd` (`LAYOUT`, `_props`, `_lights`) |
| 귀신 움직임 | `scripts/ghost.gd` |
| 걷기·달리기, 손전등 | `scripts/player.gd` |
| 픽셀 크기 | `scripts/game.gd`의 `ROWS` |
| 모델, 텍스처 | `blender/build_assets.py` |
| 귀신 | `blender/build_wraith.py` |
| 손글씨 | `blender/build_letters.py` |
| 효과음 | `blender/build_audio.py`, `blender/build_audio2.py` |

모델 스크립트는 `blender -b --factory-startup -P blender/build_assets.py`처럼 실행한다. `.blend` 파일도 같이 만들어지며 저장소에는 올리지 않는다.
다시 실행하면 직접 고친 `.blend`와 GLB를 덮어쓴다.

자동 플레이 검사: `tests/run_all.sh <고도 콘솔 실행파일> <로그 폴더>`
