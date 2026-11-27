# 🎄 must-have-love-ascii

크리스마스를 앞두고 SG 워너비와 브라운아이드걸스의 〈Must Have Love〉가 생각나서, 글자만으로 겨울 무대를 하나 만들었어요. 선물 뚜껑이 열리고 황금 종이 흔들리면, 아래에서는 그 장면을 그리는 파이썬 코드가 한 줄씩 지나갑니다. 전구처럼 보이는 점도 가까이 보면 글자예요. 😊

**[v1.0.0 무음 MP4 다운로드](https://github.com/hslcrb/must-have-love-ascii/releases/download/v1.0.0/must-have-love-ascii-1080p30-silent.mp4)** · 40초 · 1080×1920 · 30 fps · 오디오 트랙 없음.

코드를 직접 돌려보고 싶다면 [빠른 시작](#빠른-시작)으로 가세요.

## 겨울 무대에서 고른 여섯 컷

| 선물 상자 · 3.50초 | 황금 종 · 9.00초 | 가사 · 15.20초 |
| --- | --- | --- |
| ![뚜껑이 열리는 ASCII 선물 상자와 첫 두 줄](docs/preview/01_gift_boxes.webp) | ![문자로 그려진 흔들리는 황금 종과 지팡이 사탕](docs/preview/02_golden_bells.webp) | ![기울인 조선굴림체와 차콜 코드 패널](docs/preview/03_lyric_card.webp) |
| **로열 골드 트리 · 20.50초** | **간주 타이틀 · 27.50초** | **마지막 후렴 · 35.40초** |
| ![눈 아래 금빛과 에메랄드로 빛나는 문자 트리](docs/preview/04_royal_gold_tree.webp) | ![간주에 등장하는 MUST HAVE LOVE 두 줄 타이틀](docs/preview/05_title_break.webp) | ![마지막 후렴의 영어 가사와 무채색 코드 패널](docs/preview/06_last_couple.webp) |

[개발기](docs/DEVLOG.md) · [6컷 한눈에 보기](docs/preview/character-cut.jpg) · [가사 확대](docs/preview/oblique-glyph-detail.jpg)

---

## 무엇이 들어 있나

* **3D 아스키 선물 상자 일곱 개**. 상자는 진짜 상자입니다. 공간에 여덟 꼭짓점을
  두고 Y축으로 돌리며 조금 위에서 내려다보기 때문에, 회전해도 윗면과 두 옆면이
  함께 보입니다. 각 면과 모서리는 면적과 빛의 세기를 측정한 뒤 ASCII 문자로 찍고, 리본은 윗면과 옆면을 가로질러 감고, 리본이 만나는 자리에 매듭과
  고리가 놓입니다. 곡이 시작하면 뚜껑이 들리고 그 틈에서 빛이 올라옵니다.
* **지팡이 사탕, 황금 종, 눈, 별빛 폭죽**. 사탕은 막대에서 반원으로 말려 올라가고
  빨강과 흰색이 3칸씩 번갈아 칠해집니다. 종은 실루엣(왕관, 몸통, 밝은 입술, 추)을
  ASCII 문자로 채운 뒤 좌우로 흔들며 소리 호를 남깁니다. 눈은
  세 크기로 내리고, 폭죽은 마디마다 보석색으로 터집니다.
* **진짜 3D 아스키 트리**. 약 6,000개 글자를 원뿔 표면에 뿌리고, 가지 팔과 단마다
  밝은 고리를 세우고, 보석 오너먼트 150개와 스스로 숨 쉬는 전구 260개, 금빛
  가랜드 두 줄을 감았습니다. Y축으로 천천히 회전시키며 원근 투영하고, 그릴 때
  위 오른쪽 키 라이트로 명암을 줍니다. 오른쪽 면은 로얄 골드, 왼쪽 면은 에메랄드로
  남습니다.
* **선명한 오각별 토퍼**. 별을 다각형으로 채운 뒤 문자로 다시 샘플링하고, 다섯
  꼭짓점이 살아나도록 문자로 흰 윤곽을 한 번 더 올립니다. 여덟 갈래 광채와 후광이 붙습니다.
* **음원 시각에 맞춘 조선굴림체 가사**. 가사를 150 px 안팎으로 크게 식자해 획을 반
  셀만큼 두껍게 만들고 각 줄을 오른쪽으로 약 5° 기울인 글자꼴로 문자 그리드에 다시 샘플링합니다. 카드는 LRC
  타임코드에서 0.55초 앞서 열리고, 한 줄에 4~9음절, 좌우 안전 여백 84 px,
  어떤 프레임에서도 글자가 화면 끝에 닿지 않습니다.
* **실시간 코드 패널**. `ast`로 이 저장소의 소스를 실제로 파싱해 지금 막의 함수를
  띄우고 장면 진행도에 따라 한 줄씩 하이라이트합니다. 배경은 검정, 현재 줄만 차콜색입니다. 헤더는
  `gifts.py  >>>  open_gifts(ribbon=True)` 형태입니다. 표시되는 모든 소스 줄은
  68자 이내이고, 패널은 가장 긴 줄이 오른쪽 여백 안에서 끝나도록 글꼴 크기를
  스스로 맞춥니다.
* **겨울 캐롤 신스 스코어**. 음원 없이 numpy로 합성한 FM 종소리, 패드, 슬레이벨.
  가사 카드가 바뀌는 자리마다 종이 울리도록 스코어도 같은 시각 위에 놓았습니다.

## 장면과 시각

`Must Have Love`는 6/8 박자의 곡이고, 8분음표 150 BPM이면 한 마디가 2.4초입니다.
릴스 권장 구간 1:46~2:26(40초)을 이 영상의 0~40초로 두었습니다. 영상 시간 `t`는
곡 시간 `1:46 + t`에 해당하고, 화면 오른쪽 위에 그 곡 시각이 함께 뜹니다.

| 영상 | 곡 | 배지 | 장면 | 코드 패널이 보여주는 함수 |
|---|---|---|---|---|
| 0.0-6.6s | 1:46.0-1:52.6 | 1/5 GIFT BOXES | 트리가 자라고 선물 일곱 개의 뚜껑이 열림 | `gifts.py`, `open_gifts` |
| 6.6-13.1s | 1:52.6-1:59.1 | 2/5 GOLDEN BELLS | 종이 걸리고 사탕이 올라오고 폭죽이 터짐 | `bells.py`, `swing_bells` |
| 13.1-19.5s | 1:59.1-2:05.5 | 3/5 ROYAL GOLD | 트리 만개, 보석과 전구가 명멸 | `act5_lyrics.py`, `draw_block` |
| 19.5-22.4s | 2:05.5-2:08.4 | 3/5 ROYAL GOLD | 눈 내리는 트리, 가사 카드 넷째 | `act4_tree.py`, `draw_tree` |
| 22.4-32.8s | 2:08.4-2:18.8 | 4/5 SNOW SHOW | 간주. 카메라가 밀고 들어가고 타이틀이 뜸 | `gifts.py`, `parade_gifts` |
| 32.8-40.0s | 2:18.8-2:26.0 | 5/5 MUST HAVE LOVE | 마지막 후렴, 폭죽과 빛기둥 | `bells.py`, `grand_finale` |

### 가사 타임코드

가사 파일이 곧 타임코드입니다. 아래 시각은 〈Must Have Love〉의 LRC 표기 그대로이고,
렌더러가 1:46을 빼서 영상 시각으로 옮긴 뒤 0.55초 앞당겨 카드를 엽니다. 2:05와
2:18 사이는 보컬이 없는 간주라 카드를 두지 않았고, 그 자리는 선물 클로즈업과
`MUST HAVE` 타이틀이 채웁니다.

| 카드 | 곡 | 영상 | 가사 |
|---|---|---|---|
| 1 · gold | 1:46.51 | 0.0-6.0s | 말을 하지 않아도 / 알 수 있잖아 |
| 2 · wave | 1:52.64 | 6.1-12.5s | 나를 항상 웃게 하는 / 너만 있으면 돼 |
| 3 · sparkle | 1:59.10 | 12.6-18.9s | 내 맘을 다 아나 봐 / 하늘에서도 |
| 4 · rainbow | 2:05.46 | 18.9-21.9s | 세상 가득히 / 눈이 와 |
| 5 · sparkle | 2:18.82 | 32.3-38.1s | Ring the bells / sing the song |
| 6 · gold | 2:23.85 | 38.2-40.0s | This season is / the time for love |

한 줄이 들어오는 데 0.30초, 카드 전체 페이드는 0.22초입니다. 둘째 줄은 첫 줄보다
조금 늦게, 카드 길이의 42퍼센트 지점에서 열려 노래의 두 번째 구절과 만납니다.

## 핵심 기법

**1. 글자를 빛으로 더한다.** 모든 그림은 문자입니다. 글리프는 폰트에서 한 번만
래스터라이즈해 float 마스크로 캐시하고(`engine/image.py`, `GlyphAtlas`), 프레임
버퍼에 `mask × colour × gain`을 가산합니다. 수천 개의 작은 글자가 겹쳐 하나의
발광체가 되는 것이 이 영상의 질감입니다.

**2. 블룸은 렌즈처럼.** 밝은 부분만 문턱값으로 잘라 다운샘플한 뒤 여러 반경으로
블러해 다시 더합니다(`engine/bloom.py`). 클리핑은 마지막 톤매핑(`1 - exp(-x)`)에서
한 번만 일어나므로 하이라이트가 뭉개지지 않습니다.

**3. 3D는 투영만.** 트리는 yaw/pitch 회전 후 원근 나눗셈만 하면 됩니다
(`engine/projection.py`). 상자는 같은 회전을 얕은 원근(깊이에 비례해 화면 y를
조금 내리는 방식)으로 그립니다. 표면 법선과 키 라이트의 내적으로 명암을 주기
때문에 회전해도 빛이 고정됩니다.

**4. 가사는 폰트를 다시 문자로.** `ascii_lyrics.py`가 조선굴림체로 식자한 각 줄을
기준선 고정 5° 기울임으로 처리하고, 셀 단위 평균 잉크로 환산해 문자 램프에 매핑합니다. 얇은 가로획이 점선처럼 보이지
않도록 식자본을 반 셀 두껍게 만든 뒤 샘플링하고, 윤곽 셀은 램프를 한두 단 올립니다.

**5. 상자 한 면은 평행사변형 하나.** 투영이 아핀이라 상자의 각 면은 평행사변형으로
남습니다. 그래서 면 위의 점을 역변환 한 번으로 찾을 수 있고(`gifts.py`,
`_cells_in_quad`), 리본은 같은 면에서 가운데 20퍼센트만 잘라 그립니다.

**6. 코드 패널은 연출이 아니라 사실.** `code_panel.py`의 `SourceIndex`가 실제 파일을
읽고 `ast`로 함수 구간을 찾습니다. 커서는 그 함수 본문을 장면 진행도에 비례해
내려가므로, 장면과 관련된 실제 소스의 해당 줄을 차례로 읽을 수 있습니다. Python 실행 추적은 아닙니다.

## 빠른 시작

조선굴림체 원본 TTF가 함께 들어 있어 폰트를 따로 받을 필요가 없어요. 처음이라면 아래 명령으로 무음 버전부터 만들어 보세요. 영상 한 편을 기다리기 전에 `--still`로 마음에 드는 장면만 먼저 뽑아봐도 좋아요.

```bash
git clone https://github.com/hslcrb/must-have-love-ascii.git
cd must-have-love-ascii
pip install -r requirements.txt

python3 main.py --mute                              # 릴리즈와 같은 무음 출력
python3 main.py                                     # 기본 로컬 출력: 내장 합성음 포함
python3 main.py --audio ~/Music/MustHaveLove.mp3    # 내가 가진 음원으로
python3 main.py --audio must_have_love.mp3 --audio-start 106  # 1:46부터 40초
python3 main.py --still 20.5 --out tree.png         # 한 장만 미리보기
python3 main.py --stills output/stills              # 6개 키 프레임
```

ffmpeg가 없으면 `pip install imageio-ffmpeg`가 함께 설치한 바이너리를 씁니다
(`FFMPEG=/path/to/ffmpeg`로 직접 지정도 가능).

### 다른 글꼴로 한 장 먼저 보기

사용할 한글 폰트 파일(`.ttf`, `.otf`, `.ttc`)을 [프로젝트의 `fonts/` 폴더](src/must_have_love_ascii/fonts/) 바로 아래에 넣으세요. 폴더 바깥 파일은 선택하지 않습니다. 설치형은 첫 명령에 표시되는 설치 폴더를 사용하면 돼요.

```bash
python3 main.py --list-fonts
python3 main.py --font "내글꼴.ttf" --still 15.2 --out lyrics-preview.png
python3 main.py --font "내글꼴.ttf" --mute
```

가사·간주 타이틀·크레디트에 같은 글꼴과 기존 5° 기울임을 씁니다. `--font`를 생략하면 동봉된 조선굴림체가 기본입니다. 이전 `CHOSUNGU_PATH`를 쓸 때도 같은 폴더 안의 파일만 지정할 수 있어요. ASCII 격자와 코드 패널의 고정폭 폰트는 그대로입니다.

## CLI

| 옵션 | 기본값 | 설명 |
|---|---|---|
| `--out` | `output/must_have_love_ascii_1080x1920.mp4` | 출력 경로 (`--still`이면 PNG) |
| `--audio` | (내장 신스) | 사용자 음원 파일. 길이만큼 잘라 페이드 후 결합 |
| `--audio-start` | `0` | 그 음원에서 몇 초부터 쓸지 (1:46은 `106`) |
| `--fps` | `30` | 프레임레이트 |
| `--duration` | `40` | 총 길이(초) |
| `--still SEC` | - | 해당 시각 한 프레임만 렌더 |
| `--stills DIR` | - | 6개 키 프레임을 DIR에 저장 |
| `--lyrics` | `lyrics/must_have_love.txt` | 가사 파일 |
| `--list-fonts` | - | 선택 가능한 폰트 파일명과 폴더 위치 출력 |
| `--font` | 동봉된 조선굴림체 | 같은 폴더 안의 다른 폰트 파일명 |
| `--seed` | `11` | 트리와 선물 배치 시드 |
| `--exposure` | `1.16` | 전체 밝기 |
| `--bloom` | `1.0` | 번짐 강도 |
| `--handle` | `@the_yunseul.kr · Rheehose` | 배지 아래 시그니처 |
| `--no-ui` | - | 텔레메트리 오버레이 끄기 |
| `--start/--end` | - | 구간 렌더 |

## 폴더 구조

```
must-have-love-ascii/
├── main.py                        # CLI 엔트리포인트
├── must_have_love.py              # 작품 정의(막, 색, 시퀀스)
├── lyrics/must_have_love.txt      # 가사 카드 + LRC 타임코드
├── tools/refit_source.py          # 패널에 보이는 소스 줄 폭 검사기
├── assets/fonts/                  # 예전 폴더에서 새 폴더로 이동 안내
├── docs/preview/                  # README 미리보기 스틸
└── src/must_have_love_ascii/
    ├── engine/   image.py · bloom.py · projection.py · easing.py
    ├── scenes/   gifts.py · bells.py · act4_tree.py · act5_lyrics.py
    │             sky.py
    ├── fonts/                     # 공식 원본 ChosunGu.TTF와 별도 배포 고지
    ├── ascii_lyrics.py            # 조선굴림체를 문자 그리드로
    ├── code_panel.py              # ast 기반 실시간 소스 뷰어
    ├── audio_synth.py             # 겨울 종소리 스코어 합성
    ├── palette.py · fonts.py · timeline.py · render.py · ui.py
    └── cli.py
```

## 가사 바꾸기

`lyrics/must_have_love.txt`는 아주 단순한 형식입니다.

```
PART gold 01:46.51 6.2
말을 하지 않아도
알 수 있잖아
```

`PART` 뒤에 `gold` · `wave` · `sparkle` · `rainbow` 중 하나를 쓰면 그 카드의 색과
움직임이 정해집니다. 그다음이 그 줄이 노래에서 시작하는 LRC 시각(`mm:ss.cc`),
마지막이 카드를 띄워 두는 최대 시간(초)입니다. 시각을 지우면 0초부터 이어 붙여
씁니다.

## 소스 줄 폭

패널에 보이는 다섯 파일은 모든 줄이 68칸 이내입니다. 확인은 이렇게 합니다.

```bash
python3 tools/refit_source.py --check
```

넘치는 줄이 있으면 파일 이름과 줄 번호를 출력하고 0이 아닌 코드로 끝납니다.
패널은 그 위에 한 겹 더 안전장치를 두어, 가장 긴 줄이 오른쪽 여백 안에 들어오도록
글꼴 크기를 줄입니다.

## 폰트와 라이선스

* **코드**: [MIT](LICENSE) © 2026 Rheehose.
* **조선굴림체(ChosunGu)**: (주)조선일보사의 공식 원본 TTF를 파일 그대로 동봉했습니다. [조선일보 배포 안내](https://event.chosun.com/100/100font.html)에 따라 무상으로 재배포하며, 코드의 MIT 라이선스는 폰트에 적용되지 않습니다. [출처·배포 고지·SHA-256](src/must_have_love_ascii/fonts/CHOSUNGU-NOTICE.md)을 참고하세요. 5° 기울임은 그려진 이미지에만 적용하고 TTF 파일은 변경하지 않습니다.
* **〈Must Have Love〉**: 2006년 SG 워너비 & 브라운아이드걸스. 후렴 가사는 팬 메이드
  아스키 트리뷰트용으로 인용했고, 모든 권리는 작사가·가수·레이블에 있습니다.
  음원은 저장소에 포함하지 않습니다(내장 오디오는 이 저장소에서 합성한 별개의 곡).
  다른 가사로 바꾸고 싶으면 위의 `lyrics/` 파일을 고치면 됩니다.

## 렌더 성능

| 항목 | 값 |
|---|---|
| 해상도/프레임 | 1080×1920 · 30 fps · 40초 (1,200 프레임) |
| 1프레임 | 약 0.7-0.9초 (CPU 1코어, 파이썬 + numpy/Pillow) |
| 전체 | 약 15분, MP4 약 33 MB (H.264 CRF 18 + AAC 192k) |

눈 내리는 장면이 마음에 들었다면, 이걸로 조금 이른 크리스마스 인사를 대신할게요. 메리 크리스마스! 😄

만든 사람, **Rheehose** ([@hslcrb](https://github.com/hslcrb))
