# Must Have Love ASCII

## ko
### 출발과 전개
2026-11-15 초기 구현은 세로형 음악 영상의 하늘, 트리, 한글 문자와 소스 패널을 Python으로 결합했다 [E01]. 이후 선물, 종, 눈, 폭죽과 타임라인을 도입해 장면을 재구성했다 [E02]. 이는 코드 기반 시각 설계에 관한 기록이며 개인별 기여는 확정하지 않는다.
### 픽셀에서 문자로
2026-11-27 FloatFrame의 별도 도형 커버리지 버퍼를 glyph_field로 해석하고 하늘까지 문자 셀로 샘플링하도록 변경했다. 이후 블룸과 톤매핑을 합성한다. 5° 수평 전단은 글리프 이미지에 적용되며 기준선 회전이나 TTF 수정이 아니다. 차콜 코드 패널은 장면 시각과 소스 위치를 연결하지만 실행 추적기는 아니다 [E03].
### 글꼴과 재현성
공식 조선굴림체를 오프라인 패키지에 동봉하고 이후 fonts 디렉터리로 이동했다. 명시적인 글꼴 선택을 가사와 크레디트에 전달하며 고정폭 격자 글꼴과 분리한다 [E04] [E05]. 현재 Python 의존성은 하한만 고정한다. 같은 픽셀을 재현하려면 글꼴, FreeType/Pillow/NumPy, 시드, 해상도와 프레임 시간을 함께 고정해야 한다 [E06].
### 증거와 권리
기존 릴리스는 40초 무음 1080×1920, 30 fps 영상으로 기록되어 있다. 릴리스 메타데이터의 SHA-256은 과거 개발기의 값과 일치하지만 이번에는 바이너리를 다시 다운로드하거나 프레임을 비교하지 못했다 [E07]. 코드 MIT와 조선굴림체 별도 고지를 구분한다. 기존 문서는 가사 권리를 원 권리자에게 귀속시키고 원곡 음원을 포함하지 않는다고 설명한다. 무음 영상이라도 가사 및 다른 자산의 이용 허락까지 입증하지는 못한다 [E06] [E08].
### 판단과 남은 검증
실제 원본 코드 및 대표 diff는 문자 합성 구조와 오프라인 글꼴 결정을 뒷받침한다. 전체 parent별 의미 검토, 원본 영상 재현, 자산 실물 및 외부 권리 조건 확인은 미완료다. 2026-11-28 제작 프롬프트가 문자 방식과 녹음 싱크 검증을 구별하도록 개정된 점은 검수 기준을 구체화한 사례다 [E09]. 이 기록은 공개 원본의 기술적 사실과 과거 시험 주장, 이번 미검증 범위를 구분한다.

## en
### Origin and evolution
The initial implementation on 2026-11-15 combined a vertical music video's sky, tree, Korean glyphs and source panel in Python [E01]. Later changes reworked the scenes with presents, bells, snow, fireworks and a timeline [E02]. This is evidence of code-based visual design, not proof of individual contributions.
### From pixels to glyphs
On 2026-11-27 the implementation routed shape coverage through a separate FloatFrame buffer and glyph_field, and sampled the sky into character cells. Bloom and tone mapping followed. A 5° horizontal shear affects the glyph image, not baseline rotation or TTF modification. The charcoal source panel connects scene time with source locations, but is not an execution tracer [E03].
### Fonts and reproducibility
The publisher's ChosunGu font was bundled for offline packaging and later moved to the fonts directory. An explicit display face is shared by lyrics and credits, independently of the monospaced grid font [E04] [E05]. Current Python dependencies specify minimum versions only. Pixel reproduction also requires matching fonts, FreeType/Pillow/NumPy, seed, resolution and frame time [E06].
### Evidence and rights
The existing release is documented as a silent 40-second, 1080×1920 video at 30 fps. Its metadata SHA-256 agrees with the earlier devlog, but this review has not downloaded the binary again or compared frames [E07]. Distinguish MIT code from the separate ChosunGu notice. Existing documentation attributes lyric rights to their holders and states that the original recording is not included. Silence does not itself establish permission for lyrics or other assets [E06] [E08].
### Decisions and remaining verification
Actual source and selected diffs support the glyph-compositing architecture and offline font decision. Full parent-by-parent semantic review, original video reproduction, physical asset inspection and external rights verification remain incomplete. The production prompt revision on 2026-11-28 distinguishes character rendering from recording-sync verification, making acceptance criteria more concrete [E09]. This record distinguishes public source facts, historical test claims and currently unverified scope.

## ja
### 出発点と展開
2026-11-15 の初期実装は縦型音楽映像の空、ツリー、韓国語の文字、ソースパネルを Python で結合した [E01]。その後、プレゼント、ベル、雪、花火とタイムラインにより場面を再構成した [E02]。これはコードによる視覚設計の記録であり、個人別の貢献を確定するものではない。
### ピクセルから文字へ
2026-11-27 に FloatFrame の独立した図形カバレッジバッファを glyph_field で解釈し、空も文字セルにサンプリングするよう変更した。その後ブルームとトーンマッピングを合成する。5° の水平シアーはグリフ画像に適用し、ベースラインの回転や TTF の変更ではない。チャコール色のソースパネルは場面の時刻とソース位置を結ぶが、実行トレーサーではない [E03]。
### フォントと再現性
公式の ChosunGu をオフラインパッケージに同梱し、後に fonts ディレクトリへ移動した。明示的に選択した表示フォントを歌詞とクレジットで共有し、等幅グリッドのフォントとは分離する [E04] [E05]。現在の Python 依存関係は最低バージョンのみ指定する。ピクセル再現にはフォント、FreeType/Pillow/NumPy、シード、解像度、フレーム時刻も一致させる必要がある [E06]。
### 根拠と権利
既存リリースは無音の 40 秒、1080×1920、30 fps の映像として記録されている。メタデータの SHA-256 は過去の開発記録と一致するが、今回バイナリの再取得やフレーム比較は行えていない [E07]。コードの MIT と ChosunGu の別個の告知を区別する。既存文書は歌詞の権利を権利者に帰属させ、原曲音源を含まないと説明する。無音であっても歌詞や他の素材の利用許諾は立証されない [E06] [E08]。
### 判断と残る検証
実際のソースと代表的な差分は文字合成構造とオフラインフォントの判断を裏付ける。全親コミットの意味的検討、原映像の再現、素材の実物および外部の権利条件の確認は未完了である。2026-11-28 の制作プロンプト改訂は文字描画と録音同期の検証を区別し、受入基準を具体化した [E09]。本記録は公開ソースの事実、過去の試験報告、今回未検証の範囲を区別する。

## evidence
- [E01](https://github.com/hslcrb/must-have-love-ascii/commit/0f0a8d759f37820ad3a36633eec9c8e0899f5f51)
- [E02](https://github.com/hslcrb/must-have-love-ascii/commit/3a380ba922e9baba9d5f6837499dcd7efdd40387)
- [E03](https://github.com/hslcrb/must-have-love-ascii/commit/c2feaacbbcbb0871f270e8c25068bbde284ecbe5)
- [E04](https://github.com/hslcrb/must-have-love-ascii/commit/fd582641b7d5588325a979f540462ef2b1bff48b)
- [E05](https://github.com/hslcrb/must-have-love-ascii/commit/b4d38c5cb0a2186dc12b25b86cfe9e4dddd37927)
- [E06](https://github.com/hslcrb/must-have-love-ascii/tree/6ee2326dced8f3c920d65edd45dd4cfc483d9d9c)
- [E07](https://github.com/hslcrb/must-have-love-ascii/releases/tag/v1.0.0)
- [E08](https://github.com/hslcrb/must-have-love-ascii/blob/6ee2326dced8f3c920d65edd45dd4cfc483d9d9c/src/must_have_love_ascii/fonts/CHOSUNGU-NOTICE.md)
- [E09](https://github.com/hslcrb/must-have-love-ascii/commit/6ee2326dced8f3c920d65edd45dd4cfc483d9d9c)
