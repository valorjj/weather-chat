# 06. 2D 에셋 규격 및 AI 제작 가이드

## 1. 기본 픽셀 규격 (Contract)

- **기본 타일 크기:** `16x16` px 원본, 화면 2배(32px) 정수 스케일 렌더링으로 프로젝트 전체 통일 (ADR-012)
- **캐릭터 스프라이트:** `16x32` px (ADR-013, 충돌 박스는 하단 16x16), 4방향(상·하·좌·우) 대기(Idle) 1프레임 + 걷기(Walk) 2~4프레임
  - **꾸미기 부위 조합(ADR-073, 초안):** 상의·하의·모자·가방 겹침 레이어. 옷 종류 목록과 조합 규칙은 [`09-wardrobe.md`](09-wardrobe.md).
  - **wardrobe 에셋 키 규칙(ADR-073, 첫 묶음 제작분부터):** `client/public/assets/wardrobe/{top|bottom|hat|face|bag}/{key}_{m|f}.png`(face=안경 `glasses_*`, T84: 코드로 그림 `tools/build_glasses.py`, 정면·옆모습만·`_sit`은 있고 `_sit_n`은 없음) — 캐릭터 시트와 **똑같은 112x128**(16x32 칸, 행 하·좌·우·상, 열 대기+걷기 6), 투명 배경, **옷 레이어 픽셀만**(몸 픽셀 없음, 알파 0/255). 앉기는 같은 폴더 `{key}_{m|f}_sit.png`(16x32 1프레임, `characters/*_sit.png`와 같은 좌표계). `key`는 `09-wardrobe.md`의 키(`top_padding`, `bottom_jogger`, `hat_beanie`, `bag_briefcase` …). 모자·가방도 몸마다 머리·몸 위치가 달라 `_m`·`_f` 둘 다 낸다(그림 원본은 공용, 하이브리드로 위치만 옮김). 하의는 해당 성별 파일만(`bottom_shorts`는 `_m`만, `bottom_skirt`는 `_f`만). **겹침 순서(그리는 순서): 몸 → 하의 → 상의 → 가방 → 모자**(긴 상의가 하의를 덮고 모자가 맨 위). 색은 옷마다 고정 1개(변형 8종은 머리색만 바꾸는 용도라 레이어에 재채색을 적용하지 않는다). 앉기 모자는 앉은 머리 꼭대기(프레임 y≈10)에, 손에 드는 가방의 앉기 그림은 무릎 옆에 놓인 모양이다. 제작 도구 `tools/build_wardrobe_pixellab.py`(`gen` PixelLab 호출 → `build` 결정적 변환·크레딧 0 → `preview` 확인 시트), 원본 응답·요청 파라미터·실측 비용 `tools/third_party/pixellab_wardrobe/<키>/`(`raw/`, `params.json`), 확인 시트·GIF `tools/third_party/pixellab_wardrobe/preview/`. 레이어는 부위 구역 마스크 + 머리 잡음·외톨이 픽셀 후처리(ADR-073 2차). 테스트 `client/src/assets/wardrobe.test.ts`(크기·투명·몸 창 안·결정적 재생성).
  - **헤어스타일 몸 시트 키 규칙(T86, ADR-171):** 옷 레이어가 아니라 **몸 시트 통째 교체**다. `client/public/assets/characters/<스타일>/{m|f}_{0..7}.png`(112x128, 기본 몸과 같은 규격·같은 8색) + `_sit.png`·`_sit_n.png`(16x32). 스타일 키 = `hair_buzz`·`hair_side`·`hair_curly`(남)·`hair_pony`·`hair_long`·`hair_bun`·`hair_hippie`(여, 성별 1종만 파일이 있다). 모자를 쓰면 기본 머리 꼭대기 위로 솟은 매듭을 지운 변형이 필요한 스타일(`hair_pony`·`hair_bun`)은 폴더가 하나 더 있다: `<스타일>_hat/`(같은 파일 구성). Phaser 텍스처 키 `character_<폴더>_{kind}_{v}`(+ `_sit`·`_sit_n`), 걷기 애니메이션 키 `walk_<폴더>_{kind}_{v}_{dir}`(`manifest.ts` `characterKey/characterUrl(kind, v, hair?)`). **기본 머리 몸 16종은 부팅 때 로드하고, 헤어스타일 시트는 그 스타일을 입은 사람이 나타날 때만 3장(시트·앉기·뒷앉기, 약 5~10KB) 지연 로드**한다(도착 전에는 기본 머리로 그리다가 바뀜) — 처음 접속 로딩은 늘지 않는다. 원본·재생성: `tools/third_party/hair_candidates/`(PixelLab 편집 원본·`out/`), `python3 tools/build_hair_candidates.py build`(결정적, `<스타일>_hat` 포함 216장) 후 `publish`(characters/로 복사). 테스트: 클라이언트 `assets/wardrobeLayers.test.ts`(폴더 = 목록 + 규격), 서버 `tests/room/test_hair_assets.py`(생성 바이트 재현 + 허용 목록과 폴더 일치). **새 스타일 추가:** PixelLab 원본·`STYLES` → build·publish → 클라이언트 `WARDROBE_ITEMS`·`LAYER_ASSETS`(+ 솟는 높이 `HAIR_RISE_BY_KEY`·모자 변형이면 `HAIR_CLIPPED_BY_HAT`)와 서버 `WARDROBE_ASSETS` 한 줄씩.
  - **새 옷을 추가할 때 고칠 곳(3곳):** ① 에셋 파일을 이 폴더에 넣는다(원본) ② 클라이언트 `client/src/game/wardrobe.ts`의 `LAYER_ASSETS`에 한 줄 ③ 서버 `server/app/room/wardrobe.py`의 `WARDROBE_ASSETS`에 한 줄. ②는 `wardrobe.test.ts`가, ③은 `server/tests/room/test_wardrobe.py`가 폴더와 어긋나면 실패한다.
  - **시트 배치(교체 에셋도 동일하게):** 행 순서 = 하(down)·좌(left)·우(right)·상(up), 열 = 대기, 걷기1, 걷기2(, 걷기3, 걷기4). 현재 7열 = 대기 + 걷기 6(112x128 px, ADR-040). 열 수를 바꾸면 `client/src/assets/manifest.ts`의 프레임 수만 바꾼다.
  - **변형 8종(ADR-035, ADR-040):** 모든 시트가 같은 규격·같은 실루엣이고 머리·재킷·바지 색만 다르다(피부·셔츠·외곽선 공통). 원본은 PixelLab 치비 캐릭터 2종(남 `tools/third_party/pixellab_chibi24/`, 여 `tools/third_party/pixellab_chibi24_female/`, ADR-041)이며 `tools/build_character_pixellab.py --write`로 재생성한다(옛 `build_character_tinytown.py`는 대체됨). 변형 번호 = 표시 이름 `닉네임#a1b2`의 `#` 뒤 4자리 16진수 % 8(태그가 없으면 이름 해시 % 8, `client/src/game/characterVariant.ts`). 변형 수는 `manifest.ts`의 `CHARACTER_VARIANTS` 하나. 그림은 프레임 y 3~30(머리 꼭대기 y=2(여)·3(남), 발이 하단 1px 위), 가로는 중앙 x 1~14. 걷기는 6프레임 20fps. **여자 얼굴 도장(T51):** 여자 원본 얼굴은 눈·볼 픽셀이 비대칭으로 흩어져 있어, `build_character_pixellab.py`가 재채색 뒤 `stamp_face`로 정면·좌·우·앉기의 얼굴을 다시 찍는다(2x2 검은자 `170e0e`+왼쪽 위 흰 하이라이트 `f4f2f2`, 볼터치 `f6bcb5`, 입 `d1655c`, 얼굴 안 진분홍·남색 점은 피부색 `fcd1bb`로 덮음; 뒷모습은 손대지 않음). 몸 실루엣·옷 레이어 좌표는 그대로다. 남자 시트는 변경 없음.
- **날씨 소품 아이콘/오브젝트:** `16x16` px 투명 배경 PNG (ADR-014, 현황판에서는 정수 배율 확대)
- **파일 저장 경로:** `client/public/assets/`
  - `tiles/` : 바닥(보도블록·차도·횡단보도·중앙선) 타일셋 `plaza_tiles.png` + 골목·시장 타일셋 `alley_tiles.png`(112x16, 7타일, 아래 alley 절) + 하천·공원 타일셋 `park_tiles.png`(352x16, 22타일, 아래 park 절)
  - `characters/` : 아바타 스프라이트 시트 남(`m_0~7.png`)·여(`f_0~7.png`) 각 8종 (옷·머리 색만 다른 변형, ADR-035). 벤치에 앉은 자세는 시트와 별도로 정면 1프레임 16x32 `m_0~7_sit.png`·`f_0~7_sit.png`(ADR-048): 시트(112x128) 규격을 바꾸지 않고 로드 키(`character_{kind}_{v}_sit`)를 분리했다. 원본 `tools/third_party/pixellab_sit/{m,f}_sit_south.png`(44x44 캔버스)에서 창(가로 14~29, 세로 0~31)을 잘라 같은 8색 규칙으로 재채색하며(`build_character_pixellab.py`, 결정적, 창 밖으로 나가면 오류), 머리 꼭대기는 프레임 y=10(`CHARACTER.sitHeadTop`), 발 끝은 y=30·31이다. 클라이언트는 앉으면 스프라이트 발을 서 있는 위치보다 18px 올려(`SEAT_RISE_PX`) 벤치 좌석에 맞추고 depth를 벤치 그림 아래 가장자리 +1로 둔다.
  - `props/` : 날씨 소품 스프라이트(현황판 '챙기면 좋은 것'용). 광장 바닥에는 소품·거치대를 그리지 않는다(ADR-048). `stand.png`는 도구가 계속 만들지만 클라이언트는 쓰지 않는다
  - `decor/` : 여러 칸 장식·차량 그림(아래 §1 현재 에셋 상태의 표)
  - `wardrobe/` : 꾸미기 옷 레이어 시트(`top|bottom|hat|bag/{key}_{m|f}.png` + `_sit`). 첫 묶음 4종 + T47 제작분 — 상의 `top_suit`(남)·`top_blazer`(여)·`top_hoodie`·`top_track`·`top_padding`·`top_coat`·`top_tshirt`, 하의 `bottom_slacks`(남·여)·`bottom_jogger`(남·여)·`bottom_shorts`(남)·`bottom_skirt`(여), 모자 `hat_cap`·`hat_beanie`·`hat_bucket`·`hat_earmuff`·`hat_fedora`·`hat_trapper`, 가방 `bag_backpack`·`bag_cross`·`bag_tote`·`bag_briefcase`·`bag_shopping`(모자·가방은 남·여 둘 다). T48에서 여 트레이닝 바지·여 치마를 더해 목록의 옷이 모두 있다(중절모는 진한 회색·좁은 평평한 챙, 방한 털모자는 남색 + 크림색 털 테두리·귀덮개로 재생성). T62 겨울 한정 3종(2026-12-10): 상의 `top_knit`(남·여, 초록 바탕 흰 줄무늬 — 운동복 집업 레이어를 코드로 재채색, PixelLab 0회)·모자 `hat_santa`·`hat_reindeer`(남·여, 하이브리드 각 1호출)를 더했다. 한정 옷은 한국 시각 12/1~1/15에만 고를 수 있다(`09-wardrobe.md` 6절; 클라이언트 `WARDROBE_ITEMS`의 `season`·서버 `WINTER_ONLY`). 고정 색·제작 방식은 `09-wardrobe.md`·`03-progress.md` T47·T48(아래 wardrobe 에셋 키 규칙).
  - `maps/` : Tiled 맵 `gangnam_plaza.json`(station_cross 변형 0) + `station_cross_v1~v5.json`(ADR-100) + `alley_market_v0~v2.json`(골목·시장, R12) + `riverside_park_v0~v2.json`(하천·공원, R14)
  - `ui/` : 현재 빈 폴더(현황판·배지는 DOM/CSS와 코드로 그린다)
  - `fonts/` : 캔버스 위 월드 텍스트(이름표·말풍선) 폰트 `Galmuri11.woff2` + `OFL.txt` (ADR-031). 같은 폰트를 HTML UI(현황판·모달·예보 창·버튼)의 제목·숫자에도 쓴다(ADR-055·061·066, 긴 본문은 기본 폰트). 경로는 `manifest.ts`의 `FONT`에서만 관리하고 11px의 정수배로만 쓴다.
  - `CREDITS.md` : 외부 에셋(PixelLab 생성물, 갈무리 OFL)의 출처·라이선스
- **현재 에셋 상태 (ADR-046·054~059, 강남역 사거리):** `tiles/plaza_tiles.png`는 34타일 가로 544x16이고 `tools/build_pixellab_tiles.py`가 PixelLab 타일셋(`tools/third_party/pixellab_city/tileset_sidewalk_road.json`)으로 조립한다. 순서(gid-1): 0~15 Wang 바닥 타일(인덱스 = NW×8+NE×4+SW×2+SE, 코너가 보도블록이면 1; 0 전부 차도, 15 전부 보도블록), 16 옛 횡단보도 자리(미사용), 17 중앙선(노란 점선, 16px 주기), 19~33 횡단보도(행 12~16 × 왼끝·가운데·오른끝, 가로 흰 막대 4px+틈 4px, ADR-062), 18 게시판 표지판(타일셋에는 남아 있으나 게시판을 없애 맵이 쓰지 않음, ADR-055). 여러 칸 그림은 `client/public/assets/decor/{name}.png`이며 `manifest.ts`의 `DECOR_NAMES`가 이름 목록이고 맵 `objects`의 `decor_image`(`name`)로 배치한다(`02-architecture.md` §4.1). 원본은 `tools/third_party/pixellab_city/`이고 `build_pixellab_tiles.py`가 복사·합성한다(`DECOR_SOURCE`로 이름과 원본 파일이 다른 것: `bench`←`bench_long`, `bus_stop`←`bus_stop_wide`). 현재 이름과 크기: `street_row` 480x64(스카이라인2 + 이어진 거리 외벽 F3 합성, 0~3행 충돌, ADR-054), `foot_strip` 480x16(발밑 경계석 띠, 충돌 없음·캐릭터 아래), `bench` 64x16(4칸 4명, 골목·공원·승강장 나무 벤치), `bench_metal` 64x16(구 맵 `station_cross` 전용 도심형 쇠 벤치, 같은 크기·앉기 규칙, PixelLab 원본 `pixellab_city/bench_metal.png`·후보 `bench_metal_candidates/`, ADR-133; 구 맵에서 `planter_tree`·`street_tree`는 뺐다, ADR-132), `bus_stop` 64x32(4칸, 안 벤치도 앉을 수 있음, ADR-055), `streetlight` 16x32, `planter_tree` 16x32, `trash_bin` 16x16, `traffic_light` 16x32(횡단보도 모서리 4곳, ADR-102 도심형 가로 신호등 초록; 노랑 `traffic_light_y`·빨강 `traffic_light_r`은 같은 크기이고 씬이 신호에 따라 갈아 끼움, 코드로 그림 `tools/build_traffic_light.py`), `street_tree` 32x32, `bike_rack` 32x16, `vending` 16x32, `postbox` 16x16(ADR-056), `taxi_sign` 16x32·`taxi` 32x32(정면)·`taxi_side` 48x32(옆모습, ADR-058·059), `bus_blue`·`bus_green` 96x32(옆모습, 맵에 배치하지 않고 `traffic.ts`가 그림, ADR-057), `bus_red2` 96x48(2층 빨간 광역버스 옆모습, 글자·로고·노선 번호 없음, 같은 방식으로 `traffic.ts`가 그림, 아래 가장자리를 다른 버스와 같은 선에 두어 위로 16px 더 솟음, ADR-098; 원본 `pixellab_city/bus_red2.png`, 생성 도구 `tools/build_bus_red2_pixellab.py`, 후보·요청 파라미터·비용 `pixellab_city/bus_red2_candidates/`). 지하철 출구·옛 빌딩 3동(`bldg_a/b/c`)은 쓰지 않아 decor에서 뺐고(원본은 `pixellab_city/` 보관) `taxi`는 맵에 놓되 `TaxiStand`가 그린다. 맵은 `tools/gen_placeholder_assets.py`가 만든다: 0~3행 거리 외벽, 12~16행 차도(횡단보도 x13~16 통과 가능), 스폰 y18(8곳), `board`·`prop_stand` 오브젝트는 서버 규칙 호환용으로만 남음(그리지 않음). 소품 6종은 PixelLab Pro Flash 16x16 생성물(원본 `tools/third_party/pixellab_props/`, ADR-044)로 현황판에서만 보인다. 캐릭터 시트 16종(`characters/{m,f}_{0..7}.png`)은 PixelLab 치비 캐릭터(112x128, ADR-040·041, `tools/build_character_pixellab.py`)다.
- **decor 변형 그림 (ADR-100, R9):** 맵 변형 n≥1은 `decor/street_row_v{n}.png`(480x64)·`decor/foot_strip_v{n}.png`(480x16)를 쓴다(n = 1~5, 변형 0은 위 `street_row`·`foot_strip` 그대로). 조합 표는 `tools/map_variants.py`(외벽 `street_candidates/facade_{F1_style3|F2_plain3|F3_wide2}.png` 480x48 · 하늘 `skyline_{1|2}_480x32.png` · 발밑 띠 `footstrip_{A|B}_480x8.png`)이고 `tools/build_pixellab_tiles.py`가 변형별로 합성한다(재실행해도 바이트 동일). `manifest.ts`의 `VARIANT_DECOR_NAMES`가 이름 목록, `variantDecorNames(place)`가 장소가 새로 필요로 하는 두 장이며 클라이언트는 그 장소에 들어갈 때 지연 로드한다(시작 로드는 변형 0). 맵 파일: `maps/station_cross_v{n}.json`(`tools/gen_placeholder_assets.py`).

- **alley_market 에셋 (R12, ADR-109, 코드 조립·PixelLab 추가 0회):** 도구 `tools/build_alley_market.py`(`python3 tools/build_alley_market.py [--preview]`, 재실행 바이트 동일, 변형 표 `tools/map_variants.py`의 `ALLEY_MARKET_VARIANTS`)가 R11 후보(`tools/third_party/alley_market_candidates/` 원본)에서 만든다. 파일과 키(`manifest.ts`의 `ALLEY_COMMON_DECOR`·`ALLEY_ROW_NAMES`, 장소에 들어갈 때 지연 로드):
  - `tiles/alley_tiles.png` 112x16(0~2 모래 돌포장, 3~5 시멘트 블록, 6 배수로 철 덮개). 텍스처 키 `tiles_alley`, 맵 타일셋 이름 `alley_tiles`.
  - `decor/alley_row_v{0..2}.png` 480x64(하늘 + 외벽 줄. 외벽은 시장 상가·철물/세탁 상가·벽돌 주택). 간판은 영어 판을 덮고 한글 일반 명사('과일'·'분식'·'채소'·'철물'·'세탁')를 갈무리(Galmuri11, OFL) 11px 비트맵으로 코드로 덧그렸다(글자 비트맵 `GLYPHS`는 도구 안, 실제 브랜드·로고 없음).
  - `decor/alley_foot_strip.png` 480x16(바닥 띠, depth 2), `decor/alley_walls.png` 480x256(맵 4~19행의 좌·우·아래 담장 윗면, depth 2, 충돌 없음 — 가장자리 칸이 이미 막힘).
  - 소품: `alley_pole` 16x64(전봇대, 밑동 1칸), `alley_stall_red|green|blue` 48x32(좌판, PixelLab 원본 + 차양 재채색), `alley_cart` 48x32(분식 포장마차, PixelLab), `alley_crates` 16x16, `alley_pot` 16x16, `alley_pot_row` 32x16, `alley_stool` 16x16. 가로등·벤치·자판기·우체통·쓰레기통·자전거 거치대·가로수는 기존 station 그림을 그대로 쓴다.
  - 빌딩 창문 불빛(ADR-101 ④)은 `alley_row_v*`에도 켜진다(`PlazaScene.refreshNightBuilding`: 유리 색 판정만 쓴다. `FACADE_WINDOWS` 진열창 표는 street_row 전용이라 alley 외벽에는 없어 철물·세탁 가게 진열창은 일부만 켜진다).

- **riverside_park 에셋 (R14, ADR-112·113, 코드 조립 + PixelLab 큰 재생성 3회):** 도구 `tools/build_riverside_park.py`(`python3 tools/build_riverside_park.py [--preview]`, 재실행 바이트 동일, 변형 표 `tools/map_variants.py`의 `RIVERSIDE_PARK_VARIANTS`)가 R13 후보(`tools/third_party/riverside_park_candidates/` 원본)에서 만든다. 파일과 키(`manifest.ts`의 `PARK_COMMON_DECOR`·`PARK_FLAT_DECOR`·`PARK_FAR_NAMES`, 장소에 들어갈 때 지연 로드):
  - `tiles/park_tiles.png` 16x22칸(352x16, 이름순: 자전거길 4·잔디↔흙 가장자리 12·흙 3·잔디 3). 텍스처 키 `tiles_park`, 맵 타일셋 이름 `park_tiles`. 흙길은 큰 얼룩·자갈·마른 풀·밟힌 자국 질감, 자전거길 점선은 16px x 2px, 흰 실선 2px.
  - `decor/park_far_v{0..2}.png` 480x64(하늘 + 능선 + 강 건너 스카이라인 2장 + 코드 다리 + 정적 물 2행 + 갈대. 변형마다 구름·교각 위치·스카이라인 순서·뒤집힘이 다르다). 0~3행(물)과 4행(강둑)은 충돌. 실제 다리·건물 이름·로고 없음.
  - 바닥에 깔리는 그림(depth 2, 충돌 없음, `isGroundDecor`): `park_bank` 480x16(강둑 석축 윗 8px + 물가 계단), `park_mark_bike`·`park_mark_bike_l` 24x12(자전거 그림, 2px 선, 왼·오른쪽), `park_mark_arrow`·`park_mark_arrow_l` 18x8(화살표), `park_blanket` 32x20(피크닉 돗자리).
  - 소품(16 배수 캔버스, 밑동이 맨 아래 칸): `park_tree_a`·`park_tree_b`·`park_pine` 48x64(줄기가 가운데 타일, 그 1칸만 막음), `park_flowerbed_{pink,violet,red}`·`park_hedge` 32x16, `park_pampas` 16x32, 운동기구 `park_gym_walker`·`park_gym_bars`(PixelLab 큰 재생성 64x48), `park_pavilion`(PixelLab 큰 재생성 80x64). 가로등·벤치·자판기·우체통·쓰레기통·자전거 거치대는 기존 station 그림을 그대로 쓴다.
  - 밤 창문 불빛(ADR-101 ④): 원경은 그림이 한 장이라 유리색 판정 대신 도구가 만든 창문 칸 표 `client/src/game/parkFarWindows.ts`(자동 생성, 직접 고치지 않는다)를 `buildingLights.ts`가 `decor_park_far_v{n}`에 한해 쓴다.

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

## (2026-12-10) T52 현대형 가로등·맵 비우기 (ADR-119)
- **가로등 `streetlight.png`(16x32, 코드 생성):** `tools/build_streetlight.py`(Pillow, 결정적)가 `tools/third_party/pixellab_city/streetlight.png`를 만들고 `build_pixellab_tiles.py`가 decor로 복사한다. 가는 회색·남색 2px 기둥, 오른쪽으로 꺾인 팔, 납작한 LED 헤드(흰빛 바 `(10..13, 5)`). 크기·밑동(맨 아래 줄 쪽 충돌 1칸)은 옛 그림과 같고 밤 번짐 위치만 `todFx.ts STREETLIGHT_HEAD`를 (11,6)으로 옮김. 에셋 키는 `streetlight` 하나라 station_cross·alley_market·riverside_park가 모두 같은 그림을 쓴다.
- **station_cross 비우기:** 위쪽 가로수 4·아래 보도 화분·거치대·자판기 제거, 아래 보도는 신호등만.
- **이름판 슬롯:** 세 템플릿 `place_sign` = 152,0,176,66(외벽에 걸림, 충돌 없음).

## (2026-12-10) T54 마우스 커서
- `cursors/{arrow,hand}.png`(32x32)·`{arrow,hand}@2x.png`(64x64): `tools/build_cursors.py`(Pillow)로 코드 생성, 외부 에셋 없음. 핫스팟 화살표 (1,1)·손 (13,1). CSS는 `client/src/ui/cursor.css`.

## R18 지하 승강장 에셋
`tiles/subway_tiles.png`, `decor/subway_shell.png`, `maps/subway_platform_v0.json` — `tools/build_subway_platform.py`가 결정적으로 생성. 노선색은 마젠타 키(#FF00FF·#C800C8·#FF96FF)를 클라이언트가 입장 시 교체. 자체 제작, 외부 에셋 없음.

## (2026-12-10) T58 광장 동물 에셋 (ADR-131 2단계)
`client/public/assets/animals/{pigeon,cat_cheese,cat_mackerel,cat_tuxedo}.png` — PixelLab 원본(`tools/third_party/pixellab_animals/`)을 `tools/build_animals.py`(Pillow, 결정적)가 같은 칸 크기로 조립한 스프라이트시트. 열 4, 칸 크기는 `manifest.ts ANIMAL`(비둘기 34x26, 고양이 30x21), 발 위치 = 칸 가로 중앙·맨 아랫줄(Phaser origin 0.5,1). 그림자·잡티는 도구가 지운다.
- **텍스처 키:** `animal_pigeon`, `animal_cat_{cheese|mackerel|tuxedo}`(`catSheetKey`), 하트 말풍선 `animal_heart`(코드 생성 11x12). BootScene이 시작 때 모두 로드한다.
- **비둘기 행(`PIGEON_ROW`):** 0 서기(열 = 하·좌·우·상), 1~4 걷기(하·좌·우·상, 우는 좌를 도구가 좌우 반전), 5 쪼기(왼쪽만), 6 날기(왼쪽만, 4칸 날갯짓). 왼쪽만 있는 행은 오른쪽을 볼 때 좌우 반전한다.
- **고양이 행(`CAT_ROW`):** 0~3 걷기(하·좌·우·상), 4 서기(열 = 하·좌·우·상), 5 앉기·꼬리 흔들기(왼쪽만, 프레임 1~3 반복), 6 웅크려 자기(왼쪽만, 1~3 숨쉬기), 7 그루밍(왼쪽만).
- **애니메이션 키:** `pg_walk_{dir}`·`pg_peck`·`pg_fly`, `ct_{coat}_{walk_{dir}|sit|sleep|groom}` (`animalsFx.ts`가 장면에 한 번 정의).
- **털색:** cheese(원본 주황) · mackerel(회색 고등어) · tuxedo(검정+흰색): 주황 몸 픽셀의 색상·채도·밝기만 바꾸는 팔레트 교체.
- 깊이는 캐릭터와 같은 발밑 y. 날고 있는 비둘기는 95000(날씨 연출 아래), 하트 150000, 벤치 위 고양이는 `(벤치 밑동 행+1)*16+1`(앉은 캐릭터와 같음).

## hanok_old_town 에셋 (T68, ADR-141~143)

- 타일셋 `hanok_tiles`(`tiles/hanok_tiles.png`, 48x16, 판석 3종, 키 `tiles_hanok`). 장식 키: `hanok_wall_v{0,1,2}`(480x64), `hanok_glow_v{n}`(480x80, 밤 불빛 구운 덧그림), `hanok_ground_v{n}`(480x256, 변형별 바닥 그림, 깊이 2), `hanok_lantern`(32x48), `hanok_haetae`(32x48), `hanok_pine_l`(64x80), `hanok_pine_s`(48x64), `hanok_jars`(32x32), `bench_stone`(32x16, 앉기 대상).
- 청사초롱 불빛 머리 위치는 빌더가 `client/src/game/hanokNight.ts`(`HANOK_LANTERN_HEAD`)로 생성. PixelLab 원본은 `tools/third_party/pixellab_hanok_old_town/candidates/`.
- 이름판 `placeSign`에 현판 2종(나무·먹빛 금) 추가: 한 줄 폭 164·높이 48, 두 줄 높이 65, 글자 24px 갈무리11, 줄이지 않음.

## modern_cbd 에셋 (T69)

- `tiles/cbd_tiles.png`, `decor/cbd_wall_v{0..2}.png`(480x64), `decor/cbd_ground_v{0..2}.png`(480x256), 소품 `cbd_planter_{40,80,88,128}`, `cbd_tree_a/b`, `cbd_sculpture`, `cbd_cube`, `cbd_kiosk`, `cbd_bikes`, 맵 `maps/modern_cbd_v{0..2}.json`. 모두 `tools/build_modern_cbd.py`가 결정적으로 생성.

## alley_market 을지로 변형 에셋 (T70, ADR-147~149)

- 변형 3(`maps/alley_market_v3.json`)은 기존 골목 바닥 타일셋 `alley_tiles`·담장·발밑 띠·소품(전봇대·화분·가로등·수레·의자)을 그대로 쓰고, 전용 그림만 더한다: `decor/alley_row_v3.png`(480x64, 낡은 상가 외벽 줄), `decor/alley_glow_v3.png`(480x64, 밤 불빛을 구운 덧그림, 이름판 슬롯 마스크), `decor/eul_table.png`(64x32, 포장마차 테이블+플라스틱 의자 4칸, **앉는 decor**, 밑동=아랫줄 4칸), `decor/eul_crates.png`(32x32, 맥주 박스 더미). 키는 `eul_` 접두사(을지로 전용).
- 백열등 위치는 빌더가 `client/src/game/eulNight.ts`(`EUL_TABLE_BULB`)로 생성한다. PixelLab 원본은 `tools/third_party/pixellab_euljiro/`. 빌더 `tools/build_euljiro.py`(표준 라이브러리만, 재실행 바이트 동일).
- 간판은 업종 단어(인쇄·공구·조명·노가리)만 쓴다. 글자 비트맵 9자는 갈무리11을 브라우저 캔버스 12px 격자에서 11x11로 갈무리한 값이다(`GLYPHS`, 기존 `build_alley_market.GLYPHS`와 같은 규칙).

## trinkets 제보 보상 소품 에셋 (T81·T82, ADR-165 C-9)

- 경로 `client/public/assets/trinkets/<key>.png`, 16x16 투명 PNG(알파 0/255), 아래 기준선(16행 끝)에 맞춤. 화풍은 날씨 소품(`props/`)과 같다(검정 외곽·3~4톤 음영).
- **총 72종, 한 쪽 24칸 x 3쪽**(시트 `tools/third_party/trinkets/sheet_p1~p3.png`). 1쪽 = 아래 T81 24종(손난로·투명 우산은 T82에서 다시 그림), 2쪽 = 동물 12 `kitten, puppy, hamster, chick, bunny, penguin, teddy_bear, goldfish_bowl, hedgehog, frog, ladybug, butterfly` + 먹거리 12 `strawberry, cupcake, donut, kimbap, tteokbokki, ice_cream, macaron, pudding, dalgona, strawberry_milk, candy, cherry`, 3쪽 = 물건 12 `music_box, snow_globe, love_letter, crown, ribbon, gem, magic_wand, hourglass, old_key, bell, crystal_ball, mushroom` + 자연·하늘 12 `cactus, sunflower, moon, shooting_star, cloud_buddy, sun_face, little_ghost, lantern, rocket, dice, paper_crane, kite`. 한글 이름·한 줄 설명은 `tools/third_party/trinkets/catalog_extra.md`.
- 1쪽 키 24종(서버 `trinkets.py`·수집첩과 같은 이름): 겨울 `bungeoppang, sweet_potato, hand_warmer, tangerine, hoppang, snowman, mittens, hot_cocoa, hotteok, fishcake` / 비·눈 `raincoat, rain_boots, clear_umbrella, rainbow, snowflake, rubber_duck` / 공통 `coffee, paw_print, clover, balloon, konpeito, tiny_pot, lucky_coin, paper_plane`. 새 키는 소문자·밑줄만 쓰고 파일명과 일치시킨다.
- 못 받은 칸의 실루엣은 같은 PNG를 클라이언트에서 검게 칠해 쓴다(별도 파일 없음).
- 제작: `python3 tools/build_trinkets.py gen <묶음 0~12>`(PixelLab; 0~2 = T81 CAP 50, 3~10 = 공통 48종, 11 = 손난로·우산 후보, 12 = 약한 칸 재시도; T82 분 누적 CAP 60) 후 `build`(호출 없음, 결정적, 72장 + 쪽별 시트 + `sheet_redraw.png`). 채택 묶음·칸은 `params.json` 의 `use`/`cell`/`redraw`. 원본·`params.json`·시트는 `tools/third_party/trinkets/`. 샘플 6종은 `trinkets_candidates/raw_a_try1.png` 재사용.
