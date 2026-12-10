/** 에셋 키·경로·프레임 규격의 유일한 정의처 (ADR-012). 게임 코드에서 경로 문자열을 직접 쓰지 않는다. */
import type { CharacterKind, GearProp } from '../protocol/types';

export type { CharacterKind };

export const TILE_SIZE = 16;
export const MAP_COLS = 30;
export const MAP_ROWS = 20;

const BASE = '/assets';

/** 맵 템플릿(docs/10-regions.md §4.2, ADR-084). 장소마다 쓸 템플릿이 정해지고, 템플릿별 맵 파일이 생기면 여기 한 줄씩 추가한다. */
export type MapTemplate = 'station_cross' | 'alley_market' | 'riverside_park' | 'subway_platform';
export const DEFAULT_MAP_TEMPLATE: MapTemplate = 'station_cross';
const MAP_FILES: Partial<Record<MapTemplate, string>> = { station_cross: 'gangnam_plaza' };
/** station_cross 변형 수(tools/map_variants.py, ADR-100). 변형 0 = 강남 맵, 1~ = station_cross_v{n} */
export const STATION_CROSS_VARIANTS = 6;
/** alley_market 변형 수(R12, ADR-109). 맵은 변형 0도 alley_market_v0 */
export const ALLEY_MARKET_VARIANTS = 3;
/** riverside_park 변형 수(R14, ADR-112). 맵은 변형 0도 riverside_park_v0 */
export const RIVERSIDE_PARK_VARIANTS = 3;
/** subway_platform 변형 수(R18, ADR-120). 지하철역 307곳이 변형 0 하나를 쓰고 노선색만 바뀐다. 맵은 subway_platform_v0 */
export const SUBWAY_PLATFORM_VARIANTS = 1;
const validVariant = (v: number, count: number): number => (Number.isInteger(v) && v > 0 && v < count ? v : 0);
/** 변형 번호가 없거나 범위 밖이면 변형 0 */
const mapFile = (t: MapTemplate, v = 0): string => {
  if (t === 'alley_market') return `alley_market_v${validVariant(v, ALLEY_MARKET_VARIANTS)}`;
  if (t === 'riverside_park') return `riverside_park_v${validVariant(v, RIVERSIDE_PARK_VARIANTS)}`;
  if (t === 'subway_platform') return `subway_platform_v${validVariant(v, SUBWAY_PLATFORM_VARIANTS)}`;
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

/** 바닥 타일셋을 나누는 '그림 계열': alley_market 은 alley_tiles, riverside_park 는 park_tiles, subway_platform 은 subway_tiles, 나머지는 plaza_tiles. 계열이 바뀌면 바닥 레이어·차도 연출(버스·택시)을 갈아 끼운다 */
export type TemplateFamily = 'station' | 'alley' | 'park' | 'subway';
export const familyOfPlace = (p: { template?: string } | null | undefined): TemplateFamily =>
  (p?.template === 'alley_market' ? 'alley' : p?.template === 'riverside_park' ? 'park' : p?.template === 'subway_platform' ? 'subway' : 'station');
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
};

/** 여러 칸 크기 장식 그림 (맵 objects의 type "decor_image", name = 이름, 02-architecture §4.1·ADR-046). 이미지는 `decor/{이름}.png`. */
export const DECOR_NAMES = ['street_row', 'foot_strip', 'streetlight', 'bench', 'bus_stop', 'planter_tree', 'trash_bin', 'traffic_light', 'traffic_light_y', 'traffic_light_r', 'street_tree', 'bike_rack', 'vending', 'postbox', 'bus_blue', 'bus_green', 'bus_red2', 'taxi', 'taxi_sign', 'taxi_side'] as const;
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
export type DecorName = (typeof DECOR_NAMES)[number] | (typeof SUBWAY_COMMON_DECOR)[number] | (typeof ALLEY_COMMON_DECOR)[number] | (typeof PARK_COMMON_DECOR)[number] | `street_row_v${number}` | `foot_strip_v${number}` | `alley_row_v${number}` | `park_far_v${number}`;

export function isDecorName(v: unknown): v is DecorName {
  return typeof v === 'string' && ((DECOR_NAMES as readonly string[]).includes(v) || (VARIANT_DECOR_NAMES as readonly string[]).includes(v)
    || (ALLEY_COMMON_DECOR as readonly string[]).includes(v) || (ALLEY_ROW_NAMES as readonly string[]).includes(v)
    || (SUBWAY_COMMON_DECOR as readonly string[]).includes(v) || (PARK_COMMON_DECOR as readonly string[]).includes(v) || (PARK_FAR_NAMES as readonly string[]).includes(v));
}

/** 바닥에 깔리는 그림(캐릭터 아래 depth 2): 발밑 띠·골목 담장·공원 강둑 띠와 바닥 표시 (ADR-054, R12, R14) */
export function isGroundDecor(name: string): boolean {
  return name.startsWith('foot_strip') || name === 'alley_foot_strip' || name === 'alley_walls' || (PARK_FLAT_DECOR as readonly string[]).includes(name) || name === 'subway_shell';
}

/** 장소가 시작 때 불러온 것 말고 새로 필요로 하는 decor 그림 이름(station_cross 변형 0이면 없다: 처음부터 로드돼 있다) */
export function variantDecorNames(p: { template?: string; variant?: number } | null | undefined): DecorName[] {
  const v = p?.variant ?? 0;
  if (p?.template === 'alley_market') return [...ALLEY_COMMON_DECOR, `alley_row_v${validVariant(v, ALLEY_MARKET_VARIANTS)}`];
  if (p?.template === 'subway_platform') return [...SUBWAY_COMMON_DECOR];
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

export function characterKey(kind: CharacterKind, variant: number): string {
  return `character_${kind}_${variant}`;
}

export function characterUrl(kind: CharacterKind, variant: number): string {
  return `${BASE}/characters/${kind}_${variant}.png`;
}

/** 벤치에 앉은 자세 프레임(정면 1장, 16x32, 변형마다 {kind}_{v}_sit.png, ADR-048) */
export function characterSitKey(kind: CharacterKind, variant: number): string {
  return `character_${kind}_${variant}_sit`;
}

export function characterSitUrl(kind: CharacterKind, variant: number): string {
  return `${BASE}/characters/${kind}_${variant}_sit.png`;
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
export type WardrobePart = 'top' | 'bottom' | 'hat' | 'bag';
export const WARDROBE_PARTS: readonly WardrobePart[] = ['top', 'bottom', 'hat', 'bag'];

export function wardrobeKey(key: string, kind: CharacterKind): string {
  return `wardrobe_${key}_${kind}`;
}

export function wardrobeSitKey(key: string, kind: CharacterKind): string {
  return `wardrobe_${key}_${kind}_sit`;
}

export function wardrobeUrl(part: WardrobePart, key: string, kind: CharacterKind, sit = false): string {
  return `${BASE}/wardrobe/${part}/${key}_${kind}${sit ? '_sit' : ''}.png`;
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
