# 🎄 must-have-love-ascii

> **ASCII로 그린 겨울 노래** — SG 워너비 & 브라운아이드걸스 〈Must Have Love〉를
> 9:16 세로 영상(1080×1920 · 30 fps)으로 그려내는 렌더러.
> 별이 반짝이고, 별이 떨어지고, 빛이 S자를 그리며 밝아지고,
> 그 빛이 아스키 크리스마스 트리로 피어나 조선굴림체 가사가 됩니다.
> 영상 아래 판에는 **지금 이 장면을 그리고 있는 진짜 소스 코드**가 흐릅니다.

<p align="center">
  <img src="docs/preview/04_act4_royal_gold.png" width="46%" alt="Act 4 — royal gold ASCII tree">
  <img src="docs/preview/05_act5_lyrics.png" width="46%" alt="Act 5 — ChosunGu lyrics as ASCII art">
</p>

| | |
|---|---|
| ![](docs/preview/01_act1_sparkles.png) | ![](docs/preview/02_act2_streaks.png) |
| **1/4 STARS** — 네 개의 별 반짝임 | **1/4 STARS** — 빛줄기를 남기며 하강 |
| ![](docs/preview/03_act3_scurve.png) | ![](docs/preview/06_outro_title.png) |
| **2/4 EASE-IN-OUT** — S커브로 밝아지는 빛 | **4/4 MUST HAVE LOVE** — 타이틀 |

영상: `output/must_have_love_ascii_1080x1920.mp4` (직접 렌더 — 아래 [빠른 시작](#빠른-시작))

---

## 무엇이 들어 있나

* **4막 + 아웃트로 스토리보드** — 손그림 스케치의 네 장면(별 반짝임 → 빛줄기 하강 →
  easeInOut S커브 → 로얄 골드라이트·형형색색·가사)을 그대로 코드로 옮겼습니다.
* **진짜 3D 아스키 트리** — 약 5,800개 글자를 원뿔 표면에 균등 샘플링하고, Y축으로
  천천히 회전시키며 원근 투영합니다. 바늘에는 금색·은색·청록 빛 패치가 섞이고,
  오너먼트 64개, 나선 가랜드, 다섯 갈래 별(서로 90°로 교차시켜 회전 중에도 형태 유지).
* **조선굴림체(ChosunGu) 가사 아스키아트** — 가사를 조선굴림체로 크게 식자한 뒤
  촘촘한 문자 그리드(6×12 px)로 다시 샘플링해, 획의 밀도를 ASCII 문자로 바꿉니다.
  파트마다 효과가 다릅니다: 골드 글리터 · 웨이브 · 스파클 · 레인보우 시프트.
* **실시간 코드 패널** — `ast`로 이 저장소의 소스 파일을 실제로 파싱해서, 현재 막의
  함수를 화면에 띄우고 **실행 중인 줄**을 따라 하이라이트합니다. 헤더는
  `must_have_love.py  >>>  royal_gold_bloom(gold=1.0)` 형태(4번째 레퍼런스 문법).
* **스테이지 배지** — 좌상단 `1/4 STARS` → `2/4 EASE-IN-OUT` → `3/4 ROYAL GOLD`
  → `4/4 MUST HAVE LOVE`, 시그니처와 실시간 텔레메트리(rotation·letters·lights), 타이머.
* **겨울 캐롤 신스 스코어** — 음원 파일 없이 numpy로 합성한 FM 종소리·패드·슬레이벨.
  원하는 음원이 있으면 `--audio`로 넣으면 그대로 싱크·결합됩니다.

## 4막 구성

| 시각 | 막 | 화면 | 코드 패널이 보여주는 함수 |
|---|---|---|---|
| 0.0–3.0s | 1/4 STARS | 네 개의 별 반짝임 (십자 광선) | `scenes/act1_stars.py` · `draw_act1` → `star_twinkle()` |
| 3.0–6.0s | 1/4 STARS | 빛줄기를 남기며 하강 (가속 낙하) | `scenes/act2_streaks.py` · `draw_act2` → `star_fall(gravity=True)` |
| 6.0–11.0s | 2/4 EASE-IN-OUT | S자 궤적, easeInOut으로 점점 밝아짐 | `scenes/act3_scurve.py` · `draw_act3` → `ease_inout_ribbon(...)` |
| 11.0–19.0s | 3/4 ROYAL GOLD | 트리 성장 → 흐려짐 → 로얄 골드라이트 + 형형색색 | `scenes/act4_tree.py` · `draw_tree` → `royal_gold_bloom(gold=1.0)` |
| 19.0–36.6s | 4/4 MUST HAVE LOVE | 조선굴림체 가사 아스키아트 4장 | `scenes/act5_lyrics.py` · `draw_block` → `render_ascii_lyrics("Must Have Love")` |
| 36.6–40.0s | 4/4 MUST HAVE LOVE | 아스키 타이틀 + 페이드 | `must_have_love.py` · `sequence` → `compose("Must Have Love")` |

## 핵심 기법

**1. 글자를 빛으로 더한다.** 모든 그림은 문자입니다. 글리프는 폰트에서 한 번만
래스터라이즈해 float 마스크로 캐시하고(`engine/image.py` · `GlyphAtlas`),
프레임 버퍼에 `mask × colour × gain`을 **가산**합니다. 수천 개의 작은 글자가
겹쳐 하나의 발광체가 되는 것이 이 영상의 질감입니다.

**2. 블룸은 렌즈처럼.** 밝은 부분만 문턱값으로 잘라 다운샘플한 뒤 여러 반경으로
블러해 다시 더합니다(`engine/bloom.py`). 클리핑은 마지막 톤매핑
(`1 - exp(-x)`)에서 한 번만 일어나므로 하이라이트가 뭉개지지 않습니다.

**3. 3D는 투영만.** 트리는 yaw/pitch 회전 후 원근 나눗셈만 하면 됩니다
(`engine/projection.py`). 깊이(near)를 밝기와 문자 밀도에 반영해 부피가 생깁니다.

**4. 가사는 폰트를 다시 문자로.** `ascii_lyrics.py`는 조선굴림체로 식자한 이미지를
그리드 셀 단위 평균 잉크로 환산해 문자 램프에 매핑합니다. 셀이 촘촘할수록
한글 획이 살아납니다(56 px 글자 ≈ 7셀, 84 px 글자 ≈ 11셀).

**5. 코드 패널은 연출이 아니라 사실.** `code_panel.py`의 `SourceIndex`가 실제 파일을
읽고 `ast`로 함수 구간을 찾습니다. 커서는 그 함수 본문을 장면 진행도에 비례해
내려가므로, 화면에 켜진 줄은 정말로 지금 실행 중인 줄입니다.

## 빠른 시작

```bash
git clone https://github.com/hslcrb/must-have-love-ascii.git
cd must-have-love-ascii
pip install -r requirements.txt

# 조선굴림체 내려받기 (최초 1회, 약 5 MB)
python3 -m must_have_love_ascii.fonts --fetch

python3 main.py                       # output/must_have_love_ascii_1080x1920.mp4
python3 main.py --audio ~/Music/MustHaveLove.mp3   # 내가 가진 음원으로
python3 main.py --still 17 --out tree.png          # 한 장만 미리보기
python3 main.py --stills output/stills             # 6개 키 프레임
```

ffmpeg가 없으면 `pip install imageio-ffmpeg`가 함께 설치한 바이너리를 씁니다
(`FFMPEG=/path/to/ffmpeg`로 직접 지정도 가능).

## CLI

| 옵션 | 기본값 | 설명 |
|---|---|---|
| `--out` | `output/must_have_love_ascii_1080x1920.mp4` | 출력 경로 (`--still`이면 PNG) |
| `--audio` | (내장 신스) | 사용자 음원 파일. 길이만큼 잘라 페이드 후 결합 |
| `--fps` | `30` | 프레임레이트 |
| `--duration` | `40` | 총 길이(초) |
| `--still SEC` | – | 해당 시각 한 프레임만 렌더 |
| `--stills DIR` | – | 6개 키 프레임을 DIR에 저장 |
| `--lyrics` | `lyrics/must_have_love.txt` | 가사 파일 |
| `--font` | 자동 | 조선굴림체 경로 (없으면 시스템 한글 폰트) |
| `--seed` | `11` | 트리·별 배치 시드 |
| `--exposure` | `1.16` | 전체 밝기 |
| `--bloom` | `1.0` | 번짐 강도 |
| `--handle` | `@the_yunseul.kr · Rheehose` | 배지 아래 시그니처 |
| `--no-ui` | – | 텔레메트리 오버레이 끄기 |
| `--start/--end` | – | 구간 렌더 |

## 폴더 구조

```
must-have-love-ascii/
├── main.py                        # CLI 엔트리포인트
├── must_have_love.py              # 작품 정의(막·색·시퀀스)
├── lyrics/must_have_love.txt      # 가사 카드(파트=효과)
├── assets/fonts/                  # ChosunGu.TTF는 여기로(저장소에는 커밋하지 않음)
├── docs/preview/                  # README 미리보기 스틸
└── src/must_have_love_ascii/
    ├── engine/   image.py · bloom.py · projection.py · easing.py
    ├── scenes/   act1_stars.py · act2_streaks.py · act3_scurve.py
    │             act4_tree.py · act5_lyrics.py · sky.py
    ├── ascii_lyrics.py            # 조선굴림체 → 문자 그리드
    ├── code_panel.py              # ast 기반 실시간 소스 뷰어
    ├── audio_synth.py             # 겨울 종소리 스코어 합성
    ├── palette.py · fonts.py · timeline.py · render.py · ui.py
    └── cli.py
```

## 가사 바꾸기

`lyrics/must_have_love.txt`는 아주 단순한 형식입니다.

```
PART gold
함께 있단 이유로 행복했었던
우리들의 겨울날의 소중한 기억들
```

`PART` 뒤에 `gold` · `wave` · `sparkle` · `rainbow` 중 하나를 쓰면 그 카드의
애니메이션이 정해지고, 카드 수에 맞춰 시간이 자동으로 나뉩니다.

## 폰트와 라이선스

* **코드**: [MIT](LICENSE) © 2026 Rheehose.
* **조선굴림체(ChosunGu)**: 지적재산권은 (주)조선일보사에 있습니다. 개인·기업
  누구나 무료로 쓸 수 있고 다른 사람에게 배포할 수 있지만, **수정하거나 팔 수는
  없습니다**. 그래서 이 저장소는 폰트 파일을 커밋하지 않고
  `python3 -m must_have_love_ascii.fonts --fetch`로 공식 배포처
  ([event.chosun.com](https://event.chosun.com/100/100font.html))에서 받아 쓰게 했습니다.
* **〈Must Have Love〉**: 2006년 SG 워너비 & 브라운아이드걸스. 가사는 팬 메이드
  아스키 트리뷰트용으로 일부 인용했고, 모든 권리는 작사가·가수·레이블에 있습니다.
  음원은 저장소에 포함하지 않습니다(내장 오디오는 이 저장소에서 합성한 별개의 곡).
  다른 가사로 바꾸고 싶으면 위의 `lyrics/` 파일을 고치면 됩니다.

## 렌더 성능

| 항목 | 값 |
|---|---|
| 해상도/프레임 | 1080×1920 · 30 fps · 40 s (1,200 프레임) |
| 1프레임 | 약 0.35–0.45 s (CPU 1코어, 파이썬 + numpy/Pillow) |
| 전체 | 약 8–10분, MP4 약 31 MB (H.264 CRF 18 + AAC 192k) |

만든 사람 — **Rheehose** ([@hslcrb](https://github.com/hslcrb))
