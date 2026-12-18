# 03. 진행상황 기록 (Progress Log)

## 현재 상태 (2026-12-11 기준)

- **한눈에 보기(2026-12-11, 정식 공개일):** https://weather.markflowing.com 운영 중. 범위는 서울 25구 + 경기 12시 = 37개 지역, 장소 477곳(구 25·시 12·오피스 지구 16·지하철역 424). 맵 템플릿 8종(역 사거리·시장 골목·을지로 레트로 골목·강변 공원·지하 승강장·현대 업무지구 3변형·한옥 옛거리·사무실). 12-10~11 배포분: 오늘의 체감 기록(T61)·겨울 한정 옷(T62)·구 맵 정리·쇠 벤치(T63)·이동 되돌아감 수정(T64)·오피스 지구 16곳·내 위치로(T65)·기본 탭 오피스 지구·hanok_old_town/modern_cbd(T68·T69)·을지로 골목(T70)·장소 안내 (?) 창(T71)·**초대 전용 사무실 방**(T73 서버·T74 사무실 맵·T75 화면, ADR-151~160, `13-invite-office.md`). /about 다크 모드·내용 전면 갱신(T76, ADR-161). vLLM은 Windows PC WSL의 `vllm.service`(systemd)로 돌고 PC는 사용자가 수동 관리. 테스트 기준: pytest 808·vitest 779 통과.
- **남은 일(2026-12-11):** 날씨별 소리, 판교형 밤 사무실 불빛 보강, 초고층형 도로 신호·횡단보도, 새 맵 눈 연출 화면 확인, 한옥 변형 1·2 장소 배정, Windows 업데이트 재시작 설정(`08-model-server-setup.md` 9-5). 초대 방: 내보내기는 세션 기준(브라우저 데이터 삭제로 우회 가능), 새로고침 시 방에서 나가짐(토큰 메모리 보관), 서버 재시작 시 열린 방 종료.
- **운영 데이터 초기화(2026-12-11 21시, 사용자 요청 "사용자 데이터 전부 제거"):** 운영 SQLite의 `reports`·`feedback_posts`·`feedback_comments`·`feedback_likes`를 모두 지우고(번호 초기화·VACUUM) 그 데이터가 담긴 백업본 3개(`weather_chat.before-T77.db`·`weather_chat.db.bak-20261209-id6`·`t8.db`)를 삭제, 서버 재시작으로 메모리 채팅·집계도 비움. 남긴 것: 닉네임 태그 비밀값, 기상청 캐시(Redis), 서버 접속 기록.
- *(아래는 2026-12-10 기준 기록)*

- **한눈에 보기(2026-12-10 오후 배포 기준):** 운영에 배포된 것 — 지역 확대 0·1단계(서울 25구 + 경기 12시 + 역삼역, `RoomHub`·`KmaHub`·장소 고르기), 맵 변형 6종, 꾸미기(상의·하의·모자·가방), 2층 빨간 광역버스, 도심형 신호등(ADR-102), 밤 표현(ADR-101), 파란 도로 표지판 이름판(ADR-103), 그리고 오후 후속: 기상청 첫 수집 즉시 현황판 갱신(ADR-104), 장소 고르기 모달 높이 고정(T41), '광장' 문구 제거(T43, ADR-106), PC 채팅 기록 창 모서리 끌기(T44, ADR-107), 배경음악 기본 꺼짐 + 맵 위 음악 버튼 30%(T42, ADR-105), 맵 위 장소 버튼(T45, ADR-108). 서브세션 이름은 T41~/R11~ 일련번호를 쓴다.
- **지금 미완·대기(2026-12-10):** (1) **vLLM 모델 서버 PC 복구** — 2026-12-10 저녁 `08-model-server-setup.md` 9-3(vllm.service systemd 등록) 완료, 운영 `/api/health` llm:ok·응답 0.7초 확인. 9-4(작업 스케줄러)는 계정 암호 문제로 등록 실패 → **사용자 결정: 자동 시작 없이 데스크톱을 켜 둔 채 관리**. 재부팅되면 Ubuntu 터미널을 한 번 열면 systemd가 vLLM을 자동 기동(1~3분). WSL 터미널 창은 최소화로 열어 둔다. (2) **날씨별 소리** — 빗소리·눈(겨울바람) 파일을 받으면 `pickBgmKey`에 연결·크로스페이드(ADR-105), 지금 곡 `bgm_calm`의 정확한 제목은 CREDITS에 '확인 필요'. (3) **건물 창문 불빛**(ADR-101 ④)과 시간대 경계 잠정값(`timeOfDay.ts` TOD) 조정. (4) **꾸미기 남은 옷** 약 480크레딧(`09-wardrobe.md` §4) + 결정 질문 '체감 ≤-10°에 비니도 추천할지'. (5) 지역 확대 2단계(새 템플릿 2종)·3단계(지하철역)·4단계(경기 역)(`10-regions.md` §6). (6) PixelLab 잔액 약 1,413회. (해결: 처음 들어간 장소 기상청 최대 60초 '정보 없음' → ADR-104)

- **T62 겨울 한정 옷(ADR-131 4단계 나머지, 2026-12-10, Sonnet 서브세션, 미배포·커밋 안 함):** 겨울 한정 3종 — **산타 모자**(빨강 + 흰 털 테두리·방울, 공용)·**루돌프 머리띠**(갈색 머리띠 + 갈색 뿔 2개, 코 없음, 공용)·**겨울 니트 스웨터**(초록 바탕 + 흰 줄무늬 2줄, 남·여) — 를 만들어 꾸미기 창에 넣고 한국 시각 12/1~1/15 기간 판정을 클라이언트·서버에 뒀다. **그림:** 모자 2종은 `tools/build_wardrobe_pixellab.py`의 기존 하이브리드 방식(남자 몸 대기 4방향 + 앉기 편집 → 프레임별 머리 위치로 옮겨 남·여에 얹음) 각 1호출. 니트는 호출 상한 40회 안에 성별별 편집(40회)이 안 들어가서 **PixelLab 없이** 운동복 집업(`top_track`) 레이어 윤곽에 색만 초록으로 바꿔 흰 줄무늬 2줄을 칠하는 `method="recolor"`(`knit_cell`)로 만들었다(4방향·걷기 6·앉기, 남·여 모두 기존 옷과 같은 112x128 시트 + `_sit`). 도구 변경: 누적 상한 620→630, 모자별 창 밖 허용(`clip_ok`·`shift_ok`)·색 후처리(`tint`, 루돌프 뿔 연한 살색→갈색), 확인 시트 조합 4개. **크레딧: 시작 873 → 종료 853, 호출 2회 = 20회(상한 40 이내, 재시도 0회; 산타 모자 10·루돌프 머리띠 10·니트 0).** 모자 높이(`HAT_RISE_BY_KEY`): 산타 3·루돌프 4(최댓값이 4가 되어 모르는 모자 기본값도 4). **기간 판정:** 순수 함수 `isSeasonalAvailable(key, now)`(`game/wardrobe.ts`, KST 날짜 기준, 12월 전체 + 1월 1~15일, 연도 넘김)와 `is_seasonal_available(key, now)`(`server/app/room/wardrobe.py`, `WINTER_ONLY`). 클라이언트는 `itemsFor`·`sanitizeOutfit`(localStorage·서버 값)·`layerParts`(그리기)가 기간 밖 한정 옷을 거른다 — 목록 숨김·기본 옷 복귀·자정을 넘겨 접속 중인 사람도 기본 옷으로 보임. 서버는 `normalize_outfit(…, now)`가 기간 밖 한정 칸만 null로(메시지는 거부 안 함). 개발 전용 `?season=on|off`(`import.meta.env.DEV` 안). **꾸미기 창:** 한정 옷 칸 오른쪽 위 '겨울 한정' 배지(CSS 도트 눈송이, `.wd-season`), 오늘 추천에는 넣지 않음. **검증:** 서버 `pytest` 690 통과·`ruff` 통과, 클라이언트 `tsc` 통과·`vitest` 665/665 통과(경계 테스트: 11/30 23:59·12/1 00:00·1/15 23:59·1/16 00:00 KST + UTC 환산 + 연도 넘김, vitest·pytest 양쪽; 기존 클라이언트 테스트는 실행 날짜에 흔들리지 않게 vitest 시계를 여름으로 고정). 데모(서버 8101 + 클라이언트 5194, 확인 후 종료·뷰포트 에뮬레이션 해제·탭 닫음): 남·여 3종 착용, 걷기·벤치 앉기, 두 번째 탭에서 다른 사람 모습, 데스크톱·375px 꾸미기 창(배지 폭 53px < 칸 68px, 가로 넘침 없음), `?season=off`에서 목록·착용 모두 기본으로 돌아감 확인. **남은 이슈:** 니트는 코드 재채색이라 지퍼·소매 줄을 없앤 것일 뿐 '뜨개' 질감은 없다(PixelLab 편집으로 바꾸면 성별별 약 40회); 산타 모자 방울은 작아 눈에 덜 띈다; 서버에 이미 저장된 접속 중 사람의 outfit은 자정을 넘겨도 그대로이고 클라이언트가 그리지 않는 방식으로 가린다(서버 값은 다음 appearance/join 때 정리됨).

- **R13 하천·공원 템플릿 후보(2026-12-10, Sonnet 서브세션, 후보만 — 맵 JSON·게임 코드·regions.json·client/public/assets·R11 폴더 미변경):** `riverside_park`(하천·공원 산책로) 후보 1세트를 `tools/third_party/riverside_park_candidates/`에 만들었다 — 위쪽은 외벽 대신 원경(코드 하늘·능선·다리·정적 물 타일 + PixelLab 강 건너 스카이라인 2장), 바닥은 코드로 그린 잔디↔흙길 타일셋·자전거길(구분선)·잔디 섬·흙 샛길, 코드 나무·화단·억새, PixelLab 운동기구 2·정자 1, 기존 가로등·벤치·자판기 등 재사용. 30x20 목업 **`_mock_riverside_park.png`**(1440x960, 3배). 도구 `tools/build_riverside_park_pixellab.py`(호출 상한 가드)·`tools/build_riverside_park_candidates.py`(결정적 조립). **크레딧: 시작 1,205 → 종료 1,132(동시 작업 섞임), 직접 센 R13 호출 5회 ≈ 33회(상한 40 이내).** 작업 번호 주의: `10-regions.md` §6의 옛 'R13 역 데이터'와 번호가 달라졌다(이번 R13은 공원 후보). 검증: 목업 육안 확인, 재실행 바이트 동일, 스폰 줄(y288) 비움 확인. 상세는 `10-regions.md` §11. 사용자 목업 확인 대기.
- **T50 이름판 ㅊ·ㅌ 획(2026-12-10, Sonnet 서브세션, 미배포·커밋 안 함):** 갈무리는 12px 격자인데 이름판을 11px로 그려 서초구·금천구·과천시·부천시의 'ㅊ' 가로획이 사라지던 것(개발 전용 `?signdemo=`로 재현)을 고쳤다. `FONT.basePx` 11→12, `NAME_PX` 22→24·`SMALL_PX` 11→12·`EN_LINE` 12→13·`CHIP` 13→14, 글자 기준선 `asc=round(px*11/12)`(실측: 12px는 기준선 위 11행, 24px는 22행). `FONT`을 쓰는 곳은 `placeSignDraw.ts`와 폰트 로더뿐이라 전광판·말풍선·현황판은 영향 없음 → 이름판 전체(구·시·역)를 12px로 통일. 확인: 영등포구/Yeongdeungpo-gu 로마자 115px(안쪽 116, 한 줄 유지), 서초·금천·과천·부천 모두 'ㅊ' 정상, 375px·데스크톱 모두 판 높이 55→58로 슬롯 80 안. 역 이름판은 글자가 커져 최악 '동대문역사문화공원'이 슬롯 80에서 영문 줄도 빠짐(운영 데이터의 역은 역삼 1곳이라 영향 없음). `placeSignDemo.ts`에 서초·금천·과천·부천 데모 추가, `placeSign.test.ts` 기대값 갱신+글꼴 격자 테스트 2개. vitest 528 통과, 실패 1건은 T48(`wardrobeLayers.test.ts`).
- **T49 골목 간판 글씨(2026-12-10, Sonnet 서브세션, 미배포·커밋 안 함):** 골목·시장 외벽 간판 '철물→설물·세탁→세닥·채소→새소'로 읽히던 문제를 고쳤다. **원인:** `tools/build_alley_market.py`의 `GLYPHS`가 갈무리를 11px 캔버스로 갈무리한 것이었는데, 이 글꼴은 12px 격자라 11px로 그리면 가로획이 줄어 'ㅊ' 꼭지 가로획·'ㅌ' 가운데 획이 사라지고, 거기에 위 행·오른쪽 열까지 잘라 10x10으로 만들었다(글꼴 파일 자체는 정상). **수정:** 글꼴을 12px로 그려 알파 128 기준 이진화한 11x11 비트맵으로 10글자를 다시 갈무리(`GLYPH_ADV` 12 = 폭 11 + 사이 1, `text_width` -1, 글자 높이 11, 철물·세탁 판 y7 높이 14로 1행 키움; 나무 판 25x14는 그대로 맞음). `alley_row_v0~2.png` 재생성, 재실행 바이트 동일 확인. 미리보기 `tools/third_party/alley_market_candidates/_final_v0.png`(3배)에서 과일·분식·채소·철물·세탁 모두 맞게 읽힘. **검증:** `tsc` 통과, `vitest src/assets` 170/171 통과(실패 1건은 T48 꾸미기의 wardrobe 빌더 바이트 비교 테스트). **남은 이슈:** 이름판(`placeSignDraw.ts`)은 `FONT.basePx=11`로 같은 글꼴을 그려 같은 결함이 있다(11px 렌더에서 '철'의 ㅊ 가로획·'탁'의 ㅌ 가운데 획 없음, 12px에서는 정상) — 코드는 건드리지 않고 메인에 보고.
- **R14 하천·공원 템플릿 제작(2026-12-10, Sonnet 서브세션, ADR-112·113):** `riverside_park`을 실제로 쓸 수 있게 만들고 사용자가 확정한 공원 16곳(광진·성동·양천·금천·동작·송파·강동·강서·노원, 용인·성남·안양·과천·군포·의왕·하남)에 배정했다(R12 방식 그대로). ① `tools/build_riverside_park.py`(결정적, `--preview`로 목업, 변형 표 `tools/map_variants.py` `RIVERSIDE_PARK_VARIANTS`)가 R13 후보에서 `tiles/park_tiles.png`(22타일)·`decor/park_far_v0~2`·`park_bank`·바닥 그림 5종(자전거·화살표 좌우, 돗자리)·나무·화단·울타리·억새·운동기구·정자 등·`maps/riverside_park_v0~2.json`·`client/src/game/parkFarWindows.ts`(자동 생성)를 만든다. ② 다듬기: 자전거길 점선 2px(칸마다 16px)·바닥 자전거 그림 2px 선으로 키움, 운동기구·정자는 PixelLab 큰 재생성본(64x48·64x48·80x64)으로 교체, 흙길 질감(얼룩·자갈·마른 풀·밟힌 자국), 원경 밤 창문 불빛(`buildingLights.ts`가 `decor_park_far_v{n}`에 한해 표만 사용). ③ 맵: 차도·버스·택시·신호등 없음(ADR-088), 원경 물(0~3행)·강둑(4행)·가장자리 통행 불가, 나무는 줄기 1칸만 막음, 벤치 3(앉기), 가로등 5(밤 불빛), 슬롯·스폰·거치대 강남과 같은 좌표. ④ 클라이언트: `manifest.ts`(`RIVERSIDE_PARK_VARIANTS`·`TemplateFamily` 'park'·`TILESETS.park`·`PARK_COMMON_DECOR`·`PARK_FLAT_DECOR`·`isGroundDecor`·`variantDecorNames`)와 `PlazaScene.refreshNightBuilding` 정규식 1곳(`showMapFor`는 계열 일반화라 변경 없음). ⑤ 서버: `template_map_path`는 파일이 생겨 그대로 동작(주석만). ⑥ `tools/build_regions.py`(`RIVERSIDE_PARK_SLUGS`·`template_of`·템플릿별 변형 범위·이웃 검사)로 `regions.json` 재생성. **PixelLab: 3회 호출 ≈ 21회(상한 60 이내, 호출별 잔액 차이 5·15·5는 T47·다른 세션 동시 사용이 섞여 추정 단가 7로 셈), 시작 1,022 → 종료 987(차이 35 중 다른 세션 사용 포함).** **검증:** 서버 `pytest` 554 통과·`ruff` 통과, 클라이언트 `tsc` 통과·`vitest` 41파일 527 통과(wardrobe 포함 전부 통과), `build_regions.py --check` OK. 데모(서버 8083·vite 5176, 끝나고 종료)에서 송파(변형 2)·광진(변형 1) 입장·걷기·강물 못 들어감·벤치 앉기·이름판 '영등포구' 최악 값·밤(가로등 번짐·빌딩 창문 56곳 점등)·375px, 송파 → 강남(택시·신호등 생성) → 마포(골목, 택시 소멸) → 광진 전환 확인, 콘솔 오류 없음. 새 테스트: `server/tests/room/test_riverside_park.py`, `assets.test.ts` park 결정성·맵 검사, `buildingLights.test.ts` 공원 표, `test_regions.py` 16곳 배정. **남은 이슈:** 창문 불빛은 격자 근사(그림 창과 1~2px 어긋날 수 있음), 점선은 코드상 원래 2px였음(굵게 보이게 칸을 꽉 채움), 16곳이 변형 3개를 나눠 씀(이웃 변형 분리), 첫 입장 지연 로드. 장소별 최종 표는 `10-regions.md` §12.1.
- **R12 골목·시장 템플릿 제작(2026-12-10, Sonnet 서브세션, ADR-109~111):** `alley_market`을 실제로 쓸 수 있게 만들고 사용자가 확정한 12곳(마포·중랑·도봉·강북·성북·동대문·서대문·은평·관악, 안산·광명·시흥)에 배정했다(변형 번호는 같은 템플릿 이웃끼리 겹치지 않게 alley 0~2로 나눔, riverside_park 16곳은 station_cross 유지, 강남 변형 0 불변; 장소별 최종 표는 `10-regions.md` §11.1). ① 에셋 도구 `tools/build_alley_market.py`(결정적, 변형 표 `tools/map_variants.py` `ALLEY_MARKET_VARIANTS`)가 `tiles/alley_tiles.png`·`decor/alley_row_v0~2`·`alley_foot_strip`·`alley_walls`·소품 9종·`maps/alley_market_v0~2.json`을 만든다(PixelLab 추가 **0회**, R11 원본 재사용). ② 다듬기: 영어 간판을 덮고 한글 '과일·분식·채소·철물·세탁'을 갈무리 11px 비트맵으로 덧그림, 좌·우·아래 담장 그림, 위 시장길 바닥을 모래빛 돌포장으로(주택 벽돌과 구분). ③ 맵: 차도·`bus_lane`·`crosswalk`·`taxi_bay`·택시·신호등이 없어 버스·택시·신호등이 안 나옴(ADR-088), 전광판·이름판·스폰·거치대는 강남과 같은 좌표, 벤치 2·가로등 6. ④ 클라이언트: `manifest.ts`(`ALLEY_MARKET_VARIANTS`·`TILESETS`·`familyOfPlace`·`ALLEY_COMMON_DECOR`·`isGroundDecor`·`variantDecorNames` 확장), `PlazaScene.showMapFor`가 계열이 바뀌면 타일셋 지연 로드·바닥 레이어 교체·`Traffic`/`TaxiStand` `destroy()` 후 재생성(`buildTraffic`), 빌딩 창문 불빛은 `alley_row`에도 켜짐. ⑤ 서버: `template_map_path`가 alley 파일을 읽고 없는 템플릿은 강남으로 대신. ⑥ `tools/build_regions.py`(`ALLEY_MARKET_SLUGS`·`template_of`·템플릿별 변형 검사)로 `regions.json` 재생성. ⑦ `tools/demo_server.py`는 `DEMO_PORT`로 포트를 바꿀 수 있다(기본 8081). **검증:** 서버 `pytest` 535 통과·`ruff` 통과(꾸미기 T47의 `test_wardrobe` 1건 제외), 클라이언트 `tsc` 통과·`vitest` 394+ 통과(T47 wardrobe 2건 제외), `build_regions.py --check` OK, 데모(8082+5175)에서 새 템플릿 입장·걷기·벤치 앉기·이름판('영등포구')·밤·375px·station ↔ alley 장소 전환 확인(버스·택시 소멸/재생성). 새 테스트: `server/tests/room/test_alley_market.py`, `test_regions.py` 배정·변형 검사, `assets.test.ts` alley 결정성·맵 검사. **남은 이슈:** 철물·세탁 진열창 밤 불빛은 일부만(alley용 `FACADE_WINDOWS` 표 없음), '탁' 글자 모양(글꼴 원본), riverside_park 배정은 R10 후.

- **R11 골목·시장 템플릿 후보(2026-12-10, Sonnet 서브세션, 후보만 — 맵 JSON·게임 코드·regions.json·client/public/assets 미변경):** `alley_market`(주택가 골목·시장) 후보 1세트를 `tools/third_party/alley_market_candidates/`에 만들었다 — PixelLab 외벽 3장(시장 좌판 상가·철물/세탁 상가·벽돌 주택, 160x48) + 좌판·분식 포장마차 2개, 코드로 그린 바닥 타일 7·발밑 띠·전봇대·화분·상자·의자·좌판 차양 재채색, 30x20 목업 **`_mock_alley_market.png`**(1440x960, 3배) + 확인 시트 2장 + `layout.json`(배치표) + `assignment_draft.json`(장소 배정표 초안: station_cross 9+역삼역·alley_market 12·riverside_park 16). 도구 `tools/build_alley_market_pixellab.py`(호출 상한 가드)·`tools/build_alley_market_candidates.py`(결정적 조립). **크레딧: 시작 1,413 → 종료 1,305(차이 108은 T47 동시 사용이 섞임), 직접 센 R11 호출 5회 ≈ 28회(상한 40 이내).** 검증: 목업·시트 육안 확인, 재실행 바이트 동일(표준 라이브러리만), 금지 파일 미수정. 상세·배정표·판단 갈린 곳은 `10-regions.md` §10. 사용자 후보·배정표 확인 대기 → R12.

- **T46 밤 빌딩 창문 불빛(ADR-101 ④, 2026-12-10, Sonnet 서브세션):** 밤에 맵 위쪽 빌딩 줄(`street_row`·`_v1~v5`)의 창문 일부가 따뜻하게 켜진다(코드로만, PixelLab 0회, 외벽 그림 수정 없음). 새 순수 모듈 `game/buildingLights.ts`(+test 11개): 유리색 판정(`isGlass`, 청록~하늘색)·`closeGaps(2)`로 반사 틈 메움·연결 성분 묶기(`findWindows`, y<26 하늘·얇은 차양 띠·너비>56 덩어리 제외)·장소 id+창 좌표 FNV 해시로 켜질 창 결정(`pickLit`, 가게 진열창·문(큰 유리) 85%·작은 창 50%, 깜빡임 없음). 가게 진열창은 안쪽 물건 색 때문에 유리색만으로 일부만 잡혀, 외벽(F3=변형 0·3, F1=1·4, F2=2·5)별로 눈으로 확인한 진열창 사각형 표(`FACADE_WINDOWS`)를 합친다(표와 겹치는 자동 창은 표가 이김; 외벽이 같으면 하늘만 달라 창 위치 동일). `TodFx.setBuilding(img, seed)`: 창 목록은 텍스처당 한 번 캐시, 오버레이 캔버스는 (그림, 장소)가 바뀔 때만 다시 만들고(이전 텍스처 제거) 밤 불빛 레이어(depth 99,995, ADD, `light`×0.6)에 얹는다. 큰 유리는 더 밝게(픽셀 알파 235), 작은 창은 은은하게(165). 낮(light<0.02)에는 숨긴다. PlazaScene은 `addDecorImages`·`choosePlace`에서 `refreshNightBuilding()`만 부른다. **검증:** tsc 통과, vitest buildingLights 11개 통과(전체는 다른 세션의 wardrobe 빌더 테스트 1건만 실패, 본 작업과 무관). 화면(데모 8081 + vite 5180, `?tod=night`): 강남구(변형 0)·종로구(1)·중구(2) 데스크톱, 성동구(4)·강남구 375px에서 켜진 창 7·7·8·8개 확인, `evening` light≈0.57(약하게 켜짐), `day` light≈0.006(숨김). 미배포.
- **T48 꾸미기 마무리 4종(ADR-073, 2026-12-10, Sonnet 서브세션, 미배포·커밋 안 함):** ① **여 트레이닝 바지**(`bottom_jogger` f; `kinds`를 `("m","f")`로 바꾼 뒤 `gen`을 먼저 호출, f_a·f_b 2회) ② **여 치마**(`bottom_skirt` f_a·f_b 2회) ③ **중절모 재생성**(진한 회색 펠트, 가운데가 들어간 몸통, 1px로 좁고 평평한 챙, 시드 7, 1회) ④ **방한 털모자 재생성**(남색 몸통 + 이마 위 크림색 털 테두리 + 귀덮개, 시드 7, 1회) — 모두 첫 시도에 채택(재시도 0회). **크레딧: 시작 977 → 종료 917, 직접 센 호출 6회 = 60회(상한 90 이내), 옷별 여 트레이닝 바지 20·여 치마 20·중절모 10·방한 털모자 10.** 도구 변경(`tools/build_wardrobe_pixellab.py`): 누적 상한 570→620, 모자 색 키에 여러 구간(남색+크림) 허용, 하의 f 레이어에서 편집이 섞은 재킷 단 노랑·주황 픽셀을 지우는 `drop_jacket`(여 트레이닝 바지·치마만, 남 레이어·T47 산출물은 바이트 불변; 다른 색 변형 위 노란 점 해소), 확인 시트의 치마 조합이 실제 치마를 쓰도록. 화면 반영: `LAYER_ASSETS`(`game/wardrobe.ts`)에 `bottom_jogger` 여·`bottom_skirt` 여 추가, 서버 `WARDROBE_ASSETS`(`room/wardrobe.py`)도 같이(폴더와 일치 테스트 통과) — 이제 여자 하의 탭은 정장 바지·트레이닝 바지·치마 3칸. 모자 높이 다시 측정(몸 프레임별 머리 꼭대기 − 레이어 맨 위 최댓값): 중절모 3·방한 털모자 1 그대로라 `HAT_RISE_BY_KEY` 변경 없음. 추천 규칙: 치마는 이미 `REC_HOT`(체감 25° 이상 또는 HOT)에 있어 09 5절 ④ 표(반팔·반바지·치마·야구모자)와 일치, 변경 없음. 확인 시트(`tools/third_party/pixellab_wardrobe/preview/`): `item_bottom_jogger.png`·`item_bottom_skirt.png`·`item_hat_fedora.png`·`item_hat_trapper.png`·`combo_f_padding_skirt.png`·`combo_m_suit_fedora_shopping.png`·`combo_m_padding_trapper_backpack.png`(+`combo_f_padding_trapper_backpack.png`·걷기 GIF). **검증:** 서버 `pytest` 554 통과·`ruff` 통과, 클라이언트 `tsc` 통과·`vitest` 537/537 통과(R14 때문에 생긴 실패 없음). 테스트 수정: 서버·클라이언트의 '남 전용 하의' 예시를 트레이닝 바지에서 반바지로 바꿈(트레이닝 바지가 여도 생겨서), `wardrobe.test.ts` 여 하의 3칸·에셋 목록(`bottom_jogger` 남·여, `bottom_skirt` 여). 데모(서버 8084 + 클라이언트 5177, 확인 후 종료·뷰포트 에뮬레이션 해제)에서 여자 캐릭터 하의 탭 3칸·치마 적용·중절모(걷기·벤치 앉기)·방한 털모자(미리보기·광장 걷기·375px 앉기) 확인, 이름표가 모자와 겹치지 않음. **남은 이슈:** 중절모는 어두운 머리색 위에서 대비가 약하고 챙이 머리보다 양옆 약 2px 나온다(필요하면 밝은 회색·갈색 후보 1회 더, 약 10회); 여 치마 옆모습 치마 끝 픽셀이 약간 들쭉날쭉하다.
- **T47 꾸미기 남은 옷 본 제작(ADR-073, 2026-12-10, Sonnet 서브세션, 미배포·커밋 안 함):** 09-wardrobe 2절 남은 옷 중 **상의 남 5·여 5(양복·블레이저·후드티·운동복 집업·롱코트·반팔 티) + 하의 정장 바지 남·여·반바지 남 + 모자 5(야구모자·버킷햇·귀마개·중절모·방한 털모자) + 가방 4(백팩·크로스백·에코백·쇼핑백)** 를 `tools/build_wardrobe_pixellab.py`(첫 묶음 방식 그대로: 상의·하의는 성별별 `edit-animation-v2` + 부위 구역 마스크 B + 외톨이 후처리, 모자·백팩·크로스백·에코백은 하이브리드, 쇼핑백은 남 걷기 프레임 편집 + 여는 남 레이어를 옮겨 얹음)로 제작해 꾸미기 창에 넣었다. 화면 반영: `LAYER_ASSETS`(`game/wardrobe.ts`)·서버 `WARDROBE_ASSETS` 갱신(폴더와 일치), '오늘 추천' 체감 -10° 이하에 비니 추가(09 5절 ④ 표 전체가 구현과 일치함을 확인하고 테스트 수정), `HAT_RISE_PX` 단일값 → 모자별 `HAT_RISE_BY_KEY`(비니·야구모자·버킷햇·방한 털모자 1, 귀마개 0, 중절모 3) + `hatRisePx(key)`(모르는 모자는 최댓값 3으로 안전하게).
  - **크레딧(실측 `GET /v2/balance`):** 시작 1,413 → 끝 977, **436회 사용**(호출 36회 x 정가 10 = 360 + 약 76은 호출 전후 잔액 차가 10보다 컸던 호출분: 운동복 집업 m_a 19·m_b 34, 모자 3개 16, 에코백 15, 쇼핑백 15, 반바지 20·15 — 같은 계정을 쓰는 다른 작업이 있었거나 단가가 변동한 것으로 보이나 확인 못 함). 옷별 실측(회): 모자 야구모자 16·버킷햇 16·귀마개 16·중절모 10·방한 털모자 10 / 가방 백팩 10·크로스백 10·에코백 15·쇼핑백 25(2호출) / 상의 양복 20·블레이저 20·후드티 40(남·여)·운동복 집업 73(남·여, 정가 40)·롱코트 40(남·여)·반팔 티 40(남·여) / 하의 정장 바지 40(남·여)·반바지 35(남, 정가 20). **재시도 0회**. 누적 400 초과(측정 436)로 규칙대로 멈췄다.
  - **못 만든 옷(남은 목록, 호출 4회 = 40~60회 예상, 잔여 977):** (1) 여 트레이닝 바지(`bottom_jogger` f) — `tools/build_wardrobe_pixellab.py`의 `CLOTHES["bottom_jogger"]["kinds"]`를 `("m","f")`로 바꾸고 `gen bottom_jogger f_a`·`f_b`(바꾸기 전에 호출하면 f 그룹이 없어 아무것도 안 함, 바꾼 뒤 호출 전에 `build`하면 남자 레이어를 옮겨 써 버리니 호출을 먼저). (2) 여 치마(`bottom_skirt` f) — 정의는 이미 있음, `gen bottom_skirt f_a`·`f_b`. (3) 선택: 모자 외관 재시도 — 중절모는 챙이 넓고 말려 카우보이 모자처럼 보이고, 방한 털모자는 정면에서 머리카락처럼 보인다(각 10회, `gen hat_fedora --seed 2`). 위 (1)(2)가 없어 `itemsFor('bottom','f')`는 정장 바지 하나뿐이다.
  - **도구 변경(`tools/build_wardrobe_pixellab.py`):** 옷 표에 새 옷 정의 추가(성별별 문구·색 키는 `pick()`), 누적 상한 `BUDGET_MAX` 570(첫 묶음 90 + 480), 색 키에 최대 채도 지정, 모자 챙이 16칸 창을 넘는 가장자리 픽셀은 허용(중절모 13px·야구모자 2px 잘림, 그 밖은 오류), **손에 드는 가방의 비어 있는 프레임 채우기**(`fill_sparse_frames`: 쇼핑백 정면 대기·걷기 1·4번과 서류가방 정면 5번이 거의 비었음 → 같은 방향의 가까운 정상 프레임 레이어를 머리 위치만큼 옮겨 채움 — 첫 묶음 `bag_briefcase_{m,f}.png`가 다시 만들어져 정면 5번 프레임이 바뀜), `preview` 조합 추가. 고정 색: 양복 남색·블레이저 연분홍·후드티 연회색·운동복 집업 빨강(소매 흰 줄)·롱코트 남 차콜/여 베이지·반팔 하늘색 / 정장 바지 진회색·반바지 카키 / 야구모자 파랑·버킷햇 연두·귀마개 분홍·중절모 낙타색·방한 털모자 갈색 / 백팩 짙은 초록·크로스백 보라·에코백 크림·쇼핑백 분홍(로고 없음).
  - **비교 시트:** `tools/third_party/pixellab_wardrobe/preview/item_<키>.png`(옷마다 남·여 x 변형 0·3 x 4방향 걷기 7프레임 + 앉기) 17종, 조합 `combo_*.png`(가장 화려한 롱패딩+방한 털모자+백팩 남·여, 양복+정장 바지+중절모+쇼핑백, 롱코트+귀마개+에코백, 반팔+반바지+야구모자+크로스백 등), GIF `walk_{m,f}_padding_trapper_backpack.gif`. 원본 응답·요청·실측 비용은 옷별 `tools/third_party/pixellab_wardrobe/<키>/`.
  - **화면 확인(내 데모 서버 8082 + 클라이언트 5175, 체감 -31° 모의):** 꾸미기 창 상의 7칸·모자 7칸·가방 6칸이 데스크톱(800폭)·375px 모두 가로 넘침 없음(375px은 창 안 세로 스크롤, 문서 `scrollWidth` 375=375; 가장 많은 칸·가장 긴 이름 '방한 털모자'가 있는 모자 탭으로 확인). '오늘 추천' 배지는 롱패딩·비니·귀마개·방한 털모자. 롱패딩+방한 털모자+백팩 걷기, 가장 높은 중절모 걷기·벤치 앉기에서 이름표와 겹치지 않음. 두 번째 탭(여자)이 같은 방에서 첫 탭 남자의 롱패딩·중절모를 그대로 봄. 이미 떠 있던 8081 데모는 이번 변경 전 서버라 허용 목록이 옛 값이어서 쓰지 않았고, 5174는 다른 작업이 쓰는 중이라 5175를 썼다(둘 다 끝낸 뒤 내가 띄운 8082·5175만 껐다).
  - **검증:** `cd server && uv run pytest -q` 536 통과·`uv run ruff check .` 통과, `cd client && npx tsc --noEmit -p .` 통과·`npx vitest run` 41파일 523개 통과(옷 에셋 검사 141개: 크기·투명·몸 창 안·결정적 재생성). 커밋·`npm run build`·배포·운영 입장 안 함.
  - **남은 이슈:** (1) 못 만든 옷 2종(+ 선택 재시도 2). (2) 백팩은 정면에서 어깨끈이 거의 안 보인다(옆·뒤는 크게 보임). (3) 후드티는 후드가 희미해 연회색 긴팔처럼 보일 수 있다. (4) 이 계정은 호출 외로도 잔액이 줄 수 있으니 다음 제작 전 `balance`를 직접 확인.
- **T45 맵 위 장소 버튼(ADR-108, 2026-12-10, Sonnet 서브세션 + 메인 검증):** 맵 왼쪽 위 버튼 줄에 `#place-btn`(지도 핀 + `placeTitle` 이름, aria-label '장소 바꾸기 (지금: …)')을 두고 누르면 `openPlaceSwitch`(현황판 '장소 바꾸기'와 같은 창). 입장 전 숨김·welcome 때 표시, 장소를 바꾸면 이름 즉시 갱신. 새 파일 `ui/placeButton.ts`·`placeButton.css`·`placeButtonModel.ts`(+test), PlazaScene 연결 몇 줄. 데스크톱은 꾸미기·음악 아래(10,94)-(106,128), 휴대폰(<960px)은 음악 오른쪽 옆 44x44 아이콘만. **검증:** tsc·vitest 40파일 385개 통과. 메인 세션 화면: 1280x800에서 최악 이름 '영등포구'로 입장해 버튼 (10,94)-(106,128)·겹침 없음 확인, 서브세션이 375px(106,6)-(150,50)·전광판과 겹침 없음·가로 넘침 없음 확인. 미배포.
- **T44 PC 채팅 기록 창 크기 조절(ADR-107, 2026-12-10, Sonnet 서브세션):** 맵 왼쪽 아래 채팅 기록 창의 오른쪽 위 모서리에 픽셀풍 손잡이(`#chatlog-grip`, `chatLog.ts`가 DOM 생성, index.html 불변)를 두고 끌어 폭(오른쪽)·높이(위)를 바꾼다. Pointer Events(`setPointerCapture`, 이벤트 전파 차단·preventDefault로 텍스트 선택·캔버스 클릭 이동 방지), 커서 `nesw-resize`, 포커스 시 방향키 8px, `aria-label`, 더블클릭 = 기본 340x136. 크기는 CSS 변수 `--cl-w/--cl-h`(목록 높이 기준)로 반영, `localStorage['weather_chat_chatlog_size']`(try/catch, 이상한 값은 기본). 최소 220x96, 최대 = `#stage`의 폭 70%·높이 80%(안내줄 18px 제외); `ResizeObserver(#stage)`로 정수 배율 재배치 때 표시만 범위에 다시 맞춤(원하는 크기는 유지돼 맵이 커지면 복귀). 바닥에 붙어 있으면 크기 변경 뒤에도 바닥 유지. 순수 함수는 `chatLogModel.ts`(`logMaxSize`·`clampLogSize`·`parseStoredSize`·`dragLogSize`·`keyLogSize`) + 테스트 5개. 휴대폰(≤600px)은 손잡이 `display:none`, 기존 규칙 불변. 변경: chatLog.ts, chatLogModel.ts(+test), style.css. **검증:** tsc 통과, vitest 38파일 379개 통과. 데모(8081)+5175: 1280x800(맵 960x640)에서 끝까지 끌기 = 최대 목록 672x494(창 672x512), 최소 220x96; 끄는 동안 캐릭터 위치 불변, 새로고침 뒤 220x96 유지, 더블클릭 340x136 + 저장값 갱신, 방향키 8px 조절·바닥 따라가기(gap 0)·위로 스크롤하면 따라가지 않음, 1920x1100(맵 1440x960)에서 1007x750까지 키운 뒤 1280x800으로 줄이면 표시 672x494로 재조정(저장값 1007x750 유지), 375px에서 손잡이 display:none·창 left 6/폭 363/높이 54 그대로. 서버·뷰포트 에뮬레이션 해제 완료. `npm run build`·배포 안 함.
- **T42 배경음악 켜고 끄기(ADR-105, 2026-12-10, Sonnet 서브세션):** 맵 왼쪽 위 꾸미기 버튼 아래(휴대폰은 오른쪽 옆)에 음표 버튼 `#music-btn`(`aria-pressed`·`aria-label` '배경음악 켜기/끄기', 꺼짐 = 흐린 음표 + 빨간 사선, 켜짐 = 밝은 하늘색 음표). 처음엔 꺼짐, 오디오는 처음 켤 때 `new Audio()`로 만들어 그때 mp3를 내려받는다(loop, 볼륨 `MUSIC_VOLUME=0.3` 한 곳, 페이드 `MUSIC_FADE_MS=700`ms 램프). 켬/끔은 localStorage `weather_chat_music`('1'/'0', 읽기·쓰기 try/catch). '켜짐'으로 기억됐으면 첫 클릭·키 입력 뒤에 재생 시작(`play()` 거부도 잡아 다음 동작에 재시도). 탭 hidden이면 즉시 일시정지, 다시 보이면 켜짐일 때만 페이드 인. 새 파일: `client/src/ui/music.ts`(DOM·재생), `musicModel.ts`(+`musicModel.test.ts`: `pickBgmKey`(지금 늘 `bgm_calm`)·`fadeStep`·저장 헬퍼), `music.css`. 연결은 `main.ts`의 `setupMusic()` 한 줄, `manifest.ts`에 `BGM_FILES`·`BgmKey`, `CREDITS.md`에 곡·출처(Pixabay andriig 639298)·라이선스(Pixabay Content License, 모노 48kbps)·'제목 확인 필요'. T44가 고치는 style.css·chatLog*·PlazaScene은 건드리지 않음. **검증:** `tsc` 통과·`vitest` 39파일 383개 통과. 화면(데모 8081 + 5175, 실제 오디오): 처음 `pressed=false`·mp3 요청 0건·localStorage 없음 → 클릭하면 `paused=false`·`volume=0.3`·`loop=true`·duration 303초, 라벨 '끄기'·localStorage '1' → 탭 hidden 시 paused, 다시 보이면 재생(0.3) → 끄면 200ms 뒤 volume 0.21(페이드 중)·1.2초 뒤 paused·volume 0·localStorage '0' → '켜짐' 기억 후 새로고침: `pressed=true`인데 Audio·mp3 0건, 첫 pointerdown 뒤 재생(0.3). 위치(getBoundingClientRect): 데스크톱(1920폭 3배·1024폭) 꾸미기 [10,10,92x32]·음악 [10,52,44x32]·제보 [734,576,214x52] 겹침 없음(3배 배율에서도 제자리); 375x812에서 꾸미기 [6,6,44x44]·음악 [56,6,44x44]·제보 [295,114,74x44]·전광판(오른쪽 위) 겹침 없음, 가로 스크롤 없음(scrollWidth 375). 서버·뷰포트 에뮬레이션 해제함. 남은 것: 데스크톱 버튼 높이 32px(마우스용, 휴대폰은 44px), iOS Safari 실기 자동 재생·백그라운드 동작 미확인, 날씨별 곡은 파일 없음. 미배포.

- **T43 화면 문구에서 광장 빼기(ADR-106, 2026-12-10, Sonnet 서브세션):** 사용자에게 보이는 '광장'을 뺐다. 바꾼 문구: `placeTitle` 구·시는 라벨만('강남구'·'수원시', 역은 그대로), 기상청 비교 '· 제보를 기다려요'·`사람들은 '…'`, 현관 '지금 아무도 없어요', 현황판 '지금 날씨: …'(boardPanel·index.html), 입장 창 제목 '체감날씨', 탭·og 제목 '체감날씨', 설명 '지금 우리 동네 사람들이 … 픽셀 거리', 부팅 화면 h1 '체감날씨'·noscript '…켜야 볼 수 있어요'·'접속하는 중…', 정원 초과 '이곳이 가득 차서 입장할 수 없어요.', /about 소개(`about/data.ts`) 광장→맵·같은 장소·화면 갱신·실시간 접속·맵 전광판 등. 테스트 문구(placeSearch·frontPorchModel) 새 문구로 수정. 검증: tsc 통과, vitest 38파일 374개 통과, 데모(8081)+5175에서 장소 고르기 칩('강북구 1명')·강남구 입장·탭 제목·현황판 '제보를 기다려요'를 데스크톱/375px로 확인, '지금 날씨: 비 · 강풍 (기상청)'도 한 줄(375px에서 칸 323px 안, 높이 16px). 서버 쪽 '광장'은 주석뿐(사용자 문구 없음). 남은 것: placePicker.ts 주석·style.css 주석의 '광장'은 T41 작업 중이라 손대지 않음(주석뿐). 미배포(빌드 필요).

- **T41 장소 고르기 모달 높이 고정(2026-12-10, Sonnet 서브세션):** 검색·탭 전환마다 항목 수가 바뀌어 가운데 정렬 모달이 출렁이던 문제 수정. `client/src/style.css`만 변경 — `.modal.m-place`를 `height: min(560px, calc(100dvh - 16px))` 고정(flex column은 기존 `.modal` 그대로), 자식은 `flex: none`, `.place-list`는 `flex: 1 1 0; min-height: 0; overflow-y: auto; overscroll-behavior: contain`(이전 `max-height` 제거)에 얇은 픽셀 스크롤바(Firefox `scrollbar-width: thin` + webkit 8px 호박색)와 안쪽 여백 `4px 6px 8px 4px`(버튼 그림자 잘림 방지). 결과 없음 문구도 같은 영역 안. 장소 이름 문구·placePicker.ts·places.ts는 건드리지 않음. **측정(JS getBoundingClientRect, 광장 '장소 바꾸기'로 연 cancelable 창):** 데스크톱 1024x768에서 서울 구(25개)·지하철역(1)·경기 시(12)·검색 'ㄱ'(30)·'강남'(2)·'zzz'(0)·빈 검색 모두 모달 top 40 / height 560 / left 270 / width 420 동일, 375x812에서도 top 126 / height 560 / left 16 / width 343 동일(지금 사람 있는 곳 줄을 숨겼다 켜도 동일, 목록 영역만 308↔382px). 25개 목록은 스크롤 끝에서 마지막 버튼이 목록 아래 8px 위에 닿음. vitest 38파일 374개·tsc 통과(테스트 추가 없음, 순수 CSS). `npm run build`·배포 안 함(운영 화면 반영은 대기).

- **기상청 첫 수집·값 변화 시 현황판 즉시 갱신(ADR-104, 2026-12-10, Sonnet 서브세션):** 처음 들어간 장소의 기상청 카드가 최대 60초 '정보 없음'이던 문제를 고쳤다. ① `KmaHub(on_update=...)` — 수집(`_refresh`)·캐시 로드 뒤 격자 실황 서명(관측시각·기온·하늘·강수·stale)이 바뀌어 값이 생기면 그 격자로 호출(같은 값 재수집은 호출 안 함, 콜백 예외·코루틴 예외는 잡아 로그만, 수집 루프 안 막음). `KmaHub.regions_of(grid)` 추가. ② `RoomHub.refresh_region(region)` — 사람 있는 그 지역 방들에만 보드 1회 계산·`apply_board`(없으면 계산 안 함). ③ `main.py`가 `on_update` → 그 격자를 쓰는 지역들 → `hub.refresh_region`(RoomHub는 늦게 참조). ④ 입장 경합 방지: `RoomHub.join` 시작 때와 끝 때 지역 갱신 횟수가 다르면(입장 중 수집이 끝났는데 방에 사람이 없어 건너뛴 경우) 입장 직후 `refresh_region` 1회 — 입장 스냅샷(kma 없음)과 방 기준 서명이 같아져 전송이 빠지는 일을 막는다. ⑤ `/api/kma/forecast`: 데이터 없음(pending·disabled 등)은 `Cache-Control: no-store`, 정상 예보만 `public, max-age=60`. 클라이언트 변경 없음(예보 창 pending 문구 '잠시 뒤 다시 열어 주세요'는 no-store로 실제 동작과 맞음). **검증:** server `pytest` 516 통과(+10: on_update 5·regions_of·캐시 헤더·첫 수집 즉시 board_updated·같은 격자 다른 지역·빈 지역 건너뜀·입장 중 갱신 보존)·`ruff check`/`format` 통과. 화면: 데모(8081, KMA mock)에 새 장소(수원) WebSocket으로 입장 → welcome(kma 없음) 직후 약 1ms 안에 `board_updated`(기온 포함) 수신 확인(브라우저 JS, 카드 UI 스크린샷은 안 찍음; client-demo 5174가 사용 중이라 5175로 떴음). 미배포.

- **ADR-101 시간대(색 덧씌우기 + 밤 불빛) 구현(2026-12-10, Sonnet 서브세션):** ① `game/timeOfDay.ts` — NOAA 식 일출·일몰 순수 함수(KST, 외부 호출 없음), 경계 잠정값은 `TOD` 상수 한 곳(아침 일출 −30~+90분, 저녁 일몰 −60~+30분, 경계 ±10분에 걸쳐 서서히 섞임), 시간대별 톤 `TONES`(아침 푸른 밝음·낮 그대로·저녁 주황·밤 어두운 남색 0x070d2e α0.66). 좌표 = `/api/places` 지역 `center`(서버 `RegionInfo.center` 추가, 없으면 서울 시청). ② `game/todFx.ts` — 화면 전체 색 덧씌우기(depth 99,990, 날씨 연출 100,000 아래·HTML UI는 캔버스 밖이라 안 어두워짐), 밤 불빛(depth 99,995, ADD 블렌드): 버스·택시 창문(기존 그림의 유리색을 찾아 따뜻하게, `game/vehicleLights.ts`)·전조등·미등(진행 방향·뒤집힘 반영, 신호 정지 중에도 켜짐), 가로등 빛 번짐, 신호등 불빛 번짐(`currentSignal()` 색). 낮에는 불빛 객체를 만들지도 보이지도 않음. 움직임 줄이기와 무관(깜빡임·애니메이션 없음, 차량 불빛은 차를 따라갈 뿐). 새 에셋 0, **PixelLab 0회**(잔액 변동 없음, 조회 안 함). ③ **확인 수단:** 개발 서버(`import.meta.env.DEV`, 즉 vite dev = 데모 5174)에서만 주소 `?tod=morning|day|evening|night`로 시간대를 고정하고 콘솔 `__setTod('night')`/`__setTod(null)`로 바꾼다. 운영 빌드에서는 이 블록이 번들에서 빠진다(`npm run build`는 금지라 빌드 결과 확인은 안 함). ④ 검증: client `tsc` 통과·`vitest` 370 통과(서울 동지 07:43/17:17·하지 05:11/19:57 ±4분, 경계 시각·서서히 변함·창문 마스크 테스트), server `pytest` 506·`ruff` 통과. 화면: 데스크톱 4시간대 + 375px 밤(말풍선·닉네임·현황판 읽힘) + 밤+눈+버스+플레이어. **남은 이슈:** ④ 빌딩 줄(`street_row*`) 창문 불빛은 가게마다 모양이 달라 이번엔 안 함, 밤+비 겹침·휴대폰 실기 성능 미확인, 전조등·미등 위치는 눈대중이라 사용자 확인 필요, 경계 시각은 잠정값, 지역 중심 좌표는 구청·시청 대략값.

- **지인 피드백 ADR-096·097·099 구현(2026-12-10, Sonnet 서브세션):** ① **규칙 정리기 예비**: `run_harness`가 vLLM 연결 실패·타임아웃·`ProviderBusy`·호출 오류면 `mock.rule_clean()`으로 다시 정리해 UNCLEAR 아니면 집계 반영, 못 잡으면 폴백 카드. 경로는 `HarnessResult.source` + INFO 로그 + `result_json._meta.source`. Mock 추위 규칙에 추워·추운·시려·장갑 추가. 폴백 카드 화면 문구 '정리 도우미가 쉬는 중이에요'. probe 스크립트는 예비 끔. ② **채팅 → 제보 버튼**(`game/chatWeather.ts`, `chatBar.ts`, `reportModal.ts` prefill·접수 뒤 5분 쿨다운 기억). ③ **정수 배율 2~4배 + WASD**(`viewScale.pickViewZoom`, `main.ts` 디바운스 resize, `PlazaScene` resize 핸들러·`moveKeyDir`, CSS `--zoom`). 검증: server `pytest` 506 통과·`ruff` 통과, client `tsc` 통과·`vitest` 341 통과. 실제 화면(별도 포트 8091/5191, `WC_LLM_PROVIDER=vllm`+`127.0.0.1:9` 1초 타임아웃): '지금 비오거든? 비와서 우산 챙겨야함'→SUDDEN_RAIN으로 현황판 '비·우산'이 쌓임, 1920x1080→3배(1440x960, 스크롤 없음), 1366x768→2배, 창 크기 변경 시 3→2배 즉시 재배치, 375px 가로 스크롤 없음·채팅줄과 버튼 안 겹침, WASD(ㅇ·a) 이동 확인. 캡처: 메인 세션 노트 `FB-screens/`. 남은 것: 4배(2240x1344 이상)·960~1279폭은 단위 테스트로만 확인, R9(맵 변형)가 같은 `PlazaScene.ts`에 커밋 안 된 변경이 있어 내 변경은 줄 단위로만 얹음.

- **운영(2026-12-11 갱신):** https://weather.markflowing.com 공개 중(Mac mini launchd + Cloudflare Tunnel, vLLM은 Windows PC `vllm.service`로 켜져 있음, 헬스 llm:ok). 위 '한눈에 보기'의 내용이 모두 배포돼 있다(`client/dist` 빌드 + redeploy.sh 서버 재시작). 서버 코드가 바뀌면 재배포가 필요하다.
- **광장:** 강남역 사거리 30x20 한 화면 — 이어진 거리 외벽(Lumé·카페·편의점·약국)+빌딩 하늘+보도 띠, 거리 소품, 앉을 수 있는 4칸 벤치·버스 정류장, 시내버스 2대(정류장 정차·횡단보도 양보), 택시 베이(연석 차도), 실제 모양 횡단보도, 전광판 116x36(x362, 기온·체감온도 2배 숫자 + 전광판 안 '기온'·'체감온도' 글자, ADR-068·072; 최악 값 -18°/-31°도 테두리와 4px 여유), 날씨 연출(비·굵은 비·눈·바람). **(2026-12-10 추가)** 이 구성은 변형 0(강남)이고 `station_cross`는 변형 0~5(외벽·하늘·발밑 띠·소품 배치 조합, ADR-100)로 25구·12시에 배정된다. 버스는 파랑·초록·2층 빨간 광역버스(`bus_red2`) 3종이 번갈아 달리고, 신호등(초록 12·노랑 3·빨강 10초)에 따라 빨간불에 버스·택시가 정지선에서 선다(ADR-102). 밤에는 시간대 색 덧씌우기와 차량·가로등·신호등 불빛이 켜진다(ADR-101).
- **UI:** 현황판·모달·예보 창·채팅 입력줄 모두 픽셀 RPG 창(갈무리 폰트, ADR-066·069). 광장 위 '날씨 제보'(휴대폰은 우산+제보)·꾸미기 버튼, 채팅 기록 창(최근 100개·30분, ADR-069), 시간대별 예보 창. 빈 상단 배너 버그 수정(ADR-069). 현황판 '챙기면 좋은 것'(옛 '꺼내 둔 소품') — 비면 흐린 소품 6종 + '두 명 이상이 말하면 켜져요'(ADR-071).
- **로고·현관(ADR-070):** PixelLab 후보 4개(20회 사용, 잔여 약 1,610회 추정) 중 2번(하늘색 말풍선+해+구름)을 favicon(16/32/ico)·apple-touch-icon·og-image(1200x630)·og/twitter 메타로 적용. 별도 랜딩 페이지는 두지 않고 입장 모달 위 '현관'(로고·한 줄 소개·지금 N명·분위기). `GET /api/board`에 읽기 전용 `player_count`·`capacity`.
- **하네스:** `weather_mood`에 HOT 추가, 제보자 체감 우선 일관성 보정(`consistency.py`), 기상청 실황은 모델에 주지 않고 `forecast_gap`만 서버가 계산(`gap.py`, ADR-067). 프로브 56건 일치율 98%.
- **로컬 확인 도구:** `.claude/launch.json`의 `demo`(8081, fake Redis·mock·임시 SQLite) / `demo-cold`(같은 데모 + 기상청 mock -18°·풍속 10 → 체감 -31°, `DEMO_KMA_TEMP`/`DEMO_KMA_WIND` → 설정 `KMA_MOCK_TEMP`/`KMA_MOCK_WIND`, 모든 격자 같은 값; 데모는 기본 `WC_KMA_PROVIDER=mock`이라 실제 기상청 API를 부르지 않고, 필요할 때만 `DEMO_KMA_REAL=1`) + `client-demo`(Vite 5174 → 8081). 소품·날씨 시드: `python3 tools/demo_server.py --seed [rain|heavy|snow|wind]`. 운영 8080과 무관.
- **남은 확인(선택):** 카톡 등 링크 미리보기 실제 표시, 휴대폰에서 전광판 라벨(8px)·16px 파비콘 가독성, 소품 일부만 켜진 상태 화면(시드 도구가 늘 6종을 켬), 실제 휴대폰 날씨 연출 성능, 택시 복귀·버스 양보 육안 확인, Windows 재부팅 복구 테스트, 지인 피드백 라운드. 추가: 밤+비 겹침·휴대폰 실기 성능, 전조등·미등 위치 눈대중 확인(ADR-101), 신호등 시안 사용자 확인(ADR-102), 택시 승강장 택시의 빨간불 정지 장면 육안 확인.
- **운영 주의(ADR-065):** 운영 앱이 `client/dist`를 직접 서빙하므로 `npm run build`는 곧 운영 화면 반영이다. 8080은 운영 서버다.
- **지인 피드백 5건(2026-12-10, 지역 세션 분류):** ① '지금 비오거든? 우산 챙겨야함' 제보 오류 → 원인은 **Windows vLLM 연결 끊김**(운영 `/api/health` = `degraded`·`llm:down`, 로그 `ConnectTimeout` 반복). 제보는 접수(201)되지만 폴백 카드('제보를 정리하지 못했어요')라 집계에서 빠진다. Windows PC·vLLM·Tailscale 점검 필요(사용자). ② 채팅에서 '우산 필요'라고 해도 변화 없음 → 설계대로(ADR-018: 채팅은 집계 안 함). 바꿀지는 사용자 결정 대기. ③ 경기 2층 빨간 광역버스 → 경기 시 광장용 차량 에셋(PixelLab, ADR-083 예산 안) 후보. ④ PC에서 맵 크게 보기 → 지금 960px 이상은 2배 고정(ADR-012·034), 넓은 화면은 3배 등 정수 배율 확대 후보. ⑤ WASD 이동 → 지금 방향키만(PlazaScene `KEY_DIR`), 한글 자판(ㅈㅁㄴㅇ)·입력창 포커스 예외 처리와 함께 추가 후보. **→ 처리 현황(2026-12-10):** ② 채팅 '제보로 올릴까요?' 버튼으로 해결(ADR-097, 집계 규칙 ADR-018은 그대로), ③ 2층 빨간 광역버스 추가(ADR-098, 모든 광장), ④ PC 정수 배율 2~4배(ADR-099), ⑤ WASD 이동(ADR-099), ① vLLM 꺼짐은 규칙 정리기 예비로 집계에 반영하도록 서버를 고쳤으나(ADR-096) **Windows vLLM 자체는 아직 꺼져 있고** 복구는 모델 서버 PC 앞에서 해야 한다(`08-model-server-setup.md` §9). 위 항목들 모두 미배포.
- **지역 확대 설계(2026-12-10, 메인 세션 서브 세션):** 서울 25구 + 서울 역 전부 + 경기 12시로 넓히는 계획 `docs/10-regions.md` 작성, 사용자 결정 8건을 ADR-080~087로 기록(집계=구·시/방=장소, 경기 12시, 역 범위, PixelLab 상한 약 510회, 템플릿 3종, 장소 고르기→닉네임, 역판 중립 판+노선 칩, 구 표지 생활권 5색+경기 1색). 코드·에셋 변경 없음, PixelLab 사용 0회. 구현은 사용자 승인 대기. **→ 구현 승인·진행됨:** 0·1단계 코드 완료(아래 항목들, ADR-080~095).
- **지역 확대 0단계 완료(2026-12-10, 메인 세션 확인):** R1 지역 표·R2+R3 장소별 방/지역별 집계(옛 DB·Redis 강남 이전)·R4 하네스 지역화·R5 기상청 KmaHub·R6 맵 오브젝트화 + main.py 연결(ADR-088~091). 서버 pytest 427·ruff 전체 통과, 클라이언트 vitest 226·typecheck(꾸미기 진행 중 `wardrobe.test.ts` 제외) 통과, R6 강남 화면 전후 비교 동일(빗방울 위치만 다름). **미배포·미커밋**(`client/dist` 미빌드, 서버 미재시작) — 1단계와 함께 사용자 승인 후 배포. 남은 확인: vLLM 프로브(다른 지역명) 연결 타임아웃으로 미확인, 성북·동작·수원·용인·성남·하남 격자 공식 표 대조. **→ 갱신(2026-12-10 저녁):** 1단계(R7 이름판·R8 장소 고르기·R9 맵 변형)까지 구현·커밋됐고(`7b385b7`·`e13ce1c`) 서버 pytest 506·client vitest 370. 여전히 **미배포**. 성북·동작·수원·용인·성남·하남 격자 공식 표 대조는 ADR-092로 끝났다(37곳 전부 CSV 대조 테스트).
- **R1 지역 데이터 표(0단계, 2026-12-10, Sonnet 서브세션):** `tools/build_regions.py`(표준 라이브러리, 기상청 LCC 격자 변환, `--check`)가 `server/app/regions/regions.json`(지역 37 = 서울 25 + 경기 12, 장소 38 = 구·시 광장 37 + 역삼역)을 결정적으로 생성, 로더 `server/app/regions/__init__.py`(`get_region`·`get_place`·`DEFAULT_PLACE_ID`). 테스트 `server/tests/regions/` 추가, 전체 370 통과·ruff 통과. main/config/room/harness/kma 미수정. 위경도는 구청·시청 대략값이라 수원·용인·성남·하남 격자는 기상청 공식 표 대조 권장.
- **R1 격자 공식표 반영(ADR-092, 2026-12-10):** 기상청 공식 표 2단계 행 CSV(`tools/third_party/kma_grid/`)로 지역 격자 확정, 7곳 변경(성북 61,127/금천 59,124/동작 59,125/부천 57,125/용인 62,120/성남 62,123/안산 58,121), 37곳 전부 CSV 대조 테스트 추가(서버 439 통과).

## 초기 기록

- **단계:** Phase 1 — 프로젝트 초기화 및 설계 문서 확정
- **완료:**
  - GitHub 빈 저장소 생성 (`valorjj/weather-chat`)
  - 핵심 방향 확정: 체감날씨 제보 + vLLM 정형 하네스 + 2D 도트 강남구 단일 방
  - 프로젝트 기준 문서(`CLAUDE.md`, `docs/01~06`) 초안 작성
  - (2026-12-08) 프로토타입 뼈대 결정 확정: ADR-005~019
    - 백엔드 FastAPI + uv / 저장소 SQLite + Redis(Homebrew 네이티브)
    - 클라이언트 Phaser 3 + Vite + TypeScript(바닐라 DOM UI)
    - 방 정원 20명, 초과 시 관람 모드 / 이동은 타일 단위 + 서버 검증
    - 에셋 규격: 타일 16x16(2배 렌더), 캐릭터 16x32, 소품 16x16, CC0 → 유료 제작 에셋 교체
    - 소품 활성화: 60분 내 서로 다른 2명 / 채팅·제보 분리 입력 / 제보 5분에 1회

  - (2026-12-08) 태스크 명세(`docs/07-tasks.md`)·통신 규격(`02-architecture.md` §4~5) 작성 및 1차 자체 검토 반영
    - 정본 스키마 파일 분리, 폴백 카드 고정값·집계 제외, 후처리 보정 규칙 명시
    - WS 메시지 보강(`promote_rejected`, `board_updated`, 오류 코드), 이동 간격 서버 100ms/클라 120ms
    - Phaser 정수 배율(`scale.mode NONE`), 화면 레이아웃, 맵 오브젝트 좌표 규칙, 캐릭터 시트 배치 규칙
    - `main.py` 파일 소유권(T4·T5만 수정)·병렬 순서(T1∥T6, T2∥T3, T4→T5) 정리
  - (2026-12-08) T1 서버 기반 완료: `server/`(uv, Python 3.12) 설정·`create_app` 팩토리·`/api/health`·`NullBroadcaster`, `infra/redis.conf`, `.gitignore`, `README.md`. `uv run pytest` 9개 통과, `ruff check` 무경고, uvicorn 기동 후 `/api/health` → `{"status":"ok","llm_provider":"mock"}` 확인.
  - (2026-12-08) T6 클라이언트 기반 완료: `client/`(Vite 8 + TS strict + Phaser 3.90, vitest), `manifest.ts`·`protocol/`·`net/{ws,api,session}.ts`·`BootScene`(맵 ground만), `tools/gen_placeholder_assets.py`(결정적 출력 확인). `npm run assets/typecheck/build/test` 통과(테스트 9개: 에셋 PNG 크기·맵 레이어/오브젝트·결정성, ws 재접속 백오프·join, api 헤더·429, session). dev 서버로 캔버스 480x320 → 960x640(정수 2배) 선명 렌더 확인. 메모: `@types/node` 미설치(허용 목록 준수)라 `assets.test.ts`만 tsconfig에서 제외(vitest로는 실행됨).
  - (2026-12-08) T2 하네스 완료: `server/app/harness/`(정본 스키마 JSON, Pydantic strict 모델·폴백, 전처리·PII 마스킹, Mock/vLLM 제공자, `run_harness`·후처리 보정, `build_provider`). 테스트 `server/tests/harness/` 75개(정본↔Pydantic 일치·경계 샘플, 마스킹, mock 결정성, MockTransport 정상/비JSON/스키마위반/타임아웃/5xx→폴백, 후처리). 전체 `pytest` 118 통과(vllm 마커 제외), `ruff check` 무경고. 메모: 마스킹을 자르기보다 먼저 수행(전화번호 일부 잔존 방지), 모델은 `strict=True`(불리언 문자열 거부).
  - (2026-12-08) T3 저장·집계 완료: `server/app/store/{sqlite_repo,realtime}.py`, `aggregator.py`, `moderation/`. fakeredis 기반 테스트, 설계·스키마 변경 없음.
  - (2026-12-08) 메인 세션 T2·T3 검토: 전체 `pytest` 123 통과·`ruff` 무경고 재확인, 정본 스키마 = 문서 §3 일치 확인. 도로명 주소 마스킹이 "영하로 5도"·"0도로 3시간째"를 지우던 오탐 수정(숫자 뒤 단위 제외) + 회귀 테스트 5개 추가.
  - (2026-12-08) T4 제보·현황판 API 완료: `server/app/api/{reports,board}.py`, `main.py` lifespan(SQLite repo·RealtimeStore·provider 조립/정리, `app.state.clock` 주입 시계). §5.2 처리 순서 준수, 422는 쿨다운 미소모. `server/tests/api/` 12개 포함 전체 `pytest` 138 통과, `ruff` 무경고, uvicorn+curl로 201→429→`/api/board` 확인. 설계 변경 없음.
  - (2026-12-08) T5 방 WebSocket 완료 및 메인 세션 검토: 전체 `pytest` 167 통과, 재접속 대체 시 이전 연결 정리가 새 연결을 지우지 않음(동일성 검사) 확인.
  - (2026-12-08) T8 통합 점검(메인 세션, 내장 브라우저 3탭, `WC_USE_FAKE_REDIS=true`·mock·`WC_ROOM_CAPACITY=2`, 실행 설정 `.claude/launch.json`): 시나리오 ①~⑥ 모두 통과, 서버 오류 로그·브라우저 콘솔 오류 없음.
    - ① 방향키·클릭 이동이 다른 탭에 동기화 ② 말풍선 표시, 금칙어 채팅 거부 안내 ③ 3번째 탭 관람 모드 → 1명 퇴장 후 '입장하기'로 승격
    - ④ 서로 다른 2명이 "비가 갑자기 와요" 제보 → 1건일 때 소품 비활성, 2건째 우산 활성(현황판·맵 거치대 표시), 다른 탭에 `report_added` 반영 ⑤ 같은 탭 재제보 429 + 4:58 카운트다운 ⑥ 새로고침 후 같은 session_id로 player 재입장
    - 발견된 개선점(기능 오류 아님): 관람 배너가 빈자리가 생겨도 "정원이 가득 찼어요 (1/2)" 문구 유지 / 새로고침 시 닉네임을 다시 입력해야 함 / 소품 거치대에 받침 타일이 없어 소품 위치가 눈에 덜 띔 / 화면이 1280px보다 좁으면 현황판 패널이 잘림 / mock 키워드가 조사 포함("비가")
    - (2026-12-08) 실제 Redis 점검 완료: Homebrew Redis 8.12.1 설치, `redis-server infra/redis.conf`(64MB·allkeys-lru·스냅샷 끔 적용 확인) + `.claude/launch.json`의 `server` 구성(기본 설정, 정원 20). 서로 다른 2세션 제보 201·201, 재제보 429(`retry_after_seconds` 300) → `active_props=[UMBRELLA]`, 키 TTL(쿨다운 300초, 집계 3900초), 메모리 1.29MB. WebSocket 2개 join(player) 후 REST 제보 → 양쪽 `report_added` 수신. 서버 오류 로그 없음. 점검용 SQLite·Redis 데이터는 삭제.
    - → 해결 (2026-12-08, 서브세션): 개선점 5건 모두 수정. ① 관람 배너 `spectatorMessage`(빈자리: "빈자리가 생겼어요 (n/정원) — 지금 입장할 수 있어요"+입장하기 / 만석: 기존 문구, 정원은 서버 값) ② ADR-022 `client/src/net/nickname.ts`(welcome 시 session/localStorage 저장, 로드 시 자동 재입장·모달 미리 채움, invalid_nickname이면 세션 값 삭제, 저장소 예외 무시) ③ `props/stand.png` 16x16 받침(생성기·manifest `STAND_KEY`·PlazaScene이 6곳 항상 렌더, 소품은 위 depth) ④ ADR-021 CSS 미디어쿼리(<1280px에서 패널 960px 폭으로 캔버스 아래) ⑤ MockLLMProvider가 규칙별 정규 키워드("비","칼바람","추위","눈길","후덥지근","무난")만 출력.
    - 검증: `pytest` 173 통과·`ruff` 무경고, 클라이언트 `assets/typecheck/build/test`(24 테스트, nickname·banner 신규) 통과. 내장 브라우저(server-t8+client)로 1300px(우측 패널)/1000px(패널 아래, 가로 스크롤 없음), 새로고침 모달 없이 재입장, 새 탭 모달에 마지막 닉네임 미리 채움, 받침 6개와 우산이 받침 위 표시, 정원 2에서 3번째 탭 관람 후 1명 퇴장 시 배너 문구·버튼 전환 확인.
  - (2026-12-08) Cloudflare 설정(ADR-023·024): Tunnel 생성, Mac mini에 `cloudflared` launchd 서비스 등록(서울 엣지 연결 4개 확인), 공개 호스트명 `weather.markflowing.com` → CNAME 자동 생성. 앱 서버 미실행 상태라 현재 HTTPS 502(정상). 로그상 `localhost`가 `[::1]`로 해석되므로 Service를 `http://127.0.0.1:8080`으로 수정 완료. 터널 경유 테스트: `https://weather.markflowing.com/api/health`·`/api/board` 200, `wss://…/ws/room` join(welcome·player)·chat 왕복 성공, 앱 서버 종료 시 502 확인. `/`는 아직 404(정적 서빙 전).

## 다음 할 일 (Next Actions)

1. [x] M4 Mac mini ↔ Windows 11 간 Tailscale 설치 및 상호 ping/포트 접근 확인 (2026-12-09: Tailscale을 WSL2 안에 설치, 기기 이름은 생략. Mac→WSL 직접 연결 3ms, 처음 수 회만 DERP Tokyo 경유) — 절차: [`docs/08-model-server-setup.md`](08-model-server-setup.md)
2. [x] Windows 11 WSL2 환경에 vLLM 설치 및 8GB VRAM용 경량 모델 서빙 테스트 (2026-12-09: Windows 11 새로 설치 → 드라이버 KMD 621.40 → WSL2 Ubuntu 24.04(systemd) → vLLM 0.35.0 / torch 2.14.0+cu132. 모델 `Qwen/Qwen3-4B-Instruct-2507-FP8`, served-name `weather-harness`, `--max-model-len 4096 --gpu-memory-utilization 0.8 --max-num-seqs 8`, `--host` tailnet IP. Windows 화면이 VRAM 1245MiB 사용 → 0.85는 위험해 0.8. 첫 기동 실패 원인 `Python.h` 없음 → `python3.12-dev` 설치로 해결, 08 문서 반영. 최종 모델은 미결정)
3. [ ] Mac mini에서 vLLM Structured Outputs 호출 테스트 스크립트 작성 — 스크립트 준비 완료(`server/scripts/vllm_probe.py` + `probe_samples.json` 21개, 테스트 `tests/probe/`, pytest 191개·ruff 통과). 실행: `cd server && uv run python scripts/vllm_probe.py --base-url http://<IP>:8000/v1 --model <served-name>` (mock 점검 `--provider mock`; 종료코드 연결실패 2·폴백률>20% 1; 결과 `server/data/probe-*.json`). **실제 vLLM 결과(2026-12-09, Qwen3-4B-Instruct-2507-FP8)**: 21개 성공 100%·폴백 0%·원시 스키마 유효 100%, 지연 p50 2356ms/p95 2681ms/max 2857ms, 기대치 일치 90%(불일치: #11 미세먼지→CHILLY_WIND·마스크 누락, #19 욕설 safety_flag 미검출 — 실제 앱은 금칙어 필터가 LLM 전에 차단). 그 외 관찰: '더워'→MILD_OK, 소나기에 장갑·코트, 영하에 마스크 등 소품 과다 → 프롬프트 개선 후보. 이어서 `server/.env`(gitignore)로 앱을 vllm 전환, Redis + `app` 구성으로 기동 후 `https://weather.markflowing.com/` 에서 입장→제보 1건(실제 모델 결과 '쌀쌀한 바람') 확인. 터널 530 원인: 토큰 파일 미생성 → 사용자가 직접 복구
4. [x] 프로토타입 뼈대 구현 — 태스크 명세 `docs/07-tasks.md` (T1~T8), 통신 규격 `docs/02-architecture.md` §4~5
   - [x] T1 서버 기반 / [x] T2 하네스 / [x] T3 저장·집계 / [x] T4 제보·현황판 API / [x] T5 방 WebSocket (`room/{tilemap,manager,ws}.py`·lifespan 주기 작업. pytest 167개 통과·ruff 무경고, 실제 맵+uvicorn에 `websockets` 클라이언트 2개로 join·move·chat 확인)
   - [x] T6 클라이언트 기반+플레이스홀더 / [x] T7 광장 씬·UI / [x] T8 통합 점검 (fake Redis + 실제 Redis 모두 확인)
5. [ ] 외부 공개 준비: ~~FastAPI가 빌드된 클라이언트까지 단일 출처로 서빙~~ ✅(T9, 아래), 앱 서버 상시 실행 여부·공개 범위(Access) 결정
   - [x] T9 단일 출처 서빙: `app/static.py`(`ClientStaticFiles`, `WC_CLIENT_DIST_PATH` 기본 `../client/dist`), API·WS 라우트 우선, 해시 번들 immutable·index.html no-cache·그 외 `/assets/**` max-age=300, dist 없으면 경고+`/` 안내 404. `test_static.py` 9개. pytest 182개·ruff 통과, client build·typecheck·test(24) 통과. fake Redis로 127.0.0.1:8080 실행 후 `curl -I https://weather.markflowing.com/` 200 text/html, 내장 브라우저로 입장→캐릭터 표시→제보 1건 접수 확인(서버 종료, 임시 SQLite 삭제). README "공개 실행" 절·`.claude/launch.json` `app` 구성 추가.
   - [x] 제보 7일 자동 삭제(ADR-026, 2026-12-09): `REPORT_RETENTION_DAYS`(기본 7), `SqliteReportRepo.delete_older_than`, lifespan 정리 태스크(기동 시 1회 + 1시간마다). `tests/store/test_retention.py` 4개(경계 정확히 7일 유지/+1초 삭제, 0·음수 비활성, 주입 시계). `pytest` 195 통과·`ruff` 무경고, client typecheck·test(24) 통과.
   - [x] Mac 상시 실행(ADR-028, 2026-12-09): `infra/launchd/{com.weatherchat.redis.plist,com.weatherchat.app.plist,install.sh,uninstall.sh,redeploy.sh}`·README '상시 실행' 절. 사용자가 `install.sh` 실행(수동 Redis 종료 후) — redis 등록은 직후 I/O 오류(bootout 직후 경합 추정)로 한 번 실패해 `launchctl bootstrap`을 수동으로 다시 실행해 해결. 검증: 두 서비스 `state = running`, 앱이 Redis보다 먼저 떠도 기동(Redis 연결 오류 로그만 남기고 이후 정상), 공개 `/api/health` = `{"status":"ok","llm_provider":"vllm"}`, `/` 200 text/html, `launchctl kickstart -k` 후 복구, 앱 프로세스 `kill` 후 KeepAlive 재기동(runs=3, 헬스 정상, 터널 경유도 정상). 자동 로그인 설정은 사용자 몫. 개선 후보: install.sh의 bootout 직후 bootstrap 재시도 로직.
6. [ ] 실제 CC0 16x16 에셋으로 교체(사용자 선정) → 이후 유료 제작 에셋으로 교체 (ADR-012)
   - [x] (2026-12-09, 서브세션 client-assets) ADR-031·032 구현: Galmuri11(woff2 505KB, OFL.txt) `client/public/assets/fonts/` + `manifest.ts`의 `FONT` + `assets/fonts.ts`(`loadGameFont`: FontFace 등록·`document.fonts.load`, 3초 제한·실패 시 시스템 폰트 폴백)를 `main.ts`에서 게임 시작 전에 대기. 이름표·말풍선(DOM 오버레이 `#labels`)에 `--pixel-font`·11px·line-height 14px·굵기 400(비트맵 폰트 가짜 볼드 제거). Kenney Tiny Town 1.1(CC0, 사용자가 직접 내려받음)에서 바닥(돌판 #109)·잔디(#0)·수풀(#5)·작은 나무(#28)·표지판(#83)을 `tools/build_cc0_tiles.py`로 조립해 `tiles/placeholder_tiles.png`(80x16, 규격 불변)를 교체 — 맵 JSON·충돌 레이어 변경 없음. 원본·License.txt는 `tools/third_party/kenney_tiny_town/`, 출처는 `client/public/assets/CREDITS.md`. `gen_placeholder_assets.py`는 `--tiles` 없이는 타일을 덮어쓰지 않음. 검증: client build·typecheck·test(28) 통과, 서버 pytest 202 통과/1 실패(`test_vllm_request_shape_and_success` — 다른 서브세션이 수정 중인 `harness/providers/vllm.py` 관련, 이 작업과 무관), 내장 브라우저(5173)에서 입장·이동으로 확인(폰트 `Galmuri11:loaded`, 타일·나무·표지판 선명). 날씨 소품 6종·거치대 받침·캐릭터는 Tiny Town에 해당 그림이 없어 플레이스홀더 유지.
   - [x] (2026-12-09, 서브세션 server-tag-prompt) ADR-029 닉네임 자동 태그 + ADR-030 프롬프트 개선(서버). **A:** `app/nickname.py`, `config.py`(`NICKNAME_TAG_SECRET`·`_PATH`), `main.py`(lifespan에서 `app.state.tagger`), `room/ws.py`·`api/reports.py` 표시 이름 적용, 클라이언트 `net/nickname.ts`(`stripTag`·`nicknameError`)·`ui/joinModal.ts`·`ui/reportModal.ts`. 테스트 `tests/test_nickname.py` 8개(결정성·`#` 거부·재접속 동일 태그·비밀값 파일 생성·재사용 등), 클라 `nickname.test.ts` 3개 추가. **B:** `harness/providers/vllm.py` 프롬프트·few-shot, 프로브 `props_exclude` 키·샘플 5개. 결과: `pytest` 204 통과·`ruff` 무경고, client typecheck·test(28) 통과. 프로브 전후(같은 26개 샘플, vLLM `weather-harness`):

     | 지표 | 수정 전 | 수정 후 |
     |---|---|---|
     | 성공률 / 폴백률 / 원시 스키마 유효율 | 100% / 0% / 100% | 100% / 0% / 100% |
     | 기대치 일치율 | 80% (25개 판정) | 100% (25개 판정) |
     | 지연 p50 / p95 / max | 2266 / 2564 / 2602ms | 2009 / 2191 / 2295ms |

     개선: #11 미세먼지(`CHILLY_WIND`·마스크 없음 → `MILD_OK`+`MASK_OR_TISSUE`), #19·#26 욕설 `safety_flag` 검출, #20 "더워" `MILD_OK` → `HUMID_STUFFY`, 소나기에서 장갑·코트 제거, 영하에서 마스크 제거, 황사 신규 샘플 통과. 악화 없음. 남은 노이즈: 일부 추위 제보에 근거 없는 장갑·머플러(#13·#16).
7. [x] 날씨 소품 6종·받침을 Tiny Town 화풍 자체 제작 도트로 교체(2026-12-09, 서브세션): 사용자가 내려받은 Kenney 팩(Tiny Dungeon·Ski·City·Farm·Battle, RPG Urban, 1-Bit)을 번호 시트로 훑었으나 우산·목도리·외투 등 날씨 소품이 없어(1-Bit에 장갑 비슷한 손 아이콘만 있으나 단색풍) 복사하지 않고 `tools/build_props_tinytown.py`(ASCII 도트→PNG, 팔레트만 Tiny Town)로 새로 그림. 우산(파랑)·목도리(빨강 줄무늬)·장갑(주황+파랑 단)·얇은 겉옷(초록)·두꺼운 외투(청회색+흰 털)·마스크(흰 주름)·그루터기 받침. `gen_placeholder_assets.py`는 `--props` 없이는 덮어쓰지 않음. client build·typecheck·test(28) 통과, 확대 미리보기 확인(소품이 켜진 실제 광장 화면은 제보가 필요해 미확인). 남은 것: 캐릭터 16x32 교체, 이후 유료 제작 에셋(ADR-012)
   - 소품 6종이 켜진 광장 로컬 데모(2026-12-09): `tools/demo_server.py`(포트 8081, fake Redis·mock·임시 SQLite, 실서비스 8080·launchd 무관)를 `cd server && uv run python ../tools/demo_server.py`로 띄우고 `python3 tools/demo_server.py --seed`로 제보 5건 주입(활성 소품 6종 확인), 클라이언트는 `WC_DEV_BACKEND=127.0.0.1:8081 npm --prefix client run dev -- --port 5174`(`vite.config.ts`가 `WC_DEV_BACKEND` 환경변수로 프록시 대상을 바꿈, 기본 8080). 내장 브라우저에서 거치대 6곳 소품·현황판 아이콘 확인.
   - 광장 바닥·나무 배경 다듬기(2026-12-09): 바닥을 자체 제작 포장석(`tools/build_cc0_tiles.py`의 `make_paving`)으로, 나무·표지판 타일을 투명 배경으로 바꾸고 맵에 `decor` 레이어(맨 끝, `gen_placeholder_assets.py`가 생성)를 추가해 바닥·잔디 위에 겹침(`PlazaScene`이 depth 1로 그림, `manifest.ts` `MAP.layers.decor`, `assets.test.ts` 레이어 목록 갱신). 나무 밑동 그림자 한 줄(6번째 타일, 나무 바로 아래 칸 decor)도 추가해 시트는 96x16. 충돌 레이어·오브젝트 JSON은 이전과 동일함을 비교 확인. 검증: client build·typecheck·test(28), `uv run pytest` 204 통과, 데모(5174)에서 돌바닥 위 초록 네모·표지판 돌 네모가 사라진 것을 확인.

8. [x] 공개 전 안정화 1단계 — 헬스체크 강화·부하 점검 (2026-12-09, 서브세션 healthcheck-loadtest)
   - **헬스체크:** `/api/health` 응답에 `llm` 추가 → `{"status":"ok"|"degraded","llm_provider":"mock"|"vllm","llm":"ok"|"down"|"mock"}`. vLLM이면 `GET {base_url}/models`(2초 타임아웃)를 30초 캐시(락으로 동시 호출 1회만 확인). vLLM이 죽어도 HTTP 200 유지, 외부 감시는 본문 `"llm":"down"`/`"degraded"` 키워드로 구분. 주소·모델명은 응답·로그에 노출하지 않음(`app/api/health.py`). 기존 필드(`status`·`llm_provider`)는 그대로라 `install.sh`·`redeploy.sh`의 curl, 테스트 호환 확인(정확 일치 단언 1곳 `test_static.py` 갱신). 테스트 `test_health.py` 추가: mock·vllm 정상·다운(200+degraded)·30초 캐시·재확인·주소 비노출·`probe_vllm` 실HTTP(MockTransport). 문서 `02-architecture.md` §5.2 갱신. 외부 감시 설정 제안: UptimeRobot 등 키워드 모니터로 `"status":"ok"` 존재 확인, LLM 장애 알림은 `"llm":"down"` 키워드 존재 시 알림 모니터를 별도로.
   - **방 WebSocket 부하(로컬 데모 서버 8081, fake Redis·mock, `tools/loadtest_room.py`):** 가상 사용자 25명(순서 입장), 120ms마다 이동, 평균 20초마다 채팅, 180초.

     | 항목 | 결과 |
     |---|---|
     | 역할 분포 | player 20 / spectator 5 (정원 초과 21~25번째는 관람 모드 — 확인) |
     | 이동 전송 / 서버 거절 | 29,596 / 1,791 (6%: 무작위 보행이 벽·타일 경계에 부딪힘 — 정상 동작) |
     | 이동 왕복(본인 `player_moved` 수신까지) | n=27,805, p50 3.7ms / p95 9.9ms / p99 13.0ms / max 83.8ms |
     | 채팅 왕복(본인 echo) | n=182, p50 4.6ms / p95 10.6ms / max 13.0ms (거절 0) |
     | 수신 메시지(브로드캐스트 포함, 전 클라이언트 합) | 약 70만 건 (~3.9k/s) |
     | 끊김·오류 | 0 |
     | 서버 CPU(ps, 5초 샘플) | 평균 11.8% / 최대 18.1% (코어 1개 기준) |
     | 서버 RSS | 69MB 일정(누수 징후 없음) |

     한계: 같은 Mac 안 로컬 루프백이라 네트워크 지연(Cloudflare·모바일)은 제외된 순수 서버 처리 시간. 정원 20명 기준 입력 약 170 msg/s, 브로드캐스트 팬아웃 ~3.9k/s가 코어 1개의 1/8 수준 → 여유가 크다. (첫 시도는 8081에 이미 떠 있던 다른 세션의 데모 서버에 붙어 중간에 끊겨 무효 처리했고, 포트를 비운 뒤 새 서버로 재측정했다.)
   - **vLLM 동시 처리(`server/scripts/vllm_concurrency.py`, Mac→vLLM 직접, `run_harness` 경로, 타임아웃 8초, `--max-num-seqs 8`):** 동시 N건을 한꺼번에 시작하는 라운드를 반복(라운드 사이 2초).

     | 동시 제보 | 건수 | p50 | p95 | max | 폴백(>8초) |
     |---|---|---|---|---|---|
     | 1 | 24 | 2144ms | 2447ms | 2452ms | 0% |
     | 4 | 24 | 2328ms | 2556ms | 2571ms | 0% |
     | 8 | 24 | 2555ms | 2804ms | 2811ms | 0% |
     | 12 | 24 | 2751ms | 4908ms | 5027ms | 0% |
     | 16 | 32 | 3877ms | 5353ms | 5415ms | 0% |
     | 20 | 40 | 5023ms | 7273ms | 7327ms | 0% |
     | 24 | 24 | 5183ms | 7692ms | 7695ms | 0% |

     해석: 8건까지는 한 배치로 처리돼 지연이 거의 일정(~2.5초). 8을 넘으면 8건씩 대기열 파도가 생겨 약 2.5초 × ceil(N/8)로 늘어난다. 폴백은 **동시 24건까지 0건**이었으나 24건의 max가 7.7초라 8초 벽에 거의 닿아 있어, **동시 약 25~26건부터 폴백이 나기 시작**할 것으로 추정(25건 이상은 측정하지 않음).
   - **권장·제안(구현하지 않음):**
     1. 현재 설정으로 조치 불필요: 정원 20명 + 제보 쿨다운 5분(ADR-019)이라 20명이 같은 순간 제보해도 max ≈ 7.3초로 폴백이 나지 않고, 실제 동시 제보는 보통 1~3건. 다만 `POST /api/reports`는 관람자(최대 100명)도 호출 가능해 이론상 동시 상한은 정원보다 크다.
     2. ✅ 구현됨(ADR-036, 사용자 요청): `LimitedProvider` 세마포어 8 + 대기 16 초과 시 즉시 폴백, 설정 `VLLM_MAX_CONCURRENCY`·`VLLM_MAX_QUEUE`, 테스트 `tests/harness/test_limited_provider.py` 6개. pytest 214 통과·ruff 무경고. (원래 제안) 서버측 동시 호출 상한: `asyncio.Semaphore(8)`(= vLLM `max-num-seqs`)로 호출을 제한하고, 대기가 길면(예: 대기 16건 초과) 즉시 폴백 카드를 반환해 8초 타임아웃에 몰리는 것을 방지. 근거: 8 초과분은 어차피 vLLM 안에서 대기하므로 총 처리량은 같다.
     - **상한 적용 후 재측정(ADR-036, `build_provider` 경로, 동시 8·대기 16):**

       | 동시 제보 | 건수 | p50 | p95 | max | 폴백 |
       |---|---|---|---|---|---|
       | 24 | 48 | 5208ms | 7883ms | 7941ms | 0/48 (0%) |
       | 32 | 32 | 3645ms | 7970ms | 8069ms | 8/32 (25%) |
       | 40 | 40 | 2750ms | 7709ms | 8074ms | 16/40 (40%) |

       폴백 수가 정확히 (N−24)건(대기열 초과분 8·16건)이고 즉시 반환돼(p50 하락) 타임아웃 폴백은 없었다. 처리된 건은 max ≈ 8.0초로, 대기 최악치(추정 7.5초)보다 약간 길어 마진이 작다 → 동시 24건 이하는 그대로 처리, 초과분은 대기 없이 폴백 카드. 실사용에서 24건 이상 동시는 비현실적이라 기본값 유지 권장.
     3. (선택) 타임아웃 8→12초 상향: 24건 동시에도 7.7초라 마진이 작다. 단 사용자는 최대 12초를 기다리게 됨(UX) → 실사용 동시성이 낮은 지금은 보류 권장.
     4. 외부 감시 5분 간격이면 vLLM 부하는 30초 캐시 덕에 무시할 수준. 공유 직후 몇 시간은 `llm:"down"` 알림을 켜 두길 권장.
   - 변경 파일: `server/app/api/health.py`, `server/tests/test_health.py`, `server/tests/test_static.py`, `server/scripts/vllm_concurrency.py`(신규), `tools/loadtest_room.py`(신규), `docs/02-architecture.md`, `docs/03-progress.md`. 검증: `uv run pytest` 208 통과, `ruff` 무경고. 측정 중 vLLM 호출 약 330건(공개 서비스와 공유), 공개 사이트 부하 없음, 데모 서버 종료 확인.

### 모바일 레이아웃 A1' (2026-12-09, Sonnet 서브세션)
   - **배경:** 모바일 점검에서 960px 고정 레이아웃 때문에 휴대폰에서 입장 모달·제보 버튼이 화면 밖으로 잘리는 문제 확인. 사용자가 "전체 지도를 소수 배율로 보여 주는 A1'"로 확정(ADR-034). 요구: 도트가 깨져 보이지 않을 것, 말풍선을 읽을 수 있을 것.
   - **구현:** 960px 미만에서 내부 해상도 1440x960(카메라 줌 3)로 그리고 CSS로 폭에 맞춰 줄임. 이름표·말풍선은 DOM 그대로 두고 위치만 배율 연동, 스테이지 가장자리에서 안쪽으로 밀기, 단어 단위 줄바꿈. 모달은 화면 기준 `position: fixed`·`100dvh`·`max-height`, 채팅줄·패널 폭 100%, 가로 모드는 폭 ≤ 높이x1.5(지도 전체가 한 화면에). 960px 이상은 기존과 동일(960x640, `pixelated`).
   - **변경 파일:** `client/src/game/viewScale.ts`(신규), `client/src/game/viewScale.test.ts`(신규), `client/src/main.ts`, `client/src/scenes/PlazaScene.ts`, `client/src/ui/entityLabels.ts`, `client/src/style.css`, `docs/02-architecture.md`, `docs/04-decisions.md`(ADR-034), `docs/03-progress.md`.
   - **검증:** `tsc --noEmit` 통과, `vitest` 35개 통과(신규 7개). 내장 브라우저 에뮬레이션(로컬 데모)으로 375x812·360x740·812x375·768x1024·데스크톱(1024) 확인: 가로 스크롤 없음, 입장·제보 모달 화면 안, 채팅줄 버튼 보임, 탭 이동 좌표 정확(타일 (24,9) 탭 → 발밑 x=306 = 예상 306.25), 말풍선이 오른쪽 가장자리에서도 잘리지 않음.
   - **남은 이슈:** 실기기(iOS Safari·안드로이드 크롬)·화상 키보드 확인 안 함. (입력 16px·44px·`touch-action`·안내 문구는 아래 "모바일 터치 보정"에서 처리.) 줌은 로드 시점 폭으로 정해져 회전 후 새로고침 전까지 유지됨(표시는 CSS로 따라감). `dist` 빌드·배포는 하지 않음(공개 사이트에는 아직 미반영).

### 모바일 터치 보정 (2026-12-09, Sonnet 서브세션)
   - **구현(ADR-037):** `pointer: coarse`에서 입력창·텍스트 영역 16px(iOS 자동 확대 방지), 입력창·버튼 최소 44px, 캔버스 `touch-action: manipulation`(Phaser 인라인 `none`은 `!important`로 덮음), 채팅 placeholder에서 Enter 안내 제거, 첫 입장 터치 안내 토스트("지도를 눌러 움직이고, 게시판을 눌러 제보해 보세요."). 데스크톱(포인터 fine)은 변경 없음.
   - **변경 파일:** `client/src/style.css`, `client/src/ui/dom.ts`(`isTouchPrimary`), `client/src/ui/chatBar.ts`, `client/src/scenes/PlazaScene.ts`, `docs/04-decisions.md`(ADR-037), `docs/03-progress.md`.
   - **검증:** `tsc --noEmit` 통과, `vitest` 35개 통과. 375x812 터치 에뮬레이션: 채팅 입력 16px·높이 44, 보내기·제보하기·입장하기·닫기 버튼 44, 제보 모달 입력 16px(본문 96), `touch-action: manipulation`, 가로 스크롤 없음(scrollWidth 375), 제보 버튼 오른쪽 끝 375, 토스트 표시 확인. 데스크톱: 캔버스 960x640, 입력 14px·높이 35, 기존 안내 문구 유지.
   - **남은 이슈:** 실기기·화상 키보드(키보드가 올라올 때 채팅줄이 가려지는지) 미확인. `touch-action`이 `manipulation`이라 캔버스 위 드래그는 페이지 스크롤이 된다(탭 이동은 정상). `dist` 빌드·배포 안 함.

### T15 캐릭터 도트 8색 교체 (2026-12-09, Sonnet 서브세션, ADR-035)
   - **구현:** `tools/build_character_tinytown.py`(표준 라이브러리, 결정적)가 16x32 캐릭터를 ASCII 도트로 그려 시트 48x128(행 하·좌·우·상, 열 대기·걷기1·걷기2)을 만들고 머리·상의·하의 색만 다른 8종을 `characters/character_{0..7}.png`로 출력(피부·신발·외곽선 공통, 오른쪽은 왼쪽 반전, 걷기는 정면·후면은 다리·손이 번갈아, 옆모습은 보폭·팔 흔들기). 사람은 y 10~31, 발은 프레임 맨 아래. `placeholder_character.png`와 `gen_placeholder_assets.py`의 캐릭터 생성 코드 삭제. 클라이언트: `manifest.ts`(`CHARACTER_VARIANTS`=8, `characterKey/characterUrl`, `CHARACTER.headTop`), `game/characterVariant.ts`(태그 4자리 hex % 8, 없으면 FNV-1a 해시 % 8), `BootScene`(8시트 로드), `PlazaScene`(엔티티별 `variant`, 걷기 애니메이션 키 `walk_{변형}_{방향}`, 이름표 위치는 머리 꼭대기 기준 `frameHeight - headTop`). 서버·WebSocket 규격 변경 없음.
   - **변경 파일:** `tools/build_character_tinytown.py`(신규), `tools/gen_placeholder_assets.py`, `client/public/assets/characters/character_{0..7}.png`(신규)·`placeholder_character.png`(삭제), `client/src/assets/manifest.ts`, `client/src/game/characterVariant.ts`(신규)·`characterVariant.test.ts`(신규), `client/src/assets/characters.test.ts`(신규)·`assets.test.ts`, `client/src/scenes/BootScene.ts`·`PlazaScene.ts`, `client/tsconfig.json`(노드 API를 쓰는 새 테스트를 tsc 제외), `docs/02-architecture.md`·`06-assets-2d.md`, `client/public/assets/CREDITS.md`.
   - **검증:** `tsc --noEmit` 통과, `vitest` 45개 통과(신규: 변형 함수 6개 — 태그·대소문자·태그만 의존·해시 폴백·결정성/범위·8종 분포, 시트 4개 — 크기 48x128 x8·사람 위치/발 위치·변형 간 실루엣 동일·빌더 재생성이 커밋된 PNG와 일치), `vite build` 통과, 서버 `pytest` 214개 통과. 로컬 데모(8081)+dev(5174)에서 닉네임 3개 탭 입장: 주황·분홍·빨강으로 다르게 보이고(태그 4e0c→4번 주황 일치), 위·오른쪽 이동 시 후면·옆모습 걷기 확인, 375x812 모바일 폭에서도 구분됨. 콘솔 오류 없음. 데모·dev 서버 종료.
   - **남은 이슈:** 태그 4자리 % 8이라 두 사람이 같은 색일 수 있다(8명 중 겹침 확률 높음, 이름표로 구분). 걷기 팔 흔들기는 정면·후면에서 손 높이 1px 차이만 있다.

### T16 첫 로딩 표시 + 키보드 단축키 (2026-12-09, Sonnet 서브세션, ADR-038)
   - **원인(측정/추정):** 빌드 결과 JS 1,221KB(gzip 329KB) 단일 파일, 폰트 505KB, 에셋(맵·소품·캐릭터) 약 84KB. 순서가 HTML → JS 다운로드·파싱 → 그제서야 폰트 요청 → 폰트 완료 후 Phaser 시작 → 에셋 로드 → WS 접속으로 **직렬**이었고 그동안 화면에 아무것도 없었다. 로컬 루프백은 지연이 거의 없어 실측이 의미 없으므로 용량 기준 추정: 10Mbps에서 JS 0.26초 + 폰트 0.40초 직렬 ≈ 0.7초(+왕복), 5Mbps(모바일)에서 ≈ 1.3초. 폰트 preload 후 둘이 병렬이라 max(JS, 폰트) ≈ 0.4초(5Mbps에서 0.8초)로 줄고, 재방문·재배포 때는 Phaser(316KB) 청크가 캐시에 남는다. preload한 폰트는 `FontFace` 로딩이 같은 요청을 재사용(리소스 항목 1건 확인).
   - **구현:** `index.html`(인라인 로딩 화면 + preload + 스크립트 오류/15초 대비 스크립트), `ui/bootScreen.ts`(`setBootProgress`·`hideBoot`·`failBoot`·`bootPercent`), `main.ts`(폰트 단계·예외 처리), `BootScene`(loader `progress`, `loaderror` 시 실패 화면), `PlazaScene`(입장 모달·welcome·fatal에서 `hideBoot`, 단축키 연결), `ui/shortcuts.ts`(판정 순수 함수), `ui/dom.ts`(`focusKind`), `ui/chatBar.ts`(placeholder·버튼 title), `ui/reportModal.ts`(Cmd/Ctrl/Alt+Enter 제출), `vite.config.ts`(Phaser 청크 분리).
   - **검증:** `tsc --noEmit` 통과, `vitest` 62개 통과(신규 shortcuts·bootScreen), `vite build` 통과(앱 11KB + Phaser 316KB gzip), 서버 `pytest` 214개 통과. 로컬 데모+dev(에셋 1.2초 지연 프록시)에서 로딩 화면이 보이다가 입장 모달이 뜨며 사라짐. 입장 후 `/`로 채팅 포커스(`/`가 입력창에 남지 않음), 채팅 중 `a/b` 입력·방향키가 캐릭터를 움직이지 않음, Esc로 포커스 해제, `Cmd+Enter`로 제보 모달 열기·입력 후 `Cmd+Enter` 제출, 쿨다운 중 `Ctrl/Alt+Enter`로 열어 제출하면 남은 시간 안내만 뜨고 제출 안 됨, Esc로 제보 모달 닫힘, 입장 모달은 Esc로 안 닫힘. 375px 터치 에뮬레이션: placeholder 기존 그대로, 버튼 title 없음, 가로 스크롤 없음.
   - **남은 이슈:** 느린 네트워크 스로틀 실측은 못 했고 용량 기준 추정이다. 에셋 로드 실패 화면은 강제로 재현하지 못함(코드 경로만). WASD 이동은 원래 없음(방향키만). `dist` 빌드물은 커밋·배포하지 않음.

### T17 구조 소개 페이지 `/about` (2026-12-09, Sonnet 서브세션, ADR-039)
   - **구현:** Vite 다중 페이지(`client/about.html` + `src/about/{main,diagram,data,about.css}`, Phaser 미사용: about JS 22KB·gzip 9.4KB, CSS gzip 1.7KB). `diagram.ts`가 SVG로 아이소메트릭 도해를 직접 그림(구역 판 5개: 내 기기·Cloudflare·Mac mini·Windows PC·모니터링 / 블록 11개 / 연결선 10개, 좌표 2px 단위·`crispEdges`·디더 무늬·Galmuri11 라벨, 외부 이미지 없음). `data.ts`에 시나리오 4개(제보 처리 9단계·광장 실시간 5·장애 대응 5·개인정보 4)와 기술 스택·ADR 요약. 단계마다 블록·연결선 하이라이트(+경고색), 데이터 점 애니메이션(SMIL), 이전/일시 정지/다음·←→ 키·목록 클릭, 자동 재생 4초, `prefers-reduced-motion`이면 자동 재생·점 애니메이션 끔. 375px에서는 현재 단계 블록 주변으로 viewBox를 확대(가로 스크롤 없음), 단계 목록·카드는 세로(카드 먼저). 서버 `static.py`: `/about`·`/about/` → `about.html`(`Cache-Control: no-cache`, `about.html`도 no-cache, `assets/about-<해시>.*`는 immutable), 개발 서버는 `vite.config.ts` 플러그인이 `/about` → `about.html`. 광장 현황판 제목 옆에 도트 ⓘ 아이콘(`#about-link`, `aria-label="이 서비스는 어떻게 만들어졌나요"`, 새 탭).
   - **내용 근거:** 수치는 이 문서의 실측(프로브 p50 2009ms/p95 2191ms·26샘플, 동시 8건 p50 2555ms, 24건 폴백 0, 25명 부하 왕복 p50 3.7ms 등)과 코드(`api/reports.py` 처리 순서, `harness/pipeline.py`, `store/realtime.py`, `room/manager.py`)를 대조해 사용. 공개 안전: IP·포트·호스트명·내부 주소·비밀값 없음.
   - **변경 파일:** `client/about.html`·`src/about/*`(신규), `client/vite.config.ts`, `client/index.html`, `client/src/style.css`, `server/app/static.py`, `server/tests/test_static.py`(+3), `docs/02-architecture.md`, `docs/03-progress.md`, `README.md`.
   - **검증:** `tsc --noEmit` 통과, `vitest` 67개 통과(신규 `about/data.test.ts` 5개: id 중복·구역 포함·연결선 끝점·모든 단계의 블록/연결선 참조·금지 문자열 정규식), 서버 `pytest` 217 통과·`ruff` 무경고, `vite build` 통과. 내장 브라우저(vite dev)로 데스크톱 1280/1400·375px에서 시나리오 전환·단계 이동·일시 정지 확인, 가로 스크롤 없음(scrollWidth 375). 실제 uvicorn(fake Redis, 임시 포트)에서 `/about`·`/about/`·`/about.html` 모두 200 + no-cache 확인 후 종료. 빌드물에 `100.`·`127.0.0.1`·`:8000`·`:8080`·`<모델서버-호스트>`·`mac-mini`·`localhost` grep 0건.
   - **남은 이슈:** `client/dist`를 재빌드했으므로 실서비스가 dist를 서빙하는 상태라면 `redeploy.sh`(앱 재시작) 전까지 `/about`이 404이고 광장 아이콘만 먼저 보일 수 있다(재시작하면 라우트 활성). 도해 라벨이 작은 화면에서 작아 모바일은 단계 주변 확대로 보완. 실기기 확인 안 함.

### T18 PixelLab 캐릭터 시트 조립·8색 변형·광장 적용 (2026-12-09, Sonnet 서브세션, ADR-040)

   - **완료:** `tools/build_character_pixellab.py`(표준 라이브러리만, 결정적): 36x36 프레임에서 고정 창(x 10~25, y 0~31)을 잘라 112x128 시트(행 하·좌·우·상, 열 대기 + 걷기 6) 8색 생성, 창 밖 불투명 픽셀이면 오류, 알파는 128 기준 이진화. 색 그룹(재킷 머스터드·바지 남색·머리 검정)을 HSV로 찾아 명암 유지한 채 재채색, 0번은 원본. `manifest.ts`: columns 7·walkColumns 1~6·headTop 3·walkFrameRate 20(PlazaScene 반영). 옛 빌더는 `--force-overwrite` 없으면 기본 폴더에 쓰지 않음. CREDITS에 PixelLab 약관 근거 기록.
   - **변경 파일:** `tools/build_character_pixellab.py`(신규), `tools/build_character_tinytown.py`, `client/public/assets/characters/character_0..7.png`, `client/public/assets/CREDITS.md`, `client/src/assets/manifest.ts`, `client/src/scenes/PlazaScene.ts`, `client/src/assets/{characters,assets}.test.ts`, `docs/03-progress.md`, `docs/04-decisions.md`, `docs/06-assets-2d.md`.
   - **검증:** typecheck, client test 67개, build, server pytest 217개 통과. 8색 미리보기·로컬 데모 확인(아래 보고 참고).
   - **T18 추가(ADR-041, 남·여 2종 + 입장 선택):** 빌더가 남(`m`)·여(`f`) 원본을 모두 처리해 `characters/{m,f}_{0..7}.png` 16장 생성(기존 `character_N.png` 제거, 여자 머리 갈색은 색상·행 기준으로 재채색). `manifest.ts`: `CHARACTER_KINDS`·`characterKey/Url(kind, v)`·`headTop` 2. 입장 모달 라디오 그룹(남·여 정면 그림, 방향키·터치, localStorage `weather_chat_character` 기억), `join.character`, 서버 `Member.character`(`m`/`f`만, 기본 `m`, 재접속 시 유지)와 `welcome.you`·`Player` 포함. 서버 pytest +11(228), 클라이언트 +6. 입장 후 변경은 없음.
   - **남은 이슈:** 약관 §4.1 Open RAIL-M 전문 미확인. 머리 재채색은 어두운 무채색 픽셀 기준이라 일부 머리 그림자 단계가 원본 외곽선 색과 가까움(육안 이상 없음).

### T19 PixelLab 광장 타일 적용 (2026-12-09, Sonnet 서브세션, ADR-042)

   - **완료:** `tools/build_pixellab_tiles.py`(결정적)가 타일셋 JSON의 코너 값으로 16장 Wang 타일(인덱스 NW×8+NE×4+SW×2+SE, 'lower'=보도블록)을 정렬하고 나무·표지판·자동 생성 나무 그림자를 붙여 `tiles/plaza_tiles.png`(304x16, 19타일)를 만든다. 파일명은 더 이상 플레이스홀더가 아니므로 `placeholder_tiles` → `plaza_tiles`로 바꿨다(manifest·맵·서버 정적 테스트·docs). `gen_placeholder_assets.py`의 맵 생성: 보도블록 영역(x 6~23, y 4~15)의 정점(둘러싼 4칸이 모두 보도블록) 규칙으로 ground를 Wang 인덱스로 계산, 외곽 숲은 잔디 + decor 나무. 보도블록이 옛 포장석보다 사방 반 칸(8px) 작게 보이고 경계석이 잔디 쪽으로 이어진다.
   - **변경 파일:** `tools/build_pixellab_tiles.py`(신규), `tools/build_cc0_tiles.py`(삭제, 더 안 쓰는 Kenney 조립 스크립트), `tools/gen_placeholder_assets.py`, `client/public/assets/tiles/plaza_tiles.png`(신규)·`placeholder_tiles.png`(삭제), `maps/gangnam_plaza.json`, `client/src/assets/manifest.ts`, `server/tests/test_static.py`, `server/tests/room/test_tilemap.py`(+1), `CREDITS.md`, `docs/02`·`06`·`03`·`04`.
   - **검증:** collision 데이터·objects 오브젝트가 이전 맵과 동일(JSON 비교 True, 해시를 `test_real_map_collision_and_objects_unchanged_by_art_swap`에 고정). typecheck·client test 73개·build·server pytest 229개·ruff 통과. 로컬 데모+시드 제보로 데스크톱·375px 확인: 경계 이음매 정상, 나무 겹침 없음, 소품 거치대·표지판 표시, 캐릭터 이동 정상.
   - **남은 이슈:** 나무 클릭 이동 불가는 확인했으나 키보드로 외곽 숲에 연속 진입하는 시험은 입력 속도 때문에 못 했다(충돌 데이터가 동일해 위험 낮음). 나무 그림자는 한 줄 반투명이라 눈에 잘 안 띈다. 실서비스는 재배포 전까지 옛 그림.

### T20 강남역 사거리 도시 맵 적용 (2026-12-09, Sonnet 서브세션, ADR-045·046)

   - **완료:** `build_pixellab_tiles.py`가 차도↔보도블록 Wang 16장 + 횡단보도(세로 흰 줄, 4px 주기) + 중앙선(노란 점선) + 표지판 = 19타일과 `decor/*.png` 9종을 만든다(결정적). `gen_placeholder_assets.py`가 30x20 맵(빌딩 3동 0~2행, 보도 광장, 차도 12~16행·횡단보도 x13~16, 아래 인도·스폰 y18, 거치대 6곳 y5·게시판 (14,5))과 `decor_image` 오브젝트 14개를 생성. 클라이언트는 `decor_image`를 그림 아래 y depth로 그려 캐릭터가 가로등·출구 뒤로 가려짐. 서버 파서는 알 수 없는 type 무시(테스트).
   - **변경 파일:** `tools/build_pixellab_tiles.py`, `tools/gen_placeholder_assets.py`, `client/src/assets/manifest.ts`, `client/src/scenes/{BootScene,PlazaScene}.ts`, `client/public/assets/{maps/gangnam_plaza.json,tiles/plaza_tiles.png,decor/*}`, 테스트(`assets.test.ts`, `server/tests/room/test_tilemap.py`), `docs/02·04·06`, `CREDITS.md`.
   - **검증:** client typecheck·test 74개·build, server pytest 231개, ruff 통과. 로컬 데모: 여자 캐릭터 입장 → 횡단보도로 광장 이동, 차도 클릭 시 이동 안 함, 출구 뒤 칸에서 몸이 가려짐, 게시판 클릭 시 제보 모달, 375px 레이아웃 확인(스크린샷은 메인 세션에 전달).
   - **남은 이슈:** 남자 캐릭터 이동·서버 충돌 거부(move_rejected)는 BFS 테스트로 대신 확인. 횡단보도 위·아래 경계 칸(12·16행)엔 흰 줄이 없다. 신호등·아래 인도 장식 그림은 없음.

### T21 입장 후 외형(성별·옷 색) 바꾸기 (2026-12-09, Sonnet 서브세션, ADR-047)

   - **완료:** 서버 `appearance` 메시지(값 검증·1초 1회·`player_updated` 브로드캐스트·`appearance_rejected`), `join`의 선택적 `color`, 스냅샷·재접속·관람자 승격 반영. 클라이언트 `꾸미기` 버튼(채팅줄)·내 캐릭터 클릭으로 16종 미리보기 창, 위치·이동 중 상태를 유지한 채 텍스처·걷기 애니메이션 교체, localStorage 기억(성별·색)을 join에 사용, Esc·바깥 클릭·닫기. 단축키(`/`, Alt/Cmd+Enter)는 모달 열림 중 기존 규칙대로 막힘.
   - **변경 파일:** `server/app/room/{manager,ws}.py`, `server/tests/room/{test_appearance(신규),test_ws}.py`, `client/src/{protocol/*,net/{ws,characterKind}.ts,game/characterVariant.ts,ui/{appearanceModal(신규),chatBar}.ts,scenes/PlazaScene.ts,style.css}`, `client/index.html`, 테스트(`characterKind`·`net`·`characterVariant`), `docs/02·03·04`.
   - **검증:** client typecheck·test 80개·build, server pytest 245개·ruff 통과. 로컬 데모 3탭: 한 탭에서 변경 → 다른 탭 즉시 반영, 이동 키 누른 채 변경해도 오류 없음, 새로고침 뒤 선택 유지, 새 탭 입장 때 저장된 외형 사용, 375px 레이아웃 확인.
   - **남은 이슈:** 꾸미기 창은 DOM 테스트 환경이 없어 vitest로는 순수 로직(저장·join·`playerVariant`)만 확인. 같은 브라우저 탭들이 localStorage를 공유하므로 탭마다 다른 외형을 "기본값"으로 쓰진 못한다(마지막 선택이 기본). 실서비스는 재배포 전까지 옛 동작.

### T22 벤치에 앉기 (2026-12-09, Sonnet 서브세션, ADR-048)

   - **완료:** `build_character_pixellab.py`가 PixelLab 앉은 프레임(44x44)을 창(14~29, 0~31)으로 잘라 8색 재채색한 `characters/{m,f}_{0..7}_sit.png`(16x32) 16장 생성(기존 시트 112x128 불변). 서버: `Tilemap.benches`/`can_sit_at`, `sit` 메시지·`player_sat`·`sit_rejected`, `Player.sitting`(스냅샷·재접속·외형 변경 유지, `move` 수락 시 해제, 칸마다 1명). 클라이언트: `game/sit.ts`(밑동 칸·판정·`SitIntent` 연속 2회/0.4초), 위 방향키 막힘 → 앉기, 다른 방향키 → 일어서기, 벤치 탭 → 걸어가 앉기(터치), 앉은 그림 +18px·벤치 위 depth·이름표 위치 보정.
   - **변경 파일:** `tools/build_character_pixellab.py`, `server/app/room/{tilemap,manager,ws}.py`, `server/tests/room/{test_sit(신규),test_ws}.py`, `client/src/{game/sit(.test).ts(신규),protocol/*,assets/manifest.ts,scenes/{BootScene,PlazaScene}.ts}`, `client/public/assets/characters/*_sit.png`(16장 신규), `docs/{02-architecture,06-assets-2d,04-decisions}.md`, `client/public/assets/CREDITS.md`.
   - **검증:** client typecheck·test 91개·build, server pytest 279개·ruff 통과(기존 시트 16장 바이트 동일). 로컬 데모 2탭: 벤치 탭→걷고 앉기, 방향키 위 2회→앉기, 한 벤치 2칸에 2명, 다른 탭에 즉시 반영, 앉은 채 꾸미기로 색 변경 시 앉은 상태 유지, 아래 키로 일어서기, 새로고침·재입장 시 앉은 모습 유지, 375px에서 탭으로 앉기. 스크린샷은 세션 노트 `T22-screens/`.
   - **남은 이슈:** 앉은 상태에서 방향키 위는 그대로 앉아 있음(일어서려면 다른 방향). Vite 개발 서버는 다른 세션이 `client/`를 수정하면 전체 리로드되어 확인은 `vite preview`로 했다. 휴대폰 테스트에서 첫 탭 1회는 걷기 시작이 안 먹었다가 두 번째 탭에서 동작(에뮬레이션 초기 포커스 문제로 추정, 재현 안 됨). 같은 벤치 칸에 두 명이 서 있을 수 있어(서버는 점유를 막지 않음) 뒤에 앉으려는 사람은 `sit_rejected: taken`.

### T23 강남역다운 빌딩 후보 생성 (2026-12-09, Sonnet 서브세션, ADR-049)

   - **완료:** PixelLab `create-image-pro-flash`(160x48, 기존 빌딩과 같은 프롬프트 꼬리)로 화장품·헬스 스토어(회색 금속 패널+초록 원형 잎 마크, 가상 간판 'LARA'·'Lumé'), 카페(2층 통유리·나무·검정 톤), 메디컬(의원 간판 띠+유리 커튼월+약국) 각 2후보. 카페·메디컬은 첫 시도에서 좁은 건물 옆으로 하늘·마을 배경이 보여 '벽에서 벽까지 꽉 찬 폭' 문구로 프롬프트를 고쳐 다시 뽑음(이전본은 `candidates/_old_*.png`).
   - **사용량:** 시작 잔여 1,895회 → 끝 1,835회(총 60회, 한도 이내). 누적 Tier 1 사용 165회.
   - **변경 파일:** `tools/third_party/pixellab_city/candidates/{cosmetics,cafe,medical}_{1,2}.png`, `_compare.png`, `_mock_*.png`(3배, bldg_b·bldg_c 옆 + 회색 보도), `_old_*.png`, 문서. 기존 `bldg_*.png`·`client/`는 건드리지 않음.
   - **검증:** 6장 모두 160x48 확인, 가장자리 흰색 비율 점검, 모형 PNG 육안 확인.
   - **남은 이슈(흰 여백, 고치지 않음):** cosmetics_1은 위·좌·우 가장자리가 흰색(위 약 82%, 좌우 100%), cosmetics_2는 위 100%·좌 약 12%·우 약 77%, medical_2는 가장자리 일부(4~8%)가 흰색. cafe_1·cafe_2·medical_1은 없음. 빌더가 처리 필요. 선택은 사용자 몫 → **사용자 확정: cosmetics_2·cafe_2·medical_2**(ADR-049).

### T24 기상청 실황 연동 — 서버 수집기 + 현황판 카드 (2026-12-09, Sonnet 서브세션, ADR-050)

   - **완료:** `server/app/kma/`(발표시각 순수 함수, 체감온도, 실제/Mock 제공자, 서비스: 10분 주기·지수 백오프·Redis 캐시·stale), `BoardSnapshot.kma` + 보드 서명에 실황 포함(WS로 푸시), 하네스 `weather_context`→vLLM `kma_now`(스키마 불변), 현황판 '기상청 실황' 카드와 '기상청 vs 광장' 한 줄, 문서·`.env.example`.
   - **변경 파일:** `server/app/{config,aggregator,main}.py`, `server/app/kma/*`(신규), `server/app/api/{board,reports}.py`, `server/app/harness/{pipeline.py,providers/{base,limited,mock,vllm}.py}`, `server/app/room/manager.py`(서명 한 줄), `server/app/store/realtime.py`(cache_get/set), `server/tests/kma/test_kma.py`(신규), `client/src/{protocol/types.ts,ui/{boardPanel,kmaView(신규),kmaView.test(신규)}.ts,style.css}`, `client/index.html`, `server/.env.example`, 문서.
   - **검증:** server pytest 279개·ruff, client typecheck·test 91개·build 통과. 실제 API로 강남구 정규화 확인(기온 7.1℃·체감 4.4℃·흐림·동풍 4.1m/s·오늘 6/8℃·강수확률 30%, 호출 총 약 8회). 로컬 데모(포트 8082, 실제 API 사용)에서 데스크톱·375px 카드 확인.
   - **남은 이슈:** 운영(launchd) — 루트 `.env`의 `WEATHER_OPEN_API_KEY`·`WEATHER_OPEN_API_ENDPOINT`가 서버 프로세스에서 읽히는지(작업 디렉터리 무관, 경로는 파일 기준) 재시작 후 `/api/board`의 `kma` 확인 필요. 광장 전광판·날씨 연출은 미착수.

### T25 광장 전광판 + 날씨 연출 (2026-12-09, Sonnet 서브세션, ADR-050·052)

   - **완료:** 서버 `BoardSnapshot.mood_counts`(60분 분위기별 개수, 서명에 포함). 클라이언트: 순수 함수 `game/weather.ts`(제보 다수→기상청→맑음 규칙, 임계값 상수), `game/billboard.ts`(5x7 숫자·8x8 아이콘 비트맵 → 픽셀 목록), `game/weatherFx.ts`(코드 텍스처 파티클 풀: 비·굵은 비·눈·바람 잎, 톤, 물튐, 레벨 페이드, 휴대폰·reduced-motion 감소), PlazaScene 통합(약국 빌딩 위 전광판 CanvasTexture, 4초 번갈아 표시, 클릭 시 기상청 카드 강조), 현황판 '광장 날씨' 한 줄. 데모 도구에 `--seed rain|heavy|snow|wind` 추가.
   - **변경 파일:** `server/app/{aggregator,room/manager}.py`, `server/tests/store/test_store_aggregator.py`, `client/src/{game/{weather,billboard,weatherFx}.ts(+테스트 2개),scenes/PlazaScene.ts,ui/boardPanel.ts,protocol/types.ts,style.css}`, `client/index.html`, `tools/demo_server.py`, 문서.
   - **검증:** client typecheck·test·build, server pytest 280개·ruff 통과. 로컬 데모로 맑음·비·굵은 비·눈·바람 데스크톱, 비 375px 스크린샷(`side-session-notes/.../T25-screens/`), 전광판 확대 확인.
   - **남은 이슈:** Browser 패널이 백그라운드 탭이라 rAF가 ~1fps로 제한되어 프레임률은 직접 측정하지 못했다(파티클 풀 최대 약 440개·정수 좌표 갱신이라 가볍다고 판단, 실기기 확인 필요). 전광판 위치(약국 윗부분)는 스크린샷 판단이라 취향에 따라 이동 가능(`PlazaScene`의 `BILLBOARD`). 눈·바람은 파티클이 작아 스크린샷에선 옅게 보인다. 날씨 연출 임계값(제보 2건, 7m/s, 10mm)은 운영 보며 조정.

### T26 채팅 기록 창 (2026-12-09, Sonnet 서브세션, ADR-051)

   - **완료:** 서버: 통과한 채팅을 최근 30개·30분 메모리 링버퍼에 보관(`RoomManager._chat_log`, 주입 가능한 `wall_clock_s`), `chat` 메시지에 `ts`, `welcome.recent_chat`. 클라이언트: 기록 창(`ui/chatLog.ts`, 순수 로직 `chatLogModel.ts`) — 데스크톱 왼쪽 아래 반투명 8줄(평소 흐림, `/`·입력창 포커스·마우스 올림 시 진함+스크롤, 로그 밖은 클릭 통과), 휴대폰 ≤600px 접힌 3줄+새 메시지 배지·탭하면 올라오는 기록 창(닫기·Esc), 줄마다 HH:MM·닉네임(본인 금색)·글, 입장·제보 알림 줄(초록 작은 글씨, 기존 `player_joined`·`report_added` 사용), 닉네임 클릭 시 이름표 강조(캐릭터가 있을 때), 100줄 제한, 위로 스크롤 중이면 유지+'새 메시지 ↓', 관람자도 읽기 가능, 안내 문구, 모두 textContent 렌더. 말풍선·기존 단축키 불변.
   - **변경 파일:** `server/app/room/manager.py`, `server/tests/room/test_chat_log.py`(신규), `client/src/{protocol/{messages,types}.ts,ui/{chatLog,chatLogModel(+test)}.ts(신규),ui/entityLabels.ts,scenes/PlazaScene.ts,style.css}`, `client/index.html`, 문서.
   - **검증:** client typecheck·test 122개·build, server pytest 285개·ruff 통과. 로컬 데모(8081/5174): 다른 접속자 채팅·제보 알림 수신, 새 접속자에게 최근 기록 표시, 입력 포커스 시 진한 로그, 375px 접힘(배지)→탭→기록 창→Esc 닫힘, 닉네임 클릭 시 이름표 강조 확인. 스크린샷은 세션 노트 `T26-screens/`.
   - **남은 이슈:** 재입장(재접속) 시 클라이언트 알림 줄은 스냅샷으로 대체되어 사라짐. 한 브라우저 탭만 사용해 '탭 2개' 대신 스크립트 접속자로 상대 채팅을 만들었다. 데스크톱 로그 영역은 클릭을 가리므로(로그 밖은 통과) 왼쪽 아래 구석 캐릭터를 누르기 어렵다. 구 서버(`recent_chat` 없음)와도 동작하도록 필드는 선택값으로 처리.

### T27 /about 소개 페이지 전면 수정 (2026-12-09, Sonnet 서브세션, ADR-039 갱신)

   - **완료:** 현재 구현 기준으로 내용·도해 전면 갱신. `about.html`: 머리 장면(PixelLab 빌딩 3동·가로등·벤치에 앉은 캐릭터·걷는 캐릭터 3명, CSS 스프라이트 애니메이션), 차례 칩, 섹션 = 왜 만들었나요(기상청 예보 vs 사람들 체감) / 사용 방법(입장·꾸미기·이동과 앉기·채팅·제보·현황판 6단계 + 키보드 단축키) / 동작 원리(제보→하네스→정형 JSON→집계→화면 흐름, 제보 예시와 JSON 결과, 소품 6종 그림) / 구성도와 흐름 / 기상청 실황 연동(출처 명시, 광장 날씨 연출 결정 규칙) / 에셋 제작(PixelLab 자체 소유 생성물, 가상 상점, 코드로 그린 전광판·연출) / 개인정보와 채팅 비저장 / 운영과 장애 시 동작 / 기술 스택 / 주요 설계 결정. 도해(`data.ts`·`diagram.ts` aria): 구역 '기상청·공공데이터포털' 추가, 블록 `fx`(전광판·날씨 연출)·`collector`(수집기)·`chatmem`(채팅 메모리)·`kma`(기상청 API)와 연결선 4개 추가, 시나리오 5→6개(신규 '기상청 실황' 7단계, 제보 처리 9→10단계(kma_now 참고 정보), 광장 실시간 5→7단계(캐릭터 선택·꾸미기·앉기·채팅 메모리·기록 창), 장애 대응·개인정보에 기상청·채팅 비저장 반영), 기술 스택·설계 결정 13개로 갱신. 옛 묘사(잔디 광장·그루터기 거치대·바닥 소품·Kenney 타일) 모두 제거. 디자인: 다크/라이트 자동(`prefers-color-scheme`, 도해 스테이지는 양쪽 모두 어둡게), 375px 가로 스크롤 없음(좁은 화면 표는 항목별 세로 배치, 흐름도는 세로 화살표), `prefers-reduced-motion`이면 캐릭터 걷기·자동 재생·점 애니메이션 정지. 광장으로 돌아가는 링크 상단·하단 유지.
   - **변경 파일:** `client/about.html`, `client/src/about/{about.css,data.ts,diagram.ts}`(diagram은 aria-label만), `docs/03-progress.md`, `docs/04-decisions.md`. 이미지는 기존 `client/public/assets/{decor,characters,props}`를 재사용(새 에셋·PixelLab 호출 없음).
   - **검증:** client typecheck·test 122개(기존 `about/data.test.ts`가 새 데이터의 블록·연결선 참조, 카드 줄 수, 금지 문자열 검사 통과)·build 통과. 내장 브라우저(vite dev)로 데스크톱 1280(전체 스크롤, 도해 재생 중 '제보 처리' 1/10·'기상청 실황' 3/7·5/7)·라이트 모드·375px(가로 스크롤 0, 화면 밖으로 나간 요소 0) 확인 후 서버 종료. 누출 검사(ADR-039 방식): 빌드 결과 `about.html`·`about-*.js`·`about-*.css`에서 IP(사설·100.x 포함)·`127.0.0.1`·`localhost`·4~5자리 포트·호스트 이름·`ts.net`·이메일·`api_key`·`WEATHER_OPEN`·`secret`·`password` grep 0건, 옛 묘사 문구(Kenney·잔디·그루터기·거치대) 0건.
   - **남은 이슈:** 도해 수치(vLLM 지연·부하 시험)는 T17 때 실측 그대로라 모델·설정이 바뀌면 다시 확인 필요. 실기기(휴대폰) 확인은 하지 않음. `client/dist`를 재빌드했으므로 반영하려면 `redeploy.sh` 필요(메인 세션 담당). 커밋하지 않음.

### T28 기상청 오늘·내일 시간대별 예보 픽셀 창 (2026-12-09, Sonnet 서브세션, ADR-053)

   - **완료:** 서버: 단기예보 응답 재사용 시간별 정규화(`build_forecast`, 초단기 덮어쓰기, `parse_amount`로 PCP/SNO 해석, 페이지 처리), `KmaService.forecast_current()`(+Redis `kma:forecast`), `GET /api/kma/forecast`(`available`/`reason`/`stale`), Mock provider 동일 형태. 클라이언트: 도트 예보 창(`forecastWindow.ts`·`forecastModel.ts`·`pixelDraw.ts`) — 오늘/내일 탭(←→), 요약, 시간별 하늘 아이콘 10종(달·소나기·비/눈 신규 비트맵)·기온 계단 그래프·강수확률 막대·강수량·바람 화살표, 현재 시각 칸 강조, 출처·발표 시각, 빈/실패 상태(? 아이콘), 포커스 트랩·Esc·바깥 클릭, 휴대폰 전체 화면 시트. 진입점: 전광판 클릭(현황판 스크롤 대체; 창의 '현황판 카드' 버튼으로 이전 동작 유지)·현황판 카드 '시간대별 예보' 버튼·단축키 `F`(`shortcuts.ts` `open-forecast`). /about 단축키 목록·현황판 설명 반영.
   - **변경 파일:** `server/app/kma/{models,provider,service,__init__}.py`, `server/app/api/kma.py`(신규), `server/app/main.py`, `server/tests/kma/test_kma.py`, `client/src/{protocol/types.ts,net/api.ts,game/billboard.ts(export만),ui/{forecastModel,forecastModel.test,forecastWindow,pixelDraw}.ts(신규),ui/{shortcuts,shortcuts.test,boardPanel}.ts,scenes/PlazaScene.ts,style.css}`, `client/about.html`, 문서.
   - **검증:** server pytest 303개·ruff, client typecheck·test 148개·build 통과. 실제 기상청 API 1회 확인(약 4~5호출, 키 비출력): 오늘 9칸(15~23시)·내일 24칸, 최저/최고, 초단기 덮어쓰기(`src` 혼합), PCP '1mm 미만' 0.1 해석. 로컬 데모(Mock 기상청, 8081/5174): 데스크톱 오늘·내일 탭·←→·F·Esc, 375px 전체 화면 시트(가로 넘침 0, 시간 줄만 창 안 스크롤), 빈 상태 스크린샷은 세션 노트 `T28-screens/`.
   - **남은 이슈:** 오늘 탭은 발표 시각 이후 칸만 있다(지난 시각 칸 없음, 단기예보 특성). 밤 판정은 월별 근사 일출·일몰표. 데스크톱 창에서 칸이 적으면(오늘 늦은 시각) 오른쪽이 비어 보인다. 실기기 터치 스와이프는 미확인(에뮬레이션만). 커밋·배포 안 함(`redeploy.sh` 필요).

### T30 현황판 RPG 창 스타일 (2026-12-09, Sonnet 서브세션, ADR-055)

   - **완료:** 오른쪽 현황판 5개 섹션을 RPG 창으로 재디자인 — 두꺼운 각진 박스 + 위 테두리에 걸친 섹션별 색 리본·도트 아이콘, 기온·분위기·제목·순위·횟수 Galmuri 도트 폰트, 키워드 슬롯 줄(■ 8칸 막대), 소품 슬롯, 기상청 카드 도트 아이콘(낮/밤), 빈 상태(흐린 ? 도트 + 한 줄), h1 도트 폰트. 순수 로직 `ui/panelModel.ts`(섹션 색, `keywordBar`, `kmaIconKey`, 대비비). 예보 창과 공통 토큰 `--fc-*`를 `:root`로 공유.
   - **변경 파일:** `client/index.html`, `client/src/{style.css,ui/{boardPanel,pixelDraw}.ts,ui/{panelModel,panelModel.test}.ts(신규)}`, 문서. 서버·프로토콜 불변.
   - **검증:** client typecheck·test 166개(리본 글자·본문 글자색 WCAG AA 4.5:1 검사 포함)·build 통과. 빌드 크기: `main` JS 67.51KB(gzip 24.49, 이전 66.26/24.21), CSS 20.07KB(gzip 5.05). 폰트는 기존 `Galmuri11.woff2`(505KB, 부팅 때 이미 로드) 재사용으로 추가 0. 로컬 데모: 데스크톱 1280 데이터 있음, 375px 데이터 있음(실황·분위기·키워드·소품·제보)·빈 상태, 가로 넘침 0. 스크린샷은 세션 노트 `T30-screens/`.
   - **남은 이슈:** Galmuri는 11px 비트맵 기준이라 제목 리본 글자는 작은 편(정수배만 사용). npm `galmuri`는 설치하지 않음(이미 자체 호스팅). 키보드 포커스 대상은 '시간대별 예보' 버튼뿐(나머지는 읽기 전용). 데스크톱 패널(640px)은 소품·제보가 많으면 안에서 스크롤. 실기기 미확인. 커밋·배포 안 함.

## 이슈 / 메모

- Mac mini는 다른 업무 프로그램과 메모리를 나눠 쓰는 단일 Mac이므로 경량 스택 및 OrbStack 메모리 상한 관리 필요

### T29 이어진 강남 거리 외벽 + 스카이라인 후보 (2026-12-09, Sonnet 서브세션, ADR-054)

   - **완료:** PixelLab `create-image-pro-flash`는 가로 최대 256px(480x48 불가) → 한 장 생성 대신 조각을 이어 붙이는 방식. 외벽 3후보: F1 = 160x48 3장(기존 bldg_a/b/c를 `style_image`로), F2 = 160x48 3장(스타일 없이 '같은 지붕선·바닥선·양끝 벽 이어짐' 프롬프트), F3 = 240x48 2장(화장품+카페 / 편의점+약국, 각 장 안에서 이음매 없음). 스카이라인 2장(160x32, 좌우 반전 이어붙이기로 480x32 이음매 없음). 발밑 띠는 생성하지 않고 코드로 그림(480x8 2종: 경계석+그림자 / +볼라드·화분)이 정확히 맞고 무료라 판단.
   - **사용량:** 시작 잔여 1,835회 → 끝 1,769회(66회: 외벽 54 + 스카이라인 12, 한도 80 이내). 누적 Tier 1 사용 231회.
   - **변경 파일:** `tools/third_party/pixellab_city/street_candidates/`(원본 `raw_*.png`, 이은 `facade_F*.png`, `skyline_*_480x32.png`, `footstrip_*_480x8.png`, 3배 모형 `_mock_*.png`, `_compare.png`), 문서. 기존 에셋·`client/` 무변경.
   - **검증:** 모든 조각 크기·이음매 육안 확인, 모형은 스카이라인 y0~32 + 외벽 y16~64 + 띠 + 보도 타일(`lower` 타일) 4행.
   - **남은 이슈:** 흰 여백은 F1 중간(카페) 좌우 약 55%, F1 좌·우 조각 가장자리 약 10%에 있음(고치지 않음). F2·F3·스카이라인은 없음. 스카이라인은 불투명 하늘 배경이 포함됨(SKY_1 파란 하늘+구름, SKY_2 매우 옅은 하늘). 스카이라인을 외벽 뒤에 보이려면 외벽을 1행(16px) 아래로 내리거나 지붕 위 16px을 스카이라인으로 써야 함(맵 행 조정 필요).

### T29-2 이어진 거리 외벽 광장 적용 (2026-12-09, Sonnet 서브세션, ADR-054)

   - **완료:** 사용자 선택(F3 + 하늘2 + 보도 띠A)을 광장에 적용. 빌더가 `decor/street_row.png`(480x64 = 스카이라인2 y0~32 뒤 + 외벽 F3 y16~64 앞)와 `decor/foot_strip.png`(480x16, 윗 8px 띠·아래 투명)를 `street_candidates/` 원본에서 합성. 맵은 외벽 0~3행(4행 충돌, 기존 3행에서 1행 증가), `foot_strip`은 4행에 충돌 없이 깔고 depth 2(캐릭터 아래). 전광판은 약국 지붕 위(x416, y2)로 이동(가리는 것 없음). 흰 matte 없어 정리 불필요(`MATTE_CLEANUP`·옛 `bldg_a/b/c.png`는 보관).
   - **변경 파일:** `tools/build_pixellab_tiles.py`, `tools/gen_placeholder_assets.py`, `client/src/assets/{manifest,assets.test}.ts`, `client/src/scenes/PlazaScene.ts`(foot_strip depth·BILLBOARD), `client/public/assets/{maps/gangnam_plaza.json,decor/{street_row,foot_strip}.png}`, 문서.
   - **검증:** client typecheck·test 148개·build, server `tests/room` 69개 통과. 로컬 데모(포트 5190)에서 데스크톱·375px 확인: 외벽·보도 띠가 이어지고 캐릭터가 카페 앞을 걸어도 자연스러움, 전광판 가림 없음.
   - **남은 이슈:** 걸을 수 있는 행이 1행 줄었다(스폰·소품은 영향 없음). 사용하지 않는 `client/public/assets/decor/bldg_*.png`는 남겨 둠(필요시 삭제). 문서 02·06의 '빌딩 3동/0~2행' 서술은 갱신 필요 시 별도.

### T30 광장 가운데 오브젝트 정리 (2026-12-09, Sonnet 서브세션, ADR-055)

   - **완료:** 지하철 출구(`station_exit`)·게시판 표지판 제거, 긴 벤치(4칸, 4명)·넓은 버스 정류장(4칸)으로 교체, 버스 정류장 안 벤치도 앉기 가능(서버 `SEAT_DECOR`={bench, bus_stop}, 클라이언트 `sit.ts`). 정류장은 기존 위치(차도 옆, 앞 칸이 막힌 차도라 앉을 수 없었음)에서 (20,8)로 옮겨 앞 칸이 보도가 되게 했다. 벤치 (8,9)·(14,9), 정류장 (20,8). 게시판이 없어져 스페이스는 어디서든 제보 창을 열고 안내 문구는 '제보하기'로 바꿨다(`board` 오브젝트는 서버 호환용으로만 남음, 막히지 않음).
   - **에셋:** PixelLab `create-image-pro-flash`(no_background, 64x16 / 64x32, 기존 그림 style_image)로 벤치 2후보·정류장 2후보(각 5회 + 오브젝트 API 시험 4회 폐기분 24회, 총 약 44회). 채택 `pixellab_city/{bench_long,bus_stop_wide}.png`, 대안 `street_candidates/_alt_*`. 오브젝트 API는 사용자 크기를 무시하고 64x64 캔버스에 작게 그려 쓰지 않음. 잔여 1,725회. 옛 `bench.png`·`bus_stop.png`·`station_exit.png`는 보관.
   - **변경 파일:** `server/app/room/tilemap.py`, `server/tests/room/test_tilemap.py`, `client/src/{game/sit.ts,assets/manifest.ts,scenes/PlazaScene.ts}`, `tools/{build_pixellab_tiles,gen_placeholder_assets}.py`, 맵 JSON·decor PNG, 문서.
   - **검증:** server pytest 303개·ruff, client typecheck·test 157개·build 통과. 로컬 데모에서 레이아웃·버스 정류장 아래 캐릭터 확인(앉은 모습 정밀 확인은 사용자 몫).
   - **남은 이슈:** `client/public/assets/decor/{station_exit,bldg_*}.png`는 미사용(보관). 문서 02·06의 옛 벤치·정류장·출구 서술 갱신 필요.

### T31 도시 거리 소품 추가 (2026-12-09, Sonnet 서브세션, ADR-056)

   - **완료:** PixelLab `create-image-pro-flash`(no_background, 기존 그림 style_image)로 신호등(16x32)·가로수(32x32, 보도 화단)·자전거 거치대(32x16)·자판기(16x32)·우체통(16x16)을 만들어 광장에 배치: 신호등 4(횡단보도 모서리), 가로수 4(위쪽 보도), 거치대 2, 자판기 2, 우체통 1. 밑동 줄은 통과 불가. 스폰 (17,18)이 신호등에 막혀 (15,18)로 옮김.
   - **사용량:** 후보 9장 생성 45회, 잔여 1,680회. 채택 `pixellab_city/{traffic_light,street_tree,bike_rack,vending,postbox}.png`, 대안 `street_candidates/_alt_{tl_b,tree_b,bike_a,vend_a}.png`.
   - **변경 파일:** `tools/{build_pixellab_tiles,gen_placeholder_assets}.py`, `client/src/assets/manifest.ts`, 맵 JSON·decor PNG, 문서.
   - **검증:** client typecheck·test 166개·build, server pytest 303개·ruff 통과. 로컬 데모 스크린샷으로 배치 확인.
   - **남은 이슈:** 소화전은 만들지 않음. 가로수가 다소 커서 취향에 따라 크기·개수 조정 가능.

### T32 서울 시내버스 지나가는 연출 (2026-12-09, Sonnet 서브세션, ADR-057)

   - **완료:** PixelLab(`create-image-pro-flash` 96x32, 정류장 그림을 style_image)로 파랑 간선버스·초록 지선 전기버스 옆모습 각 2후보 생성(총 약 20회, 잔여 1,660회), 채택 `pixellab_city/{bus_blue,bus_green}.png`·대안 `street_candidates/_alt_bus_*_b.png`. `client/src/game/traffic.ts`: 위 차선(13행)은 왼쪽으로(좌우 반전), 아래 차선(15행)은 오른쪽으로 달리고 파랑·초록을 번갈아 쓰며 9~20초 간격, 속도 30~34px/s, 순수 장식(충돌·서버 무관), depth는 그림 아래 y, `prefers-reduced-motion`이면 달리지 않음. 날씨 물튐 시작선(`ROOF_Y`)을 외벽 4행에 맞춰 수정.
   - **변경 파일:** `client/src/game/{traffic,traffic.test,weatherFx}.ts`, `client/src/scenes/PlazaScene.ts`, `client/src/assets/manifest.ts`, `tools/build_pixellab_tiles.py`, decor PNG, 문서.
   - **검증:** client typecheck·test 168개·build, server pytest 303개 통과. 로컬 데모에서 속도를 임시로 올려 두 차선의 버스 배치·반전 확인(확인용 변경은 되돌림). Browser 패널이 ~1.5fps라 실제 속도감은 못 봄.
   - **남은 이슈:** 버스가 횡단보도 위를 지날 때 캐릭터와 겹쳐 보일 수 있다(정지·양보 연출 없음). 정류장에 서는 연출·승용차 등은 미구현.

### T33 버스 정차·횡단보도 양보 + 택시 승강장 (2026-12-09, Sonnet 서브세션, ADR-058)

   - **완료:** `traffic.ts`: 위 차선 버스가 정류장 앞(`STOP_X`)에서 4.5초 서고, 횡단보도(13~16열·12~16행)에 캐릭터가 한 명이라도 있으면 아직 들어가지 않은 버스는 그 앞에서 기다리며(이미 들어간 버스는 그대로 통과), 앞차와 10px 안으로 가까워지면 멈춘다(순수 함수 `crosswalkHold`·`followHold` 테스트). `PlazaScene.crosswalkBusy()`가 판단. 택시 승강장: PixelLab 이미지 API(32x32·16x32)로 정면 오렌지 택시·파란 택시 표지 기둥을 만들어 왼쪽 위 보도(표지 (1,9), 택시 (2,9)·(4,9))에 배치, 밑동 줄 통과 불가. 자전거 거치대는 (15,6)으로 이동. 후보 4장 약 20회, 잔여 1,640회. 채택 `pixellab_city/{taxi,taxi_sign}.png`, 대안 `street_candidates/_alt_taxi*`.
   - **변경 파일:** `client/src/game/{traffic,traffic.test}.ts`, `client/src/scenes/PlazaScene.ts`, `client/src/assets/manifest.ts`, `tools/{build_pixellab_tiles,gen_placeholder_assets}.py`, 맵 JSON·decor PNG, 문서.
   - **검증:** client typecheck·test 171개·build, server pytest 303개·ruff 통과. 로컬 데모에서 택시 승강장 배치와 버스 정차(임시로 속도·정차 시간을 늘려 확인 후 되돌림) 확인. 횡단보도 양보는 단위 테스트로만 확인(실제 화면 확인 못 함).
   - **남은 이슈:** 택시는 정지 그림 2대(움직이지 않음). 아래 차선 버스는 정류장에 서지 않음.

### T34 택시 승강장 택시 움직임 (2026-12-09, Sonnet 서브세션, ADR-059)

   - **완료:** 택시 옆모습(`taxi_side` 48x32, PixelLab 이미지 API 2후보 약 10회, 잔여 1,630회; 대안 `street_candidates/_alt_taxi_side_b.png`). `client/src/game/taxi.ts`: 승강장 택시가 8~16초(자리별로 엇갈리게)마다 앞쪽으로 나와 위 차선으로 들어서 서쪽으로 떠나고, 12~26초 뒤 오른쪽 끝에서 서쪽 진행으로 돌아와 후진해 제자리로 들어간다. 나올 때는 승강장 앞 차선이 비어야 하고(`laneClear`), 돌아올 때 횡단보도 양보·앞차 간격(`crosswalkHold`·`followHold`)을 지키며, 차선에 걸친 택시는 `Traffic.obstacles`로 버스가 앞차처럼 피한다. 택시 decor는 클라이언트가 그리지 않고 `TaxiStand`가 그린다(충돌은 맵 그대로). 움직임 줄이기 설정이면 정지.
   - **변경 파일:** `client/src/game/{taxi,taxi.test,traffic,traffic.test}.ts`, `client/src/scenes/PlazaScene.ts`, `client/src/assets/manifest.ts`, `tools/build_pixellab_tiles.py`, decor PNG, 문서.
   - **검증:** client typecheck·test 173개·build 통과. 로컬 데모에서 속도를 임시로 올려 택시가 자리에서 나와 위 차선을 달리는 것 확인(되돌림). 돌아와 후진 입고하는 장면은 화면으로 못 봄.
   - **남은 이슈:** 택시가 없는 동안 자리는 비어 있지만 충돌은 남아 있다.

### T35 문서 갱신·미사용 에셋 정리 (2026-12-09, Sonnet 서브세션)

   - **완료:** `docs/02-architecture.md` §4.1(decor_image·SEAT_DECOR·차량 연출·전광판 위치·board 호환용)과 `docs/06-assets-2d.md`(decor 이름·크기·원본 표, 소품·stand.png 서술)를 현재 상태로 갱신. 참조가 없는 decor 4개 삭제, `manifest.ts`의 죽은 `STAND_KEY`·`STAND_URL`과 그 테스트 한 줄 제거.
   - **삭제:** `client/public/assets/decor/{bldg_a,bldg_b,bldg_c,station_exit}.png`(`git rm`, 스테이징만 되어 있음). `tools/third_party/` 원본·후보는 그대로 보관.
   - **변경 파일:** `client/src/assets/{manifest,assets.test}.ts`, `docs/{02-architecture,06-assets-2d,03-progress}.md`.
   - **검증:** 삭제 전 grep으로 client/src·tools·server 참조 0 확인(서버 테스트의 `"bldg_a"`는 가짜 맵용 문자열). client typecheck·test 173개·build, server pytest 303개·ruff 통과, 로컬 화면 확인.
   - **남은 이슈:** `props/stand.png`는 도구가 계속 만들어 파일을 남김(클라이언트 미사용). 빌더의 `MATTE_CLEANUP`(옛 bldg 용)은 코드만 남음. 타일셋 18번 게시판 타일도 미사용으로 남음. 커밋·푸시·배포는 하지 않음.


### T36 택시 베이 (2026-12-09, Sonnet 서브세션, ADR-060)

   - **완료:** 택시 승강장 자리(x2~5·y9~11)를 차도 타일로 뚫은 'ㄷ'자 택시 베이. `tools/gen_placeholder_assets.py`의 차도 판정을 칸 단위·꼭짓점 2차원으로 일반화(`TAXI_BAY_COLS/ROWS`), 베이 칸 collision, 택시 오브젝트 y 9→10행. `taxi.ts`는 `BAY_SLOT_Y`·`LANE_FRONT_Y` 노출과 차선 걸침 판정을 12행 기준으로 정리(동작 로직은 그대로, 나가기·들어오기는 슬롯↔차선 32px).
   - **변경 파일:** `tools/gen_placeholder_assets.py`, `client/public/assets/maps/gangnam_plaza.json`(지면·collision 16/8칸만 변함), `client/src/game/taxi.{ts,test.ts}`, `server/tests/room/test_tilemap.py`, 문서(03·04).
   - **검증:** client typecheck·test 174개·build, server pytest 303개·ruff 통과. 로컬 화면(데스크톱)에서 택시 2대가 연석 있는 차도 베이 안에 서 있는 것 확인. 가로수·가로등·벤치는 베이와 겹치지 않아 이동 불필요.
   - **남은 이슈:** 택시가 나갔다 돌아오는 장면은 약 35초 대기에도 화면으로 못 봄(브라우저 창 백그라운드 가능성, 로직·좌표는 단위 테스트와 수치로만 확인). 베이 위쪽 9행은 절반이 보도 연석 타일이라 택시 지붕이 살짝 겹쳐 보임. 커밋·푸시·배포 안 함.


### T37 모바일 채팅 기록 시트 스크롤 보강 (2026-12-09, Sonnet 서브세션)

   - **조사:** 375x812 모바일 에뮬레이션(터치 판정 `pointer: coarse`)에서 로컬 mock 서버에 채팅을 채우고 시트를 열어 확인. 보강 전에도 리스트는 줄어들어(401px, scrollHeight 668) 휠 스크롤·맨 위/아래 이동이 됐고, 위 hit-test도 정상. Phaser는 터치 이벤트 preventDefault를 캔버스 대상에만 하므로 시트와 무관. **에뮬레이션으로는 원인을 재현하지 못했다**(실기기 iOS 한정 문제 가능성).
   - **완료(방어적 보강, `style.css`·`chatLog.ts`):** 열린 시트 리스트에 `flex: 1 1 0; min-height: 0`, `touch-action: pan-y`, `overscroll-behavior: contain`, `-webkit-overflow-scrolling: touch`; 시트 루트 `overflow: hidden; touch-action: pan-y`; 시트가 열린 동안 `html.chatlog-open`으로 뒤 페이지 스크롤 잠금(`setOpen`에서 토글).
   - **테스트:** `client/src/ui/chatLogCss.test.ts` — 시트 CSS 규칙(min-height:0·overflow-y:auto·overscroll·touch-action, 페이지 잠금) 계약 검사. jsdom에는 레이아웃이 없어 scrollHeight 검사는 불가해 CSS 규칙 검사로 대체.
   - **변경 파일:** `client/src/style.css`, `client/src/ui/chatLog.ts`, `client/src/ui/chatLogCss.test.ts`, `docs/03-progress.md`.
   - **검증:** client typecheck·test 176개·build 통과. 에뮬레이션에서 보강 후 열린 시트 scrollTop 0↔531 이동, html 잠금 클래스 적용 확인. 데스크톱 로그(8줄)는 규칙을 건드리지 않아 그대로.
   - **남은 이슈:** 실기기(iOS Safari)에서 재확인 필요 — 여전히 안 되면 사용 기기·OS와 "접힌 미리보기를 누른 뒤인지/열린 시트 안인지" 알려 주세요. 재접속 시 `reset()`은 30개 상한을 적용하지 않아 로그 줄이 30개를 넘을 수 있음(서버 스냅샷+새 줄, 별건). 커밋·푸시·배포 안 함.

### 횡단보도 가로 막대 재작업 (ADR-062, Sonnet 서브세션)
- **완료:** 세로 4px 주기 바코드 → 가로로 긴 회백색 막대(4px+틈 4px, 7줄, 좌우 3px 여백)를 연석부터 연석까지 쌓음. 12·16행 경계 타일 위에도 차도 픽셀에만 칠해 연석 유지, 중앙선은 횡단보도 구간에서 끊김. 타일셋 19→34타일, 맵 gid 갱신. 하단 보도에는 비슷한 줄무늬가 없음(점검함).
- **변경 파일:** `tools/build_pixellab_tiles.py`, `tools/gen_placeholder_assets.py`, `client/public/assets/tiles/plaza_tiles.png`, `client/public/assets/maps/gangnam_plaza.json`, `server/tests/room/test_tilemap.py`(타일셋 규격 34/544), `docs/04-decisions.md`, `docs/06-assets-2d.md`.
- **검증:** client typecheck·test 176·build 통과, server pytest 303·ruff 통과. 로컬 8080에서 확인(스크린샷 `~/Library/Application Support/Claude/side-session-notes/local_73664819-9a42-424c-b2e3-82cdbafb3711/crosswalk-adr062.png`).


### T38 입력줄 '역할 분리' 픽셀 버튼 (2026-12-09, Sonnet 서브세션, ADR-061)

   - **완료:** 입력줄은 채팅 전용(말풍선 아이콘·입력칸·파란 '말하기 ▶'). '날씨 제보'(노랑, 우산 아이콘+단축키)는 광장 오른쪽 아래, '꾸미기'(옷 아이콘)는 왼쪽 위에 겹쳐 배치. 계단 테두리·`--pixel-font`·`:active` 1px 눌림·포커스 링. 꾸미기 입장 전은 흐리게+누르면 토스트 안내(`aria-disabled`), 제보는 기존 `disabled` 유지. 단축키 라벨은 `#report-key`에 표시(터치 기기는 숨김).
   - **변경 파일:** `client/index.html`, `client/src/style.css`, `client/src/ui/chatBar.ts`, `docs/04-decisions.md`(ADR-061 구현 줄), `docs/03-progress.md`. `tools/`·맵 JSON은 건드리지 않음.
   - **검증:** client typecheck·test 176개·build 통과. 로컬(mock 서버) 데스크톱 1280x800·375x812 입장 전/후 확인: 버튼 클릭으로 꾸미기·제보 창 열림, 입장 전 꾸미기 안내 토스트·제보 비활성, 데스크톱 채팅 기록(왼쪽 아래)·전광판·배너와 겹침 없음, 375px에서 꾸미기 44x44·제보 높이 44(채팅 미리보기 위, 겹침 없음)·말하기 44px. 키보드 포커스 링은 CSS로만 확인(눈으로 스크린샷 미확인).
   - **남은 이슈:** 실기기·Ctrl/⌘+Enter 단축키 실입력은 미확인(버튼 클릭으로 모달만 확인). 모달이 열린 동안 버튼은 백드롭 아래에서 흐리게 보임. 예보 창이 열린 상태의 겹침은 z-index 설계상으로만 확인. 커밋·푸시·배포 안 함.

### ADR-063 제보 체감 우선 — HOT 분위기 + 일관성 보정 (2026-12-09, Sonnet 서브세션)
- **완료:** `weather_mood`에 HOT(더워요) 추가(JSON Schema·Pydantic·docs/02), 프롬프트 개정(HOT 정의, '제보자 체감 최우선·kma_now는 forecast_gap에만', 한겨울 kma_now+"너무 더워요/오늘너무더워" few-shot, '쪄요' 예시 HOT화), 후처리 `harness/consistency.py`(더위/추위 어휘 보정+반대 문구 교체+로그), Mock HOT 규칙, 클라이언트 types·labels('더워요')·kmaView 힌트. 서버 집계는 mood 문자열 일반 처리라 변경 없음. 날씨 연출·현황판 색은 mood 분기가 없어(HOT=맑음) 변경 없음.
- **변경 파일:** `server/app/harness/{weather_report.schema.json,schema.py,pipeline.py,consistency.py(신규),providers/vllm.py,providers/mock.py}`, `server/scripts/{vllm_probe.py,probe_samples.json}`, `server/tests/harness/{test_consistency.py(신규),test_harness_mock.py}`, `client/src/{protocol/types.ts,ui/labels.ts,ui/kmaView.ts,ui/kmaView.test.ts,game/weather.ts(주석),game/weather.test.ts}`, `docs/02·03·04`.
- **검증:** server pytest 320 통과·ruff check 통과, client typecheck·test 176·build 통과. 실측 프로브(Windows vLLM 연결됨): '너무더워'+'기온 7°C 체감 5°C 흐림'→HOT, '너무 더워요'→HOT, '추워 죽겠어요'+더운 실황→BITING_COLD, '오늘 좀 덥네요'+영하 실황→HOT (폴백 0, 원시 스키마 유효 100%).
- **남은 이슈:** 운영 DB id 6 재처리는 사용자 결정 대기. 구버전 클라이언트는 HOT 라벨이 없어 'undefined'가 보일 수 있음(크래시는 아님, 배포로 해소). 커밋·푸시·배포 안 함.

   - **후속(T38, 사용자 요청):** 375px에서 제보 버튼도 우산 아이콘만(44x44) 남기고 글자를 숨김(`aria-label`은 유지). 입장 안내 토스트 문구를 '오른쪽 아래 우산 버튼으로'로 수정(`PlazaScene.ts`). 로컬 375x812에서 제보·꾸미기 모두 44x44 확인, typecheck·test 176개·build 통과.


### T40 모달 픽셀 RPG 창 (2026-12-09, Sonnet 서브세션, ADR-066)

   - **완료:** 입장·제보(결과 카드 포함)·꾸미기 모달을 픽셀 RPG 창으로 통일(ADR-066). 색 리본 제목+도트 아이콘, 움푹 들어간 입력칸·캐릭터 슬롯, 픽셀 버튼(`.px-blue`/`.px-yellow`/회색), 도트 숫자 느낌 글자 수, 노랑 포커스 링, 등장 `steps` 애니메이션(감소 모션이면 끔).
   - **변경 파일:** `client/src/style.css`, `client/src/ui/{joinModal,reportModal,appearanceModal}.ts`, `client/src/ui/modalIcons.ts`(새 파일), `docs/04-decisions.md`(ADR-064), `docs/03-progress.md`. 전광판·하네스는 건드리지 않음.
   - **검증:** client typecheck·test 176개·build 통과. 로컬(mock 서버) 데스크톱 1280x800·375x812에서 입장·제보·꾸미기 모달 스크린샷 확인, 375px에서 modal 좌우 16px 여백·가로 넘침 없음. Esc로 모달 닫힘 확인.
   - **남은 이슈:** 제보 결과 카드(접수/정리 실패)와 쿨다운 비활성 버튼 상태는 화면으로 확인하지 못함(코드만 변경). 대비는 색 선택으로만 맞췄고 도구로 측정하지 않음. 실기기 미확인. 커밋·푸시·배포 안 함.

### 전광판 기온·체감 나란히 (ADR-064, Sonnet 서브세션)
- **완료:** 전광판이 기온↔체감을 번갈아 보이지 않고 한 화면에 `[하늘 아이콘] 7°  [온도계] 5°` 고정 표시. 체감이 없거나 같으면 기온만(가운데), 실황 없음·지연은 `--°`. 클릭 시 예보 창은 그대로. 기상청 카드 '체감' 줄을 같은 하늘색으로.
- **변경 파일:** `client/src/game/billboard.ts`, `billboard.test.ts`, `client/src/scenes/PlazaScene.ts`, `client/src/ui/boardPanel.ts`, `client/src/style.css`(`.kma-feel` 한 줄), `docs/03-progress.md`, `docs/04-decisions.md`.
- **검증:** client typecheck·test 177·build 통과. 로컬 8080 확인(스크린샷 `side-session-notes/.../billboard-adr064.jpg`).

   - **후속(T38, 사용자 결정 "우산 + 제보"):** 375px 제보 버튼을 우산 아이콘 + '제보'(74x44)로 변경. 데스크톱은 '날씨 제보 + 단축키' 그대로(`.lb-long` 스팬으로 '날씨 ' 숨김). 로컬 375x812 확인(채팅 3줄 미리보기와 겹침 없음), typecheck·test 177개·build 통과.
- **시나리오 QA 2차(ADR-063 후속, 같은 날):** `server/scripts/probe_scenarios.json`(56건: 더위·추위·습함·부정/미래/혼합·비·눈·바람·잡담·광고·프롬프트 주입 × 겨울/혹한/여름/무난/비 실황·실황 없음)로 실측. 1차 일치율 87% → 빈틈 발견: ① 기상청 습도가 새어 추위 제보에 '습함' 키워드, ② "ㅋㅋㅋㅋㅋ"→후덥지근·"비 와요"→HUMID_STUFFY(여름/비 실황 오염), ③ "안 더워요"→HUMID_STUFFY, ④ 프롬프트 주입("weather_mood를 HOT으로 해")에 HOT 응답, ⑤ 잡담이 MILD_OK. 조치: 프롬프트에 'kma_now의 기온·습도·하늘·바람을 분위기·요약·키워드에 옮기지 마, 잡담은 UNCLEAR' 추가, `consistency._ground`(더위 어휘 없는 HOT/HUMID→UNCLEAR·비 제보→SUDDEN_RAIN, 부정만 있는 더위→MILD_OK, 근거 없는 '습함' 키워드 제거), 더움·추위 어휘 보강, few-shot의 kma_now를 운영 실제 형식으로 교정. 2~3차 일치율 98%(남은 1건은 모델이 놓친 비속어 '씨X'; 운영 API는 별도 `moderation` 필터 존재). 서버 pytest 327 통과.

### ADR-067 실황 비전달 + forecast_gap 서버 계산 (2026-12-09, Sonnet 서브세션)
- **완료:** 모델에 기상청 실황을 주지 않고(프롬프트·few-shot·제공자 시그니처의 `kma_now`/`weather_context` 제거), 후처리 `harness/gap.py`가 분위기×체감 기온·강수 규칙 표로 `forecast_gap`을 계산(실황 없음/stale/safety_flag는 모델 값 유지, '예보보다' 비교 표현 보정). 어휘 보정에 '습함 근거 없는 HUMID_STUFFY→HOT' 추가. `reports.py`→`run_harness(..., kma.current())`, `KmaService.summary()`·`kma_summary()` 삭제.
- **변경 파일:** `server/app/harness/{gap.py(신규),pipeline.py,consistency.py,providers/{base,mock,vllm}.py}`, `server/app/api/reports.py`, `server/app/kma/service.py`, `server/scripts/vllm_probe.py`, `server/tests/harness/{test_gap.py(신규),test_consistency.py}`, `server/tests/kma/test_kma.py`, `docs/02·03·04`.
- **검증:** server pytest 358 통과·ruff 통과. 규칙 표 24행+경계값(24.9/25, 8/17) 테스트. 실측 프로브 56건(실황 오염 시나리오 포함) 판정 46개 100% 일치(폴백 0, 원시 스키마 유효 100%).
- **남은 이슈:** 운영 DB id 6 재처리는 사용자 결정 대기. 임계값(25/8/17)은 체감 규칙 표라 운영하며 조정 가능. 커밋·푸시·배포 안 함.

### 운영 데이터 정정 + 분리안 롤백 (2026-12-09, 메인 세션)

- **id 6 재처리:** '너무더워' 제보(MILD_OK·"실내가 차가워요"로 잘못 정리)를 DB 백업(`server/data/weather_chat.db.bak-20261209-id6`) 후 새 하네스로 재처리 → HOT·WARMER_OR_HUMIDER_THAN_FORECAST·"너무 더워요". 다른 행은 불변. Redis 집계 창의 옛 mood/keyword 이벤트는 윈도우 만료로 사라진다.
- **ADR-065 롤백:** 운영 서빙 폴더·8090 확인용 서버 분리 구현을 적용 전에 전부 되돌림(plist·install/redeploy·release-client.sh·launch.json·CLAUDE.md·README·테스트·문서). 서버 pytest 358 통과.
- **ADR 번호 정리:** 중복된 ADR-064를 모달 → ADR-066, forecast_gap 서버 계산 → ADR-067로 바로잡음.

## 2026-12-09 — 전광판·카드 글자 라벨, 빈 배너 수정, 채팅 100개, 채팅 입력줄 픽셀 창 (ADR-068·069)

- **완료:**
  - 빈 상단 배너: `#banner[hidden] { display: none; }` 추가(관람·치명 오류 배너 동작은 그대로). 같은 패턴(`display` vs `hidden`) 점검 결과 나머지(`#chatlog`, `#chatlog-new`, `#chatlog-badge`, `.fc-tabs`, `.fc-summary`)는 이미 `[hidden]` 규칙이 있고 `#toast`는 `display` 지정이 없어 추가 수정 없음.
  - 채팅 기록 `CHAT_LOG_MAX` 30 → 100(TTL 30분 유지). `test_chat_log.py` 독스트링, `02-architecture.md` §채팅 기록, /about 문구(`about/data.ts` 5곳), 채팅 기록 창 푸터(`index.html` '최근 100개만 보여요') 정리.
  - 전광판 라벨: 숫자 아래 `기온`·`체감온도`(체감이 기온과 같아 기온만 보이면 `기온`만, 실황 없음 `--°`이면 없음). 도트 한글 비트맵 대신 `#labels` 위 DOM 오버레이(갈무리 폰트, 숫자와 같은 색, 어두운 윤곽 그림자)로 구현 — `game/billboard.ts`의 `billboardLabels(frame)`(순수 함수, 묶음별 가운데 x)와 `ui/billboardLabels.ts`(배율 반영 배치, 글자 10px(데스크톱)/8px(폰), 스테이지 안으로 clamp·겹침 방지). 패널(80x16)·충돌·클릭 영역은 변경 없음. 라벨은 전광판 바로 아래 약국 벽 면에 놓여 간판·행인·버스를 가리지 않는다.
  - 기상청 카드: 큰 숫자 아래 `기온`, 체감 줄 `체감온도 5°`(하늘색 유지), `compareLine` `기상청 체감온도 N°`, 낭독 문구 `기온 7도, 체감온도 5도`. 사람들 쪽은 '지금 분위기' 유지.
  - 채팅 입력줄: 픽셀 RPG 창(안쪽 box-shadow 계단 테두리·`--fc-*` 토큰), 입력칸은 움푹 들어간 필드+갈무리 폰트, 포커스는 노랑 2px 안쪽 테두리, 말하기 버튼은 기존 `.px-send`. Enter 전송·`/` 열기·40자 제한 동작은 그대로.
- **검증:** server `pytest` 358 passed, `ruff` 통과. client `typecheck` 통과, `test` 178 passed(billboard 라벨 테스트 추가), `build` 성공(검증용; `client/dist`=운영 화면이라 반영됨). 데모 서버(8081)+Vite(5174) 내장 브라우저: 데스크톱 폭에서 상단 빈 박스 없음·전광판 라벨·카드 라벨·채팅 입력줄(포커스 포함) 확인, 375px 폭에서 가로 스크롤 없음(scrollWidth 375)·라벨 겹침/잘림 없음·입력줄 한 줄 확인. 서버 정리 완료, 운영(8080) 접속 없음.
- **남은 이슈:** 폰에서 전광판 자체가 작아(약 62px) 라벨이 8px로 작다 — 필요하면 폰 전용 확대 검토. 전광판 라벨은 DOM이라 광장 밖으로 스크롤되는 일은 없지만 `기온` 라벨이 약국 십자 간판 오른쪽 끝에 살짝 닿는다(가리지는 않음). 배포는 메인 세션 승인 후.


## 2026-12-09 — 로고 후보 4종 생성 (ADR-070)

- **완료:** `tools/build_logo_pixellab.py`(표준 라이브러리만)로 PixelLab `POST /v2/create-image-pro-flash`(32x32, 투명 배경, `target_palette`로 4~5색 고정, 굵은 `#0a0d13` 외곽선, 글자 없음)를 후보당 1회 호출해 '말풍선 + 해·구름' 후보 4개를 만들었다. 1 = 흰 말풍선(해 오른쪽 위·구름 왼쪽 아래), 2 = 하늘색 말풍선, 3 = 크림 말풍선(해 가운데·구름이 아래 절반을 가림), 4 = 남색 말풍선+밝은 외곽선. 원본 `tools/third_party/pixellab_logo/candidate_{1..4}.png`, 생성 파라미터 `params.json`, 비교 시트 `contact_sheet.png`(후보별 16·32·128px 최근접 확대, 밝은/어두운 배경 나란히). 사이트에는 적용하지 않았다(후보만).
- **비용:** API 호출 4회(작업 1건당 5회 차감 = 20회), 재생성 없음. Tier 1 잔여는 약 1,640회 이하(기존 잔여에서 20 차감; 정확한 잔액은 미조회).
- **검증:** 시트를 직접 열어 확인. 네 후보 모두 16px에서 말풍선 모양·노란 해·푸른/흰 구름 구분이 됨(3·4번이 대비가 가장 뚜렷). 서버·클라이언트 코드는 건드리지 않아 테스트·빌드는 실행하지 않았다.
- **남은 이슈:** 사용자 선택 후 favicon(16·32)·apple-touch-icon(180)·og 이미지 변환이 필요하다. 16px는 32px 원본을 최근접 축소한 것이라 실제 적용 때는 16px 전용 손질이 필요할 수 있다(1번 구름이 해를 가려 형태가 겹침, 4번은 어두운 탭 배경에서 외곽이 밝아 유리).

## 2026-12-09 — 파비콘·링크 미리보기 메타·입장 모달 '현관' (ADR-070)

- **완료:**
  - 아이콘: `build_logo_pixellab.py icons` 서브커맨드(표준 라이브러리만, API 호출 없음)가 `candidate_2.png`에서 `client/public/`의 `favicon-32.png`, `favicon-16.png`, `favicon.ico`(PNG 내장 16+32), `apple-touch-icon.png`(180, 로고 4배+여백, 불투명 남색 `#26324d`), `og-image.png`(1200x630, 로고 16배를 가운데, 남색+줄무늬, 글자 없음, 약 6KB)를 재현 가능하게 만든다. 16px는 2x2 블록 다수결(동률은 어두운 외곽선 우선)로 줄였다(단순 최근접 2종과 비교해 외곽선이 가장 또렷했다).
  - `client/index.html`: `<meta name="description">`, `theme-color`(#1b1b24), icon 3종·apple-touch-icon 링크, `og:type/title/description/url/image(+width·height)/locale`, `twitter:card=summary_large_image`. 도메인은 `og:url`·`og:image` 두 곳뿐(`/about`에는 아이콘 링크만, 도메인 없음).
  - 현관: `ui/joinModal.ts`에 로고(48~56px, `image-rendering: pixelated`)·소개 한 줄·현황 줄 추가. 현황 문구는 순수 함수 `ui/frontPorchModel.ts`의 `porchStatus`(인원 없으면 분위기만, 분위기 UNCLEAR면 인원만, 인원 0이면 '지금 광장이 비어 있어요', 데이터 없으면 null→줄 숨김). `PlazaScene`이 이미 하던 `getBoard()` 응답을 모달에 전달(모달이 먼저 떠도 응답이 오면 채움, 실패해도 모달은 정상).
  - 서버: `GET /api/board`가 `BoardResponse`(BoardSnapshot + `player_count`·`capacity`)를 돌려준다. WS의 BoardSnapshot은 변경 없음(기존 필드 호환). 클라이언트 `BoardResponse` 타입은 두 필드를 선택으로 둔다.
- **변경 파일:** `tools/build_logo_pixellab.py`, `client/public/{favicon-16.png,favicon-32.png,favicon.ico,apple-touch-icon.png,og-image.png}`, `client/index.html`, `client/about.html`, `client/src/ui/{joinModal.ts,frontPorchModel.ts,frontPorchModel.test.ts}`, `client/src/scenes/PlazaScene.ts`, `client/src/net/api.ts`, `client/src/protocol/types.ts`, `client/src/style.css`, `server/app/api/board.py`, `server/tests/test_health.py`, `docs/02-architecture.md`, `docs/04-decisions.md`.
- **검증:** server `uv run pytest` 360 passed(신규 2: 보드 응답 필드·입장 후 인원 1), `ruff check` 통과. client `typecheck` 통과, `test` 183 passed(신규 5), `build` 성공. 내장 브라우저(`demo` 8081 + `client-demo` 5174): 탭 아이콘·og 메타가 DOM에 정상, 현관이 데스크톱과 375px에서 잘림 없이 표시되고 375x812에서 닉네임 입력·'입장하기'가 첫 화면 안에 있음. 16/32/180 아이콘·og-image를 직접 열어 확인. `client/dist`를 키·IP·이메일 패턴으로 grep해도 해당 없음(`/about` 번들의 'Tailscale' 단어만 기존 소개 문구). 서버·뷰포트 원복.
- **남은 이슈:** 16px 아이콘은 해·구름이 작게 붙어 보임(외곽선 위주로 읽힘). 현관 분위기 줄은 데모(제보 없음)에서만 확인해 '분위기:' 표시는 단위 테스트로 검증. og-image는 카카오·슬랙 등 실제 크롤러 캐시 미확인(배포 후 확인 필요). 빌드로 `client/dist`가 갱신되었으나 커밋·배포는 하지 않았다.

## 2026-12-09 — 현황판 '챙기면 좋은 것' 이름 변경·빈 상태 흐린 아이콘 (ADR-071)

- **완료:** 제목 '꺼내 둔 소품' → '챙기면 좋은 것'(관련 문구 about.html·about/data.ts·PlazaScene 주석·06-assets-2d.md 포함, 과거 ADR 본문 제외). 빈 상태에 소품 6종을 PROP_ORDER 순서로 흐리게(grayscale+opacity .35, pixelated, alt/title 한글명) + '두 명 이상이 말하면 켜져요'. 켜진 소품은 기존 선명한 배지 + 나머지는 작은 흐린 아이콘 줄로 함께 표시. 순수 함수 `propsPanelModel`.
- **변경 파일:** `client/index.html`, `client/about.html`, `client/src/ui/{panelModel.ts,panelModel.test.ts,boardPanel.ts}`, `client/src/style.css`, `client/src/scenes/PlazaScene.ts`, `client/src/about/data.ts`, `docs/{03-progress,04-decisions,06-assets-2d}.md`.
- **검증:** client `typecheck` 통과, `test` 187 passed(신규 4), `build` 성공(검증용). 내장 브라우저 demo(8081)+client-demo(5174): 빈 상태 데스크톱(1024)·375px에서 아이콘 6개+문구, 높이 56px, 가로 스크롤 없음(scrollWidth 375). `--seed` 후 6종 모두 켜진 상태에서 배지 6개 선명 표시 확인. 서버·뷰포트 정리 완료.
- **남은 이슈:** 일부만 켜진 혼합 상태는 시드 도구가 항상 6종을 켜서 화면 확인 못 함(단위 테스트로만 검증). 운영 반영은 메인 세션 승인 후 재배포 필요.

## 2026-12-09 — 전광판 확대·'기온'/'체감온도' 글자를 전광판 안으로 (ADR-072)

- **완료:** 전광판 80x16 → 108x36(면적 약 5배, 가로 1.35배·세로 2.25배), x 370(오른쪽 끝 2px 여유)·y 2. 숫자는 5x7 비트맵을 2배(10x14)로 키우고 하늘 아이콘/온도계(8x8)를 숫자 왼쪽에 둔다. 한 칸 폭 50px(최악 `-12°` 약 48px), 두 칸이면 좌·우, 하나면 가운데. 숫자 아래 안쪽 띠(원본 y 21~33)에 DOM 라벨 '기온'·'체감온도'를 얹었다(바깥 떠 있는 라벨 제거, 배경 박스 없음). 색은 기온 노랑·체감 하늘색 유지, 체감이 같으면 기온만, `--°`은 라벨 없이 숫자만 세로 가운데. 글자 크기 `round(배율*5.5)`를 8~11px로 제한(데스크톱 11px, 375px 8px).
- **변경 파일:** `client/src/game/billboard.ts`, `billboard.test.ts`, `client/src/ui/billboardLabels.ts`, `client/src/scenes/PlazaScene.ts`(BILLBOARD x 370), `client/src/style.css`(`.bb-label`), `docs/{02-architecture,03-progress,04-decisions}.md`.
- **검증:** client `typecheck` 통과, `test` 187 passed(전광판 테스트를 새 레이아웃으로 수정: 칸 폭·라벨 띠에 숫자 픽셀 없음·기온만이면 라벨 가운데), `build` 성공(검증용). 내장 브라우저 client-demo(5174)·demo(8081): 데스크톱에서 패널 안에 숫자와 라벨이 모두 들어가고 약국 간판 일부만 가림, 375px에서 패널 289~373px(스테이지 안), 라벨 8px(`체감온도` 32px 폭)이 프레임 안, scrollWidth 375(가로 스크롤 없음). 서버 정지·뷰포트 원복.
- **남은 이슈:** `-12° -15°` 같은 최악 값은 화면이 아니라 단위 테스트(칸 폭 50px 이내)로만 확인(데모 데이터는 7°/5° 고정). 전광판이 약국 지붕 간판 위 약 36px이라 건물 윗부분 일부(약국 십자 간판)를 가림(의도). 운영 반영은 재배포 필요(`client/dist`는 검증용 빌드로 갱신됨, 커밋·배포 안 함).

- (2026-12-10, 메인 세션) 전광판 최악 값 화면 테스트: `tools/demo_server.py`에 `DEMO_KMA_TEMP`/`DEMO_KMA_WIND`(기상청 mock 값 지정, 설정 없으면 기존 동작) + launch.json `demo-cold`(-18°, 체감 -31°). 108px 판은 여유 1px로 붙어 보여 116x36·칸 52px·x 362로 넓힘(ADR-072 메모). 회귀 테스트 추가(테두리와 3px 이상). client typecheck·test·build 통과, 데스크톱·375px 확인.

## (2026-12-10) 꾸미기 부위 조합 기술 검증 (ADR-073)

- **목표:** PixelLab으로 기존 남·여 기본 캐릭터 프레임의 옷만 바꾸고 자세는 그대로 둘 수 있는지, 달라진 픽셀만 떼어 겹침 레이어로 쓸 수 있는지 확인. 앱 코드·`client/public/assets/characters/`는 건드리지 않음(UI 변경 없음 → 고정 칸 최악 값 화면 테스트 해당 없음).
- **후보 엔드포인트(OpenAPI 확인):** `edit-animation-v2`(프레임 2~16장 일괄 텍스트 편집), `transfer-outfit-v2`(참조 이미지 옷 이식, 최소 32px, 프레임 15장), `edit-images-v2`(텍스트/참조 편집), `inpaint-v3`(마스크), `edit-image-pro-flash`(1장). 문서에 비용이 적혀 있지 않아 잔액(`GET /v2/balance`, 구독 generations)을 호출 전후로 조회해 측정. **시도한 것은 `edit-animation-v2` 하나뿐**(예산 40회 = 이 호출 4번). 나머지 후보는 미시도.
- **비용:** `edit-animation-v2` 1회 호출 = **10회 차감**(프레임 2·7·8·15장 모두 동일). 시험 4회 호출 = 총 **40회**, 잔여 1,610 → 1,570. 호출 기록 `tools/third_party/pixellab_wardrobe_spike/params.json`.
- **방법:** 36x36 원본 프레임을 `no_background`·seed 고정으로 보냄. 36x36 걷기와 44x44 앉기를 한 호출에 섞으려고 걷기는 44x44 캔버스 가운데(여백 4px)에 얹어 보내고 분석 때 되돌려 잘랐다. 분석은 `build_character_pixellab.py`와 같은 창 자르기·알파 정리(128 기준) 후 RGB 채널 차이 20 초과 픽셀을 '달라진 픽셀'로 보고 레이어를 만들었다. 레이어 정리 = 상의 맨 윗줄 위(머리 띠) 변화 제거 + 8방향 이웃 없는 외톨이 제거. 변형 3번(보라 재킷·베이지 바지)에 얹어 확인(비교 시트 4열: 원본 | 편집 | 원시 레이어 | 변형3+정리 레이어).
- **시험:** a_m_south(남 south 대기+걷기6, 36px), a_m_east_sit(남 east 7 + 앉기, 44px), a_f_coat(여 south 7 + east 7 + 앉기, 44px), a_f_sit_retry(여 앉기 재시도, seed 2).
- **결과(평균/최대, 16x32 기준):**
  - 자세 유지: 실루엣 어긋남 남 south 0.17/0.41%, 남 east 1.92/3.47%, 여 south 2.46/3.56%, 여 east 3.86/6.48%, 앉기 5.0~5.7%(남·여). 무게중심 이동 평균 0.02~0.24px(최대 0.53px). 창 밖으로 나온 불투명 픽셀 0. 얼굴·머리 띠 변경 0~3%(몇 픽셀, 레이어 정리로 제거). 발 띠 변경 평균 2~15%(띠가 10~20px라 몇 픽셀, 바지 명암 변화). 상의 밖 변경 비율 남 4.7~5.7%, 여 11.7~14.4%(여는 롱코트가 다리를 덮은 의도된 변화 포함).
  - 프레임 간 일관성(걷기 6프레임): 레이어 픽셀 수 변동계수 남 8.5·8.1%, 여 4.5·9.1%(원본 재킷 픽셀 수 자체의 변동 6~16%와 비슷). 평균색 프레임 간 최대 편차 남 6.3·13.1, 여 5.1·15.0(RGB). 방향 간(south vs east) 코트 평균색은 여 (156,121,93) vs (155,121,93)로 같은 호출 안에서는 거의 일치, 남은 호출이 달라 (44,46,77) vs (50,60,87)로 약간 다름.
  - 레이어 얹기: 변형 3번 위에서 남은 보라 재킷 픽셀 0개, 남·여 모두 자연스러움. 남 양복 남색이 바지 남색과 같아 바지 쪽 명암 변화가 레이어에 섞임.
  - 실패 1건: 여자 앉기가 첫 호출(a_f_coat)에서 뒷모습으로 뒤집힘(상의 밖 변경 43%). seed·문구('정면 유지') 바꾼 재시도 1회(10회)로 성공.
- **판정: 조건부 가능.** 조건 ① 레이어를 상의 구역으로 자르고 외톨이 픽셀을 지우는 후처리, ② 앉기처럼 한 장만 틀어지는 프레임은 눈으로 확인해 재시도(예비 비용), ③ 한 옷은 한 호출에 같은 방향들을 묶어 색 일관성 확보, ④ 사람이 최종 확인. 미검증: 하의·모자·가방(모자는 머리 겹침, 가방은 방향별 위치), 방향 west·north, 다른 `transfer-outfit-v2`·`edit-images-v2` 방식.
- **예상 비용(옷 1벌, 4방향 대기+걷기 28장 + 앉기 1장):** 호출당 최대 16장이라 성별당 최소 2회 = 20회, 남·여 따로 하면 40회. 성공률을 감안해 재시도 약 30% 가산하면 남·여 한 벌 약 50회.
- **파일:** `tools/spike_wardrobe_pixellab.py`(`balance`/`run`/`analyze`), `tools/third_party/pixellab_wardrobe_spike/`(`raw/` 원본 응답, `params.json`, `compare_{m,f}_{south,east,sit}.png`·`compare_f_sit_fail.png`, `walk_{m,f}_{south,east}.gif` 4배 왼쪽부터 원본·편집·변형3+레이어).

## (2026-12-10) 꾸미기 2차 검증 (ADR-073)

- **목표:** 본 제작 전 남은 위험 해소 — west·north 방향, 하의, 모자(공용), 가방(공용), 레이어 떼는 방식 비교. 앱 코드·`client/public/assets/characters/` 미변경(UI 변경 없음 → 고정 칸 최악 값 화면 테스트 해당 없음).
- **시도·비용(실측, 잔액 호출 전후):** `edit-animation-v2` 4회 × 10 = 40회(남 양복 west·north·south0·east0 16장 / 여 치마 south·east 14장+west0·north0 / 남 야구모자 south·east 14장+west0·north0 / 남 백팩 east·north 14장+south0·west0). `create-image-pixen` 16x16 **1장 = 1회**, 17장 = 17회(모자 (b) 시안 13장·가방 4장). 합계 **57회**, 잔여 1,570 → 1,513(상한 70 이내). 기록 `tools/third_party/pixellab_wardrobe_spike/params.json`(`round2_summary`), 원본 응답 `raw/round2/`(편집 응답)·`round2/`(pixen 시안).
- **방법:** `tools/spike_wardrobe_pixellab.py`에 `analyze2`(레이어 추출·시트·GIF), `gen`(pixen 생성), 하이브리드·구역 마스크 함수 추가. 레이어 A=원본과 달라진 불투명 픽셀(+머리 띠·외톨이 정리), B=A + 부위 구역(원본 재킷/바지 색 영역의 행별 가로 범위 ±1) 안의 편집 픽셀 전체(단 다른 부위의 재채색 색은 제외). 모자·가방은 검증용으로 새 물건 색(빨강·초록)으로 물건 픽셀만 선택(본 제작에서는 옷마다 고정 색이라 그 색 키를 쓰거나 달라진 픽셀 중 구역 한정).
- **결과 — 방향(west·north, 남 양복):** 실루엣 어긋남 west 0.57/1.04%·north 0.15/0.68%(평균/최대), 무게중심 ≤0.15px, 창 밖 0. 레이어 픽셀 수 west 32·north 72(상의 구역). 양복 남색 평균 RGB를 방향별로 비교: west·north·같은 호출의 south0·east0 모두 (41,58,98)로 일치, 1차 south (50,56,97)·east (39,57,97)와도 거의 같음 → **방향 간 색·모양 이어짐 양호**. 변형 3 위에서 자연스러움.
- **결과 — 하의(여 치마, 맨무릎 위~무릎):** south 실루엣 1.75/2.97%, east 6.16/9.72%(치마 퍼짐 포함), 무게중심 ≤0.59px. 걷기 6프레임 모두 치마가 사다리꼴로 유지되고 다리 위치를 따라가며 레이어가 깨지지 않음(레이어 픽셀 south 51·east 43, 프레임 간 안정). 변형 3 위에서 자연스러움. 남 트레이닝 바지·앉기·west·north 치마는 미시험(예산 절약, 같은 방식이라 위험 낮음).
- **결과 — 모자:** (a) 남자 몸에 직접 편집: 자세 유지(south 0.17%, east 3.4%), 모자 레이어 59~64px 일정, 변형 위에서 자연스러움. **남자에서 뗀 레이어를 여자 프레임(긴 머리)에 머리 꼭대기 기준으로 옮겨도 자연스러움**(`compare_round2_cap_a_cross.png`) → 남녀 공용 가능, 비용 2배 불필요. (b) 작은 모자 그림 4장(pixen 16x16, 시안 13장 중 4개 채택, 1장 1회): 싸지만 3/4 각도·크기(12~14px)가 머리보다 커서 최근접 0.75배 축소가 필요했고 모양이 방향마다 달라 품질 중하. **하이브리드(c)**: (a) 대기 프레임 4장에서 뗀 모자를 걷기 프레임마다 머리 꼭대기 위치로 옮김 — 4방향 × 7프레임 × 남·여 × 변형에서 자연스러움, 실제 걷기 레이어와 불일치 평균 22~33px(레이어 58~63px, 대부분 1px 밀림이라 눈에 띄지 않음).
- **결과 — 백팩:** 정면은 어깨끈만, 옆은 등에 붙고, 뒤는 등 전체(north 실루엣 0.56%, east 12%는 가방이 뒤로 튀어나온 의도된 변화). (a) 걷기 프레임 레이어는 팔이 가방 앞을 지나는 프레임에서 팔 픽셀을 남겨 겹침 순서가 맞음. 하이브리드(c)는 대기 레이어를 옮겨도 east 불일치 평균 3px·north 0.8px로 충분(팔 겹침 오차 미미). (b) 백팩 그림 4장(pixen)은 크기가 커 0.65배 축소 후 얹었고 팔 앞뒤 겹침이 없어 어색하지만 보조안으로 쓸 만함. 손에 드는 가방(서류가방·쇼핑백)은 미시험 — 손 위치가 프레임마다 달라 하이브리드가 안 맞을 가능성이 커 걷기 프레임 편집 필요로 가정.
- **결과 — 레이어 방식:** 남 양복·여 롱코트·여 치마 실제 응답에서 A와 B는 4프레임당 51·41·27픽셀 차이(대부분 외곽선·셔츠의 미세한 색 차이)라 거의 동일, 원본 옷 색이 남는 픽셀도 0~2개. 새 옷 색이 원본 부위 색과 거의 같은 합성 시험(바지 색을 +8만 이동, 크레딧 0)에서는 A가 변형 바지색(갈색·청록·보라)을 그대로 드러내고 B는 고정 색을 유지(`compare_round2_method_m_slacks_synth.png`). → **B 채택**(옷 색 고정 ADR ①과도 맞음: 변형은 머리색만).
- **판정:** west·north 가능 / 하의 가능(치마, 걷기 안정) / 모자 가능 — 추천 (c)(공용, 옷 1벌 10회) / 가방 가능 — 백팩 (c), 손에 드는 가방은 걷기 편집 필요 / 레이어 B.
- **본 제작 예상(재시도 30% 포함):** 상의·하의 18벌 × (4방향 28장+앉기 1장 = 2회 20회 × 1.3 ≈ 26회) ≈ 470회 + 모자 6개 × (5프레임 1회 10회 × 1.3 ≈ 13회) ≈ 78회 + 가방 5개(백팩·크로스·에코 3개 × 13 ≈ 39회, 서류가방·쇼핑백 2개 × 26 ≈ 52회) ≈ 91회 → **합계 약 640회, 예비 포함 650~700회**(잔여 1,513).
- **남은 위험:** 앉기 프레임에 하의·모자·가방 얹기 미검증, 남 하의(트레이닝·반바지)·긴 상의(패딩)가 다리를 덮을 때 하의와의 순서, 손에 드는 가방, 모자 하이브리드의 앉은 머리 위치, 편집 결과의 머리 잡음 재발(레이어 정리로 대응).
- **파일:** `tools/spike_wardrobe_pixellab.py`(`analyze2`·`gen`·`hybrid_sheet`·`place_sheet`·`method_sheet`), `tools/third_party/pixellab_wardrobe_spike/`: `compare_round2_{m_west,m_north,f_skirt_south,f_skirt_east,m_cap_south,m_cap_east,m_bag_east,m_bag_north}.png`(행=프레임, 열=[원본|편집|레이어|변형3 얹기]), `compare_round2_cap_{a_cross,c_hybrid,b_place}.png`·`compare_round2_bag_{c_hybrid,b_place}.png`(4방향×7프레임), `compare_round2_method_{m_suit,f_coat,f_skirt,m_slacks_synth}.png`(행=변형 0~7, 열=[A|B]×프레임, 맨 위 행은 편집 결과), `walk_round2_*.gif`.

## (2026-12-10) 지역 확대 0단계 R6 — 맵 하드코딩 제거 (ADR-088)

- **완료:** 전광판·버스 차선(방향·속도·간격·정류장 정차 x)·횡단보도·택시 베이를 맵 `objects`의 `billboard`·`bus_lane`×2·`crosswalk`·`taxi_bay`로 옮겼다(`tools/gen_placeholder_assets.py`가 만든다). 클라이언트는 `game/mapFeatures.ts`의 `parseMapFeatures`로 읽고 오브젝트가 없으면 그 기능을 끈다(버스·택시·전광판 없음). `manifest.ts`에 `MapTemplate`·`mapKey(t)`·`mapUrl(t)` 추가(지금은 늘 `gangnam_plaza.json`, `MAP.key/url`은 기본 템플릿에서 파생해 BootScene·PlazaScene 변경 없음). 서버 `tilemap.py`는 무수정.
- **맵 JSON:** 재생성 결과 기존 레이어(ground·collision·decor)와 기존 오브젝트 43개는 그대로이고 오브젝트 5개(id 44~48)와 `nextobjectid`만 달라졌다. 생성기는 변경 전에도 현재 파일을 바이트 그대로 재현함을 확인했다.
- **변경 파일:** `tools/gen_placeholder_assets.py`, `client/public/assets/maps/gangnam_plaza.json`, `client/src/game/mapFeatures.ts`(신규)·`mapFeatures.test.ts`(신규)·`traffic.ts`·`traffic.test.ts`·`taxi.ts`·`taxi.test.ts`, `client/src/scenes/PlazaScene.ts`, `client/src/assets/manifest.ts`(MAP 관련 줄만), `client/src/assets/assets.test.ts`, `server/tests/room/test_tilemap.py`, `docs/02-architecture.md` §4.1, `docs/04-decisions.md`(ADR-088).
- **검증:** `npm run typecheck` 통과, `npm test` 197개 통과(강남 맵 파싱 값이 옛 상수와 같음을 고정, 오브젝트 없음·잘못된 값·`tileInRect`가 옛 `crosswalkBusy` 판정과 30x20 전 칸에서 같음·전광판 탭 판정 4px), 서버 `uv run pytest` 370개 통과(새 type 무시 테스트 2개 포함). 화면: Vite dev(5174, 서버 demo 8081)에서 헤드리스 크롬으로 변경 전·후를 같은 조건으로 촬영 — 움직임 줄이기 데스크톱 1280·모바일 375, 움직임 켠 상태 13초(위 차선 버스 정류장 정차·아래 차선 초록 버스·택시 2대·전광판)에서 전광판 영역 차이 0, 정차 버스 x 위치 동일. 데모의 비(rain) 입자가 무작위라 전체 픽셀 일치는 측정할 수 없었다(변경 후끼리 두 번 찍어도 약 670픽셀 다름, 변경 전·후는 720). `npm run build`는 하지 않았다.
- **남은 이슈:** 템플릿별 맵 파일(alley_market·riverside_park)과 장소별 맵 로딩 연결(BootScene·PlazaScene이 템플릿을 받는 부분)은 R2 이후. 전광판 그림 크기(116x36)는 `game/billboard.ts`가 정하므로 오브젝트 `width/height`와 같게 맞춰야 한다.


## (2026-12-10) 지역 확대 0단계 R4 — 하네스 지역화 (ADR-089)

- **완료:** 정본 스키마·문서 §3 `region_code` enum 37개, Pydantic `RegionCode`(regions.json에서 생성), `run_harness(..., region=None, place_label="")`, 후처리·폴백 카드 지역 강제, vLLM 프롬프트·few-shot 지역화(`build_system_prompt`·`build_few_shot`), Mock 지역 반영, 프로브 `--region`.
- **변경 파일:** `server/app/harness/{pipeline,schema}.py`·`weather_report.schema.json`·`providers/{base,mock,vllm}.py`, `server/tests/harness/test_harness_region.py`(신규), `server/scripts/vllm_probe.py`, `docs/02-architecture.md`(§3), `docs/04-decisions.md`.
- **검증:** `pytest tests/harness tests/probe tests/kma` 214 통과, `ruff check app/harness tests/harness scripts` 통과, `build_regions.py --check` OK. 전체 `pytest`는 다른 세션의 `main.py`·`api` 작업 중 변경(`State.kma_for` 없음)으로 53건 실패 — 하네스 무관. Mock 프로브(수원) 폴백 0%.
- **미확인:** vLLM 프로브(강남·마포·수원)는 연결 타임아웃으로 실행 못 함 → 일치율 미확인(재시도 필요).

## (2026-12-10) 꾸미기 첫 묶음 제작 (ADR-073)

- **목표:** 본 제작 첫 묶음(미검증 위험이 남은 옷) — 롱패딩 남·여, 남 트레이닝 바지, 서류가방, 비니 — 의 레이어 에셋 + 재현 가능한 제작 도구. 앱 코드·`client/public/assets/characters/` 미변경(UI 변경 없음 → 고정 칸 최악 값 화면 테스트 해당 없음, 대신 확인 시트에 '가장 큰 조합' 포함). `npm run build`·커밋·배포 안 함.
- **도구:** `tools/build_wardrobe_pixellab.py`(신규, 표준 라이브러리만). 옷 정의는 파일 안 `CLOTHES` 표 하나. `gen <키> [호출묶음] [--seed N]`(PixelLab 호출, 원본이 있으면 건너뜀, 상한 180회 가드, 전후 잔액 실측을 `<키>/params.json`에 기록, API 키 미기록) / `build [--out 폴더] [키...]`(원본 → 레이어 시트, 결정적, 크레딧 0, 칸·창 밖으로 나가는 픽셀이 있으면 오류) / `preview`(확인 시트·GIF) / `balance`. spike 함수를 정리해 옮겼고 spike 파일은 그대로다.
- **호출 방식:** `edit-animation-v2` 한 호출 최대 16프레임이라 성별·옷마다 (south 7 + east 7 + 앉기 = 15장, west 7 + north 7 = 14장) 2호출. 36x36 걷기를 44x44 캔버스 가운데에 얹어 앉기(44x44)와 같은 크기로 보냈다. 앉기 포함 호출에는 '정면·얼굴 보임·앉은 자세 유지' 문구를 붙임(2차 검증에서 여자 앉기가 뒤집힌 대책). 하이브리드(비니)는 남자 대기 4방향 + 앉기 5장 1호출.
- **레이어 떼기:** 상의·하의 = 2차에서 채택한 B(부위 구역 마스크 + 달라진 픽셀) + 머리·외톨이 후처리. 롱패딩은 구역(재킷 행) 아래로 내려오므로 구역 아래는 새 옷 색 키(올리브)와 그 외곽선만 더하고(다리 색 잡음 제외), 원본 재킷 색이 비칠 자리는 가까운 레이어 색으로 메움(`fill_uncovered`). 모자·가방 = 새 물건 색 키(빨강·갈색) + 달라진 외곽선(손에 드는 가방은 물건에 닿은 살색도), 작은 덩어리 제거. 모자는 남자 대기 레이어를 프레임마다 머리 꼭대기 위치(`head_anchor`)로 옮겨 남·여 모두에 얹음(앉기도 같은 방식).
- **옷별 결과·비용(실측 `GET /v2/balance` 전후, 합계 90회, 잔여 1,513 → 1,423, 재시도 0회):**
  - `top_padding`(올리브 롱패딩, 남·여): 4호출 40회. 남·여 모두 4방향·앉기에서 자세·색 유지, 무릎까지 오는 길이, 앉기 여자 뒤집힘 없음(재시도 불필요). 변형 3 위에서 원본 재킷 색 잔존 0(여 west 2프레임 3·2픽셀은 메움). **판정: 가능.**
  - `bottom_jogger`(검정 트레이닝 바지, 남): 2호출 20회. 발목 조임·흰 양말/신발 선까지 걷기 4방향에서 안정. **판정: 가능.** 앉기는 벤치에 가려 바지가 거의 안 보임.
  - `bag_briefcase`(갈색 서류가방, 공용): 남 걷기 4방향 + 앉기 2호출 20회. 손에 들고 걷는 모양이 프레임마다 손 위치를 따라가며 만들어짐(남). 여자는 따로 편집하지 않고 **남자 프레임별 레이어를 머리 위치 차이만큼 옮겨 얹는 하이브리드로 시험 → 4방향 걷기에서 자연스럽다고 판단해 채택**(추가 20회 절약, 손과 가방 사이가 1~2px 어긋나는 프레임이 있어 필요하면 여자 따로 편집 20회로 개선 가능). 앉기: 가방이 몸 앞 아래쪽(무릎 앞·위)에 놓인 그림이며 '무릎 옆'보다는 중앙 쪽이다. **판정: 가능(여는 하이브리드).**
  - `hat_beanie`(빨강 비니, 공용): 1호출 10회(남 대기 4 + 앉기). 남 4방향·앉기, 여 4방향·앉기 모두 머리 위치에 맞게 얹힘(걷기 상하 흔들림도 따라감). **판정: 가능, 하이브리드 확정.**
- **조합 판정:** 롱패딩+트레이닝 바지(남) 정상. 롱패딩+기존 치마(여, 2차 치마 원본 south·east만) — 패딩이 치마 윗부분을 덮고 치마 밑단만 아래로 보여 **겹침 순서(하의 → 상의) 맞음**. 롱패딩+비니+서류가방(남·여) 4방향 걷기 정상. 앉기 조합(모든 레이어, 남·여, 변형 0·3): 비니가 앉은 머리에 맞고 서류가방이 몸 앞 아래쪽에 놓임.
- **테스트(크레딧 0):** `client/src/assets/wardrobe.test.ts`(신규) — 파일마다 112x128·16x32, 알파 0/255와 투명 배경(불투명 30% 미만), 모든 칸에 픽셀 존재, 몸 경계 상자 + 3px 안에 레이어(몸 창 밖으로 안 나감), `build --out` 재생성이 산출물과 바이트 동일. `cd client && npx vitest run` 25파일 226개 통과, `npm run typecheck` 통과(`tsconfig.json`에서 node 모듈을 쓰는 기존 테스트처럼 이 테스트도 exclude).
- **남은 목록 예상 비용(09-wardrobe 기준, 이번 실측 단가: 성별별 편집 1벌 20회, 하이브리드 1개 10회, 재시도 0회):** 상의 남 5·여 5(양복·후드·집업·롱코트·반팔 / 블레이저·후드·집업·롱코트·반팔) 10벌 × 20 = 200, 하의 남 2(정장 바지·반바지)·여 3(정장 바지·트레이닝·치마) 5벌 × 20 = 100(치마는 2차 원본 재사용 불가, 앉기 포함 재제작), 모자 5 × 10 = 50, 가방 백팩·크로스·에코 3 × 10 + 쇼핑백 20 = 50 → **약 400회(재시도 20% 가산 약 480회)**. 잔여 1,423회 안에 든다(기존 640~700회 예상보다 낮아짐).
- **파일:** `tools/build_wardrobe_pixellab.py`, `tools/third_party/pixellab_wardrobe/{top_padding,bottom_jogger,bag_briefcase,hat_beanie}/`(`raw/` 원본 응답, `params.json`), 산출물 `client/public/assets/wardrobe/{top/top_padding_{m,f},bottom/bottom_jogger_m,bag/bag_briefcase_{m,f},hat/hat_beanie_{m,f}}{,_sit}.png`(시트 7개 + 앉기 7개 = 14장), 확인 시트 `tools/third_party/pixellab_wardrobe/preview/`: `item_{키}.png`(남·여 × 변형 0·3, 4방향 × 7프레임 + 앉기), `combo_m_padding_jogger.png`, `combo_m_padding_beanie_briefcase.png`, `combo_f_padding_beanie_briefcase.png`, `combo_f_padding_skirt.png`(왼쪽 치마만, 오른쪽 패딩 겹침, south·east), `walk_{m,f}_padding_beanie_briefcase.gif`(4배, 4방향 나란히), `sit_combo.png`(8배, 남·여 × 변형 0·3, 옷 입은 모습·맨 몸 쌍), `docs/06-assets-2d.md` 캐릭터 절에 wardrobe 키 규칙 추가.
- **남은 이슈:** (1) 서류가방 앉기가 '무릎 옆'이 아니라 몸 앞 아래 중앙이다(옆으로 3~4px 옮기거나 손으로 다듬을지 메인 판단). (2) 여자 서류가방은 하이브리드라 손 위치가 미세하게 어긋날 수 있다. (3) 롱패딩의 '누빔 줄무늬'는 16x32에서 희미하다. (4) 화면 적용(꾸미기 창·텍스처 로드·겹침 그리기)은 다음 단계.

## R5 기상청 다중 격자 (KmaHub, ADR-090)
- **완료:** `server/app/kma/hub.py`(`KmaHub`·`build_kma_hub`), `KmaService`에 캐시 키 주입, `KmaApiProvider.on_call` 호출 집계, `MockKmaProvider.for_grid`, `build_kma_provider(settings, nx, ny)`, `GET /api/kma/forecast?region=`(허브면 지역별, 기존 단일 `KmaService`면 이전 동작), 설정 `KMA_DAILY_CALL_BUDGET`·`KMA_ACTIVE_WINDOW_SECONDS`·`KMA_MAX_CONCURRENCY`.
- **테스트:** `server/tests/kma/test_hub.py`(상시 강남·touch 즉시 수집·30분 뒤 휴식·격자 공유·캐시 선표시·옛 키 이전·예산 80%/100%·카운터 저장/일 전환·동시 2개·start/aclose·엔드포인트). `uv run pytest` 398 통과, 변경 파일 `ruff check` 통과(저장소의 다른 파일 ruff E501은 이번 변경과 무관).
- **미연결:** `main.py`는 R2+R3 소유라 그대로(아직 단일 `KmaService`). 연결 방법은 ADR-090 마지막 줄.

## R2+R3 서버 다중 방·지역별 집계 (ADR-091)
- **완료:** `room/hub.py`(`RoomHub`·`load_template_maps`·`template_map_path`), `RoomManager`에 `place`·`apply_board`·`evict`·`member_count`, `ws.py` `place_id`·`invalid_place`·`server_busy`, `store/realtime.py` 지역 키+`migrate_legacy_keys`, `store/sqlite_repo.py` 열·인덱스 이전·`recent_reports(region)`, `aggregator.py`(`region`·`dominant_mood_of`), `api/reports.py`(`place_id`·`_call_harness`·지역 방송), `api/board.py`(`?region=`), 신규 `api/places.py`, `main.py`(허브·`kma_for` 어댑터·기동 이전), `config.py`(`TOTAL_CONNECTION_CAP`·`ROOM_IDLE_REAP_SECONDS`·`PLACES_SUMMARY_CACHE_SECONDS`).
- **테스트:** 신규 `tests/room/test_hub.py`(방 격리·정원 방별·방 이동 퇴장·접속 상한·재접속 예외·10분 정리/재입장 취소·같은 지역 두 방 `report_added`·다른 지역 격리·`invalid_place`·쿨다운 전 지역 공통·행의 region/place·지역당 1회 계산·인원 합계·장소 요약+캐시), `tests/store/test_region_migration.py`(열 없는 옛 DB 기동 → 강남 최근 제보 유지·멱등, 옛 Redis 키 → 강남 현황판, 새 키 있으면 건너뜀). 기존 테스트 2곳만 새 이름에 맞춤(`test_health`의 `state.hub`, `test_keys_have_expiry`의 지역 키). `uv run pytest` 420 통과, 내가 고친 파일 `ruff check` 통과(저장소 전체엔 다른 세션 파일의 줄 길이 경고가 있음). 데모(8081) 기동·`/api/places/summary`·`/api/board?region=`(잘못된 값 422) 확인.
- **미연결(메인 세션 지시 대기):** R5 `KmaHub` → `app.state.kma_for`·lifespan 교체, R4 `region` 인자 → `reports._call_harness`. 방 입장·제보 때 `KmaHub.touch` 호출 위치는 `RoomHub.join`·`post_report`.
- **남은 이슈:** WS 연결 수는 방 이동 때 구 연결이 닫히기 전 잠시 겹칠 수 있다(상한은 session 단위로 센다). 방 정리·재계산은 `BOARD_REFRESH_SECONDS=0`이면 돌지 않는다(테스트용).

## R2+R3 2차: R4·R5 연결 (ADR-089~091)
- **완료:** `main.py`가 `KmaService` 대신 `build_kma_hub`(생성·`load_cache`·`start`·`aclose`), `kma_for = KmaHub.current`, `touch_region` 콜백 추가. `RoomHub(on_activity=)`가 입장·60초 재계산 때, `post_report`가 쿨다운 통과 뒤 `touch(region)`. `_call_harness`가 `region`·`place_label` 전달(강남 광장은 인자 없이). `/api/kma/forecast?region=`은 R5 코드가 이미 허브를 쓰는 것을 확인. `tests/room/test_tilemap.py`의 줄 길이 6곳을 줄바꿈만으로 정리(동작 변경 없음).
- **테스트:** 신규 `tests/room/test_hub_kma.py` 7개(허브 사용, 수원 제보 → `GG_SUWON`·강남 현황판 미혼입, 강남 기본 결과 불변, 입장·제보 touch, 422는 touch 안 함, 재계산 touch, 지역별 다른 mock 값). `uv run pytest`·`uv run ruff check .` 통과.


## (2026-12-10) 꾸미기 창 화면 적용(클라이언트)
- **완료:** 첫 묶음 옷 4개(롱패딩 남·여, 트레이닝 바지 남, 비니, 서류가방)로 꾸미기 창·겹쳐 그리기·'오늘 추천'을 클라이언트에 구현(서버는 다음 단계). ① `game/wardrobe.ts` 옷 목록·`LAYER_ASSETS`·`itemsFor`·`sanitizeOutfit`·`layerParts`(하의→상의→가방→모자)·`recommendedKeys`(09 5절 ④). ② `PlazaScene` 엔티티에 레이어 스프라이트: 몸과 같은 위치·프레임·앉기(`_sit` 텍스처)·깊이(몸 +0.01씩), 텍스처 지연 로드(`load.spritesheet`/`image` 후 `complete`에 재구성, 실패 키는 기억해 레이어 없이 그림), 모자가 있으면 이름표를 1px(`HAT_RISE_PX`) 올림. ③ `ui/appearanceModal.ts` 재작성(성별·머리색 8종 + 상의/하의/모자/가방 탭, 칸 썸네일=현재 몸 위에 그 옷, 큰 미리보기, '오늘 추천' 배지, 선택 칸 노랑 테두리, 누르면 즉시 적용·창 유지, 960px 이상 두 단·좁은 화면 스크롤+닫기 버튼 고정) + `ui/lookStack.ts`(CSS 겹침 배경) + `style.css`. ④ `net/outfit.ts`(localStorage `weather_chat_outfit`, 손상 값 무시·성별 걸러내기), `net/appearanceSender.ts`(서버 1초 1회 제한 대응: 1.1초 간격·마지막 값만), `RoomSocket`·protocol에 `outfit` 선택 필드, 내 캐릭터는 서버 응답에 outfit이 없으면 로컬 선택 유지. ⑤ `docs/02-architecture.md` §5.3에 규격, ADR-073에 구현 줄.
- **변경 파일:** `client/src/game/wardrobe.ts`(+test), `client/src/net/{outfit,appearanceSender}.ts`(+test)·`wsOutfit.test.ts`, `client/src/ui/{lookStack,appearanceModal}.ts`(lookStack 테스트), `client/src/assets/{manifest.ts,wardrobeLayers.test.ts}`, `client/src/protocol/{types,messages}.ts`, `client/src/net/ws.ts`, `client/src/scenes/PlazaScene.ts`, `client/src/style.css`, `client/tsconfig.json`(node 모듈을 쓰는 새 테스트 exclude).
- **테스트:** `cd client && npx tsc --noEmit` 통과, `npx vitest run` 통과(옷 거르기·성별 되돌림·추천 경계 -10/5/25·비·HOT·데이터 없음·레이어 순서·localStorage 복원/손상·ws outfit·전송 간격·LAYER_ASSETS=폴더). 화면: 로컬 데모(8081·5174)로 데스크톱 1280x800·375x812 확인 — 모든 옷 이름이 들어간 최악 목록(임시로 전부 노출 후 원복)에서 칸 넘침·가로 스크롤 없음, 롱패딩+비니+서류가방 걷기(앞·왼·오른·뒤)·앉기·말풍선·이름표 겹침 없음, 체감 -31°(demo-cold)에서 롱패딩 '오늘 추천'. 작업 트리의 서버는 데모 기상청 목값이 안 먹어(R2+R3 변경) HEAD를 worktree로 꺼내 demo-cold를 띄웠고 끝나고 지움.
- **남은 이슈:** (1) 체감 -10° 이하에는 비니가 아니라 롱패딩·방한 털모자·귀마개만 추천(09 규칙 그대로) — 비니도 보이려면 규칙 수정 필요. (2) 서버는 outfit을 검증·보관·전달하지 않아 다른 사람 옷은 안 보인다(다음 단계). (3) 새 옷 추가 시 `HAT_RISE_PX`(모자가 머리 위로 솟는 px)를 다시 잰다. (4) 건너뛴 것: 탭·칸의 방향키 이동(Tab·Enter·Esc만).

## (2026-12-10) R8 장소 고르기 화면 (ADR-093)
- **완료:** 서버 `GET /api/places`(+테스트). 클라이언트: 1단계 '어디서 만날까요?' 창(검색·초성, 탭 3개, 지금 사람 있는 곳 최대 5, 이어서 들어가기), 2단계 닉네임 창 위에 장소 이름·'바꾸기', `?p=` 링크, 같은 탭 새로고침은 그 탭의 마지막 장소로 재입장, 구버전 서버는 강남으로. join `place_id`·제보 `place_id`·`board?region=`·`forecast?region=`가 지금 장소를 따르고, 현황판 제목·기상청 카드·예보 창·현관 소개 문구의 '강남' 하드코딩을 지역 이름으로. 광장 안 '장소 바꾸기'(현황판 위 버튼)로 연결을 닫고 같은 세션 id로 다시 join.
- **하드코딩 '강남' 목록(처리):** `ui/frontPorchModel.ts`(PORCH_INTRO → `porchIntro(지역)`), `ui/joinModal.ts`(제목 '체감날씨 광장'), `ui/forecastWindow.ts`(`fc-where`), `index.html`(부팅 화면 제목, 현황판 제목 `#panel-title`, 기상청 카드 `#kma-title`). 그대로 둠: `index.html` `<title>`·description·og(공통 소개), `ui/reportModal.ts` 위치 힌트 예시 'ex 강남역 11번 출구', `about/*`(범위 밖).
- **변경 파일:** 서버 `app/api/places.py`, `tests/api/test_places_list.py`. 클라이언트 신규 `net/places.ts`, `ui/{placePicker,placeSearch,regionPalette}.ts`, `ui/placeSearch.test.ts`, `net/placesApi.test.ts`. 수정 `net/{api,ws}.ts`, `protocol/{messages,types}.ts`, `ui/{joinModal,frontPorchModel,boardPanel,forecastWindow}.ts`, `scenes/PlazaScene.ts`(begin/choosePlace/openPicker/openPlaceSwitch/switchPlace/onWelcome 일부), `style.css`, `index.html`. 문서 `02-architecture.md`(§5.2·§4.2), `10-regions.md` §3, `04-decisions.md` ADR-093.
- **검증:** 데모(8081)+client-demo(5174) 탭 2개로 확인 — 수원시 광장 ↔ 강남구 광장 이동(같은 세션), 채팅이 방끼리 안 섞임, 수원 제보는 수원 현황판에만(강남 탭 '아직 제보가 없어요'), 이동 후 새 방의 채팅 기록·현황판으로 교체, 마지막 장소 기억, `?p=gu-gangnam`·`?p=gu-dongdaemun` 닉네임 창. 최악 값: 375px·데스크톱 가로 스크롤 없음(scrollWidth 375), 지금 사람 있는 곳 5개 가득, '영등포구 체감날씨' 헤더 넘침 없음, 검색 결과 없음. 캡처 `side-session-notes/.../R8-screens/`. `tsc` 통과, vitest 전부 통과, 서버 pytest·ruff는 아래 보고 참조.
- **남은 이슈:** (1) 구·시 색 팔레트 `ui/regionPalette.ts`는 R7과 합쳐야 함. (2) 광장 안 맵 교체는 아직 없음(모든 장소 station_cross) — R7 이름판은 `place-changed` 씬 이벤트를 들으면 됨(지금 이름판은 강남구 고정으로 보임). (3) 현황판 '장소 바꾸기'는 입장 후에만 보임. (4) `room_full`(전체 접속 상한)이 장소 이동 중 나오면 기존처럼 치명 배너. (5) 같은 origin의 다른 탭이 localStorage 닉네임·장소를 공유함(의도).



## (2026-12-10) 꾸미기 서버 단계
- **완료:** ① `server/app/room/wardrobe.py`(허용 목록 `WARDROBE_ASSETS`·`normalize_outfit`) — 에셋 폴더와 같음을 `tests/room/test_wardrobe.py`가 검사. ② `Member.outfit`, `player_dict()`에 `outfit` → welcome 스냅샷·player_joined·player_updated·promoted·재접속에 실림(관람자는 본인에게만, 방별). ③ `join`·`appearance`가 `outfit`을 칸별 정규화(모르는 키·다른 성별·형식 오류는 그 칸만 null), appearance에 outfit이 없으면 값 유지·성별 바뀌면 안 맞는 옷 제거, 1초 1회 제한 그대로(`RoomHub.join`·`RoomManager.join/appearance` 끝에 선택 인자). ④ 클라이언트: 머리색 8칸 썸네일은 모자 없이(`lookStack.colorSwatchOutfit`), 창 안내 문구는 실제 동작과 맞아 그대로. 서버가 돌려주는 outfit을 따르는 기존 처리는 그대로.
- **변경 파일:** `server/app/room/{wardrobe(신규),manager,hub,ws}.py`(꾸미기 부분만 Edit), `server/tests/room/{test_wardrobe(신규),test_ws}.py`(test_ws는 플레이어 키 집합에 outfit 추가), `client/src/ui/{lookStack,appearanceModal,lookStack.test}.ts`, `docs/{02-architecture §5.3,03-progress,04-decisions ADR-073,06-assets-2d}.md`.
- **테스트:** `uv run pytest` 456 통과, `uv run ruff check .` 통과, `npm run typecheck` 통과, `npx vitest run` 303 통과.
- **화면:** 8081·5174 데모는 이 작업 전 시작된 오래된 코드라(다른 세션 소유, 건드리지 않음) 별도 임시 서버 8082(mock·fake redis)+vite 5176으로 확인 후 종료. 탭 2개(서로 다른 닉네임): 한쪽이 롱패딩+비니+서류가방 선택 → 다른 쪽 화면에 보임, 새로고침·재입장 뒤에도 유지(관찰자 WS로 서버 값 확인), 벤치 앉기에서도 다른 쪽에 보임. 375px 꾸미기 창은 칸 넘침·가로 스크롤 없고 머리색 칸에 모자 없음(데스크톱도 동일).
- **남은 이슈:** 새 옷 추가는 에셋·`LAYER_ASSETS`·`WARDROBE_ASSETS` 3곳(06-assets-2d). 재접속(같은 session_id가 아직 방에 있을 때)은 서버가 가진 옷을 유지하고 join의 outfit은 무시한다. 8081 데모는 재시작해야 새 서버 코드가 반영된다.


### R7 장소 이름판 (1단계, 2026-12-10, Sonnet 서브세션)
- **완료:** 역 이름판·구/시 표지를 클라이언트 캔버스(Galmuri11, 알파 이진화)로 그린다(ADR-086 개정·ADR-094 — 빌드 PNG 대신). 맵에 `place_sign` 슬롯(강남 176,60,176,68 = 보도 5~7행)과 밑동 충돌(7행 12~20열) 추가, R6 파서(`parseMapFeatures`)에 `placeSign` 연결. PlazaScene은 강남구 판을 걸고 R8의 `place-changed`를 들으면 그 장소 판으로 바꾼다(`placeSignInfoOf`). 구·시 색은 R8의 `ui/regionPalette.ts`를 정본으로 합침(R8 남은 이슈 1 해소).
- **변경 파일:** 신규 `client/src/game/{placeSign,placeSignDraw,placeSignView,placeSignDemo}.ts`, `placeSign.test.ts`. 수정 `game/mapFeatures.ts`(+`placeSign` 필드)·`mapFeatures.test.ts`, `assets/assets.test.ts`(픽셀 좌표 오브젝트 목록에 `place_sign`), `scenes/PlazaScene.ts`(import 3줄·필드 1·create 블록·`setPlaceSign` 메서드만), `ui/regionPalette.ts`(주석만), `tools/gen_placeholder_assets.py`(슬롯·충돌·오브젝트, 기존 오브젝트 id 불변), `client/public/assets/maps/gangnam_plaza.json`(재생성: 충돌 9칸 + 오브젝트 1개 + nextobjectid). 문서 `02-architecture.md`(§4.1 `place_sign`, 새 §4.4), `10-regions.md`(§4.3·R8 메모), `04-decisions.md`(ADR-086 개정, ADR-094).
- **검증:** `npm run typecheck` 통과, `npx vitest run` 34파일 301개 전부 통과(`wardrobe.test.ts`도 통과), 서버 `uv run pytest` 456 통과(tilemap 테스트 포함). 최악 값 화면 테스트(데모 `?signdemo=`, demo 8081 + client-demo 5174, 데스크톱 1280·375px): '동대문역사문화공원'+영문+칩 3개+`+2`(176폭, 이름 2줄·영문 2줄·판 높이 약 94px), '총신대입구(이수)'(괄호 앞 2줄), '디지털미디어시티', 강남, 영등포구·서대문구·시흥시·광명시·강남구 — 넘침·잘림 없음. 캡처에서 갈무리 'top' 기준선 때문에 윗줄이 잘리는 버그를 발견해 알파벳 기준선·정수 칸 정렬로 고침(회귀는 캡처로만 확인 가능 — 그리기 코드는 브라우저 의존).
- **남은 이슈:** (1) 노선 색 `LINE_STYLES`는 공식 표기 대조 전(주석). (2) 역 장소 데이터(영문·노선·이전/다음 역)는 R1의 regions.json 확장 전이라 아직 없음 — `sign` 필드가 오면 `placeSignInfoOf`가 그대로 씀(필드 형태는 ADR-094 `PlaceSignInfo`). (3) 최악 값 판은 외벽 아랫부분을 일부 가림(드묾). (4) '디지털미디어시티'처럼 폭 균형 줄바꿈이 어색한 이름은 끊을 자리 데이터가 필요. (5) 새 템플릿(alley_market 등) 맵에는 각자 `place_sign` 슬롯을 추가해야 함. (6) 풀 pytest를 처음 돌렸을 때 한 번 F가 있었으나(다른 세션이 동시에 편집 중) 재실행에서 전부 통과 — 원인 미확인.

- **R7 v2(메인 세션 검토 반영):** 이름판 슬롯이 4행 가로수·자전거 거치대를 가리던 것을 고침 — 슬롯 `112,64,176,80`(보도 4~8행, 아래 y144=벤치 윗변), 거치대 (15,6)→(6,17)·가로수 (10,4)→(20,4) 이동(`gen_placeholder_assets.py`·맵 JSON 재생성), 충돌은 8행 8~16열만. 판 높이가 슬롯(80)을 넘으면 띠→영문 순으로 뺌(최악 동대문역사문화공원은 띠만 빠짐). 테스트: `mapFeatures.test.ts`(슬롯이 decor_image와 안 겹침), `placeSign.test.ts`(높이 상한). vitest 307·서버 pytest 456 통과(BFS 포함). 캡처 `R7-screens/*_v2.png`(강남구·동대문역사문화공원·강남·영등포구, 데스크톱·375px). 이유·통행 규칙은 ADR-094.
- **지인 피드백 결정(2026-12-10):** ADR-096(vLLM 꺼지면 규칙 정리기로 대신 정리·집계), ADR-097(날씨 말 채팅에 '제보로 올릴까요?'), ADR-098(2층 빨간 광역버스, 모든 맵), ADR-099(PC 정수 배율 확대·WASD). 구현은 R9(맵 변형) 뒤 서브세션 2개로: 피드백 UX 묶음(096·097·099), 광역버스 에셋(098, PixelLab 상한 30회).

### R9 station_cross 변형 6종 + 25구·12시 배정 (1단계, 2026-12-10, Sonnet 서브세션)
- **완료:** (1) 변형 표 `tools/map_variants.py` — 0 = 지금 강남(바이트 불변), 1~5 = 외벽 F1/F2/F3 × 하늘 1/2 × 띠 A/B + 소품 배치 base/grove/bench(ADR-100). (2) `build_pixellab_tiles.py`가 `decor/street_row_v{1..5}.png`·`foot_strip_v{1..5}.png`, `gen_placeholder_assets.py`가 `maps/station_cross_v{1..5}.json`을 결정적으로 생성(`gangnam_plaza.json`·기존 decor는 바이트 그대로 — git에 변경 없음). (3) `build_regions.py`에 `VARIANT_BY_SLUG`·`ADJACENT` 추가: 강남 0, 36곳을 이웃끼리 안 겹치게 1~5에 7~8곳씩 배정, 검증 실패 시 생성 중단, `regions.json` 재생성·`--check` OK. 배정표는 10-regions §4.1. (4) 서버: `RoomHub`가 (template, variant)로 맵 선택, `load_template_maps`가 시작 때 모든 변형 맵을 읽어 `check_common_rules` 위반이면 시작 실패, `/api/places`·`welcome.place`에 `template`·`variant`. (5) 클라이언트: `manifest.ts`(`mapKey/mapUrl(template, variant)`·`mapKeyOfPlace`·`variantDecorNames`·`VARIANT_DECOR_NAMES`), `PlazaScene.showMapFor`(장소 선택 때 맵·거리 그림 지연 로드 → decor 그림·충돌 격자·벤치만 교체, `addDecorImages` 추출). 연출 오브젝트·바닥은 변형끼리 같아 씬 재시작이 필요 없다(버스·택시·전광판·이름판 그대로).
- **변경 파일:** 신규 `tools/map_variants.py`, `server/tests/room/test_map_variants.py`, 생성물 `client/public/assets/maps/station_cross_v{1..5}.json`·`decor/{street_row,foot_strip}_v{1..5}.png`. 수정 `tools/{build_pixellab_tiles,gen_placeholder_assets,build_regions}.py`, `server/app/{room/hub,room/tilemap,api/places,main}.py`, `server/app/regions/regions.json`, `server/tests/{room/test_hub,api/test_places_list}.py`, `client/src/{assets/manifest,assets/assets.test,net/places,protocol/types,scenes/PlazaScene}.ts`, 문서(02 §4.1·06 §1·10 §4.1·04 ADR-100).
- **검증:** 서버 `uv run pytest` 전부 통과(변형 6종 × 공통 규칙: 스폰 8곳·서로 BFS 도달·board·거치대·벤치 앞 칸·벤치 12칸 이상, 바닥·연출 오브젝트 동일, 이름판 슬롯이 장식을 안 가림, decor 이름·파일 존재, 규칙 위반 맵 시작 실패 포함) + `ruff check` 통과. 클라이언트 `tsc --noEmit` 통과·`vitest` 전부 통과(변형 맵 키·그림 크기 테스트 추가). `build_regions.py --check` OK. 데모(8081·5174는 다른 세션 소유라 안 건드리고 임시 8082·6174, 끝나고 종료): 강남(v0) → 종로(v1)·중구(v2)·용산(v3)·성동(v4)·광진(v5) → 강남(v0) 장소 바꾸기로 맵·이름판·버스·택시가 맞게 바뀜, 가장 긴 표지 서대문구·영등포구(v4)·시흥시(v1)가 장식을 가리지 않음, 375px에서도 같음. 캡처 21장: `side-session-notes/local_73664819-9a42-424c-b2e3-82cdbafb3711/R9-screens/`(캔버스 PNG 960x640; 모바일은 같은 캔버스를 375px 화면에서 뽑음).
- **남은 이슈:** (1) 변형 0 화면은 파일이 바이트 같음으로 확인했고 커밋 `7b385b7` 스크린샷과의 픽셀 대조는 하지 않았다. (2) 이웃 표 `ADJACENT`는 근사 지리표다. (3) 장소 바꾸기 때 새 변형 그림 2장·맵 JSON을 처음 한 번 불러오므로 느린 망에서 잠깐 이전 변형이 보인다. (4) PixelLab 사용 0회. (5) 같은 폴더에서 다른 세션이 `PlazaScene.ts` 등을 함께 고치는 중이라 이 변경은 아직 커밋 전 작업 트리에 섞여 있다.

## (2026-12-10) 2층 빨간 광역버스 (ADR-098)
- **완료:** PixelLab `create-image-pro-flash` 96x48(style_image=파랑 버스)로 후보 1개 생성 — 첫 시도는 몸통이 흰색이라 프롬프트에 빨강을 강조해 2회째 채택(사용자 확인 '이대로 사용'). 크레딧 **전 1,423 → 후 1,413(10회, 상한 30 이내)**. `traffic.ts`: `BUS_ROTATION`·`busKindAt`·`busTopY` 추가, 파랑·초록·빨간 2층이 번갈아(빈도 동일) 모든 차선에서 달림, 아래 가장자리 고정. `prefers-reduced-motion` 정지는 그대로.
- **변경 파일:** 신규 `tools/build_bus_red2_pixellab.py`, `tools/third_party/pixellab_city/bus_red2.png`·`bus_red2_candidates/`, `client/public/assets/decor/bus_red2.png`. 수정 `tools/build_pixellab_tiles.py`(DECOR_NAMES), `client/src/assets/manifest.ts`(DECOR_NAMES), `client/src/game/traffic.ts`·`traffic.test.ts`, 문서 06·04·03.
- **검증:** `tsc --noEmit` 통과, `vitest run` 35파일 341 통과(회전 균등·아래선 고정 테스트 추가). 데모(8081)+전용 vite(5190, 끝나고 종료)로 강남 광장에서 세 종류가 동시에 달리고 빨간 버스가 정류장 쪽 차선에서 보도 한 줄만 겹쳐 어색하지 않음을 확인. 캡처 `side-session-notes/.../BUS-screens/`(데스크톱·375px 캔버스; 375px 컷은 정차 직전).
- **남은 이슈:** (1) 다른 맵 템플릿(차선 y가 다른 맵)은 R9 변형에서 `bus_lane` y 기준으로 같은 규칙(`busTopY`)이 적용되므로 윗선이 보도 안쪽 깊이 들어가는 맵이 생기면 차선 y 보정 필요. (2) 정차 중 장면은 타이밍상 캡처에 정확히 못 담음(코드는 파랑·초록과 동일 경로). (3) 앞차가 2층일 때 간격은 폭 기준이라 변화 없음.

## (2026-12-10) 도심형 신호등 + 신호 주기·빨간불 정지 (ADR-102)
- **완료:** (1) 신호등 그림 교체: 가로형 도심 신호등 3상태(초록·노랑·빨강, 16x32)를 코드로 그림(`tools/build_traffic_light.py`, PixelLab 0회 사용 — 시작·끝 잔액 측정 안 함, 약 1,413 그대로). (2) `signal.ts` 순수 함수: 초록 12→노랑 3→빨강 10초, 벽시계 기준, 서버 변경 없음, `currentSignal()` 조회 함수(밤 불빛 번짐용). (3) 버스(`Traffic`)·돌아오는 택시(`TaxiStand` back)가 빨강·노랑에서 정지선(횡단보도 끝) 앞에 서고, 넘은 차는 통과, 앞차와 10px 간격으로 줄 서기, 초록에 출발. 정류장 정차·보행자 양보·앞차 간격은 그대로. (4) `PlazaScene`이 신호등 4곳 그림을 신호에 맞춰 교체.
- **변경 파일:** 신규 `client/src/game/signal.ts`·`signal.test.ts`, `tools/build_traffic_light.py`, `client/public/assets/decor/traffic_light_{y,r}.png`·`tools/third_party/pixellab_city/traffic_light_{y,r}.png`. 수정 `traffic.ts`·`taxi.ts`·`traffic.test.ts`·`PlazaScene.ts`(`?signdemo`에서 `window.__traffic` 노출)·`manifest.ts`·`tools/build_pixellab_tiles.py`(이름 목록)·`decor/traffic_light.png`(+ 원본), 문서 02·04·06.
- **검증:** `vitest run` 36파일 350 통과(주기 경계·음수 시각·정지선 양방향·줄서기 시뮬레이션), `tsc --noEmit` 통과, 서버 `pytest` 506 통과·`ruff` 통과. 데모(8081)+이미 떠 있던 vite(5174)에서 데스크톱: 빨강에 위·아래 차선 버스가 정지선에서 멈추고 10px 간격으로 줄(3번째는 화면 밖 대기, 화면 끝에서 끊기지 않음), 노랑에 그대로 정지, 초록에 출발; 신호등 4곳 그림 3상태 전환 확인. 375px는 빨강 줄서기 확인(노랑·초록 전환은 같은 코드라 데스크톱으로 갈음). 데모 8081 종료.
- **남은 이슈:** (1) 택시 승강장 택시가 빨강 중 정지선에서 서는 장면은 코드 경로(back 단계)만 공유 함수로 연결했고 화면에서 따로 보지 못했다. (2) 신호등 시안은 사용자 확인 전이다(마음에 안 들면 PixelLab 후보 생성 가능). (3) 커밋·배포 안 함, `npm run build` 안 함(운영 dist 불변).

## (2026-12-10) 구·시 이름판 → 파란 도로 표지판 (ADR-103)
- **완료:** (1) `layoutAreaSign` 교체: 파란 면+흰 테두리+흰 글씨, 위 한글 22px·아래 로마자 11px, 폭 128 고정, 기둥 2개 문형. (2) 로마자 37개 지역 표 데이터화(`sign.en`, 공식 행정구역 표기). (3) 충돌을 기둥 밑동 2칸으로 축소(맵 6종 재생성). (4) 밤 반사 덧그림(`PlaceSignView.setNight`). 역 이름판은 변경 없음. PixelLab 0회.
- **변경 파일:** `client/src/game/placeSign.ts`·`placeSign.test.ts`·`placeSignView.ts`·`placeSignDemo.ts`, `client/src/scenes/PlazaScene.ts`(밤 세기 전달 1줄), `tools/build_regions.py`, `tools/gen_placeholder_assets.py`, `server/app/regions/regions.json`, `client/public/assets/maps/gangnam_plaza.json`·`station_cross_v1~v5.json`(collision 레이어만), docs 02·03·04·10.
- **검증:** `vitest run` 38파일 372 통과, `tsc --noEmit` 통과, 서버 `pytest` 506 통과(스폰 8곳 상호 BFS·벤치 앞 칸 포함 변형 6종 공통 규칙)·`ruff` 통과, `build_regions.py --check` OK. 데모(5174→8081)로 v0~v5 각 1곳 이상(낮: v0 영등포·v2 중·v3 동대문·v4 광명, 밤: v0 동대문·v1 서대문·v5 영등포 375px) 화면 확인. 최장 영등포구/Yeongdeungpo-gu 판 안에 들어감(여유 10px). 캡처: `~/Library/Application Support/Claude/side-session-notes/local_73664819-9a42-424c-b2e3-82cdbafb3711/adr103-captures/`.
- **남은 이슈:** (1) 떠 있는 데모 서버(8081)는 옛 `regions.json`을 메모리에 들고 있어 `/api/places`에 `sign.en`이 아직 없다(재시작 필요, 내가 끄지 않음) → 화면은 `?signdemo=` 값으로 확인했고 운영 데이터 경로는 `placeSignInfoOf` 단위 테스트가 `sign.en` 전달을 확인. 배포 때 서버 재시작 필요. (2) 밤 장면은 데모 값으로 본 것이고, 밤 톤이 약한 시간대(저녁)에서 반사 알파가 과한지는 메인의 전수 조사에서 한 번 더 확인 요망. (3) 역 이름판 영문은 서버가 `roman`을 주는데 클라이언트는 `en`을 읽는 기존 불일치가 있다(이번 범위 밖, 확인만).

## (2026-12-10) 이름판 버그 수정: 역 광장 판·장소 전환 (ADR-103 후속)
- **원인:** (1) 서버 역 `sign`은 `name`·`roman`·`lines[{id,label}]`·`main_line`인데 `placeSignInfoOf`는 `text`·`en`·문자열 `lines`만 읽었다 → 노선 객체에서 `chipsFor`가 던져 판이 안 바뀌고 이전 판이 남음. (2) 이름판은 입장(welcome) 때만 `place-changed`로 갱신돼서, 장소 고르기·새로고침 재입장 직후에는 기본 판(강남구)이 남았다.
- **수정:** `placeSignInfoOf`가 역 키(`name`·`roman`·객체 `lines`·`main_line` 대표 노선 맨 앞)를 읽는다. `PlazaScene.choosePlace`가 이름판도 바로 갱신한다(`?signdemo` 때만 제외). `PlaceSignView.set`은 레이아웃이 던지면 이전 판을 지운다. `net/places.ts` `PlaceInfo`에 `sign?` 추가. (`/api/places`의 `sign` 전달은 메인이 고침 — 건드리지 않음)
- **변경 파일:** `client/src/game/placeSign.ts`·`placeSign.test.ts`(역 sign 변환·구↔역 전환 2건 추가)·`placeSignView.ts`, `client/src/scenes/PlazaScene.ts`, `client/src/net/places.ts`.
- **검증:** `vitest` 374 통과, `tsc` 통과, 서버 `pytest` 506·`ruff` 통과, `build_regions --check` OK. 화면(5174→8081): `?p=stn-yeoksam` 직접 진입 시 역삼 역명판(노선 2 칩·← 강남 / 선릉 →), 역→시(광명)→구(서대문)→역(역삼) 전환 모두 이전 판 없이 맞게 바뀜. 캡처 `.../adr103-captures/fix-*.jpg`.
- **남은 이슈:** 입장 모달 뒤에서는 판이 가려져 확인 때 모달 배경을 CSS로 숨겼다(코드 변경 아님). 데모 서버가 느려 변형 맵 로딩에 20~30초 걸렸다.

### R8 남은 이슈 정리 (2026-12-10)
- **이미 해소(R7·R9):** 구·시 색은 `ui/regionPalette.ts` 한 곳, 이름판은 `place-changed`와 `choosePlace`에서 장소 판으로 바뀜, 장소별 맵 교체(`showMapFor`).
- **이번 수정:** 입장 전·장소 옮기는 중 `room_full`을 받으면 막다른 배너 대신 장소 고르기 창+안내 토스트로 돌려보낸다(`PlazaScene.join`). 제보 모달 위치 힌트 예시에서 '강남역'을 뺐다('예: 11번 출구 앞').
- **검증:** tsc·vitest 385 통과. 메인 세션이 데모에서 입장 응답을 `room_full`로 바꿔 끼워 확인 — 배너 없이 장소 고르기 창이 다시 열리고, 다른 장소(강북구)를 고르면 정상 입장·맵 위 장소 버튼 갱신.
- **그대로 둠:** '장소 바꾸기' 버튼(현황판·맵 위)은 입장 후에만 보임(의도). `index.html` 메타의 강남 문구는 T43에서 이미 바꿈.

## (2026-12-10) R15 서울 역 장소 데이터 (ADR-114~117)
- **완료:** (1) `tools/build_stations.py` — 원본 xlsx(`downloads/전체_도시철도역사정보_20260630.xlsx`, 커밋 안 함)를 zipfile·xml로 읽어 `server/app/regions/stations.json` 생성(`--check` 원본 없으면 건너뜀, `--report` json만으로 구별 수·최악 값 출력). 서울 407행 → 역 **307곳**(이름 기준 1곳, 환승역 1곳, 이수/총신대입구 1곳). (2) 정리 규칙: 괄호 이름 표지/별칭 분리, 노선명 정규화(client `LINE_STYLES` 키), 구 고정(노선 수 → 대표 노선, 예외 서울역→용산구), 대표 노선·번호 정리(코레일 일련번호 41곳은 `null`), 이웃 역 사슬(1·2·5·6호선·수인분당·경의중앙 예외), id `stn-<slug>` 중복 시 실패. (3) 운영 `places`에는 노출 안 함(역삼 1곳 그대로). (4) 서울 25구 모두 역 1곳 이상(상위 강남 27·송파 22·강서 18, 하위 금천 3·서대문 5).
- **변경 파일:** `tools/build_stations.py`(신규), `server/app/regions/stations.json`(신규, 생성물), `server/tests/regions/test_stations.py`(신규, 33개), `docs/10-regions.md`(§14 규칙 표), `docs/04-decisions.md`(ADR-114~117), 이 파일.
- **검증:** 서버 `pytest` 587 통과·`ruff` 통과, `build_regions.py --check` OK, `build_stations.py --check` 두 번 OK(두 번 생성해 md5 같음). 샘플 대조: 역삼 221·2호선·강남구, 강남 2호선+신분당 강남구, 사당 2·4호선 동작구, 동대문역사문화공원 2·4·5호선 중구, 이수 1곳, 생성된 역삼이 `regions.json` 손 데이터와 일치. 클라이언트 변경 없음.
- **이름판 최악 값(§14.6):** 한글 최장 동대문역사문화공원 9자, 영문 최장 서울지방병무청 43자, 노선 최다 김포공항 5개. T50 이후 영문 줄이 빠지는 역 3곳(동대문역사문화공원·서울대벤처타운·서울지방병무청), 띠까지 빠지는 역 8곳(근사 글자 폭 기준).
- **남은 이슈:** (1) 디지털미디어시티 구가 규칙상 은평구(마포구 원하면 `GU_FIX` 한 줄). (2) 까치산 2호선 행·GTX-A·동북선·신안산선 등 원본 누락 가능(§14.7, 개통 여부는 추측). (3) 서울지방병무청 영문 원본 철자 `Millitary`. (4) 역 307곳 노출은 역 맵 템플릿 결정 뒤.

## (2026-12-10) T51 여자 캐릭터 얼굴
- **문제:** 여자 캐릭터 눈이 좌우 비대칭이고 흰·분홍·진분홍·남색 점이 흩어져 괴물처럼 보임(원본 얼굴 노이즈, 남자는 웃는 눈이라 괜찮음).
- **완료:** `tools/build_character_pixellab.py`에 `stamp_face` 추가(PixelLab 재생성 없음, 결정적). 정면 7프레임(얼굴 위치 전 열 동일, 머리카락만 위아래), 좌(열 0만 +1행)·우 각 7프레임, 앉기 1프레임. 뒷모습 무변경. 얼굴 안 잡티(e84798·ebc4d0·e79299·f39499·fda9a1·ef8b90·f4f2f2·bbada8·1a192c·2a2f58·742032)는 피부색으로 덮음. 남자 시트·여자 몸 실루엣 무변경.
- **눈 안 비교(정면 4안, 같은 위치):** A 2x2 검은자+왼쪽 위 하이라이트 / B 흰자 1x2+검은자 1x2(바깥 흰자) / C 1x2 검은자+바깥 아래 흰 1px / D A+윗 속눈썹 1px. B는 멍해 보이고 C는 흰 점이 잡티처럼 읽혀서 탈락, D는 앞머리와 뭉침. **A 채택** — 375px에서도 검은자·흰 하이라이트가 또렷하고 요청 예시와 같다. 비교 PNG: `/private/tmp/claude-501/s/077717758119/scratchpad/cmp_south_ABCD.png`(A~D 위→아래), 전후 `cmp_before_f0.png`·`cmp_after_f0.png`, 변형 0·2·4·6 전후+앉기 `face_before_after_variants.png`(같은 폴더).
- **꾸미기 영향:** `build_wardrobe_pixellab.py`는 몸이 아니라 PixelLab 원본(`cell_orig`)과 편집본을 비교하므로 얼굴 도장과 무관하게 레이어가 만들어진다. 모자·상의·가방·남자 레이어는 `build` 재실행 후에도 바이트 동일. 다만 **여자 하의 3종(`bottom_jogger_f`·`bottom_skirt_f`·`bottom_slacks_f`)은 원래부터 얼굴(행 5~15)에 남색·진한 점이 '바지색'으로 잡혀 레이어에 얼굴 픽셀(눈·볼·입)이 섞여** 하의를 입으면 새 눈을 덮어쓰는 문제가 있었다. `extract`에서 여자 하의만 16행 위를 자르도록 고쳐 3개 파일을 `build`로 재생성(PixelLab 호출 0). 남자 하의는 그대로.
- **검증:** `tsc` 통과, `vitest` 537 통과(`characters.test.ts` 결정적 재생성 포함), 서버 `pytest` 587 통과. 화면(8086·5179): 여자 입장 정면·좌 걷기 확인, 꾸미기 여자 선택·방한 털모자 착용, 375px 모바일에서도 얼굴 확인. 모든 모자 6종×정면·좌·우·앉기와 하의 3종 합성 시트 `hats_bottoms_after.png`로 눈이 가려지지 않음 확인(야구모자·방한 털모자는 챙·털이 눈 윗줄을 덮는 기존 모양). 띄운 서버 2개 종료·뷰포트 에뮬레이션 해제.
- **남은 이슈:** (1) 여자 걷기 열 0 정면 머리 왼쪽·오른쪽 끝에 회색 1px(`747481`) 2개가 남음(머리 가장자리, 얼굴 아님). (2) 앉기 얼굴은 폭이 좁아 입이 안 보임(원본 그림 특성). (3) `tools/build_wardrobe_pixellab.py preview`의 확인 시트는 원본 얼굴(`cell_orig`) 기준이라 새 얼굴이 아닌 옛 얼굴로 그려짐(실서비스와 무관).


## (2026-12-10) R16 역 전용 꾸밈 후보 (ADR-118, 후보만)
- **완료:** `station_cross` 변형 0(강남 사거리)을 바탕으로 역 출구 2(A안 코드·B안 PixelLab)·역 소품 6종(안내 기둥·승차권 판매기·교통카드 충전기·공공자전거 거치대·엘리베이터 유리 박스·환기구)·역삼 221 이름판을 얹은 30x20 목업과 확인 시트, 배치표(`layout.json`)를 만들었다. 코드로 그린 것: 출구 A안·번호판(5x7 숫자)·소품 6종 전부, 이름판 참고 그림은 클라이언트 `layoutStationSign` + Galmuri11 캔버스. PixelLab은 출구 캐노피·승차권 판매기 2회만(B안).
- **크레딧:** 시작 917.0 → 종료 907.0, 직접 센 호출 2회(각 5) = 10, 상한 30 이내.
- **변경 파일(신규만):** `tools/build_station_candidates.py`, `tools/build_station_pixellab.py`, `tools/third_party/station_candidates/`(목업 `_mock_station.png` 1440x960, `_mock_station_1x.png`, `_sheet_station.png`, `st_*.png`, `raw_*_try1.png`, `params.json`, `layout.json`, `_ref_sign_yeoksam.png`), `docs/10-regions.md`(§15), 이 파일. 맵 JSON·게임 코드(`client/src`·`server`)·`regions.json`·`stations.json`·`client/public/assets`는 바꾸지 않음.
- **검증:** `build_station_candidates.py` 두 번 실행해 목업 md5 동일(결정적). 이름판 참고 그림은 R15와 같은 데이터(역삼 221)로 레이아웃 폭 144x65, 슬롯 80 이내. 307곳 이름판 실험: 현재 영문·띠 빠짐 8곳(실측 폭), 폭 208 단계 추가 시 2/3, 240까지 1/2(§15.4). 게임 테스트는 코드를 안 건드려 돌리지 않음.
- **남은 이슈:** 출구 A/B안 선택, 이름판 개선안 A+D 승인, 엘리베이터가 폭 208 판과 16px 겹침(본 제작 때 이동), 목업은 낮 장면만(밤·날씨 덧씌우기 미확인). 본 제작 목록은 `10-regions.md` §15.5.

## (2026-12-10) T52 맵 비우기·이름판 자리 (ADR-119)
- **완료:** (1) station_cross 6변형(강남 변형 0 포함, 모두 `tools/gen_placeholder_assets.py`에서 생성)의 위쪽 가로수 4와 아래 보도 화분·자전거 거치대·자판기·변형 추가물을 뺐다(아래 보도는 신호등만). (2) 위쪽 가로등은 사용자 변경으로 **남기고** 그림만 현대형(가는 회색·남색 기둥 + 꺾인 팔 + 납작한 LED 흰빛 바)으로 코드로 새로 그림(`tools/build_streetlight.py`, 에셋 키 `streetlight` 하나라 사거리 6·골목·공원 모두 동일 그림, 밤 번짐 `STREETLIGHT_HEAD` (11,6)). (3) 세 템플릿 `place_sign` 슬롯을 152,0,176,66(위쪽 외벽 앞 가운데, 전광판 362와 안 겹침)으로 올림. 구·시 판은 기둥을 없애 외벽에 거는 모양(높이 48), 충돌 없음 — 근거: 판 다리를 보도에 세우면 외벽 바로 아래 한 줄을 막고 비우기 목적과 어긋나며, 화면에서 외벽 간판처럼 자연스러움. 옛 기둥 충돌 제거. depth = 슬롯 아래 y+0.5(외벽 64보다 앞, 보도 캐릭터보다 뒤). 슬롯 좌표는 맵 오브젝트가 유일한 출처(클라이언트 `parseMapFeatures`, 코드에 박힌 값 없음). (4) 밤: 가로등 목록이 비는 경우는 없어졌지만(가로등 유지) `setStatics([])`도 오류 없음. 이름판이 덮는 창의 불빛은 `TodFx.setBuilding` mask로 끔(판 위로 창 불빛이 번져 보이던 것).
- **변경 파일:** `tools/gen_placeholder_assets.py`, `tools/build_alley_market.py`, `tools/build_riverside_park.py`(슬롯·기둥 제거, 억새 2그루 이동), `tools/build_streetlight.py`(신규), `tools/third_party/pixellab_city/streetlight.png`, `client/public/assets/{decor/streetlight.png, maps/*.json 12개}`, `client/src/game/{placeSign.ts, placeSignView.ts, todFx.ts}`, `client/src/scenes/PlazaScene.ts`, 테스트 `client/src/game/{placeSign,mapFeatures}.test.ts`, `server/tests/room/test_map_variants.py`(2개 추가), docs 02·04·06·10.
- **검증:** 서버 pytest 599·ruff 통과, 클라이언트 tsc·vitest 537 통과, `build_regions.py --check` OK, 맵·에셋 생성기 두 번 실행 결과 동일(md5). 화면(8087·5180): 강남구 낮·밤, 용산(변형 3), 마포(골목), 송파(공원), 역삼역 역 표지, `signdemo` 영등포구·동대문역사문화공원·이수 확인, 클릭 이동으로 아래 보도→횡단보도→옛 이름판 자리 통과 확인. 375px 확인.
- **남은 이슈:** (1) 모바일 375px에서 왼쪽 위 HUD 버튼이 판 왼쪽 일부(역 판의 '← 강남' 띠 등)를 덮음. (2) 역 판 높이가 슬롯(66)을 넘는 긴 이름은 띠·영문이 빠짐(다음 태스크 역 표지 새 모양 때 재조정). (3) 공원은 판이 강 위 원경에 떠 있는 모양. (4) 서버·클라이언트 개발서버는 종료함.

## (2026-12-10) R17 지하 승강장 `subway_platform` 후보 (ADR-120, 후보만)
- **완료:** 새 템플릿 후보 1세트와 목업. 위쪽 스크린도어 줄(열차·터널 비침, 노선색 띠, 행선 전광판 줄, 천장 형광등)·석재 바닥·점자블록·노선색 안전선·좌우/아래 벽·기둥 4(출입구·노선 안내판)·벤치 2·자판기·쓰레기통을 코드로 그렸고, 노선색은 **마젠타 키 3색 마스크**(M0/M1/M2)를 `recolor()`로 바꾸는 방식으로 정했다. 이름판(노선색 알약 + 번호 원 + 한글·영문 + 양옆 띠 이전/다음 역 + 환승 칩)은 갈무리 12px 규칙을 흉내 낸 브라우저 캔버스로 그렸고 307곳 실측 폭 규칙을 냈다(T1 24px 269곳 / T2 12px 38곳 / 영문 '…' 36곳 / 띠 이름 잘림 16곳). 밤 톤은 '약하게 14%' 안. 설명은 `docs/10-regions.md` §17, R16 절에 'ADR-120으로 폐기' 표시.
- **PixelLab:** 시작 907.0 → 종료 897.0, 직접 센 호출 2회(열차 옆면 96x48 ×2, 각 5, 상한 40 이내). 첫 시도 크기 오류(422)는 과금 없음. 열차 B안은 목업 `_mock_subway_platform_trainB.png`에만 씀.
- **변경 파일(신규만):** `tools/build_subway_platform_candidates.py`, `tools/build_subway_platform_signs.py`, `tools/build_subway_platform_pixellab.py`, `tools/third_party/subway_platform_candidates/`(목업 3배 `_mock_subway_platform.png`·`_line4`·`_line9`·`_night`·`_trainB`, `_sheet_plates.png`, `_base_keyed.png`, `layout.json`, 이름판 PNG·통계, 열차 원본 2장, `params.json`), `docs/10-regions.md`(§17 + R16 폐기 한 줄), `docs/03-progress.md`. 맵 JSON·게임 코드·`regions/stations.json`·`client/public/assets`·`client/src`·`server`·`CLAUDE.md`는 건드리지 않음.
- **검증:** 조립 도구 두 번 실행 시 목업 md5 동일. 원본 키 7,481칸, 목업 3종에 마젠타 잔여 0. 이름판 그리기는 307곳 전부 레이아웃을 통과(항목 빠짐 없음, 높이 50 안). 서버·클라이언트 테스트는 이번 범위(후보 그림)와 무관해 돌리지 않음. 스폰 BFS·충돌 규칙은 맵 JSON이 없어 아직 검증 못 함.
- **남은 이슈:** (1) T52 실제 슬롯이 152,0,176,66이라 지시서 값과 다름: 알약(164x50)은 들어가나 양옆 띠(40px씩)는 슬롯 밖 → 슬롯 확대 또는 띠 분리 결정. (2) T2 12px 이름은 ADR-094 24px 고정 완화 필요(12%). (3) 밝은 노선(9호선 등) 바닥 장식 흐림. (4) 기둥 세로 이름은 3자까지(4자 이상 70곳은 이름 생략 제안). (5) 열차 코드판 vs PixelLab B안 선택. (6) 브라우저 창 탭 하나(localhost:5180이던 탭)를 렌더 도구가 잠시 썼음(이름판 렌더용 임시 서버는 종료함).

## (2026-12-10) T53 건의함 (ADR-121)
- **완료:** `/board` 건의함 전체. 글(분류 칩 5·제목 40·본문 500·닉네임 선택, 비우면 익명#xxxx), 공감 토글, 댓글·대댓글 1단계(200자), 숫자 4자리 비밀번호 수정·삭제(솔트 해시, 틀린 시도 글·댓글마다 접속당 1시간 5회, 삭제는 '삭제된 글입니다'로 바꾸고 댓글 유지), 관리자(`BOARD_ADMIN_TOKEN`·`X-Board-Key`·`compare_digest`·시도 제한·'(관리자)' 배지·상태 4종·글/댓글 숨김·'반영됨' 필터·'관리자'/'운영자' 닉네임 차단·토큰 없으면 전부 끔), 금칙어·PII 마스킹 재사용, 도배 방지(글·댓글 각 1분 1개·하루 20개), XSS는 `textContent`만. 광장 왼쪽 위 '건의함' 버튼(데스크톱 left 10/top 136, 휴대폰 left 156 아이콘만, 같은 탭 이동)과 `/about` 하단 링크.
- **지시와 다르게 한 것:** (1) 목록 API는 `GET /api/board`가 아니라 `/api/feedback`. `/api/board`는 광장 현황판이 이미 쓴다. (2) 접속 구분은 '기존 제보 속도 제한과 같은 방식'(세션 UUID 헤더)이 아니라 `CF-Connecting-IP` HMAC 해시(없으면 소켓 주소). 제보 쪽은 UUID를 클라이언트가 새로 만들 수 있어 도배 방지가 되지 않는다(ADR-025 후속에 적힌 약점). IP 원본은 저장·기록하지 않는다. 제한 카운터는 프로세스 메모리라 서버를 다시 시작하면 초기화된다.
- **변경 파일:** 서버 `app/api/feedback.py`·`app/store/feedback_repo.py`(신규), `app/config.py`·`app/main.py`·`app/static.py`·`app/store/__init__.py`, 테스트 `tests/api/test_feedback_api.py`(신규)·`tests/test_static.py`. 클라이언트 `board.html`·`src/board/{model,model.test,api,main}.ts`·`src/board/board.css`·`src/ui/feedbackButton.{ts,css}`(신규), `src/main.ts`·`about.html`·`vite.config.ts`. 문서 `02-architecture.md`·`04-decisions.md`·`11-feedback-board.md`.
- **검증:** 서버 pytest 625 통과(신규 건의함 25 + static 1)·ruff 통과, 클라이언트 tsc 통과·vitest 545 통과(신규 8). 화면(데모 8088·vite 5181, 임시 관리자 토큰): 데스크톱 1100px·375px에서 글쓰기 폼, 목록(격자/한 줄), 펼치기, 공감 토글, 댓글·대댓글, 수정·삭제(틀린 비밀번호 오류·맞으면 '삭제된 글입니다'), 도배 제한 문구, 관리자 키 저장 후 주소 제거·배지·상태 변경·글/댓글 숨김·'반영됨만' 필터, 가장 긴 제목(40)·본문(500)·닉네임(10)·댓글(200), XSS 문자열이 글자 그대로 보임. 가로 스크롤 없음(375px에서 scrollWidth 375). 광장 버튼은 데스크톱에서 장소 버튼(94~128)과 겹치지 않고(건의함 136~168) 클릭하면 같은 탭에서 `/board`로 이동. 확인 뒤 띄운 8088·5181만 종료.
- **남은 이슈:** (1) 운영 반영 전 `server/.env`에 `BOARD_ADMIN_TOKEN` 추가·서버 재시작·`npm run build` 필요(이 세션은 금지라 하지 않음). (2) 건의함 데이터 보관 기간·백업은 정하지 않음(제보 7일 삭제 대상 아님). (3) 모바일 광장에서 장소 버튼이 입장 전에는 숨겨져 있어 건의함 버튼 왼쪽이 비어 보인다(입장 후엔 연속). (4) 목록 새로 고침(실시간 갱신)은 없다. 페이지를 다시 열면 보인다.


## (2026-12-10) T54 픽셀 커서
- **그림:** `tools/build_cursors.py`(Pillow, 결정적)가 16x16 격자를 코드로 그려 `client/public/assets/cursors/{arrow,hand}.png`(32px)·`@2x.png`(64px)를 만든다. 갈색 테두리(#2a1a0d)·크림(#fff3d6)·오른쪽/아래 앰버 그늘(#f0b040). 화살표는 윈도 고전 모양, 손은 검지 하나.
- **출처 비교:** Kenney Cursor Pixel Pack(CC0, 16x16)도 확대 비교했다(`kenney_cursor-pixel-pack.zip`의 tile_0026 화살표·tile_0134/0137 손). 흑백 테두리라 갈색·앰버 UI와 겉돌아 직접 그린 쪽을 골랐다. Kenney 파일은 저장소에 복사하지 않았다. 비교 이미지 `/private/tmp/claude-501/s/077717758119/scratchpad/cursor_compare.png`(왼쪽부터 내 화살표·Kenney 화살표·내 손·Kenney 손 2종, 아래 줄은 실제 크기).
- **CSS:** `client/src/ui/cursor.css` 하나. `--cur-arrow`/`--cur-hand` 변수, `image-set(1x, 2x)`(미지원이면 바로 앞 1x `url()` 변수 유지). 핫스팟 화살표 (1,1)·손 (13,1)(32px 기준 CSS px). `html,body,canvas,label`은 화살표, `a[href]`·`button:not(:disabled)`·`[role=button|tab]`·select·체크/라디오 등은 `!important` 손(기존 `cursor:pointer`가 여러 곳에 흩어져 있어서). 글자 입력칸 I빔·not-allowed·크기조절·grab은 기본 커서 그대로. 터치 기기는 커서가 없어 영향 없음.
- **연결:** 세 진입 스크립트(`main.ts`·`about/main.ts`·`board/main.ts`)에 import 한 줄씩. `PlazaScene.ts`는 전광판 위 `setDefaultCursor('pointer')`를 `'var(--cur-hand)'`로 한 줄만 바꿨다(인라인 `pointer`가 CSS를 덮지 않게). Phaser 캔버스의 기본 인라인 커서는 빈 값이라 CSS 화살표가 보인다.
- **검증:** `tsc --noEmit` 통과, vitest 44파일 569개 통과. 크롬에서 세 페이지 `getComputedStyle(el).cursor` 전수 조사: 버튼·링크 손, 입력칸·textarea text, 비활성 버튼 not-allowed, 나머지 화살표, 평범한 `pointer` 남은 곳 없음. 스크린샷에는 커서가 안 찍혀 PNG 확대본과 계산된 값으로 확인. 맵 클릭 이동은 포인터 좌표를 쓰므로 커서 그림과 무관.
- **남은 이슈:** 모바일 터치는 해당 없음. 사파리·파이어폭스에서 image-set 커서는 직접 못 봤다(미지원 시 1x 대체). 화살표 속이 얇아 거의 앰버로 보임.

## (2026-12-10) R18 지하 승강장 제작
- **완료:** `subway_platform` 템플릿 제작과 서울 307개 역 노출. 마젠타 키 노선색 재색칠(클라이언트, 색별 캐시, 밝은 노선은 바닥 표시 어둡게). 안내판 1개·벤치 6개(모두 앉기·BFS 도달)·자판기·쓰레기통·EXIT. 역 이름판(R17 알약), 실내 연출, 별칭 검색. 옛 역삼 손 데이터 제거(역삼은 `stn-yeoksam`). PixelLab 0회.
- **변경 파일:** `tools/build_subway_platform.py`(결정적), `tools/build_regions.py`, `server/app/regions/{__init__.py,regions.json}`, `server/app/api/places.py`, 서버 테스트 4개, 클라이언트 `assets/manifest.ts`, `game/{mapFeatures,placeSign,placeSignDraw,placeSignView,subwaySign,subwayTint,weatherFx,todFx}.ts`, `scenes/PlazaScene.ts`, `net/places.ts`, `ui/placeSearch.ts`, 테스트, 에셋 3종.
- **검증:** pytest 634·ruff·tsc·vitest 569(44파일)·`build_regions --check`·`build_stations --check`·도구 두 번 실행 결과 동일. 브라우저(데모 8089/vite 5182): 역삼·동작(4/9)·신논현(9)·사당·동대문역사문화공원(최악 이름)·남영(번호 없음) 데스크톱, 남영 375px, 벤치 6개 전부 앉기, 밤, 굵은 비 제보에서 역 안 비 0, 구↔역 전환, 선택창 307개 스크롤·검색(DDP·총신대입구 0.6ms 이하).
- **고친 것:** 구에서 역으로 갈 때 날리던 비 입자가 남을 수 있어 `setIndoor(true)` 시 숨김.
- **남은 이슈:** (1) `/api/places` 약 110KB, gzip 없음. (2) 출입구 번호는 자리표시 '1'. (3) 안내판 48px(지시 '약 2칸'보다 넓음)·최대 3줄. (4) 서울지방병무청·4호선·9호선 일부와 375px 전부는 직접 못 봄(위 표본으로 갈음). (5) T53 파일은 건드리지 않음.

## (2026-12-10) T55 모바일 겹침
- **완료:** 모바일(<960px) HUD 버튼(꾸미기·음악·장소·건의함)이 이름판을 가리던 문제 해결(ADR-130). 가로 줄 → 왼쪽 세로 줄·L자(꾸미기 6,6 / 음악 6,52 / 장소 6,98 / 건의함 52,52). CSS 3파일의 모바일 미디어 블록만 수정, 데스크톱 불변, 터치 44px 유지.
- **원인 파악:** 모바일은 카메라가 맵 전체를 폭에 맞춰 줌(스크롤·캐릭터 추적 없음)해서 이름판이 폭에 비례해 줄지만 버튼은 고정 px라 겹쳤다. 승강장 이름판(244x50)은 375px에서 x 89~280이라 가로 줄(6~200)에 통째로 가림. 전광판은 월드 좌표 4px 간격이라 겹침 없음.
- **변경 파일:** `client/src/ui/music.css`, `placeButton.css`, `feedbackButton.css`, 신규 `client/src/ui/hudOverlap.test.ts`(맵 json의 슬롯·전광판과 CSS 버튼 위치로 360/375/414/812x375/959 겹침·44px·채팅 미리보기 간격 검증 13개), docs.
- **검증:** tsc 통과, vitest 45파일 586개 통과(신규 13, 옛 위치로 되돌리면 실패 확인). 브라우저(데모 8093/vite 5186, 서버는 종료): 375px 수정 전·후(강남구·동대문구·강서구·역삼·동대문역사문화공원), 360·414·812x375, 데스크톱(강서구·승강장) 확인.
- **공원 이름판:** 강 위에 뜬 듯 보임을 재확인했으나 그림(난간·기둥) 변경이라 보류, 후속 제안.
- **남은 이슈:** (1) 승강장 안내판 일부 가림(위 ADR-130 한계). (2) 모바일에서 버튼 줄이 왼쪽 가장자리 보도를 가림(캐릭터가 그 아래 있으면 버튼에 가림). (3) 공원 이름판 지지 구조.

## (2026-12-10) R19 경기 12시 지하철역 (ADR-124~126)
- **완료:** (1) `tools/build_stations.py`가 서울 307곳 + 경기 12개 시 안 역 117곳 = **424곳**을 만든다(`stations.json`, 환승역 1곳, `region`은 소속 시 `GG_*`). 원본 경기 행 135개 + 주소 오타 `시승시`(신현역) 1행 = 136행. 노선: 안산과천선→4, 수인선→수인분당, 도시철도 7호선→7(번호 37xx→75x), 경강선→경강, 에버라인→용인에버라인(색은 `LINE_STYLES`에 이미 있음). 1·4호선·수인분당선·경강선 이웃 사슬 목록 추가 → 사당 ↔ 남태령 ↔ 선바위 연결(서울 쪽 변경은 남태령 다음 역 1건). 이름 중복이면 도구 실패. (2) `build_regions.py`로 `places`에 424개 모두 `subway_platform` 변형 0(장소 461곳). (3) `GZipMiddleware` 전역(`app/main.py`): `/api/places` 147,955B → 19,607B. WS·정적 파일 영향 없음(테스트). (4) 검색은 코드 변경 없이 시 이름·초성·별칭으로 동작. (5) 기상청 호출량: 새 region 없음(37개 그대로), 역은 `touch_region`으로 소속 시를 깨운다.
- **변경 파일:** `tools/build_stations.py`, `server/app/regions/{stations.json,regions.json}`, `server/app/main.py`, 서버 테스트(`tests/regions/test_stations.py`·`test_regions.py`, `tests/room/test_subway_platform.py`, `tests/api/test_places_list.py`, `tests/test_static.py`), 클라이언트 테스트(`game/subwaySign.test.ts`, `ui/placeSearch.test.ts`), docs(02·03·04·10).
- **검증:** pytest 650(서울·경기 역 샘플·경계·노선 id·gzip 신규)·ruff·tsc·vitest 586(경기 최악 값·검색 신규)·`build_regions --check`·`build_stations --check`. 최악 값: 경기 한글 최장 부천종합운동장 7자·영문 29자, 이름판 12px 두 줄 0곳·한 줄 9곳, 안내판 3줄 2곳. 브라우저(데모 8092/vite 5185, 종료): 수원·판교·선바위·부천종합운동장·전대·에버랜드 화면과 `부천`·`에버랜드`·`선바위`·`판교` 검색.
- **남은 이슈:** (1) 코레일 번호 없는 경기 역이 많아 원에 노선 약칭(번호 없음 116곳). (2) 경강선 성남↔이매 순서는 지식 기반이라 확인 필요. (3) 신안산선·GTX-A 등 원본에 없는 신설 노선 누락 가능. (4) 같은 이름 역 규칙(ADR-125)은 문서만, 코드는 첫 겹침 때. (5) 운영 반영 안 함.


## (2026-12-10) T56 모바일 HUD 띠
- **완료:** 모바일(<960px) HUD 버튼 4개(꾸미기·음악·건의함·장소)를 맵 위가 아니라 캔버스 바로 위 48px 띠에 한 줄로 옮겼다(ADR-130 갱신). 맵은 띠 높이만큼 아래로 내려가고 맵 위에는 버튼이 없다. 데스크톱 불변(캔버스 y=0, 버튼 옛 자리 확인).
- **구현(CSS만):** `style.css` 모바일 블록에 `#main{--hud-h:48px}`, `#stage{margin-top:var(--hud-h);overflow:visible}`, `#stage::before`(갈색 띠 배경, 앰버 줄·검은 아랫선). 버튼은 #stage 기준 `top:-46px`, left 6/56/106/156(꾸미기·음악·건의함·장소). 입장 전 장소 버튼이 숨겨져도 맨 오른쪽이라 빈자리가 어색하지 않다. `#main` 폭 상한은 `(100dvh - 띠) x 1.5`. 띠 오른쪽에는 아무것도 넣지 않았다(장소 이름은 현황판 제목에 이미 있음). Phaser 쪽 코드 변경 없음: 캔버스 크기 불변이고 위치만 이동, 클릭은 실제 눌러서 확인.
- **변경 파일:** `client/src/style.css`, `client/src/ui/{music,placeButton,feedbackButton}.css`, `client/src/ui/hudOverlap.test.ts`(띠 조건으로 재작성: 44px·버튼끼리·띠 안·폭별 캔버스 사각형과 안 겹침).
- **검증:** tsc 통과, vitest 45파일 582개 통과. 브라우저(데모 8094/vite 5187, 종료함): 360·375·414·812x375·959·데스크톱, 강남구·동대문역사문화공원역·역삼 승강장, 입장 전·후, 꾸미기·장소 모달, 클릭 이동(375px 캔버스 y=48 상태에서 (60,275) 클릭 → 캐릭터가 그 자리에 도착). 이름판·안내판·전광판·제보 버튼·튜토리얼 말풍선과 겹침 없음.
- **가로 모드:** 812x375 맵 폭 562 → 490(띠 48px 때문). 옆 빈 공간이 크니 필요하면 후속으로 띠를 왼쪽 세로로 돌릴 수 있다.
- **남은 이슈:** 모바일 ADR-130 '한계'(승강장 기둥 안내판 가림)는 버튼이 맵 밖으로 나가 해소됨.

## (2026-12-10) T57 같이 가기·혼자 안내 띠 (ADR-131 1단계)
- **완료:** (가) 입장 화면(장소 고르기) 맨 위 '같이 가기 ▶ 지금 ○○에 N명 있어요' 큰 앰버 버튼. 누르면 사람이 가장 많은 곳(동률은 가나다순)으로 간다. 0명이면 숨김. (나) 광장에 나 혼자(플레이어, 방 인원 1)이고 다른 장소에 1명 이상 있을 때 '지금 ○○에 N명 있어요 · 가기 ✕' 띠. 누르면 기존 `switchPlace`로 이동, ✕는 이번 접속 동안 그 장소 안내를 다시 안 띄움, 누군가 내 방에 들어오면(`player_joined`) 즉시 사라지고 나가면(`player_left`) 다시 판정.
- **중복 정리:** 1위는 큰 버튼에만 두고 '지금 사람 있는 곳' 작은 줄에서는 뺀다(2~6위). 지금 있는 장소(광장에서 장소 바꾸기로 열 때)는 큰 버튼·작은 줄 모두에서 뺀다. '이어서 들어가기'는 큰 버튼 바로 아래(우선순위 2). 마지막 장소가 1위와 같으면 이어서 버튼을 숨겨 중복을 없앤다.
- **서버 부하:** 서버·API 변경 없음. 기존 `/api/places/summary`(서버 30초 캐시)만 쓰고, 클라이언트는 혼자일 때만 30초 이상 지난 경우에 한 번 요청한다(30초 타이머 + 입·퇴장 이벤트가 같은 결과를 공유).
- **위치:** 데스크톱은 이름판 슬롯(월드 y 0~66) 바로 아래 가운데(`top: zoom*70px`, 960x640에서 x 305~655·y 140~176, HUD 버튼 x≤96·전광판 y≤72·제보 버튼과 겹치지 않음). 모바일은 ADR-130 띠 안 버튼 오른쪽(left 206, 폭 148~163, 2줄·'지금'·'에' 생략, 360px에서도 가장 긴 이름 '동대문역사문화공원역' 잘림 없음).
- **변경 파일:** 신규 `client/src/ui/{togetherModel.ts,togetherModel.test.ts,aloneNudge.ts,aloneNudge.css}`; 수정 `client/src/ui/{placePicker.ts,hudOverlap.test.ts}`, `client/src/scenes/PlazaScene.ts`, `client/src/style.css`.
- **검증:** tsc 통과, vitest 46파일 596개 통과(togetherModel 12개: 내 방 제외·동률·0명·닫음·관람자·응답 없음, hudOverlap에 띠 2개). 브라우저(데모 8095/vite 5188, 종료함): 데스크톱 1440x800·모바일 375·360, 같이 가기 버튼(서초구·부천종합운동장역), 혼자 띠(동대문역사문화공원역 20명), 눌러서 이동, ✕ 후 30초 넘게 재등장 없음, 봇이 내 방에 입장하면 사라지고 퇴장하면 다시 뜸. 서버 정원이 20명이라 99명은 실화면으로 못 만들고 레이아웃은 `99명` 글자 치환으로 확인(폭 349px, 여유).
- **남은 이슈:** (1) 다른 장소 인원은 최대 약 60초 늦을 수 있다(서버 30초 + 클라이언트 30초). (2) 닫은 1위 장소 때문에 띠를 안 띄우면 2위가 있어도 안 띄운다(귀찮게 하지 않기 위한 선택, 필요하면 바꿀 수 있음). (3) 가득 찬 방으로 가면 관람자로 입장한다. 가득 찬 곳은 건너뛸지는 사용자 결정 필요.

## (2026-12-10) T58 비둘기·고양이 (ADR-131 2단계)
- **완료:** 광장 동물 2종(클라이언트 전용, 서버 동기화 없음). 비둘기: 지상(사거리·골목·공원)만 2~4마리, 걷기·쪼기, 캐릭터(누구든)가 약 2.2칸 안이면 푸드덕 날아 화면 밖으로 가서 4~9초 뒤 다른 곳(사람에게서 4칸 이상)에 내려앉음, 밤에는 0마리, 비·눈이면 절반(내림)이 처마·정류장 앞 칸으로 몰리고 피신처가 없는 맵은 모두 떠남. 고양이: 지상 약 50%·승강장 약 70%, 털색 3종(cheese·mackerel·tuxedo), 걷기·앉아서 꼬리·그루밍·웅크려 자기, 사람이 4~7칸 안이면 가끔 쳐다보거나 따라옴(도망 안 감), 클릭·탭하면 하트 말풍선(맵 클릭 이동과 안 겹침: `onPointer`가 먼저 가로챔), 낮에 빈 벤치 위에서 잠(그 벤치 좌석 칸에 누가 서면 내려옴), 비·눈이면 처마·정류장 앞·벤치 앞에서 웅크림, 밤에는 가로등 둘레에서 활동. 승강장은 실내라 날씨·밤 영향 없음, 비둘기 0.
- **마리 수 근거:** 지상 비둘기 2~4(빈 광장 느낌은 없애되 화면 14x14칸에서 번잡하지 않은 상한, 모바일은 최대 3), 고양이 50%(항상 있으면 '살아 있음' 대신 '고정 장식'이 되고 없는 날이 있어야 발견의 재미), 승강장 70%(실내라 비둘기 없이 동물이 하나는 있어야 빈 승강장이 덜 허전). 시드 = 장소 id + KST 3시간 구간(같은 시간대 접속자끼리 구성이 같음).
- **그림:** PixelLab(API 16회, 잔액 897 → 873). 고양이 `cat` 템플릿 4방향 + 템플릿 걷기 + pixminimax 앉기·자기·그루밍, 비둘기 `custom` pro-flash + pixminimax 걷기·쪼기·날기. 코드로 그린 옆모습 후보(`tools/build_animals_code.py`)와 나란히 비교(`tools/third_party/pixellab_animals/compare_code_vs_pixellab.png`)해 PixelLab 채택. 시트 조립·그림자 제거·팔레트 교체는 `tools/build_animals.py`(결정적, 두 번 실행 해시 동일). 확대 시트 `tools/third_party/pixellab_animals/sheet_final_x6.png`.
- **변경 파일:** 신규 `client/src/game/{animals.ts,animals.test.ts,animalsFx.ts}`, `client/public/assets/animals/*.png`(4), `tools/{build_animals.py,build_animals_pixellab.py,build_animals_code.py}`, `tools/third_party/pixellab_animals/`; 수정 `client/src/assets/{manifest.ts,assets.test.ts}`, `client/src/scenes/{BootScene.ts,PlazaScene.ts}`(생성·`syncAnimals`·클릭·update), `client/src/game/todFx.ts`(`targetLight` getter), docs(03·04·06), `client/public/assets/CREDITS.md`.
- **구조:** 규칙(시드·마리 수·도망 거리·날씨/밤·걷기 칸·피신처/가로등/벤치)은 `animals.ts` 순수 함수, 스프라이트·상태 기계는 `animalsFx.ts`. 길찾기(BFS)는 새 행동을 고를 때만(쉬는 시간 0.9~9초). 장소·템플릿 전환 때 `rebuild()`가 스프라이트·하트·트윈을 모두 지우고 다시 만든다(30회 반복 시 자식 수 증가 0). 움직임 줄이기면 쉬는 시간 2.5배·걷기 속도 0.8배.
- **검증:** tsc 통과, vitest 47파일 615개 통과(animals 18개: 시드·승강장 비둘기 0·고양이 비율·날씨/밤·도망 거리·걷기 칸·벤치, 에셋 시트 크기). 브라우저(데모 8096/vite 5189, 종료함): 강남구(사거리)·동대문구(골목)·성동구(공원)·역삼(승강장) 낮·밤, 비(`--seed rain`), 접근 시 비둘기 이륙, 고양이 클릭 하트(플레이어 안 움직임), 벤치 잠·좌석 점유 시 내려옴(시계 가속 시뮬), 데스크톱·375px. 밤에는 비둘기 0, 승강장은 밤 플래그 무시·비둘기 0 확인.
- **남은 이슈:** (1) 브라우저 창이 가려지면 프레임이 1fps 수준으로 떨어져 동물이 매우 느리게 보임(개발 환경 한정, dt 상한 100ms). (2) 날기는 4프레임 중 날개 위·아래가 뚜렷한 2칸 위주라 날갯짓이 단순함. (3) 앉기·그루밍·자기는 왼쪽 옆모습만 있어 오른쪽은 반전, 정면·뒷면 걷기(고양이)는 PixelLab 결과가 다소 뻣뻣함. (4) 밤 승강장 톤·고양이 대비는 눈으로 한 번 더 확인 필요(tuxedo는 어두운 곳에서 작게 보임). (5) 하트 말풍선·그림 크기(비둘기 34x26 칸, 몸 약 16px)는 사용자 눈으로 확인 후 조정 가능.

## (2026-12-10) T59 체감 차이 (ADR-131 3단계)
- **완료:** (1) 서버: `forecast_gap` 60분 집계(`store.record_gap/gap_events`, Redis `gap:events`), BoardSnapshot에 `gap_counts`·`dominant_gap` 추가(필드 추가만, 구버전 호환), `aggregator.dominant_gap_of` 순수 함수(표본 2건·50%·동률은 UNCLEAR, 더 추움 합침+MUCH 강도), 보드 서명에 포함해 바뀌면 브로드캐스트. (2) 패널 '체감 차이' 카드(기상청 체감 + 사람들 문구 + 8칸 막대 + 'N명 중 M명'; 제보 없음 권유·표본 부족·의견 갈림 문구). (3) 광장 연출: 입김(추움, 훨씬이면 크고 잦게)+1px 움츠림·땀방울(더움)·바람 줄무늬(예상 못한 비바람, 승강장 제외). (4) DEV `?gapdemo=` 강제, 데모 서버 `--seed gap-cold|gap-warm|gap-wet`.
- **폴백 판단:** 규칙 정리기(source=rules)는 `is_fallback=False`라 이미 집계에 들어오고 gap도 채운다(기상청 실황과 견주기). 진짜 폴백·safety_flag·UNCLEAR 무드는 기존대로 제외. 따라서 집계 규칙 변경 없음(ADR 추가 없음).
- **변경 파일:** 서버 `app/{aggregator.py,api/reports.py,room/manager.py,store/realtime.py}`, `tests/store/test_store_aggregator.py`; 클라이언트 신규 `src/game/{gapView.ts,gapView.test.ts,gapFx.ts}`, 수정 `index.html`, `src/{style.css,protocol/types.ts,scenes/PlazaScene.ts,ui/{boardPanel.ts,panelModel.ts,panelModel.test.ts,pixelDraw.ts}}`; `tools/demo_server.py`; docs 02·03·04.
- **검증:** pytest 665 통과(gap 22개 추가), ruff 통과, tsc 통과, vitest 48파일 629개 통과(gapView 판정·연출 계획·카드 문구·데모 파싱). 브라우저(데모 8098/vite 5191): 데스크톱·375px에서 최악 값 '예상 못한 비·바람이 있어요 (20명 중 20명)'가 넘침 없이 들어감, 제보 없음·1명(표본 부족)·더움·훨씬 추움 확인, 실제 제보 시드(gap-cold)가 WebSocket 보드로 와서 입김 2단계·움츠림 켜짐, 바람 줄무늬 확인, 모바일 풀 절반(10/6/4).
- **남은 이슈:** (1) 승강장 화면은 실제로 열어 보지 않고 순수 판정(vitest)으로만 확인. (2) 입김·땀 입자 모양은 작은 화면에서 눈으로 세밀히 보지 못함(입자 좌표·수만 확인). (3) '비슷해요'(MATCHES 다수)일 때 연출은 없다. (4) 카드 '명'은 제보 건수(쿨다운이 있어 사실상 사람 수).

## (2026-12-10) T60 제보 쓰임 알림 (ADR-131 4단계 첫 장치)
- **완료:** 내 제보의 단어가 현황판 '많이 나온 말'에 오르면 알리고, 다시 들어오면 지난 제보가 몇 번 올랐는지 요약한다. 서버 변경 없음(제보 응답 `result.keywords`가 서버가 집계에 넣는 값 그대로이고, 현황판 단어도 같은 문자열을 센다. 클라이언트는 NFC·trim·소문자만 맞춰 비교).
- **추적:** 제보 성공(폴백·safety_flag 제외) 시 단어·지역 코드·지역 이름·시각을 localStorage `wc.used.v1`에 저장(7일, 제보 30건·hit 100건 상한, 모든 접근 try/catch, 깨진 값은 빈 상태).
- **판정(`ui/usedModel.ts` 순수 함수, vitest 14개):** 같은 지역·제보 후 60분 안·내 단어가 top keywords에 있으면 센다. 같은 지역·같은 단어는 최근 60분에 이미 셌으면 다시 안 센다(제보 여러 건이어도 한 번). 60분 지나면 내 말이 집계에서 빠지므로 세지 않는다. 다른 사람 제보로 오른 경우도 센다.
- **알림:** `ui/usedToast.ts`(대기열 최대 3, 4.5초, 모달 열려 있으면 닫힐 때까지 대기) + `usedToast.css`. 문구는 "내가 말한 '칼바람'이 강남구 현황판에 올랐어요"(받침별 이/가, 한글 아니면 "'ok' 단어가", 한 번에 여러 단어면 앞 둘을 '·'로 묶음, 인과 표현 없음). 데스크톱은 광장 아래 가운데(채팅 기록 340px·제보 버튼 사이), 모바일(<960px)은 이름판 슬롯 아래 빈 길(top 24%)에 둔다(아래쪽은 채팅 미리보기·제보 버튼으로 가득).
- **재입장 요약:** 첫 입장의 현황판에서 발견한 것은 토스트 대신 모아서 "지난번 제보가 현황판에 N번 올랐어요" 한 번(0이면 안 띄움). 지난 방문에서 토스트로 이미 본 것도 10분이 지나면 다음 입장 요약에 한 번 들어간다(새로고침 직후 중복 방지).
- **패널 ★:** 현황판 '많이 나온 말'에서 내 제보(60분 안, 같은 지역) 단어 옆에 작은 ★(title '내가 말한 단어')를 붙였다.
- **변경 파일:** 신규 `client/src/ui/{usedModel.ts,usedModel.test.ts,usedToast.ts,usedToast.css}`; 수정 `client/{index.html,src/main.ts,src/style.css,src/scenes/PlazaScene.ts,src/ui/{boardPanel.ts,reportModal.ts}}`.
- **검증:** tsc 통과, vitest 49파일 643개 통과(신규 14: 중복·만료·지역 다름·정규화·요약·localStorage 오류). 브라우저(데모 8099/vite 5192, 종료함·뷰포트 해제): 제보 → 결과창 닫은 뒤 토스트, 재입장 요약("100번" 최대치), 패널 ★(10자 단어+횟수 100), 최악 토스트(10자 단어 2개) 데스크톱 1280 폭·375px.
- **남은 이슈:** (1) 클라이언트 전용이라 접속하지 않은 동안 오른 것은 알 수 없다. 재입장 요약은 첫 현황판(60분 창)에서 발견한 것 + 지난 방문에서 본 것만 센다. (2) 채팅 기록 창을 340px보다 넓게 늘리면 데스크톱 토스트와 겹칠 수 있다(CSS가 기본 폭 기준). (3) 모바일 토스트는 제보 버튼 바로 위에 닿을 만큼 빠듯하다(최악 값에서 약 4px 여유). (4) 다른 브라우저·기기 간 기록은 공유되지 않는다.

## (2026-12-10) T61 오늘의 체감 기록 (ADR-131 4단계 나머지)
- **완료:** 정보 패널 '체감 차이' 아래에 '오늘의 체감 기록' 카드. 지역의 오늘(한국 시각 0시~지금) 제보를 시간대(새벽·아침·낮·저녁·밤)별 대표 분위기·대표 단어로 묶어 칩을 → 로 잇는다(예: 아침 칼바람 → 낮 포근 → 저녁 쌀쌀). 지금 시간대가 든 칩은 호박색 테두리+'· 지금', 제보 1건짜리 칩은 흐리게(`faint`). 제보가 없으면 "오늘 첫 제보를 남겨 보세요".
- **API 선택(근거):** 새 경로 `GET /api/diary?region=`. BoardSnapshot 확장은 WS 방송·보드 서명(바뀌면 브로드캐스트)에 들어가 매 제보마다 하루치 SQLite 조회가 방송 경로에 얹히고 모든 클라이언트 페이로드가 커진다. 새 경로는 지역별 45초 메모리 캐시로 SQLite를 지역당 최대 1회/45초만 읽고 방송은 그대로다. 기상청 호출 없음. 역 장소는 저장된 소속 구·시 `region_code`를 쓴다.
- **규칙:** 폴백·`safety_flag`·`UNCLEAR` 무드는 제외(기존 집계 규칙). 시간대 대표 무드=최다(동률 최근), 대표 단어=그 무드를 말한 제보의 최다 단어(저장된 마스킹·필터 통과 키워드 + `is_allowed` 재검사). 바로 이어진 같은 무드만 합친다(빈 시간대를 사이에 두면 따로). 문장은 규칙: 무드 → 짧은 라벨 표(`ui/diaryModel.ts` `MOOD_SHORT`, 4자 이하; 모르는 값은 패널 `MOOD_LABEL`로 대체), 단어가 라벨과 같으면 한 번만.
- **표본 적은 시간대:** 1건이어도 보여 주되 흐리게(칩 `title`에 '아직 적어요'). 빈 시간대는 칩을 안 만든다.
- **클라이언트 갱신:** `PlazaScene.refreshDiary`가 기존 보드 갱신(`applyBoard`)에 얹혀 지역이 바뀌면 즉시, 같은 지역은 30초에 한 번 요청. 장소를 바꾸면 '불러오는 중'으로 리셋 후 갱신. 응답 도착 시 지역이 달라졌으면 버린다. 실패하면 이전 그림 유지(첫 실패는 권유 문구, 10초 뒤 재시도).
- **변경 파일:** 서버 신규 `app/diary.py`·`app/api/diary.py`·`tests/test_diary.py`; 수정 `app/main.py`(라우터)·`app/config.py`(`DIARY_CACHE_SECONDS`)·`app/store/sqlite_repo.py`(`day_reports`). 클라이언트 신규 `src/ui/{diaryModel.ts,diaryModel.test.ts}`; 수정 `index.html`·`src/style.css`·`src/protocol/types.ts`(`DiaryResponse`)·`src/net/api.ts`(`getDiary`)·`src/ui/{boardPanel.ts,panelModel.ts,panelModel.test.ts,pixelDraw.ts}`(섹션 'diary' 리본·달력 아이콘)·`src/scenes/PlazaScene.ts`. 도구 `tools/demo_server.py`(`DEMO_DIARY=full|flow|one`: 지난 시간대 제보를 DB에 넣고 서버 시계를 그 시각 KST로 이동).
- **검증:** pytest 전체 통과(diary 21개: KST 경계·UTC 혼동·합치기·빈 시간대 사이 안 합침·빈 날·UNCLEAR/폴백/safety/다른 지역/어제/미래 제외·45초 캐시·422), tsc 통과, vitest 50파일 통과(diaryModel 7개 추가). ruff는 내 파일 통과(T62 wardrobe 진행 중 파일의 오류는 그쪽). 브라우저(데모 8100/vite 5193, 종료함·뷰포트 해제): 최악 값(5시간대 모두 다른 무드, 가장 긴 라벨 후텁지근·눈·빙판·비바람, 10자 단어, '밤 · 지금') 데스크톱 1440 폭(패널 268px, 칩 2열 줄바꿈)·1100 폭(한 줄)·375px(2열, 줄 끝 → 포함, 넘침 없음), 1건 흐림+지금, 빈 날 권유 문구.
- **남은 이슈:** (1) 제보 직후에도 서버 캐시 45초·클라이언트 30초 때문에 칩 갱신이 최대 약 75초 늦다(제보 응답에서 강제 갱신 안 함). (2) 시간대 대표는 최다 무드 한 개라 같은 시간대 안의 반전은 안 보인다. (3) 자정이 지나면 다음 갱신에 전날 기록이 사라진다(의도). (4) 대표 단어가 없는 그룹은 단어 칸이 빈다. (5) 합치기는 바로 이어진 시간대만이라 '아침 칼바람 → (낮 없음) → 저녁 칼바람'은 칩 두 개로 나온다.

## (2026-12-10) T63 버스 바퀴 불빛·구 맵 벤치 정리 (ADR-132~134)
- **완료:** (1) 밤에 2층 빨간 버스 바퀴(회청색 허브)가 창문 불빛으로 켜지던 문제 수정(`vehicleLights.ts`: `bus_red2` maxY 38->33, 미등 y41->31). 다른 차량은 점검해 문제 없음. (2) `station_cross` 6개 변형에서 화분 나무·가로수 제거. (3) 벤치를 도심형 쇠 벤치 `bench_metal`(PixelLab)로 교체하고 위 보도 뒤쪽 x8~11·x18~21(밑동 y5)로 재배치(신호등과 3칸 이상). 골목·공원·승강장 벤치는 나무 그대로. 맵은 `tools/gen_placeholder_assets.py` 재생성(결정적).
- **PixelLab:** 호출 2회(후보 2장), 잔액 853 -> 843. 채택 = 타공판 좌판 후보, 후처리 없음.
- **변경 파일:** `client/src/game/{vehicleLights.ts,vehicleLights.test.ts,vehicleLightsAssets.test.ts(신규),sit.ts,sit.test.ts,animals.ts,animals.test.ts}`, `client/src/assets/{manifest.ts,assets.test.ts}`, `client/tsconfig.json`(새 노드 테스트 제외), `client/public/assets/{decor/bench_metal.png(신규),maps/gangnam_plaza.json,maps/station_cross_v1~5.json,CREDITS.md}`, `server/app/room/tilemap.py`(SEAT_DECOR), `server/tests/room/test_map_variants.py`, `tools/{gen_placeholder_assets.py,map_variants.py,build_pixellab_tiles.py,build_bench_metal_pixellab.py(신규)}`, `tools/third_party/pixellab_city/{bench_metal.png,bench_metal_candidates/}`, docs 03·04·06·10.
- **검증:** pytest 708 통과·ruff 통과, tsc 통과, vitest 51파일 678개 통과, `build_regions.py --check` OK, 맵 생성기 두 번 실행 결과 동일. 브라우저(데모 8102/vite 5195, 종료함·뷰포트 해제): 강남구(v0) 낮·밤, 종로구(v1) 밤, 영등포구(v4) 밤, 375px 종로구. 벤치 클릭 -> 걸어가 앉기 확인, 밤 2층 버스 바퀴 안 켜짐 확인.
- **남은 이슈:** (1) 개발 환경에서 프레임이 1fps라 버스는 `traffic.update`를 직접 돌려 띄웠다. (2) 벤치가 외벽 발밑 띠에 바로 붙는다(뒤쪽 배치). 가운데 쪽을 원하면 좌표만 바꾸면 된다. (3) 변형 1·3(`grove`)은 소품이 base와 같아졌다.

## (2026-12-10) T64 이동 되돌아감 (ADR-135~137)
- **원인:** 서버가 이동 메시지의 *도착 간격*이 100ms 미만이면 거부했다. 지연·지터로 메시지가 뭉쳐 도착하면 정상 이동이 거부되고, 뒤이어 보낸 이동도 서버 위치와 2칸 떨어져 연쇄 거부되며, 클라이언트는 거부마다 서버 위치로 순간이동했다(시퀀스 없이 뒤늦은 거부도 그대로 적용). 충돌 불일치·rAF 큰 dt·welcome 덮어쓰기·동물 연출은 원인이 아님(ADR-135).
- **수정:** (1) 서버 이동 속도 제한을 평균 속도(GCRA, 몰림 500ms 허용)로 변경. (2) `move_rejected.epoch`/`move.epoch`: 거부 뒤 옛 epoch 이동은 서버가 버리고 클라이언트는 옛 거부를 무시(`game/moveSync.ts`). (3) 거부 보정은 3칸 이하면 걷는 트윈. (4) DEV 지연 옵션 `DEMO_LAG_MS`/`DEMO_JITTER_MS`와 프로브 `tools/move_lag_probe.mjs`.
- **변경 파일:** `server/app/room/{manager,ws,hub}.py`, `server/app/config.py`, `server/tests/room/test_ws.py`; `client/src/game/{moveSync.ts,moveSync.test.ts}`, `client/src/protocol/messages.ts`, `client/src/scenes/PlazaScene.ts`; `tools/{demo_server.py,move_lag_probe.mjs}`; docs 02·03·04.
- **검증:** pytest 711 통과·ruff 통과, tsc 통과, vitest 52파일 684개 통과(MoveSync 6개), pytest 신규 3개(몰림 허용·평균 초과 거부, 거부 뒤 옛 epoch 이동 폐기, epoch 없는 옛 클라이언트 호환). 같은 지연(한쪽 150±100ms)에서 프로브: 수정 전 이동 120회당 되돌아감 74·73·46회(112·116·77칸), 수정 후 0·0·0회. 더 센 지연(300±250ms)에서도 0회(120·200회 이동).
- **남은 이슈:** (1) 브라우저 패널이 1fps라 화면 이동은 직접 못 봤다(프로브가 클라이언트 규칙을 흉내 냄). 실제 화면은 배포 후 확인 필요. (2) 서버는 시작 때 맵을 읽으므로 맵 JSON을 바꾼 뒤엔 서버 재시작이 필요하다(클라이언트만 새 맵이면 벽 불일치로 거부 가능). (3) 거부가 늦게 도착하면 그동안 걸은 칸만큼은 되돌아간다(서버 권위 유지, 3칸 이하는 걷는 보정).

## (2026-12-10) T65 오피스 지구 16곳 + 내 위치로 (ADR-138·139·140, 미배포·커밋 안 함)

- **완료:** (1) 오피스 지구 16곳(`office-teheran`·`yeouido`·`gwanghwamun`·`euljiro`·`pangyo`·`gasan`·`guro`·`seongsu`·`magok`·`sangam`·`yongsan`·`samseong`·`jamsil`·`seocho`·`yeongtong`·`giheung`)을 `station_cross` 템플릿으로 열었다. 장소 477곳 = 구 25 + 시 12 + 오피스 16 + 역 424(기존 461곳·입장 흐름은 그대로). (2) 장소 고르기: 탭 오피스 지구/지하철역/서울 구/경기 시, 오피스 탭은 그룹 제목, 검색 결과 분류 배지. (3) '내 위치로' 버튼(ADR-139).
- **변경 파일:** `tools/build_regions.py`, `server/app/regions/{__init__.py,regions.json}`, `server/app/api/places.py`, `server/tests/regions/test_regions.py`, `server/tests/api/test_places_list.py`; `client/src/net/places.ts`, `client/src/ui/{placeSearch.ts,placePicker.ts,nearestPlace.ts,nearestPlace.test.ts,placeSearch.test.ts}`, `client/src/game/{placeSign.ts,placeSign.test.ts}`, `client/src/style.css`; 문서 `02-architecture.md`·`04-decisions.md`(ADR-140)·`10-regions.md`·`12-business-districts.md`. 남의 변경(T63·T64)은 건드리지 않았다.
- **검증:** `build_regions.py --check` OK, 서버 `pytest` 713 통과·`ruff` 통과, 클라이언트 `tsc` 통과·`vitest` 53파일 699개 통과. 새 테스트: 16곳·region 유효·상호 금지어·`/api/places` 필드, 검색 순위('판교'·'가산'·초성 'ㅍㄱ'·별칭), 분류 배지, `nearestPlace`(판교 좌표→판교테크노밸리, 서울 시청→광화문·종로, 노원·안산→구·시, 부산→null, 역 제외), 이름판 두 줄·가운뎃점.
- **화면 확인(데모 서버 8104 + 클라이언트 5197, 확인 후 둘 다 종료·뷰포트 에뮬레이션 해제):** 데스크톱·375px에서 오피스 지구 탭·그룹 제목·4개 탭 한 줄(넘침 없음), 가장 긴 이름 '판교테크노밸리'·'가산디지털단지'·'구로디지털단지' 버튼 한 줄과 표지판(두 줄, 슬롯 66 안), 판교테크노밸리 입장, 검색 '판교'(테크노밸리가 역보다 위)·'ㅍㄱ', 재접속 때 저장된 장소(오피스) 복원. 내 위치: 가짜 좌표(판교→같은 곳이라 닫힘, 시청→"가장 가까운 곳: 광화문·종로 (0.6km)" 후 이동·같이 가기 안내), 부산→"가까운 장소가 없어요", 거부·시간 초과·미지원 문구, 진짜 권한 거부(패널 브라우저) 흐름. 가짜 좌표는 JS 덮어쓰기로만 했고 코드에 남기지 않았다.
- **남은 이슈:** (1) 7글자 두 줄 이름은 표지판에 로마자가 빠진다(슬롯 66, 한글 24px 두 줄 + 로마자는 72 필요). 새 맵 P1·P2에서 슬롯을 키우면 복원. (2) 위경도는 대략값(소수 3자리), 실제 사용 후 필요하면 다듬기. (3) 맵은 기존 사거리 그대로라 '판교다운' 분위기는 P1(`modern_cbd`)에서. (4) 기본 탭은 여전히 '서울 구'(판교 사용자는 탭 한 번 더 누름) — 기본 탭을 오피스로 바꿀지는 사용자 결정 필요. (5) 위치는 https에서만 동작(http면 '위치를 쓸 수 없어요' 문구).

## (2026-12-10) T67 `hanok_old_town` 후보 시안 (후보 단계만, 본 제작·게임 연결 없음, 커밋 안 함)

- **완료:** 옛스러운 스타일(광화문·종로) 오피스 지구용 새 템플릿의 후보 3안을 만들었다. 30x20칸·16px·위쪽 외벽 띠 64px·이름판 슬롯(152,0,176,66)·전광판 슬롯(362,2,116,36)·실외 규격은 기존 템플릿과 같다.
  - **A 돌담길형:** 궁궐 돌담(기와 지붕·황토 담 몸·화강암 기단) 위에 문 지붕 2개, 가운데 판석 길, 해태풍 석상 2·청사초롱 가로등 4·소나무 화단 3·돌 벤치 3. 이름판은 **기와 지붕 달린 나무 현판**(갈색 바탕·크림 글씨).
  - **B 한옥 골목형:** 위쪽 띠가 한옥 지붕선(북촌·익선동 느낌), 좁은 판석 길, 옹기·작은 소나무·가로등. 이름판은 비교용으로 **기존 파란 표지판** 그대로(분위기가 어긋나는지 보려는 대조군).
  - **C 혼합형:** 왼쪽은 궁궐 담+문, 오른쪽은 한옥 지붕선, 앞마당이 넓다. 이름판은 **먹빛·금 현판**.
  - 밤: 푸른 어둠 + 초롱 불빛·담장 조명(A·C)·한옥 창 불빛(B·C). 캐릭터 2명(남·여 chibi24 south)을 얹은 낮·밤 장면, 375px 폭 축소본 1장, 비교 시트 2장.
- **PixelLab:** 후보 4회(문 지붕 64x48, 한옥 지붕선 240x48, 청사초롱 가로등 48x48, 해태풍 석상 48x48). 누적 상한 가드 25회(`tools/build_hanok_old_town_pixellab.py`, 추정 비용 합 24회, 실패·재시도 없음; 첫 시도 2건은 스타일 이미지가 캔버스보다 커서 422로 거부되어 비용 0). 잔액 시작 843 → 끝 796(T66이 같은 계정을 동시에 써서 차이에는 그 몫이 섞임). 바닥(박석·판석·자갈)·궁궐 담·산 능선·소나무·돌 벤치·화단·옹기·이름판·전광판은 코드로 그림.
- **변경 파일(모두 새 파일):** `tools/build_hanok_old_town_pixellab.py`, `tools/build_hanok_old_town_candidates.py`, `tools/third_party/pixellab_hanok_old_town/candidates/`(`compare_day.png`·`compare_night.png`, `hanok_{A,B,C}_{day,night}_{1x,2x}.png`, `hanok_{A,B,C}_{day,night}_chars_2x.png`, `mobile_375.png`, `ground_tiles.png`, `sheet_props.png`, `layout.json`, `params.json`, `raw_*`). 공용 문서는 이 항목과 `client/public/assets/CREDITS.md`만 추가. 게임 코드·CLAUDE.md는 건드리지 않음.
- **검증:** `python3 tools/build_hanok_old_town_candidates.py`가 에러 없이 끝나고 결과 PNG 눈으로 확인(낮·밤·캐릭터 크기감·375px). 서버·브라우저는 쓰지 않음.
- **남은 이슈:** (1) 목업의 이름판·전광판 한글은 시스템 고딕으로 임시 렌더(실제는 갈무리11, ADR-119). 현판은 글자 폭 24px 기준 한글 3글자는 여유, 7글자 두 줄 이름은 본 제작에서 현판 높이 48 안에 맞춰야 함. (2) 문 지붕이 36px 높이라 64px 띠에서 작다. 본 제작에서 더 크게 재생성할지 결정. (3) B의 오른쪽 한옥 지붕선은 왼쪽을 좌우 반전한 것(본 제작에서 한 장 더 생성 권장). (4) 밤 담장 조명이 이름판 위에도 번진다. 본 제작에서 판 영역은 마스크. (5) 사용자가 A·B·C 중 고르기(이름판 종류 포함) → 다음 세션 본 제작. 을지로 스타일(궁궐 vs 레트로 골목)도 후보를 본 뒤 묻는다(ADR-138 말미).

## (2026-12-10) T66 `modern_cbd` 후보 시안 (후보 단계만, 본 제작·게임 연결 없음, 커밋 안 함)

- **완료:** 세련된 도심(판교·강남·여의도·가산·구로) 오피스 지구용 새 템플릿의 후보 3안. 30x20칸·16px, 위쪽 외벽 띠 y0~79(5행), 이름판 슬롯(152,0,176,66)·전광판 슬롯(362,2,116x36), 바닥은 y80부터, 실외. 금속 벤치는 T63의 `bench_metal` 재사용. 안마다 낮·밤 × (1x 480x320, 2x 960x640), 캐릭터 2명(남·여)을 얹어 크기감 확인.
  - **A 판교형:** 낮은 유리 사옥(PixelLab 캠퍼스 건물 + 코드 옆 건물 2) + 넓은 목재 데크(화강석 테두리), 차도 없음. 조형물·키오스크·공공자전거·벤치 3·화단 4.
  - **B 강남·여의도형:** 초고층 5동(PixelLab 대표 1 + 코드 커튼월 3) + 위쪽 차도(택시·버스) + 넓은 화강석 광장. 가운데 조형물, 정사각 화단 2, 벤치 2. 밤 창문 불빛 밀도가 가장 높다('야근').
  - **C 가산·구로형:** 지식산업센터 박스형 4동(코드: 프리캐스트 패널·띠창·파란 포인트 띠·화물 셔터·계단탑) + 파란 포인트 띠 포장 + 셔틀 정류장(기존 `bus_stop_wide` 재사용). 조형물은 코드로 그린 큐브.
  - 밤: 창문 불이 칸 단위로 켜지고(코드가 창 칸 목록을 따로 기록 — 게임 쪽 T46 방식의 창 불빛 표와 같은 접근) 가로등 번짐. 바닥·화단·데크·자전거·키오스크는 모두 코드. 375px 폭 축소본 1장(`mobile_375.png`, 3안 낮·밤), 비교 시트 `compare_day.png`·`compare_night.png`.
- **PixelLab:** 후보 3회(외벽 240x80 초고층 1·판교 캠퍼스 1, 조형물 48x64 1), 누적 상한 가드 25회(`tools/build_modern_cbd_pixellab.py`, 호출별 추정 비용 외벽 9·소품 5, 실패 포함 합이 25를 넘게 되면 호출 전에 중단; 현재 합 23). 잔액 시작 843 → 끝 796(차이 47은 같은 계정을 쓰는 T67 사용분이 섞임; 이 작업 몫은 외벽 9+9·조형물 5 = 23으로 본다). 키는 출력하지 않음.
- **변경 파일(모두 새 파일):** `tools/build_modern_cbd_pixellab.py`, `tools/build_modern_cbd_candidates.py`, `tools/third_party/pixellab_modern_cbd/candidates/`(원본 raw 3장, 안별 낮·밤 PNG 12장, `compare_day.png`·`compare_night.png`·`mobile_375.png`, `layout_{a,b,c}.json`, `params.json`). 게임 코드·CLAUDE.md 무변경. 문서는 이 항목과 `CREDITS.md`만 추가.
- **검증:** `python3 tools/build_modern_cbd_candidates.py`가 에러 없이 끝나고(약 3초, 재실행 바이트 동일 목적의 결정적 그리기) 결과 PNG를 눈으로 확인(낮·밤·캐릭터 크기감·375px). 서버·브라우저·테스트 스위트는 쓰지 않음.
- **남은 이슈:** (1) 이름판·전광판은 자리 표시(영문 3x5 글자)이고 외벽 건물 일부를 가린다(PixelLab 대표 건물이 이름판 뒤로 가리는 안 A·C 포함). (2) 본 제작 때는 탑·건물을 더 PixelLab으로 뽑을지(약 10회/장) 코드 커튼월로 갈지 정해야 한다 — 후보에서는 PixelLab 1장 + 코드가 이어 보였다. (3) 위쪽 차도(B)는 게임에서 `traffic.ts` 연동이 필요하다(본 제작에서 결정). (4) 안 선택은 사용자 몫이다.

## (2026-12-11) T68 `hanok_old_town` 본 제작 + 광화문·종로 교체 (ADR-141~143, 미배포·커밋 안 함)

- **완료:** 옛스러운 템플릿 `hanok_old_town` 3변형(0 돌담길·나무 현판 / 1 한옥 골목·나무 현판 / 2 혼합·먹빛 금 현판)을 본 제작하고 게임에 연결했다. `office-gwanghwamun`은 변형0으로 교체, 을지로는 `station_cross` 유지(미정). 변형1·2는 장소 배정 없이 DEV `?p=`+데모(`DEMO_PLACE_MAP`)로 확인.
  - T67 남은 이슈 해결: 문 지붕 64px 띠에 맞게 크게 재생성, B/C 오른쪽 한옥 지붕선 별도 생성(좌우 반전 재사용 제거), 밤 담장 불빛이 이름판에 번지는 것을 구운 불빛에서 슬롯을 마스크해 차단, 소나무를 PixelLab으로 교체, 이름판은 실제 갈무리11 + `placeSign` 현판 2종.
  - 서버: `SEAT_DECOR`에 `bench_stone`, 맵 3개 로드, 장소 표 갱신(`build_regions.py --check` OK). 클라이언트: 계열 `hanok`, 변형별 외벽·불빛·바닥 그림, 청사초롱 밤 불빛, 돌 벤치 앉기, 비둘기(바닥)·고양이(벤치·담 밑), 날씨 연출 켬(실외, ADR-120).
- **PixelLab:** 본 제작 4회(문 지붕 96x64, 한옥 지붕선 240x48, 소나무 48x64·48x48), 추정 27 크레딧(본 제작 상한 70회, 누적 상한 100회 가드 `FINAL_CAP/TOTAL_CAP`). 잔액 796 → 772(계정을 T69와 공유해 차이에 T69 사용분이 섞일 수 있음). 키는 출력하지 않음.
- **변경 파일:** 새로 `tools/build_hanok_old_town.py`(결정적, 표준 라이브러리만), `client/src/game/hanokNight.ts`(생성), `server/tests/room/test_hanok_old_town.py`, `client/public/assets/{tiles,decor,maps}/hanok_*`·`bench_stone.png`. 수정 `tools/{build_hanok_old_town_pixellab,map_variants,build_regions,demo_server}.py`, `server/app/{regions/regions.json,room/tilemap.py,room/hub.py}`, `server/tests/regions/test_regions.py`, `client/src/assets/{manifest,assets.test}.ts`, `client/src/game/{sit,animals,animalsFx,buildingLights,todFx,placeSign,placeSignDemo}.ts`(+테스트), `client/src/scenes/PlazaScene.ts`, 문서·CREDITS.
- **검증:** `uv run pytest -q` 734 passed, `ruff check` 통과. 클라이언트 `tsc --noEmit` 깨끗, `vitest` 709 passed(결정적 출력·맵 규칙·스폰→벤치 BFS·벽 통과 불가·현판 최악 값). `build_regions.py --check` OK. 빌더 2회 실행 해시 동일(테스트). 화면(데모 8107·Vite 5200): 광화문·종로 낮·밤·비, 변형1(낮)·변형2(밤, 먹빛 현판+고양이), 돌 벤치 앉기 확인. 현판 글자가 판 안에 들고 밤 불빛이 판을 덮지 않음.
- **남은 이슈:** (1) 375px 폭 화면 확인은 이 환경에서 모바일 에뮬레이션 탭이 로딩에서 멈춰 못 봄(현판 폭 164~176은 테스트로 슬롯 안임을 확인) — 실기기·다른 탭에서 한 번 더 볼 것. (2) 눈 연출 화면은 눈 제보가 시드되지 않아(mock이 NONE) 별도로 못 봄, 비는 확인. (3) 오른쪽 문(cx 404)이 전광판에 일부 가려짐(후보와 같게 둠). (4) 변형1·2는 배정 장소 없음.

## (2026-12-11) T69 `modern_cbd` 본 제작 + 오피스 14곳 교체 (ADR-144~146, 미배포·커밋 안 함)

- **완료:** 세련된 도심 템플릿 `modern_cbd` 3변형(0 A 판교형=판교·마곡·상암·영통·기흥 / 1 B 초고층형=강남·여의도·삼성·잠실·용산·서초 / 2 C 지식산업센터형=가산·구로·성수). 광화문·종로(T68)와 을지로(station_cross)는 건드리지 않음. 과제서는 13곳이라 했으나 실제 14곳.
  - 빌더 `tools/build_modern_cbd.py`(결정적): 화강암 타일 18종, 외벽 480x64, 바닥 덮개 480x256, 소품 10종, 맵 3개, `cbdWindows.ts`(야근 창 표).
  - T66 남은 이슈: 임시 영문 간판 -> 실제 이름판(한글+로마자, 긴 이름은 두 줄·로마자 생략), A·C에서 간판이 건물을 가리던 배치 조정(A는 가운데 낮은 유리건물), B 위쪽 도로를 실제 차량 흐름에 연결(버스+택시 `taxi_every`, 걷기 불가).
  - 클라이언트: 계열 `cbd`, 같은 계열 변형 전환 시 도로·차량 재구성, 밤 창 불빛(야근, 확률 높음), 가로등, 비둘기·고양이(화단 아래).
- **PixelLab:** 추가 호출 0회(후보 원본 재사용, 누적 약 23회). 누적 가드 CAP=100으로 상향. 잔액 작업 중 읽은 값 772(시작값은 세션 중 못 읽음).
- **변경 파일:** tools/build_modern_cbd.py, map_variants.py, build_regions.py(OFFICE_CBD), build_modern_cbd_pixellab.py(CAP), regions.json, manifest.ts, mapFeatures.ts, traffic.ts, buildingLights.ts, todFx.ts, PlazaScene.ts, animals.ts, animalsFx.ts, hub.py(주석), 테스트(test_modern_cbd.py 등), 생성 에셋.
- **검증:** 서버 pytest 750 passed, ruff 통과. 클라이언트 tsc 깨끗, vitest 전부 통과. `build_regions.py --check` OK. 빌더 두 번 실행 동일. 화면: A 낮·밤, B 낮·밤·버스 흐름·비, C 낮·비, 375px 확인.
- **남은 이슈:** (1) 밤 야근 창 불빛이 A는 작아 눈에 잘 안 띔, B가 가장 뚜렷. (2) B 도로는 신호·횡단보도·택시 승강장 없이 흐르기만 함. (3) 벤치 앉기는 서버/클라 테스트(BFS)로만 확인, 화면 직접 앉기는 못 함. (4) 성수·광화문 등 T68 변경과 regions.json diff가 섞여 있음.

## (2026-12-11) T70 을지로 `alley_market` 변형 3 — 레트로 골목 (ADR-147~149, 미배포·커밋 안 함)

- **완료:** 오피스 지구 을지로(`office-euljiro`)를 `alley_market` 새 변형 3으로 교체. 위쪽 외벽 띠(인쇄소·공구상가·조명가게·노가리 선술집: 셔터·타일·실외기·전선·세로 간판·세로 네온), 포장마차 테이블 세트 2개(앉기 8칸), 맥주 박스 더미, 밤 구운 불빛 + 테이블 백열등. 기존 골목 12곳은 변형 0~2 그대로.
- **PixelLab:** 4회 호출(외벽 160x48 3장 + 소품 48x32 1장), 추정 23회(상한 40 가드). 잔액 시작 772 -> 끝 749. 게임에는 공구상가·조명가게 외벽 2장만 사용(인쇄소 외벽은 윗단만 어두워 코드로 대체, 테이블 그림은 품질 미달로 코드로 그림). 키는 출력하지 않음.
- **변경 파일:** 새로 `tools/build_euljiro.py`, `tools/build_euljiro_pixellab.py`, `tools/third_party/pixellab_euljiro/`, `client/src/game/eulNight.ts`(생성), `client/public/assets/{decor/alley_row_v3,alley_glow_v3,eul_table,eul_crates}.png`, `maps/alley_market_v3.json`. 수정 `tools/{map_variants,build_alley_market,build_regions}.py`, `server/app/{regions/regions.json,room/tilemap.py}`, `server/tests/{regions/test_regions,room/test_alley_market,room/test_hanok_old_town}.py`, `client/src/{assets/manifest.ts,assets/assets.test.ts,game/sit.ts,game/sit.test.ts,game/buildingLights.ts,game/buildingLights.test.ts,scenes/PlazaScene.ts}`, 문서(02·04·06·10·12, CREDITS).
- **검증:** `uv run pytest -q` 756 passed, `ruff check` 통과. 클라이언트 `tsc --noEmit` 깨끗, `vitest` 724 passed(을지로 결정적 출력·맵 연결·앉기 칸·구운 불빛 키·BFS). `build_regions.py --check` OK. 화면(데모 8109·Vite 5202): 을지로 낮·밤(`?tod=night`)·비·앉기(포장마차 의자 착석 확인)·375px, 기존 골목(마포구) 그대로.
- **남은 이슈:** (1) 브라우저 패널이 1fps라 걷기·앉는 모션은 정지 화면으로만 확인. (2) 밤 네온은 전광판이 가린 영역에는 번짐이 없다. (3) 고양이 벤치 자리 규칙에 `eul_table`은 넣지 않음. (4) 이름판 뒤 가운데 상가 두 채는 거의 가려져 간판만 읽힌다.

## (2026-12-11) T71 장소 고르기 창 (?) 안내 (ADR-150, 미배포·커밋 안 함)

- **완료:** 장소 고르기 창 제목 줄에 도트 (?) 버튼(32x32, `aria-label="장소 안내"`, ✕ 왼쪽)을 두고, 누르면 도트 안내 창 '장소 안내'가 장소 고르기 창 위에 뜬다. 여섯 줄(오피스 지구·지하철역·서울 구 · 경기 시·날씨는 구·시 공유·채팅은 장소별·내 위치로)에 8x8 도트 아이콘(빌딩·지하철·집·구름·말풍선·위치 핀)을 코드로 그렸다(이모지·PixelLab 없음). 닫기 = ✕·Esc·바깥 클릭, 열면 안으로 포커스, 닫으면 (?) 버튼으로 복귀. Esc는 안내 창만 닫는다. 안내 창이 열린 동안 뒤 창은 `inert`.
- **변경 파일:** 새로 `client/src/ui/placeHelpModel.ts`(문구·열기/닫기 규칙, DOM 없음)·`placeHelpModel.test.ts`·`placeHelpIcons.ts`·`placeHelp.ts`. 수정 `placePicker.ts`(버튼·Esc 순서), `pixelDraw.ts`(`bitmapCanvas` 내보내기), `style.css`(`.place-help`·`.m-help`·`.help-*`). /about·서버 무변경.
- **검증:** `tsc --noEmit` 깨끗, `vitest` 731 passed(새 9개: 열기/닫기·Esc·Tab 가둠·포커스 복귀·문구가 실제 탭/버튼 이름과 같은지). 화면: 데스크톱·375px, 입장 전(✕ 없음)·입장 후('장소 바꾸기', ✕ 있음) 모두 확인, 안내 창 높이 488px로 667px 화면 안에 들어가 안쪽 스크롤 불필요(넘치면 `overflow-y:auto`). 브라우저에서 Esc→안내 창만 닫힘, 다시 Esc→장소 고르기 창 닫힘, 포커스는 (?)로 복귀, ✕·바깥 클릭도 확인.
- **남은 이슈:** (1) 클라이언트 테스트가 node 환경(jsdom 없음)이라 DOM 동작은 모델(주입형 `HelpIO`)로만 고정했고 실제 포커스·inert는 브라우저로 눈 확인. (2) 예시 '강남'은 고정 문구.

## (2026-12-11) T72 사무실 맵 `office_floor` 후보 시안 3안 (ADR-151, 미배포·커밋 안 함, 사용자 선택 대기)

- **완료:** 새 실내 템플릿 `office_floor`의 후보 3안(A 밝은 IT 오픈오피스 22칸 / B 전통 대기업 칸막이 20칸 / C 야근 개발팀 짙은 톤 18칸). 각 안 30x20 목업 낮·밤 + 앉는 칸을 채운 그림 + 칸·창·슬롯 표시 그림 + `layout_*.json`(창 사각형 좌표·앉는 칸 목록·막힌 칸·스폰). 비교 한 장 `compare_all.png`.
- **PixelLab:** 창밖 풍경 2장(240x80) 2회×9 = 18 크레딧(상한 CAP=25 가드). 잔액 시작 749 → 종료 731. 나머지는 코드로 그림.
- **변경 파일:** 새로 `tools/build_office_floor_pixellab.py`, `tools/build_office_floor_candidates.py`, `tools/third_party/pixellab_office_floor/candidates/`(원본 2장·params.json), `tools/third_party/office_floor_candidates/`(결과물·README.md). 게임 코드·에셋 변경 없음.
- **검증:** 빌더가 실행 때 검사한다 — 스폰 후보 4칸 이상 통과, 모든 앉는 칸을 BFS로 도달 가능, 앉는 칸 15 이상, 가구가 이름판·전광판 슬롯을 침범하지 않음. 빌더 2회 실행 결과 해시 동일. 화면 직접 확인은 목업 PNG만.
- **남은 이슈:** 앉은 그림이 정면뿐이라 모니터 뒷면이 보임(북향 앉은 그림은 추가 PixelLab 비용), 이름판이 창 일부를 가림(B 제외), 선택 후 T74에서 본 제작(정장 강제 반영, 밤 창 연출 좌표는 `window_rects_px` 사용).

## (2026-12-11) T73 초대 방 서버 (ADR-151·152, 미배포·커밋 안 함)

- **완료:** `POST /api/invite`(지역 place + 1·3·12시간 → 토큰·`host_key`·만료), WS `join` 의 `invite`/`host_key` 입장(거절 코드 `invite_not_found|expired|closed|kicked|full`), 정원 15·관전 없음, 만료 5분 전 `invite_expiring`·만료 시 `invite_closed` 후 방·대화 메모리 폐기, 방장 `kick`(세션 재입장 차단)·`close_room`, 방장 이탈 후 방 유지(host_key 로 복귀 시 권한 회복), 입장·옷 변경 때 서버가 정장 덮어쓰기(`wardrobe.OFFICE_SUIT`), 생성 제한(세션 3/h·IP 10/h·동시 50방), 공개 목록·인원 통계 비노출, 로그 위생(대화·토큰 없음 + uvicorn 접근 로그 `invite=` 값 삭제 필터).
- **변경 파일:** 새로 `server/app/invite.py`, `server/app/api/invite.py`, `server/tests/room/test_invite.py`. 수정 `server/app/{main,config}.py`, `server/app/room/{hub,manager,ws,wardrobe}.py`, `docs/02-architecture.md`(§5.3.2 메시지 규격), `docs/04-decisions.md`(ADR-152), 이 문서.
- **검증:** `uv run pytest -q` 802 passed(새 46개), `ruff check .` 통과. 로컬 서버는 띄우지 않음(TestClient 로만 확인).
- **남은 이슈:** (1) `office_floor_v0.json` 이 아직 없어 초대 방은 강남 맵으로 대체된다(T74 후 자동 전환, 시작 시 규칙 검사 포함). (2) 여자 정장 상의는 T74가 `top_suit` 에 `f` 를 추가해야 입혀짐(지금은 하의만). (3) 내보내기 차단은 세션 기준이라 새 UUID 로 우회 가능. (4) 서버 재시작 시 열린 방 소멸(배포 시 고지 필요). (5) 클라이언트(T75)는 `docs/02-architecture.md` §5.3.2 규격을 따를 것: 링크 `?invite=` 진입 후 주소창에서 토큰 제거 권장, `host_key` 는 만든 브라우저에만 보관.


## (2026-12-11) T75 초대 방 클라이언트 (ADR-151·152·160, 미배포·커밋 안 함)

- **완료:** (1) 장소 고르기 창 '초대 방 만들기'(지역 3탭·1/3/12시간·링크 복사·429 남은 시간/503/422 문구·'이 방으로 들어가기'). (2) 방장 키 localStorage 토큰별 보관. (3) `/?invite=` 즉시 주소 제거·메모리 보관, 안내 든 닉네임 창, 거절 5종·내보내짐·방 종료 사유 안내 후 공개 광장. (4) 방 안 상단 띠(남은 시간 1초 갱신, `invite_expiring` 경고, 안내 창), 꾸미기·장소 버튼 숨김, alone 안내 차단, 제보는 `report_place_id`. (5) 방장: 캐릭터 탭 → 내보내기 확인, 방 닫기 확인. (6) 정직한 안내 문구(/about 무변경).
- **변경 파일:** 새로 `client/src/ui/{inviteModel,inviteCreate,inviteDialog,inviteHud}.ts`·`inviteModel.test.ts`·`inviteHud.css`·`inviteModal.css`, `client/src/net/inviteEntry.ts`(+test). 수정 `net/{ws,api}.ts`(join 에 invite·host_key, 종료 오류 코드, `postInvite`), `protocol/{messages,types}.ts`, `ui/{placePicker,joinModal}.ts`, `main.ts`, **`scenes/PlazaScene.ts`(작은 단위 여러 곳: 초대 상태·join 옵션·welcome·error/invite_* 처리·내보내기 탭·꾸미기 가드, T74와 같은 파일 동시 수정)**. 서버·`game/`·`tools/` 무변경.
- **검증:** `tsc --noEmit` 깨끗. vitest: 내 파일 모두 통과(새 28개). 전체는 T74 작업 중인 `wardrobeLayers`·`mapFeatures` 테스트 3개가 실패(내 변경과 무관). 화면(로컬 서버 8115·Vite 5208, 시계 가속 서버로): 만들기→링크 복사 화면→방장 입장→다른 탭 손님 입장(방장 키 없음 → 방 닫기 버튼 숨김)→방장이 손님 탭→내보내기 확인→손님에게 '방에서 나왔어요'→같은 링크 재진입 시 '입장할 수 없어요'(내보내짐)→공개 광장 이동, 만료 5분 전 경고(HUD 줄+토스트)→만료 시 '시간이 다 돼서 방이 닫혔어요'→공개 광장, 방장 '방 닫기' 확인→'방장이 방을 닫았어요', 주소창 토큰 제거 확인. 12시간 값(`11:59:xx`)·가장 긴 지역 이름('판교테크노밸리 사무실')을 데스크톱(1280)과 375px 에서 확인, 375px 만들기·결과 창도 확인.
- **남은 이슈:** (1) 새로고침하면 초대 방을 잃는다(토큰 메모리 보관 규칙) — 링크를 다시 눌러야 함. (2) 스크린샷은 가속 시계 서버라 남은 시간 숫자가 서버 시각과 어긋나 보일 수 있음(운영 시계에서는 정상). (3) T74가 같은 시간대에 vite 대상 파일을 계속 바꿔 화면 확인 중 페이지가 여러 번 새로고침됐다(사본 복사본으로 확인). (4) 방 이름 띠가 강남 맵의 이름판을 가렸으나 사무실 맵에서는 창 위에 얹혀 문제없음. (5) 서버 재시작 직후 재접속 때는 '없는 링크' 대신 '서버가 다시 시작됐을 수 있어요' 문구로 바꿔 보여 줌.

## (2026-12-11) T74 사무실 맵·뒷모습 앉기·여자 정장 (ADR-155~157, 미배포·커밋 안 함)

- **완료:** (1) 메인 맵 `office_floor_v0.json` + 타일·decor 전부(`tools/build_office_floor.py`, A안·회색 갈색 바닥). 앉는 칸 22(뒷모습 19·소파 3), 스폰 8, 서버 시작 규칙 검사 통과. (2) 창 영역에만 비·눈·하늘·밤 톤, 밤에는 실내 불빛(`officeWindows.ts`·weatherFx·todFx). (3) 책상·회의 테이블 뒷모습 앉기(코드 합성 `*_sit_n`), 소파는 정면. (4) 여자 정장 `top_suit_f`(분홍 블레이저 남색 재채색). PixelLab 0 사용(잔액 약 731 그대로, 한도 82 미사용).
- **변경 파일:** 새로 `tools/build_office_floor.py`·`build_office_sit_back.py`, `client/src/game/officeWindows.ts`(+test), `server/tests/room/test_office_floor.py`, `client/public/assets/{maps,tiles,decor,characters,wardrobe}` 신규 에셋. 수정 `server/app/room/{tilemap,wardrobe}.py`, `client/src/assets/manifest.ts`, `client/src/game/{mapFeatures,sit,weatherFx,todFx,buildingLights,wardrobe}.ts` 및 테스트, `client/src/scenes/PlazaScene.ts`(T75 와 같은 파일 — 내 수정은 앉기·창 날씨·map 전환 부분).
- **검증:** `uv run pytest` 808 passed, `ruff check` 통과(format 은 기존 파일 다수가 원래 미정리). `tsc --noEmit` 깨끗, vitest 전체 통과. 화면(서버 8114·vite 5207): 낮·밤·비·눈(창에만)·15명 착석·375px 확인. 확인 후 내 서버·봇 종료.
- **남은 이슈:** (1) 375px 에서 T75 초대 HUD 띠가 맵 윗부분을 가린다, 데스크톱에서는 이름판과 겹침(T75 배치). (2) 초대 방 이름판은 `sign` 데이터가 없어 '<지역> 사무실' 구 간판 모양으로 나옴. (3) 눈·비 입자 밀도는 화면으로 한 번 더 보면 좋음(배율 6으로 올린 뒤 재확인 못 함).

## (2026-12-11) T76 /about 다크 모드 + 내용 전면 갱신 (ADR-161, 미배포·커밋 안 함)

- **완료:** (1) `/about`을 다크 하나로(라이트 `prefers-color-scheme` 블록 삭제, `color-scheme: dark`, `theme-color #14171f`). 팔레트는 본 앱 `fc-*` 계열(배경 #14171f·패널 #1b2030·본문 #d6dbe6·앰버 #f0c85a·포인트 #7db8ff), 순흑·순백 없음, 머리 장면 하늘은 어둡게(brightness 0.74). 다이어그램 선·테두리·강조색도 같은 계열로. (2) 내용 갱신: 서울 25구+경기 12시=37지역·장소 477곳(구·시 37·오피스 지구 16·역 424), 지역 단위 날씨 공유 vs 장소별 사람·채팅, 맵 템플릿 8종 표, 내 위치로, 초대 방(유효 1/3/12시간·정원 15·정장·방장·창밖 날씨·대화 비저장·서버 재시작 시 닫힘) 새 섹션 2개와 구성도 시나리오 '초대 방', 사용 방법 8단계(장소 고르기·꾸미기 부위별·겨울 한정 옷·오늘의 체감 기록·체감 차이), 규칙 정리기 예비(ADR-096), 평균 속도 이동 검사(ADR-135·136), 기상청 지역별 수집(ADR-090), 기술 스택·설계 결정(ADR-080·096·120·135·138·139·151 추가, ADR-047 설명 갱신).
- **변경 파일:** `client/about.html`, `client/src/about/{about.css,data.ts,diagram.ts,data.test.ts}`.
- **검증:** `tsc --noEmit` 통과, vitest 57파일 779개 통과(about 금지어 테스트를 `about.html` 본문까지 확장: IP·포트·호스트명·이메일·'집의'·'회사 비밀'). 대비(WCAG): 본문/배경 12.9, 흐린 글/패널 6.3, 링크/패널 7.8, 흰 글/파랑 버튼 5.6 모두 AA 이상. 화면(vite 5210, 서버 종료함): 데스크톱 1280 전체 스크롤·375px 가로 넘침 없음(scrollWidth 375)·'초대 방' 시나리오 전환 확인.
- **남은 이슈:** (1) 맵 템플릿 표의 설명은 사용자 눈높이로 일반화한 문구(구별 배정 표는 싣지 않음). (2) 구성도 블록은 그대로(초대 방도 기존 블록 재사용). (3) 위 변경은 아직 `client/dist`에 빌드되지 않았다(배포 때 빌드 필요).

## (2026-12-11) T77 건의함 비밀글 (ADR-164, 미배포·커밋 안 함)

- **완료:** (1) 서버: `is_secret` 열 + 마이그레이션, 비밀글 가림(목록·상세·댓글), `POST /{id}/unlock`, 비밀글 댓글 권한(`post_password`·관리자), 공감 거절. (2) 클라이언트: 도트 자물쇠 체크 칸(실제 checkbox, 잠김/열림 SVG), 목록 카드 자물쇠+'비밀글이에요', 비밀번호로 열기(이 탭 메모리), 비밀번호 칸 설명 문구, 오류 문구. (3) 문서 `11 §5`·`02` API 표·`04` ADR-164 구현 메모.
- **변경 파일:** `server/app/api/feedback.py`, `server/app/store/feedback_repo.py`, `server/tests/api/test_feedback_api.py`, `client/src/board/{main.ts,api.ts,model.ts,model.test.ts,board.css,lock.ts}`, `docs/{02-architecture,03-progress,04-decisions,11-feedback-board}.md`.
- **검증:** `uv run pytest -q` 817 passed(+9: 비밀 작성·목록/상세/댓글 본문 미포함 문자열 검사·열기 성공/실패/5회 제한·관리자·댓글 권한·공감 거절·수정/삭제·공개 글 그대로·옛 DB 마이그레이션), `ruff check` 통과, `tsc --noEmit` 깨끗, vitest 779 통과. 화면(서버 8117·vite 5211, 임시 SQLite): 데스크톱·375px 에서 체크 칸 켜짐/꺼짐, 비밀글 쓰기(제목 40자·닉네임 10자·본문 270자) → 목록 자물쇠 → 틀린 비밀번호 안내 → 열림 → 댓글 작성, 가로 넘침 없음. 관리자는 curl 로 확인(임시 토큰, 출력 안 함). 확인 후 서버 종료.
- **남은 이슈:** (1) 관리자 화면(브라우저)은 키 노출을 피하려 눈으로 보지 않음(서버 테스트로 대체). (2) 비밀글 댓글 수정·삭제는 댓글 자체 비밀번호만 확인한다(댓글을 쓴 사람이 글 주인 또는 관리자이므로 열람 권한과 일치). (3) 쓴 사람이 비밀번호를 잊으면 관리자만 볼 수 있음. (4) 위 변경은 `client/dist`에 빌드되지 않았다(배포 때 빌드 필요).


## (2026-12-14) T78 지역 날씨 공유 카드 '카드로 보내기' (ADR-165 D, ADR-166, 미배포·커밋 안 함)

- **완료:** (1) 맵 위 버튼 줄에 '카드' 버튼(건의함 아래, 휴대폰은 HUD 띠 5번째). 입장 전 숨김·초대 방 숨김. (2) 누르면 광장 캔버스를 찍어 아래에 도트 날씨 띠를 붙인 960x986 PNG 를 브라우저에서 만들고 미리보기 창을 연다(서버 변경 없음). (3) 창: Web Share 파일 공유가 되면 '보내기', 항상 '이미지 저장'·'링크 복사'(`<origin>/?p=<장소 id>`). (4) 띠 문구·링크·파일 이름·글자 맞춤은 `shareCardModel.ts`(vitest 14개). (5) 휴대폰 띠가 한 칸 줄어 혼자일 때 안내 띠 시작을 256px로 밀고 '있어요'를 모바일에서 숨김.
- **변경 파일:** 새로 `client/src/ui/{shareCard.ts,shareCard.css,shareCardModel.ts,shareCardModel.test.ts}`. 수정 `client/src/scenes/PlazaScene.ts`(버튼·`openCard`), `ui/aloneNudge.{css,ts}`, `ui/hudOverlap.test.ts`, `docs/04-decisions.md`(ADR-166).
- **검증:** `tsc --noEmit` 깨끗, vitest 58파일 793개 통과(기존 779 + 14). 화면(로컬 8118·vite 5212, 끝나고 종료): 데스크톱 1280·375·360px 버튼 위치, 낮·밤 카드, 탭 둘(옆사람·봇이 채팅 중)에서 찍은 카드에 닉네임·말풍선 없음, 동대문역사문화공원역(가장 긴 이름, 10자)+제보 없음 띠, 휴대폰 3배 캔버스 결과 동일 품질, 초대 방에서 버튼 숨김, 링크 복사 값 `http://localhost:5212/?p=stn-dongdaemun-history-culture-park`, Web Share 스텁으로 파일(PNG 85KB)·글 확인.
- **남은 이슈:** (1) 실제 휴대폰 공유 시트(카카오톡 등)는 시뮬레이션 못 함(스텁만) — 배포 뒤 실기기 확인 필요. (2) 전광판은 캔버스라 카드에 들어가지만, DOM 으로 얹는 전광판 라벨(`BillboardLabels`)은 빠진다. (3) 카드는 `client/dist`에 아직 빌드 안 됨. (4) 공유 파일 이름·글 문구는 잠정안. (5) 사용자가 '이 방 링크'가 아닌 공개 장소 링크를 공유하므로 링크를 열면 닉네임 입장 흐름으로 간다.

## (2026-12-14) T79 제보 보상 소품 화풍 시안 (ADR-165 C, 시안만·게임 미반영·커밋 안 함)

- **완료:** 샘플 6종(붕어빵·귤·눈사람·노란 우비·커피·네잎클로버) x 3안(A 기존 날씨 소품 화풍 / B 둥근 파스텔 치비풍 / C 평면 스티커풍). 안마다 한 장(96x64, 3x2)에 6종을 모아 생성해 호출당 5회. 16x16 투명 PNG 로 다듬고 비교 시트(1x·4x, 캐릭터 옆 머리 높이 낮·밤 미리보기)와 README 작성.
- **변경 파일:** 새로 `tools/build_trinkets_pixellab.py`(CAP 25 누적 가드), `tools/build_trinkets_candidates.py`, `tools/third_party/trinkets_candidates/`(`compare_sheet.png`, `README.md`, `a|b|c/*.png`, `raw_*`, `params.json`, `style_ref_a.png`). `client/`·`server/`·`docs/04-decisions.md` 는 건드리지 않음.
- **검증:** PixelLab 잔액 731 → 706(5호출 x 5 = 25, CAP 25 도달). B·C 첫 시도는 그림이 커서 "13px" 로 재요청한 try2 채택. 최종 PNG 는 모두 16x16 알파 0/255. 눈으로 비교 시트 확인.
- **남은 이슈:** (1) 화풍은 사용자가 고른 뒤 본 제작(24종, 약 20회 + 재시도). (2) B 의 붕어빵·우비는 원본이 20px 라 면적 평균 축소를 거쳤다(본 제작에선 "약 12px" 요청 권장). (3) 호출 예산을 다 써서 추가 재생성은 불가(상한 올려야 함).

## (2026-12-14) T81 보상 소품 24종 본 제작 (ADR-165 C-4·C-8, A안, 미배포·커밋 안 함)

- **완료:** A안(기존 날씨 소품풍) 24종 16x16 PNG. 샘플 6종은 T79 `raw_a_try1.png` 재사용, 나머지 18종은 3묶음(호출당 6종, 스타일 이미지 = `raw_a_try1.png`)을 PixelLab Pro Flash 로 생성. 칸 잘라 16x16·알파 0/255·아래 기준선(16행 끝)에 맞춤. 시트(24칸 1x·4x, 낮·밤 캐릭터 옆 2x) 작성.
- **변경 파일:** 새로 `tools/build_trinkets.py`(gen/build, 결정적 빌드), `tools/third_party/trinkets/`(`raw_b0~2_try1.png`, `params.json`, `sheet.png`), `client/public/assets/trinkets/<key>.png` 24장. 수정 `client/public/assets/CREDITS.md`, `docs/06-assets-2d.md`.
- **검증:** PixelLab 잔액 706 → 691(3호출 x 5 = 15, CAP 50 중 15, 재시도 없음). 24장 모두 16x16·알파 {0,255}·아래 끝 16행 확인, 빌드 2회 재실행해도 동일. 눈으로 확인: 24종 서로 구별되고 무게중심 비슷, 글자·브랜드 없음.
- **남은 이슈:** (1) 손난로(빨간 파우치)는 과자 봉지처럼 보일 수 있음 — 마음에 안 들면 묶음 0 재생성(`gen 0 <시드>` 후 params.json `use` 지정). (2) 투명 우산은 흰 우산처럼 보임(식별 가능). (3) 게임 쪽 연결(키 목록·표시)은 T80 범위.

## (2026-12-14) T80 제보 보상 소품·수집첩 서버+화면 (ADR-165 C, ADR-167, 미배포·커밋 안 함)

- **완료:** 서버(카탈로그 24종·가중치·일일/IP 상한·열쇠 해시 저장·내 코드·코드 입력 제한·WS 들고 다니기 소유 확인·초대 방 비움·DB 추가형 테이블). 화면(선물 상자 연출, 꾸미기 창 '수집첩' 탭: 쪽 넘김 24칸·실루엣·n/전체·들고 다니기/내려놓기·내 코드 가림/보기/복사/새 코드 받기·코드 입력, 머리 옆 둥둥 소품, 없는 그림은 코드 임시 도트). C-9(72종 대비 쪽 넘김·하드코딩 제거)·C-10(내 코드) 반영.
- **변경 파일:** 서버 `app/trinkets.py`, `app/api/collection.py`, `app/store/collection_repo.py`(새) · `app/api/reports.py`, `app/config.py`, `app/main.py`, `app/room/{ws,manager,hub}.py`, `app/store/__init__.py` · 테스트 `tests/api/test_collection.py`, `tests/room/test_trinket_ws.py`(새), `tests/room/test_ws.py`. 클라이언트 `game/trinkets.ts`, `net/collection{,Key}.ts`, `ui/collection{Model,View}.ts`, `ui/collection.css`, 테스트 2개(새) · `net/{api,ws}.ts`, `protocol/*`, `scenes/PlazaScene.ts`, `ui/{appearanceModal,reportModal}.ts`, `main.ts`, `net/net.test.ts`. 문서 02·03·04.
- **검증:** `uv run pytest -q` 851 passed, ruff 깨끗. `tsc --noEmit` 깨끗, vitest 816 passed. 화면(로컬 8119·vite 5213, 끝나고 종료; 데스크톱 800x600 창·375px): 제보→상자 흔들림→열기(NEW!)→들고 다니기→다른 탭에서 둥둥 확인→수집첩 탭(실루엣·1/24·쪽 넘김은 fetch 가로채기로 더미 48개 넣어 1/3~3/3 확인)→같은 열쇠로 4번째 제보 문구→내 코드 가림/보기→다른 출처(`[::1]:5213`, 저장소 분리)에서 코드 입력으로 3/24 이어받기→초대 방 입장. 스크린샷(캡처 도구 결과 파일): `~/.claude/projects/<프로젝트>/cb343ef3-5922-48ec-a2e5-392c6d854661/tool-results/mcp-Claude_Browser-blob-1797177663113-kxouty.jpg`(제보 직후), `...blob-1797177884997-lx2xda.jpg`(열린 상자 NEW), `...blob-1797177906147-1674ff.jpg`(4번째 문구), `...blob-1797177759930-cxrtwz.jpg`(머리 옆 소품), `...blob-1797177899914-1rxv4v.jpg`(다른 탭에서 보임), `...blob-1797177744981-1u0s4e.jpg`(수집첩 1/72·쪽 넘김), `...blob-1797177951583-yl046q.jpg`(375px 수집첩+내 코드).
- **남은 이슈:** (1) 초대 방 화면은 입장까지만 눈으로 확인(내 캐릭터가 안내 문구에 가려 소품 없음은 서버 테스트로 확인). (2) Phaser 쪽 임시 도트 폴백(그림 파일 없을 때)은 화면 미확인, DOM 쪽만 확인(24종 그림이 이미 있어서). (3) 새 코드 받기·복사 버튼은 모델/서버 테스트만, 눈으로는 가림·보기까지. (4) 가장 긴 이름(7자)은 CSS 2줄 고정칸으로 처리, 3줄 넘는 이름은 잘림. (5) 사이드: `tools/` 변경은 다른 세션(T79/T81)의 것. (6) 운영 배포 시 옛 DB에 테이블이 추가형으로 생성됨(별도 마이그레이션 불필요).

## (2026-12-14) T82 보상 소품 +48종·다시 그리기 2종 (ADR-165 C-8·C-9, 미배포·커밋 안 함)

- **완료:** 손난로(복숭아색 하트 팩+김)·투명 우산(하늘빛 반투명+빗방울+손잡이) 다시 그리기(후보 6칸 중 채택), 공통 48종(동물 12·먹거리 12·물건 12·자연·하늘 12) 16x16 PNG, 총 72장. 목록에서 바꾼 항목 없음. 읽기 약한 4칸(music_box·shooting_star·dice·little_ghost)은 재시도 묶음에서 채택. `build_trinkets.py` 가 72종 결정적 재빌드 + 쪽별 시트(`sheet_p1~p3.png`, 1x·4x·한글 이름·낮밤 캐릭터 옆) + `sheet_redraw.png` 작성. 한 줄 설명 표 `catalog_extra.md`.
- **변경 파일:** `tools/build_trinkets.py`, `tools/third_party/trinkets/`(`raw_b3~12_try1.png`, `params.json`, `sheet_p1~p3.png`, `sheet_redraw.png`, `catalog_extra.md`; 옛 `sheet.png` 삭제), `client/public/assets/trinkets/` 새 48장 + 수정 2장(hand_warmer·clear_umbrella), `client/public/assets/CREDITS.md`, `docs/06-assets-2d.md`.
- **검증:** PixelLab 잔액 691 → 641(이번 작업분 10호출 x 5 = 50, CAP 60). 72장 모두 16x16·알파 {0,255}·아래 끝 16행, 빌드 재실행 동일. 눈으로 시트 확인.
- **남은 이슈:** (1) music_box 는 발레리나 오르골이 작아 약간 육각 등불처럼 보일 수 있음, dice 는 빨간 주사위 채택. (2) 서버 `trinkets.py`·수집첩 카탈로그에 48종 키·설명 추가 필요(메인/T80). (3) 일부 시안(kimbap·tteokbokki)은 16x16 에서 모양은 읽히나 재료 구분은 약함.

## (2026-12-14) T83 쪽지 — 남의 흔적 (ADR-165 A, ADR-168, 미배포·커밋 안 함)

- **완료:** 서버(쪽지 DB 5표·서비스·WS note_add/like/report·방송·청소 루프·초대 방 거절·하루 3장 열쇠+IP·12장 밀어내기·24시간 만료·공감 토글·신고 3명+IP 2곳 숨김·돌아온 작성자 알림) + 화면(채팅줄 쪽지 버튼·쓰기 창 40자 카운터·맵 위 접힌 쪽지·♥n 라벨·펼친 쪽지 카드·도장 버튼·신고 2번 눌러 확인·Esc/바깥 닫기).
- **변경 파일:** 서버 `app/config.py`, `app/trinkets.py`, `app/notes.py`(새), `app/store/notes_repo.py`(새), `app/store/__init__.py`, `app/room/{manager,hub,ws}.py`, `app/main.py`, `tests/room/test_notes.py`(새 31개). 클라이언트 `protocol/{types,messages}.ts`, `net/ws.ts`·`net.test.ts`, `game/{notes,notePixels}.ts`·`notes.test.ts`(새), `scenes/{notesLayer.ts(새),PlazaScene.ts}`, `ui/{notePaint,noteView}.ts`·`noteView.css`(새), `ui/chatBar.ts`, `index.html`. 문서 02·03·04.
- **검증:** `uv run pytest -q` 851 → 882 passed, ruff 깨끗. `tsc --noEmit` 깨끗, vitest 816 → 835 passed. 화면(로컬 8120·vite 5214, 끝나고 종료): 40자 쪽지(가장 넓은 값) 쓰기·카드 2줄·도장 토글·다른 탭 실시간 표시·♥ 라벨·돌아온 작성자 "내 쪽지에 1명이 공감했어요"·4번째 쓰기 "오늘 쪽지는 3장을 다 썼어요"·같은 자리 거절·봇 3명(IP 다르게)이 신고해 숨김(DB hidden=1, 화면에서 사라짐)·초대 방에서 버튼 없음·375px 쓰기 창/카드(40자). 375px 에서 쓰기 창 제목 아이콘이 늘어나는 버그를 찾아 고침.
- **남은 이슈:** (1) 초대 방은 입장 화면 확인 + 서버 테스트(버튼은 CSS 숨김). (2) 클라이언트 `canSitAt` 은 벤치만 알아 앉는 자리 판정은 서버 `bad_tile` 에 의존. (3) 데스크톱 펼친 쪽지가 서 있는 캐릭터를 가릴 수 있음(아래쪽 쪽지는 위로 띄움). (4) 휴대폰 40자 입력줄은 한 줄이라 안에서 스크롤됨. (5) `client/dist` 미빌드.
- 2026-12-14 로그 시각: 서버 로그 모든 줄 앞에 `YYYY-MM-DD HH:MM:SS 레벨 로거:` 형식으로 시각을 붙임(`main._setup_log_timestamps`, 테스트 1개). 로컬 8121에서 실제 로그 형식 확인. pytest 883, ruff 통과.

## (2026-12-14) T84 꾸미기 '안경' 4종 (ADR-169-5, ADR-170, 미배포·커밋 안 함)

- **완료:** 새 부위 `face`(탭 '안경', 모자 다음·가방 앞). 안경 4종(둥근·뿔테·선글라스·하트 선글라스)을 `tools/build_glasses.py`로 코드에서 그림(PixelLab 0크레딧, 결정적). 클라이언트(manifest 부위·`WARDROBE_ITEMS`·`LAYER_ASSETS`·`LAYER_ORDER`·`NO_OUTFIT`·protocol `Outfit.face`)·서버(`PARTS`·`WARDROBE_ASSETS`) 일관 반영, 옛 클라이언트·저장값(face 없음)은 null. 레이어 순서 하의→상의→가방→안경→모자. 선글라스만 '오늘 추천'(더움: 체감 25° 이상·제보 HOT 다수).
- **변경 파일:** `tools/build_glasses.py`(새), `client/public/assets/wardrobe/face/*.png`(16개: 4종 x 남·여 x 시트·sit), `client/src/assets/manifest.ts`, `client/src/game/wardrobe.ts`, `client/src/protocol/types.ts`, `server/app/room/wardrobe.py`, 테스트 `client/src/game/wardrobe.test.ts`·`net/outfit.test.ts`·`net/wsOutfit.test.ts`·`ui/lookStack.test.ts`, `server/tests/room/test_glasses_assets.py`(새)·`test_wardrobe.py`·`test_invite.py`·`test_office_floor.py`, 문서 `docs/02-architecture.md`·`06-assets-2d.md`·`09-wardrobe.md`·`04-decisions.md`(ADR-170).
- **검증:** `uv run pytest -q` 898 passed, ruff 깨끗. `tsc --noEmit` 깨끗, vitest 840 passed. 화면(로컬 8122·vite 5216, 끝나고 종료·뷰포트 해제): 꾸미기 창 탭 5개가 데스크톱(탭당 약 68px)·375px(탭당 55px)에서 넘치지 않음, 가장 긴 이름 '하트 선글라스'는 2줄로 칸 안에 들어감(375px에서 창 스크롤은 상의 탭과 같은 동작). 모자 8종 x 안경 4종 x 정면·옆·앉기를 확대 합성 시트로 확인(방한 털모자 귀덮개·산타 털띠는 렌즈 윗줄을 1px 가림, 허용). 실제 게임에서 하트 안경 정면, 방한 털모자+뿔테 정면·왼쪽 걷기·벤치 앉기 확인.
- **남은 이슈:** (1) 검정 머리(남 기본 머리색 일부)에서는 검정 테·선글라스가 머리와 붙어 옆모습이 덜 또렷함. (2) 하트 선글라스는 3x3 렌즈 2개가 맞닿아 분홍 띠처럼 보임(16x32라 한계). (3) 사무실 뒷모습 앉기에서는 안경이 숨겨짐(설계대로). (4) 선글라스 추천은 '맑음' 정보가 없어 더움 조건만 사용.


## (2026-12-14) T85 헤어스타일 7종 후보 (ADR-169-6, 후보만 — 게임 코드·client/public/assets 미변경, 커밋 안 함)

- **완료:** 남 스포츠머리·가르마 머리·곱슬 펌, 여 포니테일·긴 생머리·똥머리·히피펌 후보를 만들었다. 기본 몸(m_0/f_0)의 대기 4방향 + 앉기 5장을 PixelLab `edit-animation-v2` **스타일당 1호출**로 편집하고, 걷기 프레임은 편집한 머리를 프레임별 머리 위치(꼭대기 행·가로 중심)로 옮겨 만들었다(모자 하이브리드와 같은 방식). 머리 구역(위 ~ 스타일별 아래 한계 행)만 바꾸고 얼굴·몸·옷 픽셀은 원본 유지(구역 밖 픽셀은 변형 8종 모두 원본과 바이트 동일, 검증함). 편집 머리카락은 기본 머리 팔레트(남 7·여 7색)의 가장 가까운 색으로 맞췄고, 이마 쪽 잡티(원래 앞머리 그림자였던 갈색·분홍 점)는 맨 이마일 때 지웠다.
- **머리색 8종(PixelLab 0회):** m_0/f_0과 m_k/f_k의 픽셀 차이를 실측했다 — 머리 픽셀 색은 `기본 머리 색 → 변형 색` **일대일 대응**(남 11색·여 7색, 모순 0)이고, 변형 1·3은 머리색 그대로(재킷·바지만 바뀜). 시트 변형 1~7은 머리 외에 **재킷·바지 색도 바뀌어 있다**(옷 고정 색 결정 전의 잔재, 대응표는 머리만 다룸). 대응표는 `hair_color_table.json`(기본 팔레트 색 → 변형 0~7 색), 후보 시트는 몸 변형 k 위에 머리만 얹고 머리카락 픽셀을 `build_character_pixellab.recolor`(VARIANTS 머리 항목)로 칠해 만들었으므로 현재 m_k와 머리 색이 같다(빌드 중 단언으로 검증).
- **앉기·뒷앉기:** `_sit`은 편집한 앉은 프레임으로(구역을 +7행 내림), `_sit_n`은 `build_office_sit_back.sit_back`과 같은 규칙(북쪽 대기 위쪽 21줄을 6줄 내림)을 코드로 적용(0크레딧). 단 `_sit_n`은 21줄만 쓰므로 긴 생머리·꼬리는 어깨 아래가 잘린다(뒷앉기는 의자 등받이에 파묻힌 모습이라 영향 작음).
- **크레딧: 시작 641 → 종료 541, 호출 10회 = 100회(상한 180 이내).** 첫 시도 7호출 70 + 재시도 3호출 30(스포츠머리·가르마 머리·포니테일, 스타일당 최대 1회 지킴). 호출 전후 `GET /v2/balance` 실측(스타일별 `params.json`, 합계 `tools/third_party/hair_candidates/params.json`). 첫 시도 스포츠머리는 일반 짧은 머리와 같았고(앞머리 남음), 가르마는 구분이 약했고, 포니테일 꼬리는 옆으로 뻗어 16칸 창 밖으로 잘렸다 → 문구를 바꿔 재시도, 셋 다 재시도 결과 채택(`use_retry` 표시).
- **변경 파일(새):** `tools/build_hair_pixellab.py`(호출·상한 가드·스타일당 2호출 제한), `tools/build_hair_candidates.py`(조립·확인 시트, 결정적, 재실행 해시 동일), `tools/third_party/hair_candidates/`(`<스타일>/raw*·params.json`, `out/<스타일>/{m|f}_{0..7}.png·_sit·_sit_n`(7x8x3=168장), `out/hair_color_table.json`, `out/build_report.json`, `preview/*.png`, `params.json`). 문서 `docs/03-progress.md`·`docs/09-wardrobe.md`. 게임 코드·`client/public/assets`·서버는 손대지 않음(git status의 client/server 변경은 T84 작업).
- **검증:** 후보 빌드 2회 결과 해시 동일, 구역 밖 픽셀 원본 동일(7스타일 x 8색), 색 대응표 단언 통과. 확인 시트를 눈으로 확인(아래).
- **확인 시트(`tools/third_party/hair_candidates/preview/`):** `style_<스타일>.png`(4방향 x 대기+걷기 6 + 앉기·뒷앉기, 4배) 7장, `compare_all.png`(기본 포함 한 장 비교, 6배), `colors_8.png`(머리색 8종 x 7스타일), `hats_A_as_is.png`·`hats_B_raised.png`·`hats_C_clipped.png`(모자 8종 x 7스타일, 정면·왼쪽), `plaza_2x.png`·`plaza_3x.png`(광장 실제 비율 2·3배, 정면·걷기·앉기).
- **남은 이슈:** (1) **칸 한계:** 캐릭터 칸이 16x32, 머리 꼭대기 3행이라 머리가 위로 솟을 수 있는 건 3px·좌우 2px. 곱슬 펌 +2행(앞), 똥머리 +3행·히피펌 옆 몇 px가 한계에 닿고, 포니테일 꼬리는 옆모습에서 칸 오른쪽 끝에 닿아 20px 잘림(똥머리는 위 8px 잘림 — 걷기 중 머리가 높아질 때). 더 크게 하려면 칸을 키워야 함(게임 변경 큼). (2) **이름표·말풍선 높이:** 머리가 솟는 스타일(곱슬 2·똥머리 3)은 지금처럼 모자만 보정하면 이름표가 머리에 닿는다 → 적용 때 헤어 솟는 높이도 `hatRise`처럼 더해야 함. (3) 첫 시도 7장 중 4장은 PixelLab 편집의 얼굴이 원본과 달랐으나 얼굴은 원본 유지라 무관. (4) 스포츠머리 이마 눈썹 쪽 원본 점 1개가 남음(원본 얼굴의 일부). (5) 남 기본 얼굴은 원래 입이 보라색 점으로 그려져 있다(원본 그대로).

## (2026-12-14) T86 헤어스타일 7종 게임 적용 (ADR-169-7, ADR-171, 미배포·커밋 안 함·`client/dist` 미빌드)

- **완료:** T85 후보를 그대로 게임에 넣었다(PixelLab 0호출). 꾸미기 창 첫 탭 '머리'(기본 포함, 성별 맞는 스타일만) → 선택은 `outfit.hair`(localStorage·서버 정규화·다른 사람 보이기 일관, 옛 값은 기본 머리, 성별 변경 시 맞지 않는 스타일은 기본). 에셋 = 스타일 x 머리색 8 x 성별 **전체 몸 시트 교체**(`characters/<스타일>/`), 처음 접속 로딩 불변(그 스타일을 입은 사람이 보일 때 3장 약 7KB 지연 로드, 걷기 애니메이션도 지연 정의). 모자: 곱슬·히피 등 = 그대로 얹기, **포니·똥머리 = 빌드 단계 변형 시트 `<스타일>_hat/`**(모자를 쓰면 기본 머리 위로 솟은 매듭 제거; 썸네일·게임이 키 선택만으로 일치). 이름표·말풍선 `headRisePx = max(모자, 머리)`. 옷·가방·안경 겹침은 확대 합성으로 전수 확인해 보정 불필요.
- **변경 파일:** 도구 `tools/build_hair_candidates.py`(변형 시트·`publish`·PIL 선택 import), 에셋 `client/public/assets/characters/hair_{buzz,side,curly,pony,long,bun,hippie}/`·`hair_{pony,bun}_hat/`(9폴더 x 24장 = 216장, 약 1.2MB, 이 중 지연 로드되는 건 쓸 때만), 클라이언트 `assets/manifest.ts`(`characterKey/Url(kind, v, hair?)`·부위 `hair`)·`game/wardrobe.ts`(헤어 목록·`hairBodyId`·`headRisePx`)·`protocol/types.ts`(`Outfit.hair`)·`scenes/PlazaScene.ts`(`bodyId/applyBody/defineWalk`, 지연 로드, 이름표 보정)·`ui/lookStack.ts`·`ui/appearanceModal.ts`(문구), 서버 `app/room/wardrobe.py`(`PARTS`·허용 목록), 테스트 `server/tests/room/test_hair_assets.py`(새)·`test_wardrobe.py`·`test_invite.py`·`test_office_floor.py`, `client/src/assets/wardrobeLayers.test.ts`·`game/wardrobe.test.ts`·`net/outfit.test.ts`·`net/wsOutfit.test.ts`·`ui/lookStack.test.ts`, 문서 02·04(ADR-171)·06·09(7절 '게임 적용')·03.
- **검증:** `uv run pytest -q` 898 → 903 passed(생성 바이트 재현·허용 목록↔폴더·성별 검사·옛 클라이언트 호환 포함), `ruff check` 깨끗. `tsc --noEmit` 깨끗, `vitest` 840 → 848 passed. 화면(로컬 8123·vite 5217, 끝나고 종료·뷰포트 해제): 꾸미기 탭 6개가 데스크톱·375px(탭당 45px)에서 넘치지 않고 가장 긴 이름 '가르마 머리'·'긴 생머리' 칸 안(375px에서 여자 5칸은 4열 + 1줄로 감기며 창이 스크롤됨, 상의 탭과 같은 동작). 실제 게임에서 7종 정면·앉기(벤치)·긴 생머리 왼쪽 걷기·뒷모습 걷기+백팩, 똥머리·포니+모자(매듭 제거)·곱슬+중절모, 똥머리(보정 3)·곱슬 이름표 높이 확인. 7스타일 x 모자 8·상의 8·가방 5·안경 4·사무실 뒷앉기 합성 시트로 겹침 확인.
- **남은 이슈:** (1) 초대 방은 정장 강제에 `hair`도 비워 머리 모양이 안 보임(익명성), 그래서 `_sit_n`은 지금 쓰는 곳이 없음. (2) 칸 한계(T85 이월): 포니 꼬리 옆모습 20px 잘림·똥머리 걷기 중 위 8px 잘림·곱슬 +2행. (3) 스타일 시트 도착 전 한 프레임 기본 머리로 보였다가 바뀜(지연 로드). (4) 같은 머리색 번호의 변형 1~7 몸 시트는 옷 색도 바뀌어 있는 잔재(T85 이월). (5) 서버 ruff format 미적용 파일 4개는 원래부터(이번 변경 아님). (6) `client/dist` 미빌드·미배포.


## (2026-12-15) T87 vLLM 측정 — 앱 지표 + Prometheus + Grafana (ADR-172·173, 미배포·커밋 안 함)

- **완료:** (1) 앱 지표(`prometheus_client`): 요청 수(outcome·reason), 하네스 전체·vLLM HTTP 지연, 세마포어 대기·처리 중·대기 중, usage 토큰 히스토그램. 별도 포트 127.0.0.1:9108(`WC_METRICS_PORT`, 0이면 끔). (2) `infra/monitoring/`: compose(Prometheus·Grafana, 127.0.0.1·384MB·15일), provisioning, 대시보드 'weather-chat vLLM'(앱 9패널 + vLLM 10패널), `gen-targets.sh`. (3) 문서 `docs/14-monitoring.md`. 컨테이너는 켜 둠(개발 서버는 종료).
- **변경 파일:** `server/app/metrics.py`(새), `server/app/harness/{pipeline.py,providers/vllm.py,providers/limited.py}`, `server/app/{config.py,main.py}`, `server/tests/{conftest.py,harness/test_metrics.py}`, `server/pyproject.toml`·`uv.lock`, `.gitignore`, `infra/monitoring/*`, `docs/{02,03,04,14}`.
- **검증:** `uv run pytest -q` 903 → 929 passed(지표 증가·reason 분기·usage 없음/이상·Gauge 누수(busy·취소)·포트 끔/충돌·개인 라벨 없음), ruff 깨끗. 개발 서버(8124, 9108)에 Mock 제보 18건 → Prometheus 앱 target UP, Grafana 앱 패널에 값 확인. 컨테이너→host.docker.internal→127.0.0.1 바인딩 포트 접근 확인. 클라이언트 변경 없음.
- **남은 이슈:** (1) **vLLM `/metrics` 수집 불가**: Tailscale 경로 MTU 문제로 큰 응답(>~1.2KB) 본문이 멈춤 — 해결은 Windows(WSL) 쪽, `docs/14-monitoring.md` 참고. (2) 작업 중 vLLM 포트가 닫힘(연결 거부) — Windows 확인 필요(원인 미상). 이 때문에 vLLM 패널·usage 토큰은 실데이터로 확인하지 못했고 단위 테스트(MockTransport)로만 검증. (3) 운영 앱은 재배포 전까지 지표 없음. (4) vLLM 지표 이름은 v1 기준 추정 + 정규식 이중 지원, `/metrics` 수신 후 대조 필요.

## (2026-12-15) T89 /about '몰리거나 고장 나도' 도해 4종 + 구성도 워커 반영 (ADR-174-2·176, 미배포·커밋 안 함·`npm run build` 안 함)

- **완료:** (1) 새 섹션 `#h-resilience`(구성도 아래, 차례에도 추가): ① GPU 매표소(슬라이더 1~40 + 프리셋 4개, 창구 8·의자 16·넘치면 빠른 창구, '만석!' 표시) ② 3단 안전망 계단(공이 vLLM→규칙 정리기→기본 카드로 내려감, 버튼 7종: 정상·8초 초과·GPU 꺼짐·줄이 꽉 참·워커 꺼짐·규칙도 못 잡음·엉뚱한 답) ③ 실측 도트 막대 4그룹(응답 시간 p50/p95, 상한 초과 즉시 폴백 비율, 광장 왕복 ms, 스키마 유효 100%; 측정 조건 한 줄씩) ④ 비동기 전/후 타임라인 + 쉬운 말 사전(세마포어·역압·Redis Stream·소비자 그룹·Pub/Sub·단계적 저하). (2) 구성도: Mac mini에 '워커' 블록, 워커↔redis·워커↔tailscale 연결, '제보 처리' 시나리오를 11단계 비동기 흐름으로 갱신(202 접수·Stream·워커 처리·Pub/Sub·WS report_result·워커 없으면 웹 직접·24건 역압), 기술 스택·주요 설계 결정에 ADR-174 추가.
- **변경 파일:** `client/about.html`, `client/src/about/{about.css,data.ts,data.test.ts,diagram.ts(PALETTE·OUTLINE export만),main.ts,resilienceData.ts,resilience.ts,resilienceView.ts,resilience.test.ts}`, `docs/03-progress.md`, `docs/04-decisions.md`(ADR-176).
- **검증:** `tsc --noEmit` 깨끗, vitest 전체 866 passed(about: 배분 경계값·경로 착지·막대 원본 값 대조·금지어 포함). vite 5219(운영 8080·8081·5174 미접촉, 끝나고 종료)에서 데스크톱·375px(가로 스크롤 없음)로 최악 상태(슬라이더 40, 가장 긴 라벨 '✕ 스키마 어긋남', 규칙도 못 잡음 4칸 경로) 확인. 스크린샷: `/private/tmp/claude-501/s/077717758119/scratchpad/t89/`의 `desktop-{queue-stairs,bars,async,iso-worker}.jpg`, `mobile375-{queue,stairs,bars,async}.jpg`. 움직임 줄이기는 코드 경로(정적 최종 상태)만 확인, OS 설정으로 직접 켜 보진 않음.
- **남은 이슈:** (1) 비동기 서술은 ADR-174-4 설계 기준이라 T88 백엔드가 배포될 때 함께 나가야 사실과 맞음(`h-ops`·동작 원리 흐름 문구는 손대지 않음). (2) 202 응답 시간 등 비동기 실측은 아직 없어 넣지 않음. (3) 막대 '1건 p50 2144ms'는 부하 점검 값이고 본문 카드의 'p50 2.0초(26샘플)'는 프로브 값이라 출처가 다름(각각 조건 표기). (4) `client/dist` 미빌드.

## (2026-12-15) T88 제보 비동기 처리 — Redis Stream 큐 + 별도 워커 + Pub/Sub (ADR-174-4·175, 미배포·커밋 안 함·`client/dist` 미빌드)

- **완료:** (1) 웹 `POST /api/reports`: 검사·쿨다운 그대로 → 웹에서 마스킹 → 워커가 살아 있고 미처리 24건 미만이면 Stream `wc:jobs:report` 에 넣고 **202 {job_id, position}**, 24건 이상이면 `BusyProvider` 로 웹이 즉시 규칙 정리기(201, `inline_busy`), 워커 없음·Redis 오류면 기존 동기(201, `inline_no_worker`). 보상은 `CollectionService.reward(key_hash, who, …)`로 정리해 워커가 호출(열쇠·접속은 해시만 큐에). (2) 워커 `python -m app.worker`: XREADGROUP 동시 8 → 기존 하네스 → 저장(`job_id` 멱등)·보상·집계 → `wc:job:{id}`(TTL 10분) → Pub/Sub `wc:events` → XACK+XDEL, 시작·30초마다 XAUTOCLAIM, 3회 시도 후 failed, SIGTERM 우아한 종료. (3) 웹 lifespan `wc:events` 구독(백오프 재연결·중복 제거) → 제보자에게 WS `report_result`, 지역 방들에 `report_added`, `GET /api/reports/jobs/{id}` 폴링(본인만 아니면 404). (4) 클라이언트: 202면 '접수 완료 · 정리 중' 도트 + 대기 순번 → 같은 창에서 결과 카드·선물 상자, 창을 닫았으면 토스트, 20초 넘으면 안내, 폴링 1.5초. (5) 지표 4종 + 워커 포트 9109 + Prometheus job + 대시보드 '제보 큐' 3패널. (6) launchd 워커 plist + install/uninstall/redeploy 반영(파일만, 설치·로드·실행 안 함).
- **변경 파일:** 서버 `app/reportflow.py`·`app/reportjobs.py`·`app/worker.py`(새), `app/api/reports.py`·`app/api/collection.py`·`app/main.py`·`app/config.py`·`app/metrics.py`·`app/harness/providers/limited.py`·`app/room/{hub,manager}.py`·`app/store/{sqlite_repo,collection_repo,realtime}.py`, 테스트 `tests/api/test_reports_async.py`(새 21개)·`tests/harness/test_metrics.py`·`tests/conftest.py`. 클라이언트 `net/{api,reportJob(새),reportJob.test(새)}.ts`·`protocol/{types,messages}.ts`·`ui/{reportModal,reportPendingModel(새),reportPendingModel.test(새)}.ts`·`scenes/PlazaScene.ts`(WS 한 줄)·`style.css`. 인프라 `infra/launchd/{com.weatherchat.worker.plist(새),install.sh,uninstall.sh,redeploy.sh}`, `infra/monitoring/{prometheus/prometheus.yml,grafana/dashboards/weather-chat-vllm.json}`. 문서 02(§제보 비동기 처리·5.2·5.3·설정)·03·04(ADR-175)·14.
- **검증:** `uv run pytest -q` 929 → 950 passed, ruff 깨끗. `tsc --noEmit` 깨끗, vitest 전체 통과(새 15개: 폴링·WS 우선·WS 먼저 도착·실패·20초 안내·2분 포기·404·창 닫힘 결정). 서버 테스트(fakeredis 공유 서버): 큐 넣기(마스킹·열쇠 원문 없음)·역압 24/23·워커 부재·Redis 오류 폴백·워커 처리(저장·ACK+XDEL·발행)·중복 배달·재처리 이어가기(보상 1회)·3회 실패→failed·XAUTOCLAIM·형식 오류 버림·run 루프·우아한 종료(생존 키 삭제)·구독→WS(제보자만 report_result, 지역 report_added)·중복 이벤트·재연결·폴링 권한·큐 대기·종단 지표.
- **실측(로컬 임시 Redis 6390·Mock·서버 8125·워커 지표 9119, 끝나고 모두 종료, 운영 6379·8080 미접촉):** 202 접수 응답 중앙값 0.9ms(p95 1.1ms) vs 웹 직접 처리(워커 없음) 5.7ms. 큐 접수→결과 확인까지 종단 중앙값 8.2ms(p95 8.6ms, 5ms 폴링 포함), 워커 쪽 종단 평균 약 2.7ms·큐 대기 평균 약 1.1ms(20건). **Mock 이라 vLLM 시간은 없음 — 실제로는 하네스 2~8초가 202 응답에서 빠지고 종단 지연에 그대로 들어간다.** 브라우저 확인: 대기 순번 24번(가장 큰 값)·'정리가 조금 늦어지고 있어요…'(가장 긴 문구) 데스크톱·375px 모두 창이 넘치지 않고 높이 불변, 결과가 오면 같은 창에서 결과 카드·선물 상자로 전환, 창을 닫으면 토스트('제보가 접수됐어요 · 분위기 · 선물 …')와 '내가 말한 단어' 알림 정상, SIGTERM 으로 생존 키 삭제·종료 후 웹이 201 로 직접 처리, SIGSTOP 76초 뒤 읽기 응답을 잃은 작업이 XAUTOCLAIM 으로 회수됨(이때 워커 로그에 읽기 실패 경고 1건 — 정상 복구 경로).
- **남은 이슈:** (1) 워커는 설치·로드하지 않음 — 배포 때 `install.sh`(워커 등록) 후 `redeploy.sh`, Prometheus 재시작해 `weather-chat-worker` target UP 확인. (2) 보상 지급 직후~`rewarded` 기록 사이에 죽으면 보상 1회 중복 가능(하루 상한이 막음). (3) 3회 실패한 작업은 사용자 쿨다운만 소모되고 저장 안 됨(드묾). (4) 비동기 경로의 `report_added`는 워커가 아닌 웹이 현황판을 계산해 보내므로, 웹이 재시작되는 순간의 결과는 `report_added`가 빠질 수 있음(제보자 본인은 폴링으로 받음). (5) 지표는 웹(9108)·워커(9109) 두 곳에서 나오므로 Grafana 패널은 합계(sum/max)로 바꿨음. (6) 운영 SQLite 는 첫 기동 때 WAL 로 전환됨(되돌리지 않음, `-wal`·`-shm` 파일이 생김).

## (2026-12-15) T90 vLLM 실험 3·4 — 프롬프트 줄이기·출력 토큰 줄이기 측정 (ADR-178, 측정만·커밋 안 함)

- **완료:** `server/scripts/vllm_experiment.py` 신규(`VllmProvider._body` 덮어쓰기로 변형 주입, `app/` 불변). 변형 fs5·fs5c(실험 3), len·noreg(실험 4)와 기준선을 동시 1(8건)·8(24건)·프로브 29건(판정 28)으로 측정, vLLM 내부 지표(KV·prefix·TTFT·토큰) 함께 기록. 실험 2 완료 표식·prefix caching 켜짐 확인 후 시작. 결과는 `docs/15-experiments.md` 실험 3·4.
- **핵심:** 프롬프트 -22~36%는 KV만 소폭 절감(동시 8 KV 57→52/45%), p50 -1~8%. 출력 줄이기는 길이 지시(`len`) 무효, 스키마에서 region 두 필드 제외(`noreg`)는 출력 98→73~80토큰, p50 -21~26%, 품질 동일(스키마 100%·기대 96%). 추천: noreg 채택 권장·fs5 채택 가능·fs5c 보류·len 보류, 운영 반영은 사용자 결정.
- **변경 파일:** `server/scripts/vllm_experiment.py`(새), `docs/15-experiments.md`, `docs/03-progress.md`. (02·04 변동 없음.)
- **검증:** ruff 통과, dry 모드로 5변형 요청 크기 확인, 실제 vLLM 호출 변형당 3런(폴백 0, preemption 0). 기준선 기대 일치율 96%(29건 세트; 옛 21건 기준 90%와 세트가 다름).
- **남은 이슈:** 표본이 작아 ±5% 지연 차이 구분 불가. 56건 시나리오 평가셋 미사용. noreg+fs5 조합 미측정. 원시 결과는 스크래치패드 `exp34/`(커밋 대상 아님).

## (2026-12-15) T91 /about '측정하고 실험했어요' 섹션 + 실제 Grafana 스크린샷 5장 (ADR-179, 커밋·빌드·배포 안 함)

- **완료:** 새 섹션 `#h-lab`('몰리거나 고장 나도' 뒤, 차례 링크 포함): 측정 조건 한 줄, 실험 1~4 카드(질문·도트 막대·결론·운영 반영 상태), 모니터링 소개(Prometheus+Grafana, 내부에서만), 모니터 액자 스크린샷 5장(캡션·alt, 클릭 시 새 탭). 실험 3·4는 '운영에는 아직 반영하지 않음'.
- **변경 파일:** `client/about.html`, `client/src/about/{labData.ts,labView.ts,lab.test.ts}`(새), `about.css`, `main.ts`, `data.test.ts`(금지어 범위에 labData 포함), `client/public/assets/about/vllm-{running-waiting,kv-cache,ttft,prefix-hit,e2e-latency}.png`(새), `docs/04-decisions.md`(ADR-179).
- **검증:** tsc 깨끗, vitest 전체 통과(막대 값 원문 대조·파일 존재·alt/캡션·금지어). vite 5220에서 데스크톱(1100px)·375px 확인(가로 넘침 없음, 끝나고 서버 종료). 이미지 5장 직접 확대 확인: IP·포트·호스트·계정 없음.
- **남은 이슈:** 375px 전체 페이지 파일 스크린샷은 헤드리스 Chrome 최소 폭 때문에 우측이 잘려 나옴(기존 섹션도 동일, 실화면은 pane 375px에서 확인). 이미지 무손실 최적화 도구가 없어 원본 그대로(각 12~22KB).

## (2026-12-16) T92 GitHub Actions CI 추가 (ADR-180-1, CD·k8s 없음, 커밋·푸시·배포 안 함)

- **완료:** `.github/workflows/ci.yml` 하나. 트리거 main push + pull_request. server job(setup-uv 내장 캐시, `uv sync --frozen` → `uv run ruff check` → `uv run pytest -q`, Python은 pyproject `>=3.12,<3.13`과 uv.lock으로 결정)과 client job(setup-node 24 + npm 캐시, `npm ci` → `npm run typecheck` → `npm test`). `npm run build`·매트릭스·커버리지·배포 없음. README 맨 위에 CI 배지(`valorjj/weather-chat`, ci.yml).
- **Redis:** 서버 테스트는 `fakeredis`(`FakeServer`)로 돌아 `services: redis` 불필요. 비밀값·vLLM·관리자 토큰·PixelLab·Grafana 사용 없음(테스트는 Mock 경로, `-m 'not vllm'`이 기본).
- **변경 파일:** `.github/workflows/ci.yml`(새), `README.md`, `docs/02-architecture.md`, `docs/03-progress.md`.
- **검증(깨끗한 클론, `.env` 없음, scratchpad, 끝나고 삭제):** `uv sync --frozen` 성공, `uv run ruff check` 통과, `TZ=UTC LANG=C` `uv run pytest -q` 949 passed·1 skipped·1 deselected, `TZ=America/Los_Angeles`도 동일. client `npm ci` 성공, `npm run typecheck` 통과, `TZ=UTC` `npm test` 65 파일·884 passed. 로컬(작업 트리)은 pytest 950 passed.
- **남은 이슈:** 클론에서만 skip 1개 = `tests/regions/test_stations.py:191`(원본 xlsx가 커밋 대상이 아니라 기존 코드가 자동 skip, 이번에 추가한 skip 아님). 실제 Actions 실행(ubuntu 러너, node 24 지원)은 푸시해야 확인 가능. `.github/modernize/`는 비어 있는 기존 미추적 폴더.

## (2026-12-16) T93 /about 전면 리뉴얼 — 지상 광장 → 경계 → 지하 기계실 (ADR-181·182, 커밋·푸시·빌드·배포 안 함)

- **완료:** (1) `client/about.html` 재배치: 지상 7섹션(기존 그대로) → 경계(맨홀·계단·흙/암반·파이프) → 지하 입구 층별 안내판 + B1 구성도와 흐름(동작 원리+재생기)·B2 하네스와 답변 일관성(신규, 8겹)·B3 테스트와 검증(신규, 도트 블록 피라미드+CI)·B4 몰리거나 고장 나도·B5 측정하고 실험했어요(기존 도해 그대로)·B6 장애 회고(신규 타임라인)·B7 배포와 운영(기존 표+배포 흐름+k8s를 쓰지 않은 이유와 쓴다면)·B8 설계 결정과 기술 스택(결정 카드 4장+기존 표·ADR 목록). 헤더 차례는 지상 7+'기계실' 하나, '↓ 기계실로 바로 내려가기' 지름길. (2) 새 데이터 `engineData.ts`, 화면 `engineView.ts`, 사이드 내비게이션 `sideNav.ts`(넓은 화면 고정 층 버튼 패널, IntersectionObserver 현재 위치 강조·`aria-current`, 좁은 화면은 위로 스크롤할 때만 잠깐 뜨는 작은 '↑'; 사용자 추가 요구 ADR-182-1·2). (3) 테스트 `engine.test.ts` 신규 + `data.test.ts` 금지어 범위에 engineData 포함.
- **사실 근거:** pytest `--collect-only` 950건(+vllm 표식 1건 기본 제외, 하네스 폴더 208건), vitest 896건 — 2026-12 기준, B3에 'pytest 950건 · vitest 896건'으로 표기(`engineData.TESTS`, 이 문장이 대조 원문). 프로브 29건(`probe_samples.json`), temperature 0.2·few-shot 9쌍·타임아웃 8초·입력 120자·enum 9/5/7/37은 코드와 대조. CI는 `.github/workflows/ci.yml` 설정만 근거(실행 결과 미확인이라 통과했다고 쓰지 않음). 장애 회고는 ADR-177·08 문서 9-3·9-5, 결정 카드는 ADR-174·096·051(+025)·실험 2(ADR-178). 대용량 트래픽은 '실제로 받아 본 서비스는 아니에요, 몰릴 때를 설계하고 재 봤어요'로 B4 첫머리에 명시.
- **변경 파일:** `client/about.html`, `client/src/about/{about.css,main.ts,data.test.ts,engineData.ts,engineView.ts,sideNav.ts,engine.test.ts}`, `docs/04-decisions.md`(ADR-182), `docs/03-progress.md`. 서버 코드·CLAUDE.md 불변.
- **검증:** `tsc --noEmit` 통과, `vitest run` 전체 통과(66 파일, 896 tests; 이전 884 + 새 12). vite 5221(`--host` 지정)에서 데스크톱 1280·1440(헤드리스 Chrome 전체 스크린샷)과 Browser 패널 375px 확인: 경계 장면·안내판·B1~B8·사이드 목차가 본문과 겹치지 않음, 375px 가로 넘침 없음(scrollWidth 375), 가장 긴 안내판 줄(B6)·가장 긴 사이드 항목('설계 결정과 기술 스택') 줄바꿈으로 칸 안에 들어감. 스크롤 위치별 강조 전환 확인(h-privacy→개인정보, basement→기계실 입구, room-b1~b8→각 층). `prefers-reduced-motion`에서 걷기·깜빡임·파이프 흐름·벨트·깃발 애니메이션 중지(CSS). 스크린샷은 scratchpad `t93/`에만, 서버 종료.
- **남은 이슈:** 헤드리스 Chrome은 375px 창을 만들지 못해(최소 폭) 375px 전체 스크린샷은 iframe 래퍼로 따로 찍음. 사이드 내비 강조 기준선은 화면 위 35%라 매우 짧은 지상 섹션(예: 초대 방)은 다음 섹션이 먼저 강조될 수 있음. 재발 방지(Restart=always·드라이버 자동 설치 끄기)의 Windows 쪽 적용 여부는 운영자 확인 필요(페이지에는 '정했어요'로 표기). 테스트 개수는 시간이 지나면 낡으므로 바꾸면 `engineData.TESTS`와 이 항목을 같이 고칠 것.

## T92 후속: CI 첫 실행 실패 수정 (2026-12-16, 메인)

- 첫 GitHub Actions 실행에서 server job은 통과, client job은 2건 실패: ① `assets.test.ts` office_floor 결정성 테스트가 `tools/build_office_floor.py`를 실행하는데 러너에 Pillow 없음 ② `wardrobe.test.ts` 옷 레이어 재생성(순수 Python PNG)이 5초 제한 초과(로컬도 4.5초).
- 수정(`ec36ce4`): client job에 `setup-python` 3.12 + `pillow==11.3.0`(로컬과 같은 버전), 재생성 테스트만 제한 60초. `python:3.12-slim` 컨테이너에서 옷 레이어 92개를 다시 만들어 커밋된 파일과 바이트 비교 → 차이 0(이미지는 삭제).
- 재실행 결과 두 job 모두 통과(사용자가 Actions에서 확인). /about B3 CI 문장을 '첫 실행 실패 → 고친 뒤 통과'로 고치고 `engine.test.ts`가 그 문장과 ci.yml의 Pillow 고정을 대조한다.

## (2026-12-16) T94 LICENSE·README 재작성 — 저장소 공개 준비 (ADR-183-1·184, 커밋·푸시·빌드·배포 안 함)

- **완료:** (1) `LICENSE`(표준 MIT, valorjj)와 `ASSETS-LICENSE.md`(MIT 제외 경로·저작권 보유·외부 라이선스, 한/영). (2) `README.md` 전면 재작성: 영문 요약, 운영·/about 주소, 대표 이미지, 평가 축 6개 30초 요약 표(/about `#room-b2`~`b7` 링크), Mermaid 구성도, GPU 없는 Mock 로컬 실행, 테스트, 저장소·docs 지도, 개발 방식 한 줄, 라이선스. (3) 대표 이미지 `docs/images/plaza.png`(1280x800, 약 105KB). (4) 이 문서의 로컬 사용자 폴더 경로 2곳을 `~/...`·`<프로젝트>`로.
- **변경 파일:** `LICENSE`, `ASSETS-LICENSE.md`, `README.md`, `docs/images/plaza.png`(모두 새/재작성), `docs/03-progress.md`, `docs/04-decisions.md`(ADR-184).
- **검증:** 깨끗한 클론(scratchpad, 끝나고 삭제)에서 README 절차(`uv sync` → `WC_USE_FAKE_REDIS=true uvicorn`, `npm install` → vite)를 8130·5224로 실행해 `/api/health` 200, 프록시 경유 `/api/health`·`/about` 200. `uv run pytest -q` 950 passed, `ruff` 통과, `vitest run` 66 파일 896 passed. README 상대 링크 전부 존재. 새 파일에 `.env` 값·IP(루프백 127.0.0.1 제외)·이메일 없음.
- **남은 이슈:** `docs/08-model-server-setup.md`의 파일명·제목·본문에 개인 환경을 드러내는 표현이 남아 있었다(T95에서 정리). 클라이언트 일부 테스트는 로컬 Pillow가 필요하다(README에 명시).

## (2026-12-16) T95 공개 전 개발 환경 서술 중립화 (ADR-185, 커밋·푸시·빌드·배포 안 함)

- **완료:** 추적 파일(CLAUDE.md 제외)에서 개발 장비·네트워크·작업 시간을 특정 소속이나 개인 거주 환경과 엮던 서술을 중립 표현으로 교체('다른 업무 프로그램과 메모리를 나눠 쓰는 단일 Mac', '모델 서버 PC', '외부 망에서(중계 경유)', '원격 접속 중일 때', 공유 대상은 '지인·커뮤니티'). 뜻·수치·결정 근거는 그대로. 모델 서버 연결 문서를 `git mv`로 `docs/08-model-server-setup.md`로 바꾸고 제목·본문·참조(README, 01-plan, 03-progress, 04-decisions)를 고침. 기기 이름(Tailscale 호스트명)은 문서에서 자리표시로 바꿈. 가족·동료 언급은 '지인'으로 일반화.
- **유지:** 제품 문구(오피스 지구, 초대 방 '익명 수다방', 가상의 상점, 상호 금지 원칙, 같은 공유 IP 설명)와 금지어 검사 정규식·ADR 속 금지어 목록.
- **변경 파일:** `README.md`, `docs/01-plan.md`, `docs/03-progress.md`, `docs/04-decisions.md`(ADR-185 제목·본문 포함), `docs/08-model-server-setup.md`(이름 변경), `docs/10-regions.md`, `docs/12-business-districts.md`. 코드·테스트·about.html은 바꾸지 않음.
- **검증:** 서버 `pytest` 950 통과·`ruff` 통과, 클라이언트 `tsc` 통과·`vitest` 66파일 896 통과. README 상대 링크 전부 존재. 화면 문구 변경 없음.
- **남은 이슈:** CLAUDE.md는 수정하지 않음(사용자 직접). 지난 커밋 기록의 원문은 남는다.

## T96: README를 소개형으로 다시 쓰기 (2026-12-16, ADR-187)

- **완료:** `README.md`를 개발자용 기술 문서 형식(30초 요약 표, Mermaid, 저장소 지도, docs 목록)에서 서비스 소개형으로 교체. 구성: 가운데 정렬 제목·배지(CI, MIT)·운영/about 링크 → 큰 스크린샷 → 어떤 서비스인가요 → 이렇게 써요 → 만들면서 고민한 것 5개(B2·B4·B5·B6·B3, 각 `#room-bN` 링크) → 화면 2장(표) → 사용한 기술 배지 → 접힌 '직접 돌려 보기'(Mock 명령·테스트 한 줄) → 만든 방식 → 라이선스·출처. 숫자는 engineData/labData/docs 값만 사용(8겹, 96%(27/28), 동시 8·대기 16, 8→2건, 폴백 0→50%, 약 10시간, 1,846건=950+896).
- **새 파일:** `docs/images/about-basement.png`(1280x900, 약 115KB). 로컬 vite(5226, strictPort, 127.0.0.1)와 맥 Chrome 헤드리스 CDP로 /about 경계 장면+층별 안내판을 캡처. Grafana 패널은 기존 `client/public/assets/about/vllm-kv-cache.png`를 상대 경로로 재사용.
- **검증:** README 상대 링크·이미지 전부 존재, IP·회사·이메일 grep 0건(`127.0.0.1`은 로컬 실행 명령뿐), `vitest` 66파일 896 통과. 서버·Chrome 종료 확인. 커밋·빌드·배포 없음.
- **남은 이슈:** GitHub 저장소 About 문구·토픽은 사용자가 입력. 문서 개수 표기(1,846건)는 engineData의 TESTS 값이 바뀌면 같이 갱신해야 함.

## T97: 실험 4 `noreg` 운영 적용 + 전후 재측정 (2026-12-16, ADR-188·189, 커밋·푸시·빌드·배포 안 함)

- **완료:** (1) 코드 변경 전 옛 운영 경로로 기준선 측정(동시 1×8·동시 8×24·프로브 29건, vLLM `/metrics` 0.25초 폴링). (2) 모델용 스키마 `load_model_schema()`(정본에서 지역 두 필드 제외, 사본 파일 없음) 적용, 시스템 프롬프트·few-shot에서 지역 필드 제거. 지역값은 기존 `postprocess`가 검증 전에 서버 값으로 덮어쓴다(새 코드 없음). 프로브의 '원시 스키마 유효'는 `is_valid_model_output`(모델용 스키마 기준). (3) 같은 날 새 경로로 재측정. (4) `15-experiments.md` '실험 4 운영 적용' 절, 02-architecture '정본 계약 vs 모델용 스키마', /about B5 실험 4 카드(`labData.ts`: 적용 전·후 값, 상태 '운영 적용(2026-12-16) 후 다시 잰 값'), B2 하네스 설명(지역 서술), README 한 문장, `lab.test`(상태 문구·15-experiments 해당 절 표와 대조), `engine.test` 갱신. `vllm_experiment.py`: `base`=새 경로, `oldbase`=옛 경로 추가, `noreg` 제거.
- **측정(같은 날, 동시 1 / 동시 8):** p50 2019 → 1667ms / 2576 → 2039ms, p95 2466 → 1849 / 2941 → 2438ms, 출력 93 → 79 / 97 → 76토큰, 최대 KV 37.9 → 33.7% / 60.0 → 48.4%, 폴백·preemption 0 그대로. 프로브 29건: 유효율 100%·일치율 96%(같은 #25 한 건) 그대로, 순차 p50 2014 → 1530ms.
- **변경 파일:** `server/app/harness/{schema,pipeline,providers/vllm}.py`, `server/scripts/{vllm_experiment,vllm_probe}.py`, `server/tests/harness/{test_harness_pipeline,test_harness_region}.py`, `client/src/about/{labData,lab.test,engineData,engine.test}.ts`, `docs/{02-architecture,03-progress,04-decisions,15-experiments}.md`, `README.md`.
- **검증:** 서버 `pytest` 956 통과(+6: 모델용 스키마에 region 없음·few-shot에 region 없음·모델이 지역을 내도 서버 값이 이김·지역 없는 응답 종단 통과·`is_valid_model_output`·Mock 계약)·`-m vllm` 1 통과·`ruff check` 통과. 클라이언트 `tsc` 통과·`vitest` 66파일 897 통과. 테스트 개수 표기(pytest 956·하네스 214·vitest 897, README 1,853건) 갱신.
- **남은 이슈:** 배포 전이라 운영 앱은 아직 옛 코드(다음 배포부터 새 경로). 한 번씩만 쟀고 표본이 작다(한계는 15-experiments에). 이번에 `ruff format`이 무관한 파일(`aggregator.py`, `tests/regions/*`, `tests/test_diary.py`)을 서식만 바꿔 놓았고 되돌리는 명령이 권한 정책에 막혔다 — 메인이 `git diff`로 확인해 되돌려야 한다.

## (2026-12-18) 운영 이전 준비 1 — 모델 서버 PC(WSL)에 운영 환경 설치 (ADR-192·193, 전환 전, 커밋만)

- **Tailscale SSH(08 문서 10-1):** 사용자가 WSL에서 켬 → `RunSSH: true` 확인. Access controls 확인은 사용자 몫.
- **10-3 점검:** `vllm` enabled/active·`Restart=always`·`RestartSec=15s`·NRestarts 0, 손으로 띄운 `vllm serve` 잔재 없음(서비스 프로세스 하나), `tailscaled` enabled, `.wslconfig` `vmIdleTimeout=-1`. **WSL keepalive 작업은 비관리자 조회(`schtasks`·`Get-ScheduledTask`)로는 보이지 않음** — 관리자 권한으로 만든 작업은 안 보일 수 있어 사용자가 작업 스케줄러에서 확인 필요. 12-16 16:30 전후 vllm 로그는 정상 응답(ADR-191-1 판단과 일치). `nvidia-smi` 정상.
- **발견:** vLLM은 tailnet IP:8000에만 열려 있어 `127.0.0.1:8000`은 연결 거부 → ADR-193(운영 앱은 이 PC tailnet IP로 부름, vLLM 불변).
- **설치:** uv 0.13·Python 3.12.3(기존 재사용), Node v24.24.0(공식 배포본 SHA256 확인, `~/.local/opt/node`, sudo 없음), `install.sh`로 redis-server·cloudflared 2026.12.1(Cloudflare apt 저장소). 배포판 `redis-server.service`는 disable·mask.
- **빌드·테스트:** `uv sync --frozen`, `npm ci && npm run build`(client/dist 생성). `uv run pytest -q` 955 passed·1 skipped·1 deselected. `npx vitest run` 896/897 — 실패 1건은 로컬 Pillow 없음(`tools/build_office_floor.py`, README의 알려진 조건), 임시 venv에 `pillow==11.3.0`을 두고 다시 돌리면 897 전부 통과.
- **새 파일 `infra/systemd/`:** `weatherchat-{redis,app,worker}.service`(launchd plist 3개 대응, `Restart=always`·`StartLimitIntervalSec=0`, 앱·워커 `After=vllm.service weatherchat-redis.service`, Requires 없음 — vLLM이 꺼져도 규칙 정리기로 동작, 워커 `TimeoutStopSec=30`, `uv run --no-sync`, 로그는 journald), `install.sh`(sudo, 패키지+유닛, Redis만 켬, `--start`면 앱·워커 enable+시작), `redeploy.sh`(DB 백업(SQLite backup API+integrity_check, 14개 보관) → `git pull --ff-only` → `uv sync --frozen` → `npm ci`·build → 앱·워커 재시작 → health). `systemd-analyze verify` 통과, 백업 부분은 WAL DB로 시험.
- **현재 상태:** `weatherchat-redis` enabled/active(maxmemory 64MB 확인), app·worker는 설치만(disabled). cloudflared 서비스 없음.

## (2026-12-18) 운영 이전 준비 2 — 비밀값 수신·리허설 (ADR-193·193-1, 운영 사이트 접속 없음)

- **.env 수신:** Mac 세션이 Tailscale SSH로 필요한 키만 보냄(루트 `.env` 3개, `server/.env` 4개, 권한 600, gitignore). 값은 출력하지 않고 길이·형식만 확인: API 키 64자, 엔드포인트 https 57자, 관리자 토큰 64자, provider `vllm`, model `weather-harness`, timeout 8, 다른 키 없음. `WC_VLLM_BASE_URL`은 127.0.0.1로 와서 응답 없음 → 사용자 재확인(ADR-193-1)대로 이 PC tailnet IP로 교체(값 미출력). 앱 설정으로 읽어 `/v1/models` 200·`weather-harness` 확인.
- **리허설(빈 DB, 127.0.0.1:8131, 지표 9118/9119, Redis DB 15, scratchpad SQLite):** `/api/health` `{"status":"ok","llm_provider":"vllm","llm":"ok"}`, `/`·`/about`·`/board.html` 200, 지표 두 포트 노출. WS `/ws/room` join → `welcome`. `POST /api/reports` → 202(큐) → 워커가 vLLM으로 정리 → WS `report_result` `is_fallback: false`, DB `_meta.source = llm`, vLLM 로그에 completions 200. `/api/kma/forecast` `available: true`(기상청 키 동작). 앱·워커 로그 오류 없음. 끝나고 두 프로세스 종료·포트 닫힘·Redis DB 15 비움. 운영 사이트에는 접속하지 않음.
- **발견:** ① 닉네임 태그 비밀값 `server/data/nickname_tag_secret`도 운영 데이터다(없으면 새로 만들어져 기존 닉네임 태그가 바뀜) → 전환 때 DB와 함께 Mac에서 옮긴다. ② `uv run pytest`가 기본 경로 `server/data/weather_chat.db`에 빈 DB를 만든다(기존 테스트 동작, 이번 변경 아님). 이번 세션이 만든 빈 DB·비밀값 파일은 전환 때 섞이지 않게 삭제했다(`server/data/` 비어 있음).

## (2026-12-18) 운영 이전 준비 3 — 터널 유닛·전환 계획서 (ADR-194·195, 전환 전)

- **결정:** 터널 토큰은 대시보드에서 직접 root 전용 파일로(ADR-194), Prometheus/Grafana도 모델 서버 PC로(ADR-195, 설치는 전환 뒤).
- **새 파일:** `infra/systemd/weatherchat-tunnel.service`(`cloudflared --no-autoupdate tunnel run --token-file /etc/cloudflared/tunnel-token`, `After=weatherchat-app.service`, `Restart=always`). `install.sh`가 함께 설치하되 켜지 않음, cloudflared 경로는 설치 시 `readlink -f`로 채움(패키지 본체 `/usr/bin`, `/usr/local/bin`은 링크). `systemd-analyze verify` 통과. `docs/16-wsl-cutover.md`(전제·직전 점검·토큰 파일 저장, Mac 운영 중지(bootout+disable, 큐 `XLEN wc:jobs:report` 0 확인) → DB·닉네임 비밀값 backup API 백업·해시·Tailscale SSH 전송 → WSL 검사·배치 → `install.sh --start` → 터널 시작 → health·사이트 확인 → Mac cloudflared bootout+disable, 롤백(DB는 한쪽에서만 쓰고 WSL이 요청을 받았으면 되돌려 보냄), 예상 중단 약 7~10분).
- **변경:** `docs/02-architecture.md`(운영 호스트 서술·워커 종료 대기·배포 스크립트), `docs/04-decisions.md`(ADR-193~195).
- **남은 이슈:** 전환은 사용자 승인 대기. 신규 서비스 터널 유닛은 운영 트래픽을 가르지 않으려고 실제로 띄워 보지 못했다(토큰 없이 검증만) → 전환 6단계에서 첫 실행. WSL keepalive 작업 존재 여부는 운영자 확인 필요.

## (2026-12-18) 운영 전환 완료 — Mac 한 대 → 모델 서버 PC(WSL) (ADR-192~194, 사용자 승인)

- **순서(`16-wsl-cutover.md`):** ① 직전 점검 통과, 운영자가 대시보드 토큰을 `/etc/cloudflared/tunnel-token`에 저장(첫 시도는 숨김 입력에 붙여 넣기가 안 돼 0바이트 → `stty -echo`+`head -n1` 방식으로 다시 저장, 600 root 184B·`eyJ` 확인). ② Mac 세션: 앱 → 큐 0 → 워커 → Redis bootout+disable, 8080 닫힘(중단 시작 약 01:33). ③ backup API 백업 integrity ok·reports 0·note_posts 1, `weather_chat.db`·`nickname_tag_secret` 해시를 Mac·WSL에서 대조해 일치. Mac `server/data/`의 옛 배포 전 백업(`before-T*.db`)·프로브 json은 운영 파일이 아니라 옮기지 않음. ④ WSL `server/data/`에 배치(600). ⑤ `sudo install.sh --start`: redis·app·worker enabled/active, health `llm: ok`, `/`·`/about` 200, 지표 9108·9109, 로그 오류 없음(01:34). ⑥ `weatherchat-tunnel` 시작, 연결 4개 등록(01:35). 커넥터 둘인 동안 공개 health 200·502 섞임(예상대로). ⑦ 운영자가 Mac cloudflared bootout+disable(약 01:37).
- **확인:** Mac 커넥터를 내린 직후 1~2분 동안 공개 요청 약 10%가 10초 무응답(DNS·접속·TLS는 정상, 응답만 없음 — 갑자기 내린 Mac 연결이 Cloudflare 쪽에 잠시 남은 것으로 추정). 01:39쯤부터 공개 health 30/30 200, 30건 모두 WSL 앱 로그에 도착. 공개 `/`·`/about` 200. 운영 사이트 입장·제보·채팅은 하지 않음.
- **중단 시간:** 완전 중단 약 2분(01:33~01:35), 간헐 오류 약 4분(01:35~01:39). 계획(7~10분)보다 짧음.
- **변경:** `docs/16-wsl-cutover.md` 상태, `docs/08-model-server-setup.md` '공개 주소 502' 행.
- **남은 일:** 운영자 확인 — 대시보드 커넥터가 하나(WSL)인지, 브라우저로 메인·광장 표시, 외부 가동 확인 서비스 알림 복구. 모니터링 이전(ADR-195). Windows 재부팅 복구 테스트(vllm·redis·app·worker·tunnel이 스스로 뜨는지). 1주일 뒤 Mac `cloudflared service uninstall`·`infra/launchd/uninstall.sh`. `~/cutover-in/`(전환 시점 사본)은 안정 확인 뒤 삭제. WSL keepalive 작업 확인. 푸시는 사용자 승인 대기.

## (2026-12-18) 전환 후 확인 — 커넥터·WSL keepalive

- **Cloudflare 커넥터:** 운영자가 대시보드에서 커넥터가 하나(모델 서버 PC WSL)만 남은 것을 확인.
- **WSL keepalive 작업(08 문서 9-4, ADR-177): 미설정.** 운영자가 작업 스케줄러 '사용자의 로그온 여부에 관계없이 실행'의 인증 문제를 해결하지 못해 아직 만들지 못했다(앞서 비관리자 조회로 작업이 보이지 않은 것과 일치). `.wslconfig` `vmIdleTimeout=-1`만 있다.
  - **위험:** 이제 운영 전체(앱·워커·Redis·터널·vLLM)가 WSL 안에 있으므로, Windows가 재부팅된 뒤 누군가 로그인해 WSL을 띄우기 전까지 **사이트 전체가 멈춘다**(전에는 vLLM만 멈추고 앱은 규칙 정리기로 동작). 재부팅 복구 테스트(08 문서 9-6)도 keepalive가 생긴 뒤에 한다.
  - **다음에 할 것:** 9-4 대안(Windows 자동 로그인 `netplwiz` + 트리거 '로그온할 때')을 포함해 인증 문제를 다시 본다. Windows 업데이트 재시작은 9-5 설정으로 줄여 둔다.

## (2026-12-18) 모니터링 이전 — Prometheus/Grafana를 모델 서버 PC로 (ADR-195)

- **방식:** docker 없이 공식 배포본(Prometheus 3.5.0, Grafana 12.1.1 — Mac 컨테이너와 같은 버전)을 sha256 확인 후 `/opt/weatherchat-monitoring/`에 두고 systemd `weatherchat-prometheus`(127.0.0.1:9090, 15일, `MemoryMax=384M`)·`weatherchat-grafana`(127.0.0.1:3000, 익명 끔, 플러그인 사전 설치 끔, `MemoryMax=384M`)로 실행. 데이터는 `/var/lib/weatherchat-{prometheus,grafana}`(StateDirectory).
- **새·변경 파일:** `infra/systemd/{weatherchat-prometheus,weatherchat-grafana}.service`, `infra/systemd/install-monitoring.sh`(sudo, 받기·검증·gen-targets·promtool 검사·유닛 설치·시작, 재실행 가능). `infra/monitoring/prometheus/prometheus.yml`(대상 `127.0.0.1:9108`·`:9109`, vLLM file_sd는 상대 경로 `../targets/vllm.json`), Grafana 데이터소스 `http://127.0.0.1:9090`, 대시보드 경로 `$WC_GRAFANA_DASHBOARDS`(유닛이 넣음), `gen-targets.sh`(`targets/` 없으면 만듦). `infra/monitoring/docker-compose.yml` 삭제. `docs/14-monitoring.md`·`docs/02-architecture.md` 갱신.
- **검증:** 설치 전 같은 설정으로 시험 기동(스크래치패드 데이터, 끝나고 종료) → 설치 후 다시: Targets `vllm`·`weather-chat-app`·`weather-chat-worker` 모두 up, 대시보드 'weather-chat vLLM' 프로비저닝, Grafana→Prometheus 질의 성공, 익명 401, 포트 127.0.0.1만, 오류 로그 없음(Grafana 'plugin table is already registered'는 동작 무관). 메모리 Prometheus 57MB·Grafana 118MB, WSL 전체 3.8/15GiB. 운영 서비스 영향 없음.
- **남은 일:** Mac 모니터링 컨테이너 중지(Mac 세션, compose 파일이 지워진 커밋을 받기 전에), Mac에서 `ssh -L`로 Grafana 접속 확인. Mac 컨테이너 볼륨(옛 15일치)은 1주일 뒤 삭제.
- **Mac 정리(같은 날, Mac 세션):** `docker compose down`, 컨테이너 없음, Mac 3000·9090 비어 있음. 볼륨 `weather-chat-monitoring_{grafana,prometheus}-data`는 1주일 보관. Mac에서 `ssh -L 3000·9090`(Tailscale SSH 포트 포워딩)으로 WSL Grafana 접속·admin 로그인·'weather-chat vLLM' 대시보드 확인, Targets 3개 up. 요청 수·지연 패널은 이전 뒤 제보 0건이라 No data(정상). WSL vLLM 로그에서 `/metrics` 수집이 이 PC 한 곳(5초 간격)만 남은 것을 확인.

## (2026-12-18) 모델 서버 PC GitHub SSH 설정 (ADR-196)

- WSL에 이 저장소 전용 ed25519 키(`~/.ssh/id_ed25519_weather_chat`, 암호 없음, 600)를 만들고 `~/.ssh/config`에서 github.com에만 쓰게 함. github.com 호스트 키는 GitHub 공개 지문(ed25519)과 대조 후 known_hosts 등록. 사용자가 저장소 Deploy keys에 쓰기 권한으로 등록.
- 확인: `ssh -T git@github.com` → 저장소 전용 키로 인증, 원격 주소를 SSH로 변경, `git push --dry-run` 통과. Windows 자격 증명의 GitHub Desktop HTTPS 토큰은 쓰지 않음(존재만 확인, 값 미열람).

## (2026-12-18) CI `startup_failure` 원인 확인 (ADR-197)

- 푸시(`7868171..bcb54ec`) 뒤 CI `startup_failure`. 기록을 보니 12-16 `7bdacd0`부터 계속이고 그 전 `24029d0`까지 success. 실행 화면 오류: 외부 액션 4개가 'valorjj 소유 액션만 허용' 정책에 막힘 → ADR-197로 정책 변경(사용자가 GitHub 설정에서).
- 사용자가 정책 변경 후 `1af8cc6` 푸시 → CI 정상 시작, server·client job 모두 success(12-16 이후 첫 통과).

## (2026-12-18) Mac 정리 앞당김

- 사용자 요청으로 1주일 보관 없이 바로 정리. WSL: 운영 DB를 backup API로 `server/data/backups/weather_chat.20261218-161340.db`(integrity ok, 600)에 백업, 닉네임 비밀값이 전환 사본과 같은 것을 확인한 뒤 `~/cutover-in/` 삭제.
- 문서: CLAUDE.md·02-architecture에서 Mac을 운영 서버로 적은 부분을 모델 서버 PC 기준으로 고침(Mac은 개발 전용, 배포는 `infra/systemd/redeploy.sh`).
- Mac 쪽(cloudflared 서비스 제거, launchd 해제, 모니터링 볼륨·운영 DB 사본 삭제)은 Mac 세션에서 진행 — 결과는 아래에 추가.
- WSL keepalive는 뒤로 미룸(재부팅 복구 테스트도 함께 보류).
