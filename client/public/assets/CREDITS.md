# 에셋 출처와 라이선스

| 파일 | 출처 | 라이선스 |
|---|---|---|
| `tiles/plaza_tiles.png`, `decor/*.png` | [PixelLab](https://www.pixellab.ai) 로 2026-12-09 생성한 도시 에셋: 보도블록↔차도 타일셋(Wang 16장), 빌딩 외벽 3동, 강남역 출구·가로등·벤치·버스 정류장·가로수 화분·쓰레기통(원본 `tools/third_party/pixellab_city/`)과 표지판(`tools/third_party/pixellab_plaza/`). 횡단보도·중앙선은 차도 타일 위에 코드로 그렸다(`tools/build_pixellab_tiles.py`, 이전 잔디 타일셋은 더 이상 쓰지 않음) | PixelLab 이용약관상 생성물 소유·상업/공개 이용 가능 — 근거는 아래 캐릭터 항목과 같음 |
| `fonts/Galmuri11.woff2` | [갈무리 Galmuri v2.40.4](https://github.com/quiple/galmuri) (Lee Minseo) | SIL OFL 1.1 — 전문 `fonts/OFL.txt` |

광장 타일은 ADR-042부터 Kenney Tiny Town을 쓰지 않는다(원본 폴더 `tools/third_party/kenney_tiny_town/`와 CC0 전문은 보관).

`props/*.png`(날씨 소품 6종·그루터기 받침)는 [PixelLab](https://www.pixellab.ai)으로 2026-12-09에 생성한 16x16 오브젝트(Pro Flash, Tier 1 구독 계정 = 프로젝트 소유자 계정)다. 원본은 `tools/third_party/pixellab_props/`, 약관 근거는 아래 캐릭터 항목과 같다.

## 캐릭터 `characters/{m,f}_{0..7}.png` (ADR-040)

- **출처:** [PixelLab](https://www.pixellab.ai) 으로 2026-12-09에 생성한 치비 캐릭터 남·여 2종(각 4방향 + 걷기 6프레임, 무료 체험 계정 = 프로젝트 소유자 계정). 원본은 `tools/third_party/pixellab_chibi24/`(남), `tools/third_party/pixellab_chibi24_female/`(여). `tools/build_character_pixellab.py`가 16x32로 잘라 시트로 조립하고 재킷·바지·머리 색만 바꿔 8색을 만든다(재현 가능).
- **앉은 자세 `characters/{m,f}_{0..7}_sit.png` (ADR-048):** 같은 PixelLab 계정에서 2026-12-09에 `animate-character`로 만든 남·여 앉는 동작의 마지막 프레임 1장씩(원본 `tools/third_party/pixellab_sit/`, Tier 1 구독 계정 = 프로젝트 소유자 계정)을 `build_character_pixellab.py`가 잘라 8색으로 재채색한 것이다. 약관 근거는 아래와 같다.
- **근거(PixelLab 이용약관, https://www.pixellab.ai/termsofservice, 최종 수정 2026-10-30 판):** 사용자가 생성물의 소유권을 가지며(§1.3, §3.3), 상업·비상업 용도로 제한 없이 사용·수정·배포할 수 있다(§1.3, §3.3). 출처 표기 의무는 없다. 약관은 무료 체험/유료 구독자를 구분하지 않는다. 제한: 생성물로 다른 AI 모델을 학습시키는 것 금지(§1.2, §3.3), 프로그램 호출은 공식 API로만(§2.2).
- **확인하지 못한 점:** §4.1이 Open RAIL-M 라이선스를 인용한다(전문 미확인). 요금제 페이지에 무료 체험 생성물의 별도 조건이 있는지는 확인하지 않았다. 약관 본문상 무료 체험이라고 공개 이용이 막히지는 않는다.
