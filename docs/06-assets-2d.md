# 06. 2D 에셋 규격 및 AI 제작 가이드

## 1. 기본 픽셀 규격 (Contract)

- **기본 타일 크기:** `16x16` px 원본, 화면 2배(32px) 정수 스케일 렌더링으로 프로젝트 전체 통일 (ADR-012)
- **캐릭터 스프라이트:** `16x32` px (ADR-013, 충돌 박스는 하단 16x16), 4방향(상·하·좌·우) 대기(Idle) 1프레임 + 걷기(Walk) 2~4프레임
  - **꾸미기 부위 조합(ADR-073, 초안):** 상의·하의·모자·가방 겹침 레이어. 옷 종류 목록과 조합 규칙은 [`09-wardrobe.md`](09-wardrobe.md).
  - **wardrobe 에셋 키 규칙(ADR-073, 첫 묶음 제작분부터):** `client/public/assets/wardrobe/{top|bottom|hat|bag}/{key}_{m|f}.png` — 캐릭터 시트와 **똑같은 112x128**(16x32 칸, 행 하·좌·우·상, 열 대기+걷기 6), 투명 배경, **옷 레이어 픽셀만**(몸 픽셀 없음, 알파 0/255). 앉기는 같은 폴더 `{key}_{m|f}_sit.png`(16x32 1프레임, `characters/*_sit.png`와 같은 좌표계). `key`는 `09-wardrobe.md`의 키(`top_padding`, `bottom_jogger`, `hat_beanie`, `bag_briefcase` …). 모자·가방도 몸마다 머리·몸 위치가 달라 `_m`·`_f` 둘 다 낸다(그림 원본은 공용, 하이브리드로 위치만 옮김). 하의는 해당 성별 파일만(`bottom_jogger`는 `_m`만). **겹침 순서(그리는 순서): 몸 → 하의 → 상의 → 가방 → 모자**(긴 상의가 하의를 덮고 모자가 맨 위). 색은 옷마다 고정 1개(변형 8종은 머리색만 바꾸는 용도라 레이어에 재채색을 적용하지 않는다). 앉기 모자는 앉은 머리 꼭대기(프레임 y≈10)에, 손에 드는 가방의 앉기 그림은 무릎 옆에 놓인 모양이다. 제작 도구 `tools/build_wardrobe_pixellab.py`(`gen` PixelLab 호출 → `build` 결정적 변환·크레딧 0 → `preview` 확인 시트), 원본 응답·요청 파라미터·실측 비용 `tools/third_party/pixellab_wardrobe/<키>/`(`raw/`, `params.json`), 확인 시트·GIF `tools/third_party/pixellab_wardrobe/preview/`. 레이어는 부위 구역 마스크 + 머리 잡음·외톨이 픽셀 후처리(ADR-073 2차). 테스트 `client/src/assets/wardrobe.test.ts`(크기·투명·몸 창 안·결정적 재생성).
  - **새 옷을 추가할 때 고칠 곳(3곳):** ① 에셋 파일을 이 폴더에 넣는다(원본) ② 클라이언트 `client/src/game/wardrobe.ts`의 `LAYER_ASSETS`에 한 줄 ③ 서버 `server/app/room/wardrobe.py`의 `WARDROBE_ASSETS`에 한 줄. ②는 `wardrobe.test.ts`가, ③은 `server/tests/room/test_wardrobe.py`가 폴더와 어긋나면 실패한다.
  - **시트 배치(교체 에셋도 동일하게):** 행 순서 = 하(down)·좌(left)·우(right)·상(up), 열 = 대기, 걷기1, 걷기2(, 걷기3, 걷기4). 현재 7열 = 대기 + 걷기 6(112x128 px, ADR-040). 열 수를 바꾸면 `client/src/assets/manifest.ts`의 프레임 수만 바꾼다.
  - **변형 8종(ADR-035, ADR-040):** 모든 시트가 같은 규격·같은 실루엣이고 머리·재킷·바지 색만 다르다(피부·셔츠·외곽선 공통). 원본은 PixelLab 치비 캐릭터 2종(남 `tools/third_party/pixellab_chibi24/`, 여 `tools/third_party/pixellab_chibi24_female/`, ADR-041)이며 `tools/build_character_pixellab.py --write`로 재생성한다(옛 `build_character_tinytown.py`는 대체됨). 변형 번호 = 표시 이름 `닉네임#a1b2`의 `#` 뒤 4자리 16진수 % 8(태그가 없으면 이름 해시 % 8, `client/src/game/characterVariant.ts`). 변형 수는 `manifest.ts`의 `CHARACTER_VARIANTS` 하나. 그림은 프레임 y 3~30(머리 꼭대기 y=2(여)·3(남), 발이 하단 1px 위), 가로는 중앙 x 1~14. 걷기는 6프레임 20fps.
- **날씨 소품 아이콘/오브젝트:** `16x16` px 투명 배경 PNG (ADR-014, 현황판에서는 정수 배율 확대)
- **파일 저장 경로:** `client/public/assets/`
  - `tiles/` : 바닥(보도블록·차도·횡단보도·중앙선) 타일셋
  - `characters/` : 아바타 스프라이트 시트 남(`m_0~7.png`)·여(`f_0~7.png`) 각 8종 (옷·머리 색만 다른 변형, ADR-035). 벤치에 앉은 자세는 시트와 별도로 정면 1프레임 16x32 `m_0~7_sit.png`·`f_0~7_sit.png`(ADR-048): 시트(112x128) 규격을 바꾸지 않고 로드 키(`character_{kind}_{v}_sit`)를 분리했다. 원본 `tools/third_party/pixellab_sit/{m,f}_sit_south.png`(44x44 캔버스)에서 창(가로 14~29, 세로 0~31)을 잘라 같은 8색 규칙으로 재채색하며(`build_character_pixellab.py`, 결정적, 창 밖으로 나가면 오류), 머리 꼭대기는 프레임 y=10(`CHARACTER.sitHeadTop`), 발 끝은 y=30·31이다. 클라이언트는 앉으면 스프라이트 발을 서 있는 위치보다 18px 올려(`SEAT_RISE_PX`) 벤치 좌석에 맞추고 depth를 벤치 그림 아래 가장자리 +1로 둔다.
  - `props/` : 날씨 소품 스프라이트(현황판 '챙기면 좋은 것'용). 광장 바닥에는 소품·거치대를 그리지 않는다(ADR-048). `stand.png`는 도구가 계속 만들지만 클라이언트는 쓰지 않는다
  - `decor/` : 여러 칸 장식·차량 그림(아래 §1 현재 에셋 상태의 표)
  - `wardrobe/` : 꾸미기 옷 레이어 시트(`top|bottom|hat|bag/{key}_{m|f}.png` + `_sit`). 첫 묶음 4종(롱패딩 남·여, 트레이닝 바지 남, 비니·서류가방 남·여)만 있다(아래 wardrobe 에셋 키 규칙).
  - `maps/` : Tiled 맵 `gangnam_plaza.json`(station_cross 변형 0) + `station_cross_v1~v5.json`(ADR-100)
  - `ui/` : 현재 빈 폴더(현황판·배지는 DOM/CSS와 코드로 그린다)
  - `fonts/` : 캔버스 위 월드 텍스트(이름표·말풍선) 폰트 `Galmuri11.woff2` + `OFL.txt` (ADR-031). 같은 폰트를 HTML UI(현황판·모달·예보 창·버튼)의 제목·숫자에도 쓴다(ADR-055·061·066, 긴 본문은 기본 폰트). 경로는 `manifest.ts`의 `FONT`에서만 관리하고 11px의 정수배로만 쓴다.
  - `CREDITS.md` : 외부 에셋(PixelLab 생성물, 갈무리 OFL)의 출처·라이선스
- **현재 에셋 상태 (ADR-046·054~059, 강남역 사거리):** `tiles/plaza_tiles.png`는 34타일 가로 544x16이고 `tools/build_pixellab_tiles.py`가 PixelLab 타일셋(`tools/third_party/pixellab_city/tileset_sidewalk_road.json`)으로 조립한다. 순서(gid-1): 0~15 Wang 바닥 타일(인덱스 = NW×8+NE×4+SW×2+SE, 코너가 보도블록이면 1; 0 전부 차도, 15 전부 보도블록), 16 옛 횡단보도 자리(미사용), 17 중앙선(노란 점선, 16px 주기), 19~33 횡단보도(행 12~16 × 왼끝·가운데·오른끝, 가로 흰 막대 4px+틈 4px, ADR-062), 18 게시판 표지판(타일셋에는 남아 있으나 게시판을 없애 맵이 쓰지 않음, ADR-055). 여러 칸 그림은 `client/public/assets/decor/{name}.png`이며 `manifest.ts`의 `DECOR_NAMES`가 이름 목록이고 맵 `objects`의 `decor_image`(`name`)로 배치한다(`02-architecture.md` §4.1). 원본은 `tools/third_party/pixellab_city/`이고 `build_pixellab_tiles.py`가 복사·합성한다(`DECOR_SOURCE`로 이름과 원본 파일이 다른 것: `bench`←`bench_long`, `bus_stop`←`bus_stop_wide`). 현재 이름과 크기: `street_row` 480x64(스카이라인2 + 이어진 거리 외벽 F3 합성, 0~3행 충돌, ADR-054), `foot_strip` 480x16(발밑 경계석 띠, 충돌 없음·캐릭터 아래), `bench` 64x16(4칸 4명), `bus_stop` 64x32(4칸, 안 벤치도 앉을 수 있음, ADR-055), `streetlight` 16x32, `planter_tree` 16x32, `trash_bin` 16x16, `traffic_light` 16x32(횡단보도 모서리 4곳, ADR-102 도심형 가로 신호등 초록; 노랑 `traffic_light_y`·빨강 `traffic_light_r`은 같은 크기이고 씬이 신호에 따라 갈아 끼움, 코드로 그림 `tools/build_traffic_light.py`), `street_tree` 32x32, `bike_rack` 32x16, `vending` 16x32, `postbox` 16x16(ADR-056), `taxi_sign` 16x32·`taxi` 32x32(정면)·`taxi_side` 48x32(옆모습, ADR-058·059), `bus_blue`·`bus_green` 96x32(옆모습, 맵에 배치하지 않고 `traffic.ts`가 그림, ADR-057), `bus_red2` 96x48(2층 빨간 광역버스 옆모습, 글자·로고·노선 번호 없음, 같은 방식으로 `traffic.ts`가 그림, 아래 가장자리를 다른 버스와 같은 선에 두어 위로 16px 더 솟음, ADR-098; 원본 `pixellab_city/bus_red2.png`, 생성 도구 `tools/build_bus_red2_pixellab.py`, 후보·요청 파라미터·비용 `pixellab_city/bus_red2_candidates/`). 지하철 출구·옛 빌딩 3동(`bldg_a/b/c`)은 쓰지 않아 decor에서 뺐고(원본은 `pixellab_city/` 보관) `taxi`는 맵에 놓되 `TaxiStand`가 그린다. 맵은 `tools/gen_placeholder_assets.py`가 만든다: 0~3행 거리 외벽, 12~16행 차도(횡단보도 x13~16 통과 가능), 스폰 y18(8곳), `board`·`prop_stand` 오브젝트는 서버 규칙 호환용으로만 남음(그리지 않음). 소품 6종은 PixelLab Pro Flash 16x16 생성물(원본 `tools/third_party/pixellab_props/`, ADR-044)로 현황판에서만 보인다. 캐릭터 시트 16종(`characters/{m,f}_{0..7}.png`)은 PixelLab 치비 캐릭터(112x128, ADR-040·041, `tools/build_character_pixellab.py`)다.
- **decor 변형 그림 (ADR-100, R9):** 맵 변형 n≥1은 `decor/street_row_v{n}.png`(480x64)·`decor/foot_strip_v{n}.png`(480x16)를 쓴다(n = 1~5, 변형 0은 위 `street_row`·`foot_strip` 그대로). 조합 표는 `tools/map_variants.py`(외벽 `street_candidates/facade_{F1_style3|F2_plain3|F3_wide2}.png` 480x48 · 하늘 `skyline_{1|2}_480x32.png` · 발밑 띠 `footstrip_{A|B}_480x8.png`)이고 `tools/build_pixellab_tiles.py`가 변형별로 합성한다(재실행해도 바이트 동일). `manifest.ts`의 `VARIANT_DECOR_NAMES`가 이름 목록, `variantDecorNames(place)`가 장소가 새로 필요로 하는 두 장이며 클라이언트는 그 장소에 들어갈 때 지연 로드한다(시작 로드는 변형 0). 맵 파일: `maps/station_cross_v{n}.json`(`tools/gen_placeholder_assets.py`).

## 2. `gear_props` ↔ 파일명 매핑 규칙

vLLM JSON의 `gear_props` 값이 활성화되면 아래 파일을 불러와 현황판 '챙기면 좋은 것'에 표시한다(광장 바닥에는 그리지 않음, ADR-048).

- `UMBRELLA` → `props/umbrella.png` (2D 도트 우산)
- `MUFFLER` → `props/muffler.png` (2D 도트 목도리)
- `GLOVES` → `props/gloves.png` (2D 도트 장갑)
- `LIGHT_JACKET` → `props/light_jacket.png` (2D 도트 얇은 겉옷)
- `HEAVY_COAT` → `props/heavy_coat.png` (2D 도트 두꺼운 외투)
- `MASK_OR_TISSUE` → `props/mask_tissue.png` (2D 도트 마스크/휴지)
- (gear_props와 무관) `props/stand.png`(16x16 그루터기 받침)는 도구(`gen_placeholder_assets.py`·`build_props_tinytown.py`)가 만들지만 클라이언트는 더 이상 불러오지 않는다.

## 3. AI 에셋 제작 워크플로우 (비전공자 기준)

1. **임시 프로토타입 단계:** 개발 초기에는 무료 CC0 16x16 픽셀 에셋 1세트로 이동·충돌·소품 표시 로직부터 검증한다. 이후 같은 규격·경로·파일명으로 유료 제작 에셋을 덮어써 교체한다 (ADR-012).
2. **전용 에셋 생성 단계:**
   - **PixelLab:** 기본 캐릭터(4방향 걷기 시트) 및 강남구 광장 바닥/건물 타일셋 생성
   - **Retro Diffusion:** `props/`에 들어갈 우산, 목도리, 장갑, 외투 등 단품 소품 아이콘 생성
3. **후처리 체크리스트:**
   - 배경 투명화(Alpha 채널) 확인
   - 파일명 소문자 스네이크 케이스 준수 (`muffler.png`)
   - 픽셀 외곽선이 뭉개지지 않도록 캔버스 렌더링 시 `imageSmoothingEnabled = false` 적용

- **밤 불빛 (ADR-101, 코드, 에셋 없음):** 새 이미지 파일 없이 `todFx.ts`가 런타임에 만든다 — 버스·택시 창문 불빛은 기존 그림의 유리색(회청색)을 찾아 따뜻한 색으로 칠한 오버레이, 전조등·미등·가로등·신호등 번짐은 4단 동심원 빛 텍스처(`tod_glow`, ADD 블렌드). 차량별 전조등·미등 좌표는 `game/vehicleLights.ts`의 `VEHICLE_LIGHTS`(원본 오른쪽 보기 기준). 새 차량 그림을 `decor/`에 추가하면 이 표에도 넣는다.
