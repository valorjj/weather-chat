/**
 * 제보 보상 소품의 그림·움직임 규칙(ADR-165 C, ADR-167). DOM·Phaser 없음(vitest로 시험).
 * 본 그림은 `public/assets/trinkets/<key>.png`(16x16, T79가 만든다). 파일이 없으면 아래 코드로 그린
 * 임시 자리표시를 쓴다 → 파일이 생기면 코드 변경 없이 바뀐다.
 */
export const TRINKET_SIZE = 16;

export const trinketUrl = (key: string): string => `/assets/trinkets/${key}.png`;
export const trinketTexKey = (key: string): string => `trinket:${key}`;

/** 같은 문자열이면 늘 같은 수(FNV-1a) */
function hash(s: string): number {
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193); }
  return h >>> 0;
}

function mulberry(seed: number): () => number {
  let a = seed;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function hsl(h: number, s: number, l: number): string {
  const k = (n: number) => (n + h / 30) % 12;
  const a = s * Math.min(l, 1 - l);
  const f = (n: number) => l - a * Math.max(-1, Math.min(k(n) - 3, Math.min(9 - k(n), 1)));
  const hex = (x: number) => Math.round(x * 255).toString(16).padStart(2, '0');
  return `#${hex(f(0))}${hex(f(8))}${hex(f(4))}`;
}

export type PlaceholderPixels = (string | null)[][];

/** 임시 자리표시 16x16: 키로 정해지는 좌우대칭 도트 덩어리 + 어두운 테두리 + 밝은 점 */
export function placeholderPixels(key: string): PlaceholderPixels {
  const rnd = mulberry(hash(key));
  const hue = Math.floor(rnd() * 360);
  const fill = hsl(hue, 0.65, 0.62);
  const shade = hsl(hue, 0.6, 0.45);
  const light = hsl(hue, 0.7, 0.82);
  const edge = '#0a0d13';
  const body: boolean[][] = Array.from({ length: TRINKET_SIZE }, () => Array<boolean>(TRINKET_SIZE).fill(false));
  for (let y = 3; y <= 12; y++) {
    const half = 2 + Math.floor(rnd() * 4); // 한쪽 폭 2~5칸
    for (let dx = 0; dx < half; dx++) { body[y]![7 - dx] = true; body[y]![8 + dx] = true; }
  }
  const out: PlaceholderPixels = Array.from({ length: TRINKET_SIZE }, () => Array<string | null>(TRINKET_SIZE).fill(null));
  for (let y = 0; y < TRINKET_SIZE; y++) {
    for (let x = 0; x < TRINKET_SIZE; x++) {
      if (body[y]![x]) out[y]![x] = y >= 9 ? shade : fill;
      else if (body[y - 1]?.[x] || body[y + 1]?.[x] || body[y]?.[x - 1] || body[y]?.[x + 1]) out[y]![x] = edge;
    }
  }
  const hx = 5 + Math.floor(rnd() * 3);
  if (body[5]![hx]) out[5]![hx] = light;
  if (body[6]![hx]) out[6]![hx] = light;
  return out;
}

/** 걷기·앉기·뒷모습 모두 같은 자리: 머리 옆(오른쪽), 어깨 높이. 머리 꼭대기에서 아래로 BELOW px */
/** 게임 안 표시 크기(px). 원본 16px을 3/4로 — 캐릭터(16x32) 옆에서 너무 크지 않게, 2·3·4배 화면에서도 원본 픽셀이 빠지지 않는다 */
export const TRINKET_DISPLAY_PX = 12;
export const TRINKET_SIDE_PX = 12;
export const TRINKET_BELOW_HEAD_PX = 10;
const BOB_PERIOD_MS = 1800;
const BOB_AMPLITUDE_PX = 2;

/** 천천히 위아래로 둥둥(정수 px). 움직임 줄이기 설정이면 가만히 */
export function trinketBob(timeMs: number, reduced: boolean): number {
  if (reduced) return 0;
  return Math.round(Math.sin((timeMs / BOB_PERIOD_MS) * Math.PI * 2) * BOB_AMPLITUDE_PX) + 0; // +0: -0 을 0으로
}

/** 캐릭터 발밑·머리 꼭대기 y(화면 px)에서 소품 중심 위치 */
export function trinketPosition(spriteX: number, headTopY: number, timeMs: number, reduced: boolean): { x: number; y: number } {
  return { x: spriteX + TRINKET_SIDE_PX, y: headTopY + TRINKET_BELOW_HEAD_PX + trinketBob(timeMs, reduced) };
}

/** 소품 key로 쓸 수 있는 값인가(서버가 준 값을 파일 경로에 넣기 전에 거른다) */
export const isTrinketKey = (v: unknown): v is string => typeof v === 'string' && /^[a-z][a-z0-9_]{1,31}$/.test(v);
