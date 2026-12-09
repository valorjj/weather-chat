# 에셋 출처와 라이선스

| 파일 | 출처 | 라이선스 |
|---|---|---|
| `tiles/placeholder_tiles.png` | [Kenney "Tiny Town" 1.1](https://kenney.nl/assets/tiny-town) (www.kenney.nl) 의 `tilemap_packed.png` 에서 타일 6종(잔디 0, 돌판 109, 수풀 5, 작은 나무 28, 표지판 83)을 골라 `tools/build_cc0_tiles.py` 로 조립(바닥(돌판)·잔디·수풀·작은 나무·표지판) | CC0 1.0 — 전문 `tools/third_party/kenney_tiny_town/License.txt` |
| `fonts/Galmuri11.woff2` | [갈무리 Galmuri v2.40.4](https://github.com/quiple/galmuri) (Lee Minseo) | SIL OFL 1.1 — 전문 `fonts/OFL.txt` |

`props/*.png`(날씨 소품 6종·받침)는 Kenney 에셋을 복사하지 않고 직접 그린 자체 제작 도트(`tools/build_props_tinytown.py`, 색만 Tiny Town 팔레트 참고)이며, `characters/character_{0..7}.png`(캐릭터 8색)도 외부 에셋을 복사하지 않고 직접 그린 자체 제작 도트(`tools/build_character_tinytown.py`, 색만 Tiny Town 팔레트 참고)다.
