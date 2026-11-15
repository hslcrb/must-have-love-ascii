# 🎄 must-have-love-ascii

> **ASCII로 그린 겨울 노래**. SG 워너비 & 브라운아이드걸스 〈Must Have Love〉의
> 9:16 세로 영상(1080×1920 · 30 fps · 40초)을 위한 렌더러입니다.
> 별이 반짝이고, 별이 빛줄기를 남기며 떨어지고, 금빛 혜성이 S자를 그리며
> 밝아지다가, 로얄 골드 아스키 트리로 피어나 조선굴림체 가사가 됩니다.
> 화면 아래 판에는 **지금 이 장면을 그리고 있는 진짜 소스 코드**가 흐릅니다.

<p align="center">
  <img src="docs/preview/04_act4_tree_gold.png" width="46%" alt="Act 4, royal gold ASCII tree">
  <img src="docs/preview/05_act5_lyrics.png" width="46%" alt="Act 5, ChosunGu lyrics as ASCII art">
</p>

| | |
|---|---|
| ![](docs/preview/01_act1_sparkles.png) | ![](docs/preview/02_act2_streaks.png) |
| **1/4 STARS**, 네 개의 별 반짝임 | **1/4 STARS**, 빛줄기를 남기며 하강 |
| ![](docs/preview/03_act3_scurve.png) | ![](docs/preview/06_outro_title.png) |
| **2/4 EASE-IN-OUT**, S커브로 밝아지는 빛 | **4/4 MUST HAVE LOVE**, 타이틀 |

영상: `output/must_have_love_ascii_1080x1920.mp4` (직접 렌더, 아래 [빠른 시작](#빠른-시작))

---

## 무엇이 들어 있나

* **다섯 장면과 아웃트로**. 손그림 스케치의 네 장면(별 반짝임, 빛줄기, easeInOut
  S커브, 로얄 골드라이트와 형형색색)을 코드로 옮기고, 그 위에 가사 카드를 얹었습니다.
* **진짜 3D 아스키 트리**. 약 8,700개 글자를 원뿔 표면에 뿌리고, 가지 팔을 밝은
  능선으로 세우고, 보석 오너먼트 120개와 금빛 가랜드 두 줄을 감았습니다. Y축으로
  천천히 회전시키며 원근 투영하고, 그릴 때 위 오른쪽 키 라이트로 명암을 줍니다.
  오른쪽 면은 로얄 골드, 왼쪽 면은 에메랄드로 남습니다.
* **선명한 오각별 토퍼**. 별을 다각형으로 채운 뒤 문자로 다시 샘플링하고, 다섯 꼭짓점이
  살아나도록 흰 테두리를 한 번 더 그립니다. 네 갈래 십자 광채와 후광이 붙습니다.
* **조선굴림체 가사 아스키아트**. 가사를 150 px 안팎으로 크게 식자해 획을 반 셀만큼
  두껍게 만든 뒤, 5×11 px 문자 그리드로 다시 샘플링합니다. 한 줄에 4~6음절, 좌우
  안전 여백 88 px, 어떤 프레임에서도 글자가 화면 끝에 닿지 않습니다.
* **실시간 코드 패널**. `ast`로 이 저장소의 소스를 실제로 파싱해 지금 막의 함수를
  띄우고 실행 중인 줄을 따라 하이라이트합니다. 헤더는
  `must_have_love.py  >>>  compose("Must Have Love")` 형태입니다.
  표시되는 모든 소스 줄은 68자 이내이고, 패널은 가장 긴 줄이 오른쪽 여백 안에서
  끝나도록 글꼴 크기를 스스로 맞춥니다.
* **겨울 캐롤 신스 스코어**. 음원 없이 numpy로 합성한 FM 종소리, 패드, 슬레이벨.
  가사 카드가 바뀌는 박마다 종이 울리도록 스코어도 같은 박자 위에 놓았습니다.

## 장면과 박자

`Must Have Love`는 6/8 박자의 곡이고, 8분음표 150 BPM이면 한 마디가 2.4초입니다.
릴스 권장 구간 1:46~2:26(40초)을 이 영상의 0~40초로 두고, 화면의 모든 전환을
2.4초 마디 위에 맞췄습니다. 영상 시간 `t`는 곡 시간 `1:46 + t`에 해당합니다.

| 영상 | 곡 | 마디 | 장면 | 코드 패널이 보여주는 함수 |
|---|---|---|---|---|
| 0.0-3.0s | 1:46.0-1:49.0 | 0-1 | 네 개의 별 반짝임 | `act1_stars.py`, `draw_act1` → `ray()` |
| 3.0-6.0s | 1:49.0-1:52.0 | 1-2 | 빛줄기를 남기며 하강 | `act2_streaks.py`, `draw_act2` → `fall()` |
| 6.0-11.0s | 1:52.0-1:57.0 | 2-4 | easeInOut S커브, 밝아짐 | `act3_scurve.py`, `draw_act3` → `ease_inout_cubic` |
| 11.0-16.8s | 1:57.0-2:02.8 | 4-7 | 트리 성장, 로얄 골드라이트 | `act4_tree.py`, `draw_tree` → `draw_topper` |
| 16.8-36.0s | 2:02.8-2:22.0 | 7-15 | 조선굴림체 가사 카드 4장 | `act5_lyrics.py`, `draw_block` → `draw_cells` |
| 36.0-40.0s | 2:22.0-2:26.0 | 15-16 | 타이틀과 형형색색 | `must_have_love.py`, `sequence` → `compose()` |

### 가사 카드 타임코드

한 장은 두 줄, 한 줄에 한 마디(2.4초)입니다. 카드는 마디선에서 바뀌고, 줄도 마디선에서
들어옵니다. 트리는 첫 카드 바로 앞 마디에서 만개해, 후렴 첫 소절이 컷 위에 떨어집니다.

| 카드 | 줄 | 영상 | 곡 | 마디 |
|---|---|---|---|---|
| 1 · gold | 함께 있어서 | 16.8s | 2:02.8 | 7 |
| | 행복한 날 | 19.2s | 2:05.2 | 8 |
| 2 · wave | 내 안에 담긴 | 21.6s | 2:07.6 | 9 |
| | 소중한 너 | 24.0s | 2:10.0 | 10 |
| 3 · sparkle | 너와 나 함께 | 26.4s | 2:12.4 | 11 |
| | 라면 언제든 | 28.8s | 2:14.8 | 12 |
| 4 · rainbow | Must Have | 31.2s | 2:17.2 | 13 |
| | Love | 33.6s | 2:19.6 | 14 |

한 줄이 들어오는 데 0.30초, 카드 전체 페이드는 0.22초와 0.35초입니다. 박에 맞춰
빠르게 열리고, 다음 마디가 시작되기 전에 조용히 빠집니다. 첫 줄만 떠 있는 동안에는
블록이 반 줄만큼 내려와 있어서, 화면 가운데가 비어 보이지 않습니다.

## 핵심 기법

**1. 글자를 빛으로 더한다.** 모든 그림은 문자입니다. 글리프는 폰트에서 한 번만
래스터라이즈해 float 마스크로 캐시하고(`engine/image.py`, `GlyphAtlas`), 프레임
버퍼에 `mask × colour × gain`을 가산합니다. 수천 개의 작은 글자가 겹쳐 하나의
발광체가 되는 것이 이 영상의 질감입니다.

**2. 블룸은 렌즈처럼.** 밝은 부분만 문턱값으로 잘라 다운샘플한 뒤 여러 반경으로
블러해 다시 더합니다(`engine/bloom.py`). 클리핑은 마지막 톤매핑(`1 - exp(-x)`)에서
한 번만 일어나므로 하이라이트가 뭉개지지 않습니다.

**3. 3D는 투영만.** 트리는 yaw/pitch 회전 후 원근 나눗셈만 하면 됩니다
(`engine/projection.py`). 깊이를 밝기와 문자 밀도에 반영해 부피가 생깁니다.
표면 법선과 키 라이트의 내적으로 명암을 주기 때문에 회전해도 빛이 고정됩니다.

**4. 가사는 폰트를 다시 문자로.** `ascii_lyrics.py`가 조선굴림체로 식자한 이미지를
셀 단위 평균 잉크로 환산해 문자 램프에 매핑합니다. 얇은 가로획이 점선처럼 보이지
않도록 식자본을 반 셀 두껍게 만든 뒤 샘플링하고, 윤곽 셀은 램프를 한두 단 올립니다.

**5. 코드 패널은 연출이 아니라 사실.** `code_panel.py`의 `SourceIndex`가 실제 파일을
읽고 `ast`로 함수 구간을 찾습니다. 커서는 그 함수 본문을 장면 진행도에 비례해
내려가므로, 화면에 켜진 줄은 정말로 지금 실행 중인 줄입니다.

## 빠른 시작

```bash
git clone https://github.com/hslcrb/must-have-love-ascii.git
cd must-have-love-ascii
pip install -r requirements.txt

# 조선굴림체 내려받기 (최초 1회, 약 5 MB)
python3 main.py --fetch-fonts

python3 main.py                                     # output/..._1080x1920.mp4
python3 main.py --audio ~/Music/MustHaveLove.mp3    # 내가 가진 음원으로
python3 main.py --audio must_have_love.mp3 --audio-start 106  # 1:46부터 40초
python3 main.py --still 16.9 --out card1.png        # 한 장만 미리보기
python3 main.py --stills output/stills              # 6개 키 프레임
```

ffmpeg가 없으면 `pip install imageio-ffmpeg`가 함께 설치한 바이너리를 씁니다
(`FFMPEG=/path/to/ffmpeg`로 직접 지정도 가능).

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
| `--font` | 자동 | 조선굴림체 경로 (없으면 시스템 한글 폰트) |
| `--seed` | `11` | 트리와 별 배치 시드 |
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
├── lyrics/must_have_love.txt      # 가사 카드(파트=효과)
├── tools/refit_source.py          # 패널에 보이는 소스 줄 폭 검사기
├── assets/fonts/                  # ChosunGu.TTF는 여기로(저장소에는 커밋하지 않음)
├── docs/preview/                  # README 미리보기 스틸
└── src/must_have_love_ascii/
    ├── engine/   image.py · bloom.py · projection.py · easing.py
    ├── scenes/   act1_stars.py · act2_streaks.py · act3_scurve.py
    │             act4_tree.py · act5_lyrics.py · sky.py
    ├── ascii_lyrics.py            # 조선굴림체를 문자 그리드로
    ├── code_panel.py              # ast 기반 실시간 소스 뷰어
    ├── audio_synth.py             # 겨울 종소리 스코어 합성
    ├── palette.py · fonts.py · timeline.py · render.py · ui.py
    └── cli.py
```

## 가사 바꾸기

`lyrics/must_have_love.txt`는 아주 단순한 형식입니다.

```
PART gold
함께 있어서
행복한 날
```

`PART` 뒤에 `gold` · `wave` · `sparkle` · `rainbow` 중 하나를 쓰면 그 카드의 색과
움직임이 정해집니다. 카드 수에 맞춰 마디가 자동으로 나뉘고, 여섯 음절을 넘는 줄은
자동으로 접힙니다.

## 소스 줄 폭

패널에 보이는 여섯 파일은 모든 줄이 68칸 이내입니다. 확인은 이렇게 합니다.

```bash
python3 tools/refit_source.py --check
```

넘치는 줄이 있으면 파일 이름과 줄 번호를 출력하고 0이 아닌 코드로 끝납니다.
패널은 그 위에 한 겹 더 안전장치를 두어, 가장 긴 줄이 오른쪽 여백 안에 들어오도록
글꼴 크기를 줄입니다.

## 폰트와 라이선스

* **코드**: [MIT](LICENSE) © 2026 Rheehose.
* **조선굴림체(ChosunGu)**: 지적재산권은 (주)조선일보사에 있습니다. 개인·기업
  누구나 무료로 쓸 수 있고 다른 사람에게 배포할 수 있지만, **수정하거나 팔 수는
  없습니다**. 그래서 이 저장소는 폰트 파일을 커밋하지 않고
  `python3 main.py --fetch-fonts`로 공식 배포처
  ([event.chosun.com](https://event.chosun.com/100/100font.html))에서 받아 쓰게 했습니다.
* **〈Must Have Love〉**: 2006년 SG 워너비 & 브라운아이드걸스. 가사는 팬 메이드
  아스키 트리뷰트용으로 일부 인용했고, 모든 권리는 작사가·가수·레이블에 있습니다.
  음원은 저장소에 포함하지 않습니다(내장 오디오는 이 저장소에서 합성한 별개의 곡).
  다른 가사로 바꾸고 싶으면 위의 `lyrics/` 파일을 고치면 됩니다.

## 렌더 성능

| 항목 | 값 |
|---|---|
| 해상도/프레임 | 1080×1920 · 30 fps · 40초 (1,200 프레임) |
| 1프레임 | 약 0.35-0.50초 (CPU 1코어, 파이썬 + numpy/Pillow) |
| 전체 | 약 8-10분, MP4 약 21 MB (H.264 CRF 18 + AAC 192k) |

만든 사람, **Rheehose** ([@hslcrb](https://github.com/hslcrb))
