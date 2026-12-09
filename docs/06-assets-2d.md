# 06. 2D 에셋 규격 및 AI 제작 가이드

## 1. 기본 픽셀 규격 (Contract)

- **기본 타일 크기:** `16x16` px 원본, 화면 2배(32px) 정수 스케일 렌더링으로 프로젝트 전체 통일 (ADR-012)
- **캐릭터 스프라이트:** `16x32` px (ADR-013, 충돌 박스는 하단 16x16), 4방향(상·하·좌·우) 대기(Idle) 1프레임 + 걷기(Walk) 2~4프레임
  - **시트 배치(교체 에셋도 동일하게):** 행 순서 = 하(down)·좌(left)·우(right)·상(up), 열 = 대기, 걷기1, 걷기2(, 걷기3, 걷기4). 현재 7열 = 대기 + 걷기 6(112x128 px, ADR-040). 열 수를 바꾸면 `client/src/assets/manifest.ts`의 프레임 수만 바꾼다.
  - **변형 8종(ADR-035, ADR-040):** 모든 시트가 같은 규격·같은 실루엣이고 머리·재킷·바지 색만 다르다(피부·셔츠·외곽선 공통). 원본은 PixelLab 치비 캐릭터 2종(남 `tools/third_party/pixellab_chibi24/`, 여 `tools/third_party/pixellab_chibi24_female/`, ADR-041)이며 `tools/build_character_pixellab.py --write`로 재생성한다(옛 `build_character_tinytown.py`는 대체됨). 변형 번호 = 표시 이름 `닉네임#a1b2`의 `#` 뒤 4자리 16진수 % 8(태그가 없으면 이름 해시 % 8, `client/src/game/characterVariant.ts`). 변형 수는 `manifest.ts`의 `CHARACTER_VARIANTS` 하나. 그림은 프레임 y 3~30(머리 꼭대기 y=2(여)·3(남), 발이 하단 1px 위), 가로는 중앙 x 1~14. 걷기는 6프레임 20fps.
- **날씨 소품 아이콘/오브젝트:** `16x16` px 투명 배경 PNG (ADR-014, 현황판에서는 정수 배율 확대)
- **파일 저장 경로:** `client/public/assets/`
  - `tiles/` : 바닥, 보도블록, 광장, 강남역 출구 느낌의 배경 오브젝트
  - `characters/` : 아바타 스프라이트 시트 남(`m_0~7.png`)·여(`f_0~7.png`) 각 8종 (옷·머리 색만 다른 변형, ADR-035)
  - `props/` : 날씨 소품 스프라이트 + 소품 거치대 받침(`stand.png`)
  - `ui/` : 현황판 프레임, 날씨 배지
  - `fonts/` : 캔버스 위 월드 텍스트(이름표·말풍선) 폰트 `Galmuri11.woff2` + `OFL.txt` (ADR-031). 경로는 `manifest.ts`의 `FONT`에서만 관리하고 11px의 정수배로만 쓴다.
  - `CREDITS.md` : 외부 에셋(Kenney Tiny Town CC0, 갈무리 OFL)의 출처·라이선스
- **현재 에셋 상태 (ADR-032):** `tiles/placeholder_tiles.png`는 6타일 가로 96x16(순서 0 광장 바닥 포장석(자체 제작)·1 잔디·2 수풀 벽(잔디 배경 포함, 외곽 숲)·3 작은 나무(**투명 배경**)·4 표지판(**투명 배경**)·5 나무 그림자(반투명 한 줄, 나무 바로 아래 칸에 배치), Kenney Tiny Town(CC0) 조립본, `tools/build_cc0_tiles.py`로 재생성). 3~5번은 맵 `decor` 레이어(`02-architecture.md` §4.1)에서 바닥·잔디 위에 겹친다. 소품 6종·`stand.png`는 Tiny Town 화풍(외곽선 #3f2631, 평면 채색)으로 직접 그린 도트(`tools/build_props_tinytown.py`로 재생성)이고, 캐릭터 시트 8종(`characters/{m,f}_{0..7}.png`)는 PixelLab으로 생성한 치비 캐릭터(112x128 = 대기 + 걷기 6프레임 × 4방향, ADR-040, `tools/build_character_pixellab.py`로 재생성)다. 플레이스홀더 에셋은 더 이상 없고, `tools/gen_placeholder_assets.py`는 맵 JSON·거치대 받침만 만든다.

## 2. `gear_props` ↔ 파일명 매핑 규칙

vLLM JSON의 `gear_props` 값이 활성화되면 아래 파일을 불러와 광장 소품 거치대 및 현황판에 표시한다.

- `UMBRELLA` → `props/umbrella.png` (2D 도트 우산)
- `MUFFLER` → `props/muffler.png` (2D 도트 목도리)
- `GLOVES` → `props/gloves.png` (2D 도트 장갑)
- `LIGHT_JACKET` → `props/light_jacket.png` (2D 도트 얇은 겉옷)
- `HEAVY_COAT` → `props/heavy_coat.png` (2D 도트 두꺼운 외투)
- `MASK_OR_TISSUE` → `props/mask_tissue.png` (2D 도트 마스크/휴지)
- (gear_props와 무관) 거치대 받침 → `props/stand.png` (`16x16` 투명 PNG, 교체 대상 에셋). 맵의 모든 `prop_stand` 위치에 소품 활성 여부와 상관없이 항상 그려지고, 활성 소품은 그 위에 표시된다. 받침 모양은 타일 하단(y 9~14) 쪽에 두어 소품과 겹쳐도 보이게 한다.

## 3. AI 에셋 제작 워크플로우 (비전공자 기준)

1. **임시 프로토타입 단계:** 개발 초기에는 무료 CC0 16x16 픽셀 에셋 1세트로 이동·충돌·소품 표시 로직부터 검증한다. 이후 같은 규격·경로·파일명으로 유료 제작 에셋을 덮어써 교체한다 (ADR-012).
2. **전용 에셋 생성 단계:**
   - **PixelLab:** 기본 캐릭터(4방향 걷기 시트) 및 강남구 광장 바닥/건물 타일셋 생성
   - **Retro Diffusion:** `props/`에 들어갈 우산, 목도리, 장갑, 외투 등 단품 소품 아이콘 생성
3. **후처리 체크리스트:**
   - 배경 투명화(Alpha 채널) 확인
   - 파일명 소문자 스네이크 케이스 준수 (`muffler.png`)
   - 픽셀 외곽선이 뭉개지지 않도록 캔버스 렌더링 시 `imageSmoothingEnabled = false` 적용
