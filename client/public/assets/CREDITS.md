# 에셋 출처와 라이선스

| 파일 | 출처 | 라이선스 |
|---|---|---|
| `tiles/placeholder_tiles.png` | [Kenney "Tiny Town" 1.1](https://kenney.nl/assets/tiny-town) (www.kenney.nl) 의 `tilemap_packed.png` 에서 타일 6종(잔디 0, 돌판 109, 수풀 5, 작은 나무 28, 표지판 83)을 골라 `tools/build_cc0_tiles.py` 로 조립(바닥(돌판)·잔디·수풀·작은 나무·표지판) | CC0 1.0 — 전문 `tools/third_party/kenney_tiny_town/License.txt` |
| `fonts/Galmuri11.woff2` | [갈무리 Galmuri v2.40.4](https://github.com/quiple/galmuri) (Lee Minseo) | SIL OFL 1.1 — 전문 `fonts/OFL.txt` |

`props/*.png`(날씨 소품 6종·받침)는 Kenney 에셋을 복사하지 않고 직접 그린 자체 제작 도트(`tools/build_props_tinytown.py`, 색만 Tiny Town 팔레트 참고)다.

## 캐릭터 `characters/{m,f}_{0..7}.png` (ADR-040)

- **출처:** [PixelLab](https://www.pixellab.ai) 으로 2026-12-09에 생성한 치비 캐릭터 남·여 2종(각 4방향 + 걷기 6프레임, 무료 체험 계정 = 프로젝트 소유자 계정). 원본은 `tools/third_party/pixellab_chibi24/`(남), `tools/third_party/pixellab_chibi24_female/`(여). `tools/build_character_pixellab.py`가 16x32로 잘라 시트로 조립하고 재킷·바지·머리 색만 바꿔 8색을 만든다(재현 가능).
- **근거(PixelLab 이용약관, https://www.pixellab.ai/termsofservice, 최종 수정 2026-10-30 판):** 사용자가 생성물의 소유권을 가지며(§1.3, §3.3), 상업·비상업 용도로 제한 없이 사용·수정·배포할 수 있다(§1.3, §3.3). 출처 표기 의무는 없다. 약관은 무료 체험/유료 구독자를 구분하지 않는다. 제한: 생성물로 다른 AI 모델을 학습시키는 것 금지(§1.2, §3.3), 프로그램 호출은 공식 API로만(§2.2).
- **확인하지 못한 점:** §4.1이 Open RAIL-M 라이선스를 인용한다(전문 미확인). 요금제 페이지에 무료 체험 생성물의 별도 조건이 있는지는 확인하지 않았다. 약관 본문상 무료 체험이라고 공개 이용이 막히지는 않는다.
