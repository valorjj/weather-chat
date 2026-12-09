/** 에셋 키·경로·프레임 규격의 유일한 정의처 (ADR-012). 게임 코드에서 경로 문자열을 직접 쓰지 않는다. */
import type { GearProp } from '../protocol/types';

export const TILE_SIZE = 16;
export const MAP_COLS = 30;
export const MAP_ROWS = 20;

const BASE = '/assets';

export const MAP = {
  key: 'gangnam_plaza',
  url: `${BASE}/maps/gangnam_plaza.json`,
  tilesetName: 'placeholder_tiles',
  layers: { ground: 'ground', collision: 'collision', objects: 'objects', decor: 'decor' },
} as const;

export const TILESET = {
  key: 'tiles',
  url: `${BASE}/tiles/placeholder_tiles.png`,
  frameWidth: TILE_SIZE,
  frameHeight: TILE_SIZE,
} as const;

/** 캐릭터 색 변형 수 (옷·머리 색만 다른 시트 character_0..N-1.png, ADR-035) */
export const CHARACTER_VARIANTS = 8;

export function characterKey(variant: number): string {
  return `character_${variant}`;
}

export function characterUrl(variant: number): string {
  return `${BASE}/characters/character_${variant}.png`;
}

/** 캐릭터 시트: 행 = 하·좌·우·상, 열 = 대기·걷기1·걷기2 (docs/06 §1). 변형마다 같은 규격의 시트가 하나씩 있다. */
export const CHARACTER = {
  variants: CHARACTER_VARIANTS,
  frameWidth: 16,
  frameHeight: 32,
  /** 프레임 위쪽 투명 여유(px). 머리 꼭대기는 프레임 y=10이다. 이름표 위치 계산용. */
  headTop: 10,
  directions: ['down', 'left', 'right', 'up'] as const,
  columns: 3,
  idleColumn: 0,
  walkColumns: [1, 2] as const,
} as const;

export type Direction = (typeof CHARACTER.directions)[number];

/** 방향·열 → 스프라이트시트 프레임 인덱스 */
export function characterFrame(dir: Direction, column: number): number {
  return CHARACTER.directions.indexOf(dir) * CHARACTER.columns + column;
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

/** 소품 거치대 받침 (16x16). 맵의 모든 prop_stand 위치에 항상 그려진다. (docs/06 §2) */
export const STAND_KEY = 'prop_stand_base';
export const STAND_URL = `${BASE}/props/stand.png`;

/** 캔버스 위 월드 텍스트(이름표·말풍선) 폰트: 갈무리 Galmuri11, SIL OFL 1.1 (ADR-031). 기준 크기 11px의 정수배로만 쓴다. */
export const FONT = {
  family: 'Galmuri11',
  url: `${BASE}/fonts/Galmuri11.woff2`,
  licenseUrl: `${BASE}/fonts/OFL.txt`,
  basePx: 11,
} as const;
