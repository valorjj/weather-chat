/**
 * 맵 objects 레이어의 연출 위치 오브젝트(ADR-088, 02-architecture §4.1)를 읽는 순수 함수.
 * 전광판·버스 차선·횡단보도·택시 베이는 맵마다 위치가 다르거나 아예 없을 수 있어 코드에 박지 않고 맵에서 받는다.
 * 오브젝트가 없으면 해당 기능은 꺼진다(차도 없는 맵 = 버스·택시 없음). 좌표·크기는 모두 픽셀.
 */

/** Phaser/Tiled 오브젝트 중 쓰는 필드만. properties는 Tiled 배열 또는 이미 풀린 객체 둘 다 받는다 */
export interface TiledObj {
  type?: string;
  name?: string;
  x?: number;
  y?: number;
  width?: number;
  height?: number;
  properties?: { name: string; value: unknown }[] | Record<string, unknown>;
}

export interface Rect { x: number; y: number; w: number; h: number }

export interface LaneSpec {
  y: number; // 버스 그림 윗변
  dir: 1 | -1; // -1 서쪽(왼쪽), 1 동쪽
  speed: number; // px/s
  gapMs: [number, number];
  stopX?: number; // 정차 위치(버스 왼쪽 x). 서쪽 진행 차선에서만 쓴다
  taxiEvery?: number; // N번째 차량마다 버스 대신 택시(옆모습)가 지나간다(modern_cbd 위쪽 차도, T69). 없으면 버스만
}

export interface TaxiBaySpec extends Rect { laneFrontY: number }

export interface MapFeatures {
  billboard: Rect | null;
  lanes: LaneSpec[];
  crosswalk: Rect | null;
  taxiBay: TaxiBaySpec | null;
  /** 장소 이름판 슬롯(R7). 판은 이 사각형의 아래 가운데에 붙는다. 없으면 이름판을 그리지 않는다 */
  placeSign: Rect | null;
  /** 지하 승강장의 출입구 안내판 슬롯(R18, ADR-122). 판은 사각형 바닥(밑동 줄 아래 가장자리) 왼쪽에 서고 높이는 내용에 따른다. 없으면 안 그린다 */
  entranceSign: Rect | null;
  /** 실내 맵의 통창 사각형(T74, office_floor). 비·눈·하늘 톤은 이 안에만 보인다(이름판·전광판 슬롯은 뺀다, game/officeWindows.ts). 없으면 야외 맵 */
  windows: Rect[];
}

function props(o: TiledObj): Record<string, unknown> {
  const p = o.properties;
  if (!p) return {};
  if (Array.isArray(p)) return Object.fromEntries(p.map((q) => [q.name, q.value]));
  return p;
}

const num = (v: unknown): number | null => (typeof v === 'number' && Number.isFinite(v) ? v : null);

function rectOf(o: TiledObj): Rect | null {
  const x = num(o.x), y = num(o.y), w = num(o.width), h = num(o.height);
  if (x === null || y === null || w === null || h === null || w <= 0 || h <= 0) return null;
  return { x, y, w, h };
}

function laneOf(o: TiledObj): LaneSpec | null {
  const p = props(o);
  const y = num(o.y), speed = num(p.speed), dir = num(p.dir);
  const gmin = num(p.gap_min), gmax = num(p.gap_max);
  if (y === null || speed === null || speed <= 0 || (dir !== 1 && dir !== -1) || gmin === null || gmax === null || gmax < gmin) return null;
  const stop = num(p.stop_x), taxi = num(p.taxi_every);
  return { y, dir, speed, gapMs: [gmin, gmax], ...(stop !== null && dir === -1 ? { stopX: stop } : {}), ...(taxi !== null && taxi >= 2 ? { taxiEvery: Math.floor(taxi) } : {}) };
}

/** 첫 오브젝트만 쓰는 단일 항목(전광판·횡단보도·택시 베이), 차선은 모두 모아 y 오름차순 */
export function parseMapFeatures(objs: readonly TiledObj[]): MapFeatures {
  const ofType = (t: string): TiledObj[] => objs.filter((o) => o.type === t);
  const billboard = ofType('billboard').map(rectOf).find((r) => r !== null) ?? null;
  const crosswalk = ofType('crosswalk').map(rectOf).find((r) => r !== null) ?? null;
  let taxiBay: TaxiBaySpec | null = null;
  for (const o of ofType('taxi_bay')) {
    const r = rectOf(o), front = num(props(o).lane_front_y);
    if (r && front !== null) { taxiBay = { ...r, laneFrontY: front }; break; }
  }
  const lanes = ofType('bus_lane').map(laneOf).filter((l): l is LaneSpec => l !== null).sort((a, b) => a.y - b.y);
  const placeSign = ofType('place_sign').map(rectOf).find((r) => r !== null) ?? null;
  const entranceSign = ofType('entrance_sign').map(rectOf).find((r) => r !== null) ?? null;
  const windows = ofType('window').map(rectOf).filter((r): r is Rect => r !== null);
  return { billboard, lanes, crosswalk, taxiBay, placeSign, entranceSign, windows };
}

/** 칸 (tx, ty)가 사각형 안인가 (칸 왼쪽 위 픽셀 기준) */
export function tileInRect(tx: number, ty: number, r: Rect, tile: number): boolean {
  const px = tx * tile, py = ty * tile;
  return px >= r.x && px < r.x + r.w && py >= r.y && py < r.y + r.h;
}

/** 사각형 안(여유 margin px)에 점이 있는가 — 전광판 탭 판정 */
export function pointInRect(px: number, py: number, r: Rect, margin = 0): boolean {
  return px >= r.x - margin && px < r.x + r.w + margin && py >= r.y - margin && py < r.y + r.h + margin;
}
