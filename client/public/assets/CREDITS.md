# 에셋 출처와 라이선스

> **권리 표시:** 이 디렉터리의 캐릭터·맵·타일·소품·옷 그림(PixelLab 생성물과 코드로 그린 것 포함)은 체감날씨 운영자가 제작했고 저작권은 운영자에게 있습니다. 무단 복제·재배포·다른 서비스나 상업적 이용·AI 학습용 사용을 금지합니다. 아래 표에서 외부 라이선스(SIL OFL 1.1 글꼴, 공공데이터 등)로 표시된 항목만 해당 라이선스를 따릅니다.

| 파일 | 출처 | 라이선스 |
|---|---|---|
| `tiles/plaza_tiles.png`, `decor/*.png` | [PixelLab](https://www.pixellab.ai) 로 2026-12-09~10 생성한 도시 에셋: 보도블록↔차도 타일셋(Wang 16장), 거리 외벽·스카이라인(이어 붙인 `street_row`·`foot_strip`과 맵 변형 `street_row_v1~5`·`foot_strip_v1~5`는 같은 생성물을 `tools/map_variants.py` 조합표로 결정적으로 합성), 가로등·벤치·버스 정류장·가로수 화분·쓰레기통·자판기·우체통·자전거 거치대·택시·시내버스(파랑·초록)·2층 빨간 광역버스 `bus_red2`(원본 `tools/third_party/pixellab_city/`)와 표지판(`tools/third_party/pixellab_plaza/`). 횡단보도·중앙선은 차도 타일 위에 코드로 그렸다(`tools/build_pixellab_tiles.py`, 이전 잔디 타일셋은 더 이상 쓰지 않음) | PixelLab 이용약관상 생성물 소유·상업/공개 이용 가능 — 근거는 아래 캐릭터 항목과 같음 |
| `decor/bench_metal.png` | [PixelLab](https://www.pixellab.ai) `create-image-pro-flash`로 2026-12-10 생성한 도심형 쇠 벤치 64x16(구 맵 전용, ADR-133; 후보 2장 중 1장 채택, 후처리 없음, 실제 브랜드·로고 없음). 원본·요청 `tools/third_party/pixellab_city/bench_metal*`. Tier 1 구독 계정 = 프로젝트 소유자 계정, 약관 근거는 캐릭터 항목 | 생성물 소유권은 사용자(PixelLab 약관 §1.3·§3.3) |
| `decor/traffic_light{,_y,_r}.png` | 외부 에셋 없음 — 도심형 가로 신호등 초록·노랑·빨강 3상태를 코드로 그림(`tools/build_traffic_light.py`, ADR-102) | 프로젝트 자체 제작 |
| `wardrobe/**/*.png` | [PixelLab](https://www.pixellab.ai) `edit-animation-v2`로 2026-12-10 기존 PixelLab 캐릭터 프레임의 옷만 바꾼 결과에서 달라진 픽셀만 떼어 만든 꾸미기 옷 레이어(첫 묶음 롱패딩·트레이닝 바지·비니·서류가방 + 2026-12-10 T47 상의 양복·블레이저·후드티·운동복 집업·롱코트·반팔 티, 하의 정장 바지·반바지, 모자 야구모자·버킷햇·귀마개·중절모·방한 털모자, 가방 백팩·크로스백·에코백·쇼핑백 + 2026-12-10 T48 여 트레이닝 바지·여 치마, 중절모·방한 털모자 재생성; 원본 응답·요청 파라미터 `tools/third_party/pixellab_wardrobe/`, 변환 `tools/build_wardrobe_pixellab.py`). 같은 PixelLab 계정(Tier 1 구독 = 프로젝트 소유자 계정) | 약관 근거는 아래 캐릭터 항목과 같음 2026-12-10 T62 겨울 한정 모자 2종(`hat_santa`·`hat_reindeer`)은 같은 방식(`edit-animation-v2` 하이브리드, 같은 Tier 1 구독 계정 = 프로젝트 소유자 계정)으로 2호출(20회, 잔액 873 → 853)을 썼고, 겨울 니트 스웨터(`top_knit`)는 PixelLab 호출 없이 기존 운동복 집업 레이어를 코드(`tools/build_wardrobe_pixellab.py`)로 재채색했다. |
| `tiles/alley_tiles.png`, `decor/alley_*.png` | 골목·시장 템플릿(R11·R12, ADR-109). [PixelLab](https://www.pixellab.ai) 2026-12-10 생성분: 외벽 3장(시장 좌판 상가·철물/세탁 상가·벽돌 주택, 각 160x48)·과일 좌판·분식 포장마차(각 48x32), 원본 `tools/third_party/alley_market_candidates/raw_*`(R11, 약 28회, 호출·비용은 `params.json`). 나머지(바닥 타일·전봇대·화분·상자·의자·담장·발밑 띠·좌판 차양 재채색·한글 간판 글자)는 외부 에셋 없이 코드로 그린 것(`tools/build_alley_market.py`; 간판 글자는 갈무리 Galmuri11 11px 글자를 비트맵으로 갈무리해 넣음). 외벽 속 'hardware'·'laundromat'은 한글 간판으로 덮었고 실제 브랜드·로고는 없다 | PixelLab 이용약관(위 근거와 같음) + 갈무리 SIL OFL 1.1 + 프로젝트 자체 제작 |
| `tiles/park_tiles.png`, `decor/park_*.png` | 하천·공원 템플릿(R13·R14, ADR-112·113). [PixelLab](https://www.pixellab.ai) 2026-12-10 생성분(Pro Flash, Tier 1 구독 계정 = 프로젝트 소유자 계정): 강 건너 스카이라인 2장(각 240x48, R13), 운동기구 2(R13 48x32 후보, R14 큰 재생성 64x48)·정자(R13 64x48 후보, R14 큰 재생성 80x64). 원본·요청 파라미터·호출 기록 `tools/third_party/riverside_park_candidates/`(`raw_*`, `params.json`). 하늘·능선·다리·물 타일·갈대·강둑·바닥 타일셋(잔디·흙·자전거길)·나무·화단·울타리·억새·자전거 그림·화살표·돗자리는 코드로 그림(`tools/build_riverside_park_candidates.py`·`tools/build_riverside_park.py`, 외부 에셋 없음). 가로등·벤치·자판기·우체통·쓰레기통·자전거 거치대는 기존 PixelLab 도시 에셋 재사용. 실제 브랜드·다리·건물 이름·로고 없음. 원경 창문 불빛 표 `client/src/game/parkFarWindows.ts`는 도구가 계산한 코드 데이터 | PixelLab 생성물: 소유권 사용자, 상업·비상업 제한 없음(아래 캐릭터 항목의 약관 근거와 같음). 코드 그림은 프로젝트 자체 제작 |
| `maps/*.json` | 프로젝트 자체 제작 — `tools/gen_placeholder_assets.py`가 만든 Tiled 맵(`gangnam_plaza.json`, `station_cross_v1~5.json`, `alley_market_v0~2.json` — `tools/build_alley_market.py`, `riverside_park_v0~2.json` — `tools/build_riverside_park.py`) | 프로젝트 자체 제작 |
| `fonts/Galmuri11.woff2` | [갈무리 Galmuri v2.40.4](https://github.com/quiple/galmuri) (Lee Minseo) | SIL OFL 1.1 — 전문 `fonts/OFL.txt` |

광장 타일은 ADR-042부터 Kenney Tiny Town을 쓰지 않는다(원본 폴더 `tools/third_party/kenney_tiny_town/`와 CC0 전문은 보관).

`props/*.png`(날씨 소품 6종·그루터기 받침)는 [PixelLab](https://www.pixellab.ai)으로 2026-12-09에 생성한 16x16 오브젝트(Pro Flash, Tier 1 구독 계정 = 프로젝트 소유자 계정)다. 원본은 `tools/third_party/pixellab_props/`, 약관 근거는 아래 캐릭터 항목과 같다.

## 캐릭터 `characters/{m,f}_{0..7}.png` (ADR-040)

- **출처:** [PixelLab](https://www.pixellab.ai) 으로 2026-12-09에 생성한 치비 캐릭터 남·여 2종(각 4방향 + 걷기 6프레임, 무료 체험 계정 = 프로젝트 소유자 계정). 원본은 `tools/third_party/pixellab_chibi24/`(남), `tools/third_party/pixellab_chibi24_female/`(여). `tools/build_character_pixellab.py`가 16x32로 잘라 시트로 조립하고 재킷·바지·머리 색만 바꿔 8색을 만든다(재현 가능).
- **앉은 자세 `characters/{m,f}_{0..7}_sit.png` (ADR-048):** 같은 PixelLab 계정에서 2026-12-09에 `animate-character`로 만든 남·여 앉는 동작의 마지막 프레임 1장씩(원본 `tools/third_party/pixellab_sit/`, Tier 1 구독 계정 = 프로젝트 소유자 계정)을 `build_character_pixellab.py`가 잘라 8색으로 재채색한 것이다. 약관 근거는 아래와 같다.
- **근거(PixelLab 이용약관, https://www.pixellab.ai/termsofservice, 최종 수정 2026-10-30 판):** 사용자가 생성물의 소유권을 가지며(§1.3, §3.3), 상업·비상업 용도로 제한 없이 사용·수정·배포할 수 있다(§1.3, §3.3). 출처 표기 의무는 없다. 약관은 무료 체험/유료 구독자를 구분하지 않는다. 제한: 생성물로 다른 AI 모델을 학습시키는 것 금지(§1.2, §3.3), 프로그램 호출은 공식 API로만(§2.2).
- **확인하지 못한 점:** §4.1이 Open RAIL-M 라이선스를 인용한다(전문 미확인). 요금제 페이지에 무료 체험 생성물의 별도 조건이 있는지는 확인하지 않았다. 약관 본문상 무료 체험이라고 공개 이용이 막히지는 않는다.

## 코드로 만드는 시각 요소 (에셋 파일 없음)

- 밤 표현(ADR-101): 화면 색 덧씌우기, 버스·택시 창문·전조등·미등·가로등·신호등 불빛 번짐은 런타임에 코드로 그린다(`client/src/game/todFx.ts`). 이미지 파일·외부 출처 없음.
- 장소 이름판(역·구·시 표지, ADR-094)은 갈무리 폰트로 캔버스에 그린다. 노선 칩은 중립 판 위의 자체 색이며 실제 로고·서체를 쓰지 않는다.

## 배경음악 `audio/bgm_calm.mp3` (ADR-105)

- **곡:** 정확한 곡 제목은 모름 — 제목 확인 필요.
- **출처:** [Pixabay](https://pixabay.com) — 올린 사람 andriig, Pixabay 번호 639298, 원본 파일명 `andriig-no-copyright-music-639298.mp3`.
- **라이선스:** Pixabay Content License. 용량을 줄이려고 모노 48kbps로 변환해 사용(약 5분 3초, 1.8MB). 원본은 `downloads/`에만 두고 커밋하지 않는다.

## 마우스 커서 `cursors/*.png` (T54)

- `tools/build_cursors.py`(Pillow)가 코드로 그린 자체 제작 그림이다. 외부 에셋·출처 표기 없음. (Kenney Cursor Pixel Pack(CC0)을 비교용으로만 봤고 쓰지 않았다.)
- 지하 승강장(R18): 직접 그린 자체 제작물, 외부 출처 없음.

## 광장 동물 `animals/*.png` (T58, ADR-131)

- 비둘기 `pigeon.png`, 고양이 `cat_{cheese,mackerel,tuxedo}.png`: [PixelLab](https://www.pixellab.ai) 2026-12-10 생성분(Tier 1 구독 계정 = 프로젝트 소유자 계정). 고양이는 `create-character-with-4-directions`(cat 템플릿, 낮은 탑다운) + 템플릿 걷기·`pixminimax` 앉기·웅크려 자기·그루밍, 비둘기는 `create-character-pro-flash`(custom 몸) + `pixminimax` 걷기·쪼기·날기. API 호출 16회(잔액 897 → 873, 생성 24건). 원본 프레임·요청 파라미터·호출 기록 `tools/third_party/pixellab_animals/`(`params.json`), 조립 `tools/build_animals.py`.
- 털색 mackerel·tuxedo는 외부 호출 없이 cheese 시트의 주황 몸 픽셀 색만 바꾼 팔레트 교체(자체 제작).
- 코드로 직접 그린 옆모습 후보(`tools/build_animals_code.py`)는 비교용으로만 남기고 게임에는 쓰지 않는다(비교 시트 `tools/third_party/pixellab_animals/compare_code_vs_pixellab.png`).
- 약관 근거는 위 캐릭터 항목과 같다(생성물 소유·상업/공개 이용 가능).

## 옛스러운 맵 `hanok_old_town` 후보 시안 (T67, 후보 단계 — 게임에는 아직 쓰지 않음)

- 문 지붕·한옥 지붕선·청사초롱 가로등·해태풍 석상: [PixelLab](https://www.pixellab.ai) 2026-12-10 생성분(Pro Flash, Tier 1 구독 계정 = 프로젝트 소유자 계정) 4장. 원본·요청 파라미터·호출 기록 `tools/third_party/pixellab_hanok_old_town/candidates/`(`raw_*`, `params.json`). 실제 문·석상·건물 복제, 상호·로고·글자 없음.
- 박석·판석·자갈 바닥, 궁궐 담, 산 능선, 소나무, 돌 벤치, 화단, 옹기, 이름판·전광판은 코드로 그림(`tools/build_hanok_old_town_candidates.py`, 외부 에셋 없음). 약관 근거는 위 PixelLab 항목과 같다.

## 세련된 도심 맵 `modern_cbd` 후보 시안 (T66, 후보 단계 — 게임에는 아직 쓰지 않음)

- 유리 초고층 외벽 1장(240x80)·유리 캠퍼스 건물 1장(240x80)·추상 조형물 1장(48x64): [PixelLab](https://www.pixellab.ai) 2026-12-10 생성분(Pro Flash, Tier 1 구독 계정 = 프로젝트 소유자 계정) 3장. 원본·요청 파라미터·비용은 `tools/third_party/pixellab_modern_cbd/candidates/`(`params.json`). 실제 작품·회사·로고를 요청하지 않았다. 약관 근거는 위 캐릭터 항목과 같다.
- 하늘, 유리 커튼월 탑, 박스형 건물, 화강석·데크 바닥, 화단, 공공자전거, 키오스크, 큐브 조형물, 이름판·전광판 자리 표시는 코드로 그림(`tools/build_modern_cbd_candidates.py`, 외부 에셋 없음). 벤치·가로등·거치대·가로수·택시·버스·정류장은 기존 `pixellab_city` 재사용.

## 옛스러운 도심 맵 `hanok_old_town` (T68, 본 제작)

- 문 지붕(96x64)·한옥 지붕선 오른쪽(240x48)·소나무 2장(48x64, 48x48): [PixelLab](https://www.pixellab.ai) 2026-12-11 생성분(Pro Flash, Tier 1 구독 계정 = 프로젝트 소유자 계정). 원본·파라미터·비용은 `tools/third_party/pixellab_hanok_old_town/candidates/`(`params.json`). 후보 단계 4장(문 지붕·한옥 지붕선·청사초롱·해태)은 위 T67 항목. 실제 작품·상호·경복궁 문 복제를 요청하지 않았다.
- 나머지(타일·담·바닥·돌 벤치·옹기·화단·불빛)는 코드로 그림(`tools/build_hanok_old_town.py`, 외부 에셋 없음).

## modern_cbd (T69)

- `cbd_*` 타일·외벽·바닥·소품: `tools/build_modern_cbd.py`가 생성. 외벽 A의 캠퍼스 조각과 조각상은 PixelLab(후보 단계 생성물, 추가 호출 없음)을 재사용.

## alley_market 을지로 변형 (T70, 변형 3, 레트로 골목)

- 공구상가 외벽(160x48)·조명가게 외벽(160x48): [PixelLab](https://www.pixellab.ai) 2026-12-11 생성분(Pro Flash, Tier 1 구독 계정 = 프로젝트 소유자 계정) 각 1장. 원본·요청 파라미터·호출 기록 `tools/third_party/pixellab_euljiro/`(`params.json`). 같은 호출에서 나온 인쇄소 외벽·포장마차 테이블 그림 2장은 게임에 쓰지 않았다(원본만 보관). 약관 근거는 위 PixelLab 항목과 같다.
- 인쇄소·노가리 선술집·가운데 상가 외벽, 셔터·타일·실외기·전선·네온·세로 간판, 포장마차 테이블 세트(`eul_table`), 맥주 박스(`eul_crates`), 밤 불빛(`alley_glow_v3`)은 코드로 그림(`tools/build_euljiro.py`, 외부 에셋 없음). 간판 글자(인쇄·공구·조명·노가리)는 갈무리11(OFL) 11x11 비트맵이며 실제 상호·브랜드·로고는 쓰지 않았다.

## trinkets 제보 보상 소품 72종 (T81·T82, ADR-165 C)

- T82(2026-12-14): 같은 방식으로 공통 48종(8묶음)과 손난로·투명 우산 다시 그리기(후보 6칸 1묶음), 읽기 약한 4칸 재시도 1묶음을 추가 생성해 총 72장(PixelLab 10회 x 5 = 50, 호출 기록은 `params.json`). 스타일 이미지는 T81과 같이 `trinkets_candidates/raw_a_try1.png`. 실제 브랜드·로고·글자 없음.
- `trinkets/<key>.png` 16x16 (T81분 24장, 위 T82 포함 총 72장): [PixelLab](https://www.pixellab.ai) 2026-12-14 생성분(Pro Flash, Tier 1 구독 계정 = 프로젝트 소유자 계정). 한 장(96x64)에 6종씩 모아 생성한 4묶음(샘플 6종은 T79 `trinkets_candidates/raw_a_try1.png`, 나머지 18종은 3묶음)을 잘라 16x16·알파 0/255로 맞춘 것. 원본·요청 파라미터·잔액 `tools/third_party/trinkets/`(`params.json`), 빌더 `tools/build_trinkets.py`. 실제 브랜드·로고·글자 없음. 약관 근거는 위 PixelLab 항목과 같다.
