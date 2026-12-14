/** 에셋 키·경로·프레임 규격의 유일한 정의처 (ADR-012). 게임 코드에서 경로 문자열을 직접 쓰지 않는다. */
import type { CharacterKind, GearProp } from '../protocol/types';

export type { CharacterKind };

export const TILE_SIZE = 16;
export const MAP_COLS = 30;
export const MAP_ROWS = 20;

const BASE = '/assets';

/** 맵 템플릿(docs/10-regions.md §4.2, ADR-084). 장소마다 쓸 템플릿이 정해지고, 템플릿별 맵 파일이 생기면 여기 한 줄씩 추가한다. */
export type MapTemplate = 'station_cross' | 'alley_market' | 'riverside_park' | 'subway_platform' | 'hanok_old_town' | 'modern_cbd' | 'office_floor';
export const DEFAULT_MAP_TEMPLATE: MapTemplate = 'station_cross';
const MAP_FILES: Partial<Record<MapTemplate, string>> = { station_cross: 'gangnam_plaza' };
/** station_cross 변형 수(tools/map_variants.py, ADR-100). 변형 0 = 강남 맵, 1~ = station_cross_v{n} */
export const STATION_CROSS_VARIANTS = 6;
/** alley_market 변형 수(R12, ADR-109). 맵은 변형 0도 alley_market_v0 */
export const ALLEY_MARKET_VARIANTS = 4;
/** alley_market 변형 3 = 을지로 레트로 골목(T70, ADR-147). 외벽 줄 alley_row_v3 에 구운 밤 불빛 alley_glow_v3 와 전용 소품(포장마차 테이블·맥주 박스)이 따라온다 */
export const EULJIRO_VARIANT = 3;
export const EULJIRO_DECOR = ['eul_table', 'eul_crates', 'alley_glow_v3'] as const;
/** riverside_park 변형 수(R14, ADR-112). 맵은 변형 0도 riverside_park_v0 */
export const RIVERSIDE_PARK_VARIANTS = 3;
/** subway_platform 변형 수(R18, ADR-120). 지하철역 307곳이 변형 0 하나를 쓰고 노선색만 바뀐다. 맵은 subway_platform_v0 */
export const SUBWAY_PLATFORM_VARIANTS = 1;
/** hanok_old_town 변형 수(T68, ADR-141·142). 0 돌담길(궁궐 담+문)·1 한옥 골목·2 혼합. 맵은 변형 0도 hanok_old_town_v0 */
export const HANOK_OLD_TOWN_VARIANTS = 3;
/** modern_cbd 변형 수(T69, ADR-144). 0 판교형(낮은 유리 사옥+데크)·1 초고층형(위쪽 차도)·2 지식산업센터형. 맵은 변형 0도 modern_cbd_v0 */
export const MODERN_CBD_VARIANTS = 3;
/** office_floor 변형 수(T74, ADR-151·153). 초대 전용 사무실(실내) 하나뿐이다. 맵은 변형 0 = office_floor_v0 */
export const OFFICE_FLOOR_VARIANTS = 1;
const validVariant = (v: number, count: number): number => (Number.isInteger(v) && v > 0 && v < count ? v : 0);
/** 변형 번호가 없거나 범위 밖이면 변형 0 */
const mapFile = (t: MapTemplate, v = 0): string => {
  if (t === 'alley_market') return `alley_market_v${validVariant(v, ALLEY_MARKET_VARIANTS)}`;
  if (t === 'riverside_park') return `riverside_park_v${validVariant(v, RIVERSIDE_PARK_VARIANTS)}`;
  if (t === 'subway_platform') return `subway_platform_v${validVariant(v, SUBWAY_PLATFORM_VARIANTS)}`;
  if (t === 'hanok_old_town') return `hanok_old_town_v${validVariant(v, HANOK_OLD_TOWN_VARIANTS)}`;
  if (t === 'modern_cbd') return `modern_cbd_v${validVariant(v, MODERN_CBD_VARIANTS)}`;
  if (t === 'office_floor') return `office_floor_v${validVariant(v, OFFICE_FLOOR_VARIANTS)}`;
  const variant = t === 'station_cross' ? validVariant(v, STATION_CROSS_VARIANTS) : 0;
  return variant === 0 ? (MAP_FILES[t] ?? 'gangnam_plaza') : `${t}_v${variant}`;
};
export const mapKey = (t: MapTemplate = DEFAULT_MAP_TEMPLATE, v = 0): string => mapFile(t, v);
export const mapUrl = (t: MapTemplate = DEFAULT_MAP_TEMPLATE, v = 0): string => `${BASE}/maps/${mapFile(t, v)}.json`;
/** 장소(template·variant 는 선택)가 쓸 맵 키. 이 키가 같으면 같은 맵·같은 decor 그림이다 */
export const mapKeyOfPlace = (p: { template?: string; variant?: number } | null | undefined): string =>
  mapKey((p?.template as MapTemplate | undefined) ?? DEFAULT_MAP_TEMPLATE, p?.variant ?? 0);
export const mapUrlOfPlace = (p: { template?: string; variant?: number } | null | undefined): string =>
  mapUrl((p?.template as MapTemplate | undefined) ?? DEFAULT_MAP_TEMPLATE, p?.variant ?? 0);

/** 바닥 타일셋을 나누는 '그림 계열': alley_market 은 alley_tiles, riverside_park 는 park_tiles, subway_platform 은 subway_tiles, hanok_old_town 은 hanok_tiles, modern_cbd 는 cbd_tiles, office_floor 는 office_tiles, 나머지는 plaza_tiles. 계열이 바뀌면 바닥 레이어·차도 연출(버스·택시)을 갈아 끼운다 */
export type TemplateFamily = 'station' | 'alley' | 'park' | 'subway' | 'hanok' | 'cbd' | 'office';
export const familyOfPlace = (p: { template?: string } | null | undefined): TemplateFamily =>
  (p?.template === 'alley_market' ? 'alley' : p?.template === 'riverside_park' ? 'park' : p?.template === 'subway_platform' ? 'subway' : p?.template === 'hanok_old_town' ? 'hanok' : p?.template === 'modern_cbd' ? 'cbd' : p?.template === 'office_floor' ? 'office' : 'station');
export const MAP = {
  key: mapKey(),
  url: mapUrl(),
  tilesetName: 'plaza_tiles',
  layers: { ground: 'ground', collision: 'collision', objects: 'objects', decor: 'decor' },
} as const;

export const TILESET = {
  key: 'tiles',
  url: `${BASE}/tiles/plaza_tiles.png`,
  frameWidth: TILE_SIZE,
  frameHeight: TILE_SIZE,
} as const;

/** 계열별 타일셋(맵 JSON의 tilesets[0].name 과 같은 이름, 텍스처 키, 파일). station 은 시작 때 불러온 TILESET, alley 는 그 장소에 들어갈 때 지연 로드 */
export const TILESETS: Record<TemplateFamily, { name: string; key: string; url: string }> = {
  station: { name: MAP.tilesetName, key: TILESET.key, url: TILESET.url },
  alley: { name: 'alley_tiles', key: 'tiles_alley', url: `${BASE}/tiles/alley_tiles.png` },
  park: { name: 'park_tiles', key: 'tiles_park', url: `${BASE}/tiles/park_tiles.png` },
  subway: { name: 'subway_tiles', key: 'tiles_subway', url: `${BASE}/tiles/subway_tiles.png` },
  hanok: { name: 'hanok_tiles', key: 'tiles_hanok', url: `${BASE}/tiles/hanok_tiles.png` },
  cbd: { name: 'cbd_tiles', key: 'tiles_cbd', url: `${BASE}/tiles/cbd_tiles.png` },
  office: { name: 'office_tiles', key: 'tiles_office', url: `${BASE}/tiles/office_tiles.png` },
};

/** 여러 칸 크기 장식 그림 (맵 objects의 type "decor_image", name = 이름, 02-architecture §4.1·ADR-046). 이미지는 `decor/{이름}.png`. */
export const DECOR_NAMES = ['street_row', 'foot_strip', 'streetlight', 'bench', 'bench_metal', 'bus_stop', 'planter_tree', 'trash_bin', 'traffic_light', 'traffic_light_y', 'traffic_light_r', 'street_tree', 'bike_rack', 'vending', 'postbox', 'bus_blue', 'bus_green', 'bus_red2', 'taxi', 'taxi_sign', 'taxi_side'] as const;
/** 변형 거리 그림(ADR-100): street_row_v1.. / foot_strip_v1.. . 변형 0은 위 street_row·foot_strip 그대로 */
export const VARIANT_DECOR_NAMES = Array.from({ length: STATION_CROSS_VARIANTS - 1 }, (_, i) => [`street_row_v${i + 1}`, `foot_strip_v${i + 1}`] as const).flat();
/** alley_market 전용 그림(R12): 템플릿 공통(발밑 띠·담장·전봇대·좌판·포장마차·상자·화분·의자)과 변형별 외벽 줄 alley_row_v{n}. 장소에 들어갈 때 지연 로드 */
export const ALLEY_COMMON_DECOR = ['alley_foot_strip', 'alley_walls', 'alley_pole', 'alley_stall_red', 'alley_stall_green', 'alley_stall_blue', 'alley_cart', 'alley_crates', 'alley_pot', 'alley_pot_row', 'alley_stool'] as const;
export const ALLEY_ROW_NAMES = Array.from({ length: ALLEY_MARKET_VARIANTS }, (_, i) => `alley_row_v${i}` as const);
/** riverside_park 전용 그림(R14): 바닥에 깔리는 그림(강둑 띠·자전거길 표시·돗자리, depth 2)과 나무·화단·생울타리·억새·운동기구·정자, 변형별 원경 park_far_v{n}. 장소에 들어갈 때 지연 로드 */
export const PARK_FLAT_DECOR = ['park_bank', 'park_mark_bike', 'park_mark_bike_l', 'park_mark_arrow', 'park_mark_arrow_l', 'park_blanket'] as const;
export const PARK_COMMON_DECOR = [...PARK_FLAT_DECOR, 'park_tree_a', 'park_tree_b', 'park_pine', 'park_flowerbed_pink', 'park_flowerbed_violet', 'park_flowerbed_red', 'park_hedge', 'park_pampas', 'park_gym_walker', 'park_gym_bars', 'park_pavilion'] as const;
export const PARK_FAR_NAMES = Array.from({ length: RIVERSIDE_PARK_VARIANTS }, (_, i) => `park_far_v${i}` as const);
/** subway_platform 전용 그림(R18): 노선색 키가 든 480x320 껍데기. 장소에 들어갈 때 지연 로드하고 노선색으로 칠한 텍스처를 쓴다(game/subwayTint.ts) */
export const SUBWAY_COMMON_DECOR = ['subway_shell'] as const;
/** hanok_old_town 전용 그림(T68): 공통 소품(청사초롱·해태·소나무 화단 2·옹기·돌 벤치)과 변형별 외벽 띠 hanok_wall_v{n}·밤 불빛 덧그림 hanok_glow_v{n}(더하기 합성, 맵 오브젝트가 아니라 외벽 띠 이름으로 찾는다)·바닥 그림 hanok_ground_v{n}(깔림). 장소에 들어갈 때 지연 로드 */
export const HANOK_COMMON_DECOR = ['hanok_lantern', 'hanok_haetae', 'hanok_pine_l', 'hanok_pine_s', 'hanok_jars', 'bench_stone'] as const;
export const HANOK_WALL_NAMES = Array.from({ length: HANOK_OLD_TOWN_VARIANTS }, (_, i) => `hanok_wall_v${i}` as const);
export const HANOK_GLOW_NAMES = Array.from({ length: HANOK_OLD_TOWN_VARIANTS }, (_, i) => `hanok_glow_v${i}` as const);
export const HANOK_GROUND_NAMES = Array.from({ length: HANOK_OLD_TOWN_VARIANTS }, (_, i) => `hanok_ground_v${i}` as const);
/** modern_cbd 전용 그림(T69): 공통 소품(화단 4종·활엽수 2·조형물·큐브 조형물·키오스크·공공자전거)과 변형별 외벽 cbd_wall_v{n}(480x64)·바닥 그림 cbd_ground_v{n}(480x256, 외벽 아랫줄·데크·차도·띠, 깔림). 장소에 들어갈 때 지연 로드 */
export const CBD_COMMON_DECOR = ['cbd_planter_88', 'cbd_planter_40', 'cbd_planter_80', 'cbd_planter_128', 'cbd_tree_a', 'cbd_tree_b', 'cbd_sculpture', 'cbd_cube', 'cbd_kiosk', 'cbd_bikes'] as const;
export const CBD_WALL_NAMES = Array.from({ length: MODERN_CBD_VARIANTS }, (_, i) => `cbd_wall_v${i}` as const);
export const CBD_GROUND_NAMES = Array.from({ length: MODERN_CBD_VARIANTS }, (_, i) => `cbd_ground_v${i}` as const);
/** office_floor 전용 그림(T74): 480x80 벽+통창 office_wall, 480x240 바닥 office_ground(깔림), 밤 덧그림 office_glow(480x320, 더하기 합성, 벽 이름으로 찾는다)와 가구(앉는 decor 3종 office_seat·office_meet·office_sofa 포함). 장소에 들어갈 때 지연 로드 */
export const OFFICE_COMMON_DECOR = ['office_wall', 'office_ground', 'office_glow', 'office_seat', 'office_meet', 'office_sofa', 'office_desk_ext_mug', 'office_desk_ext_papers', 'office_desk_ext_plant', 'office_desk_ext_cups', 'office_plant_big_a', 'office_plant_big_b', 'office_plant_small', 'office_printer', 'office_water', 'office_fridge', 'office_cabinet', 'office_trash', 'office_coffee_table', 'office_counter', 'office_counter_sink', 'office_counter_coffee', 'office_counter_kettle', 'office_counter_micro'] as const;
export type DecorName = (typeof DECOR_NAMES)[number] | (typeof SUBWAY_COMMON_DECOR)[number] | (typeof ALLEY_COMMON_DECOR)[number] | (typeof EULJIRO_DECOR)[number] | (typeof PARK_COMMON_DECOR)[number] | (typeof HANOK_COMMON_DECOR)[number] | (typeof CBD_COMMON_DECOR)[number] | (typeof OFFICE_COMMON_DECOR)[number] | `cbd_wall_v${number}` | `cbd_ground_v${number}` | `hanok_wall_v${number}` | `hanok_glow_v${number}` | `hanok_ground_v${number}` | `street_row_v${number}` | `foot_strip_v${number}` | `alley_row_v${number}` | `park_far_v${number}`;

export function isDecorName(v: unknown): v is DecorName {
  return typeof v === 'string' && ((DECOR_NAMES as readonly string[]).includes(v) || (VARIANT_DECOR_NAMES as readonly string[]).includes(v)
    || (ALLEY_COMMON_DECOR as readonly string[]).includes(v) || (EULJIRO_DECOR as readonly string[]).includes(v) || (ALLEY_ROW_NAMES as readonly string[]).includes(v)
    || (SUBWAY_COMMON_DECOR as readonly string[]).includes(v) || (PARK_COMMON_DECOR as readonly string[]).includes(v) || (PARK_FAR_NAMES as readonly string[]).includes(v)
    || (HANOK_COMMON_DECOR as readonly string[]).includes(v) || (HANOK_WALL_NAMES as readonly string[]).includes(v) || (HANOK_GLOW_NAMES as readonly string[]).includes(v) || (HANOK_GROUND_NAMES as readonly string[]).includes(v)
    || (OFFICE_COMMON_DECOR as readonly string[]).includes(v) || (CBD_COMMON_DECOR as readonly string[]).includes(v) || (CBD_WALL_NAMES as readonly string[]).includes(v) || (CBD_GROUND_NAMES as readonly string[]).includes(v));
}

/** 바닥에 깔리는 그림(캐릭터 아래 depth 2): 발밑 띠·골목 담장·공원 강둑 띠와 바닥 표시 (ADR-054, R12, R14) */
export function isGroundDecor(name: string): boolean {
  return name.startsWith('foot_strip') || name === 'alley_foot_strip' || name === 'alley_walls' || (PARK_FLAT_DECOR as readonly string[]).includes(name) || name === 'subway_shell' || name.startsWith('hanok_ground') || name.startsWith('cbd_ground') || name === 'office_ground';
}

/** 장소가 시작 때 불러온 것 말고 새로 필요로 하는 decor 그림 이름(station_cross 변형 0이면 없다: 처음부터 로드돼 있다) */
export function variantDecorNames(p: { template?: string; variant?: number } | null | undefined): DecorName[] {
  const v = p?.variant ?? 0;
  if (p?.template === 'alley_market') { const n = validVariant(v, ALLEY_MARKET_VARIANTS); return [...ALLEY_COMMON_DECOR, `alley_row_v${n}`, ...(n === EULJIRO_VARIANT ? EULJIRO_DECOR : [])]; }
  if (p?.template === 'subway_platform') return [...SUBWAY_COMMON_DECOR];
  if (p?.template === 'hanok_old_town') { const n = validVariant(v, HANOK_OLD_TOWN_VARIANTS); return [...HANOK_COMMON_DECOR, `hanok_wall_v${n}`, `hanok_glow_v${n}`, `hanok_ground_v${n}`]; }
  if (p?.template === 'modern_cbd') { const n = validVariant(v, MODERN_CBD_VARIANTS); return [...CBD_COMMON_DECOR, `cbd_wall_v${n}`, `cbd_ground_v${n}`]; }
  if (p?.template === 'office_floor') return [...OFFICE_COMMON_DECOR];
  if (p?.template === 'riverside_park') return [...PARK_COMMON_DECOR, `park_far_v${validVariant(v, RIVERSIDE_PARK_VARIANTS)}`];
  return Number.isInteger(v) && v > 0 && v < STATION_CROSS_VARIANTS ? [`street_row_v${v}`, `foot_strip_v${v}`] : [];
}

export function decorKey(name: DecorName): string {
  return `decor_${name}`;
}

export function decorUrl(name: DecorName): string {
  return `${BASE}/decor/${name}.png`;
}

/** 캐릭터 종류: 남(m)·여(f). 입장 때 고른다 (ADR-041). 서버 허용값과 같다. */
export const CHARACTER_KINDS: readonly CharacterKind[] = ['m', 'f'];
export const DEFAULT_CHARACTER_KIND: CharacterKind = 'm';

export function isCharacterKind(v: unknown): v is CharacterKind {
  return typeof v === 'string' && (CHARACTER_KINDS as readonly string[]).includes(v);
}

/** 캐릭터 색 변형 수 (옷·머리 색만 다른 시트 {m,f}_0..N-1.png, ADR-035·041) */
export const CHARACTER_VARIANTS = 8;

/**
 * 몸 시트 에셋 이름. `hair`는 헤어스타일 몸 id(T86, ADR-171): 없으면(null·undefined) 기본 머리 몸이고,
 * 있으면 `characters/<hair>/{kind}_{v}*.png` 이다(`hair_buzz`·…·모자용 변형 `hair_pony_hat`·`hair_bun_hat`). 기본 머리 몸은 부팅 때 전부 불러오고
 * 헤어스타일 몸은 그 스타일을 입은 사람이 나타날 때 지연 로드한다.
 */
export function characterKey(kind: CharacterKind, variant: number, hair?: string | null): string {
  return hair ? `character_${hair}_${kind}_${variant}` : `character_${kind}_${variant}`;
}

const characterDir = (hair?: string | null): string => (hair ? `${BASE}/characters/${hair}` : `${BASE}/characters`);

export function characterUrl(kind: CharacterKind, variant: number, hair?: string | null): string {
  return `${characterDir(hair)}/${kind}_${variant}.png`;
}

/** 벤치에 앉은 자세 프레임(정면 1장, 16x32, 변형마다 {kind}_{v}_sit.png, ADR-048) */
export function characterSitKey(kind: CharacterKind, variant: number, hair?: string | null): string {
  return `${characterKey(kind, variant, hair)}_sit`;
}

export function characterSitUrl(kind: CharacterKind, variant: number, hair?: string | null): string {
  return `${characterDir(hair)}/${kind}_${variant}_sit.png`;
}

/** 뒷모습 앉은 자세(위를 보고 앉음, 16x32 1장, T74·ADR-154): 사무실 책상·회의 테이블 앉는 칸에서 쓴다. {kind}_{v}_sit_n.png */
export function characterSitBackKey(kind: CharacterKind, variant: number, hair?: string | null): string {
  return `${characterKey(kind, variant, hair)}_sit_n`;
}

export function characterSitBackUrl(kind: CharacterKind, variant: number, hair?: string | null): string {
  return `${characterDir(hair)}/${kind}_${variant}_sit_n.png`;
}

/** 캐릭터 시트: 행 = 하·좌·우·상, 열 = 대기·걷기 6프레임 (docs/06 §1, ADR-040). 변형마다 같은 규격의 시트가 하나씩 있다. */
export const CHARACTER = {
  variants: CHARACTER_VARIANTS,
  frameWidth: 16,
  frameHeight: 32,
  /** 프레임 위쪽 투명 여유(px). 머리 꼭대기는 프레임 y=2(여)·3(남)이다 (PixelLab 치비, ADR-040·041). 이름표 위치 계산용. */
  headTop: 2,
  /** 앉은 프레임({kind}_{v}_sit.png)에서 머리 꼭대기 행(ADR-048) */
  sitHeadTop: 10,
  directions: ['down', 'left', 'right', 'up'] as const,
  columns: 7,
  idleColumn: 0,
  walkColumns: [1, 2, 3, 4, 5, 6] as const,
  /** 걷기 6프레임 = 두 걸음(STEP_MS 120ms×2 ≈ 240ms)에 한 주기에 가깝게: 20fps ≈ 300ms 주기. */
  walkFrameRate: 20,
} as const;

export type Direction = (typeof CHARACTER.directions)[number];

/** 방향·열 → 스프라이트시트 프레임 인덱스 */
export function characterFrame(dir: Direction, column: number): number {
  return CHARACTER.directions.indexOf(dir) * CHARACTER.columns + column;
}

/** 꾸미기 옷 레이어 에셋(ADR-073, docs/06 wardrobe 키 규칙): `wardrobe/{부위}/{키}_{m|f}.png`(캐릭터 시트와 같은 규격) + `_sit.png`(16x32 1장) */
export type WardrobePart = 'hair' | 'top' | 'bottom' | 'hat' | 'face' | 'bag';
/** 꾸미기 창 탭 순서. 'face'는 안경(T84, ADR-170), 'hair'는 헤어스타일(T86, ADR-171: 옷 레이어가 아니라 몸 시트를 통째로 바꾼다) */
export const WARDROBE_PARTS: readonly WardrobePart[] = ['hair', 'top', 'bottom', 'hat', 'face', 'bag'];

export function wardrobeKey(key: string, kind: CharacterKind): string {
  return `wardrobe_${key}_${kind}`;
}

export function wardrobeSitKey(key: string, kind: CharacterKind): string {
  return `wardrobe_${key}_${kind}_sit`;
}

export function wardrobeUrl(part: WardrobePart, key: string, kind: CharacterKind, sit: boolean | 'back' = false): string {
  return `${BASE}/wardrobe/${part}/${key}_${kind}${sit === 'back' ? '_sit_n' : sit ? '_sit' : ''}.png`;
}

/** 초대 방 정장(서버 wardrobe.OFFICE_SUIT 와 같다)의 옷 레이어: 뒷모습 앉은 그림은 이 옷에만 만들어 둔다 */
export const OFFICE_SUIT_LAYERS = [['top', 'top_suit'], ['bottom', 'bottom_slacks']] as const;

/** 옷 레이어 뒷모습 앉은 그림 키(정장 상의·하의에만 있다) */
export function wardrobeSitBackKey(key: string, kind: CharacterKind): string {
  return `wardrobe_${key}_${kind}_sit_n`;
}

/** gear_props ↔ props/*.png (docs/06 §2). NONE은 이미지가 없다. */
export const PROP_FILES: Record<Exclude<GearProp, 'NONE'>, string> = {
  UMBRELLA: 'umbrella.png',
  MUFFLER: 'muffler.png',
  GLOVES: 'gloves.png',
  LIGHT_JACKET: 'light_jacket.png',
  HEAVY_COAT: 'heavy_coat.png',
  MASK_OR_TISSUE: 'mask_tissue.png',
};

export const PROP_SIZE = 16;

export function propKey(prop: Exclude<GearProp, 'NONE'>): string {
  return `prop_${prop}`;
}

export function propUrl(prop: Exclude<GearProp, 'NONE'>): string {
  return `${BASE}/props/${PROP_FILES[prop]}`;
}

export const PROP_ORDER = Object.keys(PROP_FILES) as Exclude<GearProp, 'NONE'>[];

/** 캔버스 위 월드 텍스트(이름표·말풍선) 폰트: 갈무리 Galmuri11, SIL OFL 1.1 (ADR-031). 기준 크기 12px(갈무리는 12px 격자 — 11px로 그리면 'ㅊ' 가로획·'ㅌ' 가운데 획이 사라진다, T50)의 정수배로만 쓴다. */
export const FONT = {
  family: 'Galmuri11',
  url: `${BASE}/fonts/Galmuri11.woff2`,
  licenseUrl: `${BASE}/fonts/OFL.txt`,
  basePx: 12,
} as const;

/** 배경음악(ADR-105). 키 → 파일. 날씨별 곡(빗소리·눈)이 생기면 여기에 키를 더하고 `pickBgmKey`만 바꾼다. 경로 규칙: `audio/{키}.mp3` */
export const BGM_FILES = { bgm_calm: `${BASE}/audio/bgm_calm.mp3` } as const;
export type BgmKey = keyof typeof BGM_FILES;

/**
 * 광장 동물(T58, ADR-131 2단계): 비둘기 시트 1장 + 고양이 털색 3장. 모두 `tools/build_animals.py` 가 PixelLab 원본으로 조립한 시트이고
 * 열 = 프레임 4개, 행 = 아래 ANIMAL_ROW. 비둘기·고양이 모두 '왼쪽'과 '오른쪽'을 따로 그린 행이 있는 것(걷기·서기)과 왼쪽만 있는 것(쪼기·날기·앉기·자기·그루밍)이 있고, 왼쪽만 있는 행은 오른쪽을 볼 때 좌우 반전한다.
 */
export const ANIMAL = {
  cols: 4,
  pigeon: { key: 'animal_pigeon', url: `${BASE}/animals/pigeon.png`, frameWidth: 20, frameHeight: 15 },
  cat: { frameWidth: 30, frameHeight: 21, coats: ['cheese', 'mackerel', 'tuxedo'] as const },
} as const;
export type CatCoat = (typeof ANIMAL.cat.coats)[number];
export const catSheetKey = (coat: CatCoat): string => `animal_cat_${coat}`;
export const catSheetUrl = (coat: CatCoat): string => `${BASE}/animals/cat_${coat}.png`;
/** 시트 행 번호. 방향 행은 하·좌·우·상 순서의 열 0~3(서기) 또는 방향마다 한 행(걷기) */
export const PIGEON_ROW = { stand: 0, walk: { down: 1, left: 2, right: 3, up: 4 }, peck: 5, fly: 6 } as const;
export const CAT_ROW = { walk: { down: 0, left: 1, right: 2, up: 3 }, stand: 4, sit: 5, sleep: 6, groom: 7 } as const;
