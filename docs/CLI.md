# CLI 사용 안내

저장소를 내려받은 뒤 그 폴더에서 실행합니다. Python 3.10 이상이 필요합니다. 설치와 첫 실행은 [README의 빠른 시작](../README.md#빠른-시작)을 참고하세요. 아래 명령에서 `python3` 대신 Windows의 `py -3`을 써도 됩니다.

## 폰트 바꾸기

1. `python3 main.py --list-fonts`를 실행해 `fonts:` 뒤에 표시되는 폴더를 확인합니다. 소스 checkout에서는 [`src/must_have_love_ascii/fonts/`](../src/must_have_love_ascii/fonts/)입니다. 이전 `assets/fonts/`는 안내만 남아 있고, 더 이상 읽지 않습니다.
2. 한글 글리프가 있는 `.ttf`, `.otf`, `.ttc` 파일을 표시된 폴더 바로 아래에 복사합니다. 하위 폴더나 바깥을 가리키는 심볼릭 링크는 사용할 수 없습니다. `My Korean Font.ttc`는 예시이므로 실제 파일명으로 바꾸고, 공백이 있는 이름은 따옴표로 감쌉니다.
3. 먼저 한 장을 확인하고 마음에 들면 영상으로 뽑습니다.

```bash
python3 main.py --list-fonts
python3 main.py --font ChosunGu.TTF --still 15.2 --out output/chosungu.png
python3 main.py --font "My Korean Font.ttc" --still 15.2 --out output/lyrics-preview.png
python3 main.py --font "My Korean Font.ttc" --mute --out output/custom-silent.mp4
```

별도로 재정의하지 않으면 동봉된 조선굴림체 원본을 사용합니다. 예전 스크립트의 `CHOSUNGU_PATH`도 같은 폴더의 파일만 사용할 수 있으며, `--font`가 우선합니다. `--fetch-fonts`는 호환용으로 원본의 위치만 출력하고 다운로드하지 않습니다.

가사, 간주 타이틀, 크레디트에만 선택한 폰트를 씁니다. 각 줄의 글리프 이미지에 기존 **5° 오른쪽 기울임**을 적용하면서 기준선은 수평으로 유지합니다. 원본 폰트 파일, 배경 ASCII 격자, 하단 코드 패널의 고정폭 글꼴은 바꾸지 않습니다. 사용자 폰트는 Git과 설치 패키지에 포함되지 않습니다. 조선굴림체의 출처와 조건은 [배포 고지](../src/must_have_love_ascii/fonts/CHOSUNGU-NOTICE.md)에 있습니다.

## 스틸과 영상 만들기

```bash
# 영상 15.2초의 PNG 한 장 (출력 이름은 .png)
python3 main.py --still 15.2 --out output/lyrics.png

# CLI에 정의된 여섯 장의 PNG
python3 main.py --stills output/stills

# 1.5초 구간, 8 fps, 무음: 전체 인코딩 전 빠른 확인
python3 main.py --start 14.75 --end 16.25 --fps 8 --mute --out output/quick-preview.mp4

# 40초 전체, 1080×1920, 30 fps, 오디오 트랙 없음
python3 main.py --mute --out output/must-have-love-silent.mp4

# 직접 제공한 음원의 1:46 지점부터
python3 main.py --audio "my-song.mp3" --audio-start 106 --out output/with-audio.mp4
```

`--still`, `--start`, `--end`는 **영상** 시각(초)입니다. `--audio-start`는 **음원**에서 영상 0초에 대응할 시각입니다. 40초 편집본은 음원 시작점이 이미 1:46이면 오프셋을 생략합니다. 무음이 목적이면 꼭 `--mute`를 넣으세요. 기본 실행에서 `--audio`까지 생략하면 내장 합성음이 붙습니다.

`--stills`의 고정 시각은 2.0 / 9.2 / 14.6 / 20.5 / 27.0 / 39.2초입니다. README의 전시용 WebP는 따로 고른 3.5 / 9.0 / 15.2 / 20.5 / 27.5 / 35.4초이므로 같은 컷이 필요하면 `--still`에 해당 시각을 직접 지정하세요.

## 전체 옵션

```bash
python3 main.py --help
```

| 옵션 | 동작과 기본값 |
| --- | --- |
| `--help` | CLI 도움말 |
| `--list-fonts` | 선택할 수 있는 파일명과 폴더 위치만 출력 |
| `--font FILE` | 표시용 글꼴 선택. 기본값: `ChosunGu.TTF` |
| `--fetch-fonts` | 구버전 호환용. 번들 위치만 출력 |
| `--still SEC` | 영상 시각 SEC의 단일 PNG 저장 |
| `--stills DIR` | 내장 기준 시각의 PNG 여섯 장을 DIR에 저장 |
| `--out PATH` | 영상 기본값: `output/must_have_love_ascii_1080x1920.mp4`. `--still`에서 `.png`를 지정하지 않으면 `output/still.png` |
| `--mute` | 오디오 트랙 제거. `--audio`보다 우선 |
| `--audio FILE` | 사용자 MP3/M4A/WAV. 무음 옵션이 없고 생략하면 내장 합성음 |
| `--audio-start SEC` | 음원 오프셋, 기본 0초. 구간 렌더에서는 영상의 `--start` 시간만큼 추가 이동 |
| `--fps N` / `--duration SEC` | 기본 30 fps / 40초. 원래 연출을 짧게 잘라 볼 때는 구간 옵션을 권장 |
| `--start SEC` / `--end SEC` | 영상 출력 구간. 기본 0초부터 `--duration`까지 |
| `--lyrics PATH` | 사용자 가사 파일. 기본 `lyrics/must_have_love.txt` |
| `--seed N` | 배치용 시드, 기본 11 |
| `--exposure N` / `--bloom N` | 전체 밝기 1.16 / 번짐 강도 1.0 |
| `--handle TEXT` | 무대 배지 아래 표기, 기본 `@the_yunseul.kr · Rheehose` |
| `--no-ui` | 텔레메트리 및 크레디트 숨기기. 하단 코드 패널은 유지 |
| `--quiet` | 프레임 진행 표시 생략. 시작과 결과 메시지는 출력 |

## 오류가 날 때

- **`Font error`**: `--list-fonts`의 파일명과 대소문자를 확인하세요. 확장자만 맞고 실제 폰트가 아니거나 파일이 손상된 경우도 선택 시 오류로 끝납니다. 다른 얼굴로 저절로 바뀌지 않습니다. 목록은 열 수 있는지나 한글 지원 여부까지 검사하지 않으므로 15.2초 스틸로 한글을 확인하세요.
- **조선굴림체가 목록에 없음**: 최신 소스 또는 패키지를 다시 설치해 동봉 파일을 복구하세요. 새로 다운로드하라는 옵션은 없습니다. 이전 `CHOSUNGU_PATH`가 다른 폴더를 가리키면 지우거나 올바른 파일명을 `--font`로 명시하세요.
- **설치 명령이 다름**: `python3 -m pip install -e .`로 설치한 경우 같은 저장소에서 `must-have-love`를 `python3 main.py` 대신 쓸 수 있습니다. 일반 휠 설치는 폰트는 포함하지만 저장소의 기본 가사 파일은 포함하지 않으므로, 작품을 그대로 재현하려면 소스 checkout에서 실행하세요.
- **FFmpeg를 찾지 못함**: 프로젝트 의존성의 `imageio-ffmpeg`가 제공하는 바이너리를 사용하거나, 환경 변수 `FFMPEG`에 실행 파일 경로를 지정하세요.

내부 흐름과 화면 비교 결과는 [개발기](DEVLOG.md#글꼴-선택만-바꾸고-그림은-그대로)에 있습니다.
