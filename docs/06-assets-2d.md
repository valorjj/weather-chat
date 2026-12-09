# 06. 2D 에셋 규격 및 AI 제작 가이드

## 1. 기본 픽셀 규격 (Contract)

- **기본 타일 크기:** `16x16` px 원본, 화면 2배(32px) 정수 스케일 렌더링으로 프로젝트 전체 통일 (ADR-012)
- **캐릭터 스프라이트:** `16x32` px (ADR-013, 충돌 박스는 하단 16x16), 4방향(상·하·좌·우) 대기(Idle) 1프레임 + 걷기(Walk) 2~4프레임
  - **시트 배치(교체 에셋도 동일하게):** 행 순서 = 하(down)·좌(left)·우(right)·상(up), 열 = 대기, 걷기1, 걷기2(, 걷기3, 걷기4). 현재 7열 = 대기 + 걷기 6(112x128 px, ADR-040). 열 수를 바꾸면 `client/src/assets/manifest.ts`의 프레임 수만 바꾼다.
  - **변형 8종(ADR-035, ADR-040):** 모든 시트가 같은 규격·같은 실루엣이고 머리·재킷·바지 색만 다르다(피부·셔츠·외곽선 공통). 원본은 PixelLab 치비 캐릭터 2종(남 `tools/third_party/pixellab_chibi24/`, 여 `tools/third_party/pixellab_chibi24_female/`, ADR-041)이며 `tools/build_character_pixellab.py --write`로 재생성한다(옛 `build_character_tinytown.py`는 대체됨). 변형 번호 = 표시 이름 `닉네임#a1b2`의 `#` 뒤 4자리 16진수 % 8(태그가 없으면 이름 해시 % 8, `client/src/game/characterVariant.ts`). 변형 수는 `manifest.ts`의 `CHARACTER_VARIANTS` 하나. 그림은 프레임 y 3~30(머리 꼭대기 y=2(여)·3(남), 발이 하단 1px 위), 가로는 중앙 x 1~14. 걷기는 6프레임 20fps.
- **날씨 소품 아이콘/오브젝트:** `16x16` px 투명 배경 PNG (ADR-014, 현황판에서는 정수 배율 확대)
- **파일 저장 경로:** `client/public/assets/`
  - `tiles/` : 바닥, 보도블록, 광장, 강남역 출구 느낌의 배경 오브젝트
  - `characters/` : 아바타 스프라이트 시트 남(`m_0~7.png`)·여(`f_0~7.png`) 각 8종 (옷·머리 색만 다른 변형, ADR-035). 벤치에 앉은 자세는 시트와 별도로 정면 1프레임 16x32 `m_0~7_sit.png`·`f_0~7_sit.png`(ADR-048): 시트(112x128) 규격을 바꾸지 않고 로드 키(`character_{kind}_{v}_sit`)를 분리했다. 원본 `tools/third_party/pixellab_sit/{m,f}_sit_south.png`(44x44 캔버스)에서 창(가로 14~29, 세로 0~31)을 잘라 같은 8색 규칙으로 재채색하며(`build_character_pixellab.py`, 결정적, 창 밖으로 나가면 오류), 머리 꼭대기는 프레임 y=10(`CHARACTER.sitHeadTop`), 발 끝은 y=30·31이다. 클라이언트는 앉으면 스프라이트 발을 서 있는 위치보다 18px 올려(`SEAT_RISE_PX`) 벤치 좌석에 맞추고 depth를 벤치 그림 아래 가장자리 +1로 둔다.
  - `props/` : 날씨 소품 스프라이트 + 소품 거치대 받침(`stand.png`)
  - `ui/` : 현황판 프레임, 날씨 배지
  - `fonts/` : 캔버스 위 월드 텍스트(이름표·말풍선) 폰트 `Galmuri11.woff2` + `OFL.txt` (ADR-031). 경로는 `manifest.ts`의 `FONT`에서만 관리하고 11px의 정수배로만 쓴다.
  - `CREDITS.md` : 외부 에셋(PixelLab 생성물, 갈무리 OFL)의 출처·라이선스
- **현재 에셋 상태 (ADR-046, 강남역 사거리):** `tiles/plaza_tiles.png`는 19타일 가로 304x16이고 `tools/build_pixellab_tiles.py`가 PixelLab 타일셋(`tools/third_party/pixellab_city/tileset_sidewalk_road.json`)으로 조립한다. 순서(gid-1): 0~15 Wang 바닥 타일(인덱스 = NW×8+NE×4+SW×2+SE, 코너가 보도블록이면 1; 0 전부 차도, 15 전부 보도블록), 16 횡단보도(차도 + 세로 흰 줄, 4px 주기), 17 중앙선(노란 점선, 16px 주기), 18 게시판 표지판(투명, `decor` 레이어). 여러 칸 그림은 `decor/{bldg_a,bldg_b,bldg_c,station_exit,streetlight,bench,bus_stop,planter_tree,trash_bin}.png`(원본 `tools/third_party/pixellab_city/`를 그대로 복사)이고 맵 `objects`의 `decor_image` 오브젝트로 배치한다(`02-architecture.md` §4.1). 맵은 `tools/gen_placeholder_assets.py`가 만든다: 0~2행 빌딩, 12~16행 차도(횡단보도 x13~16 통과 가능), 거치대 6곳 y5 + 게시판 (14,5), 스폰 y18. 소품 6종·`stand.png`(그루터기)는 PixelLab Pro Flash 16x16 생성물(원본 `tools/third_party/pixellab_props/`, ADR-044)이고 광장에서는 소품을 받침보다 6px 위에 그린다(`PlazaScene`). 캐릭터 시트 16종(`characters/{m,f}_{0..7}.png`)은 PixelLab 치비 캐릭터(112x128, ADR-040·041, `tools/build_character_pixellab.py`)다.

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
