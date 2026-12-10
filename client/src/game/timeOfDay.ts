/**
 * 시간대(아침·낮·저녁·밤) 계산 (ADR-101). 장소 위도·경도로 그날 일출·일몰을 외부 호출 없이 계산(NOAA 식)하고,
 * 그 시각으로 시간대와 화면 색·밤 불빛 세기를 정하는 순수 함수 모음. 시간은 KST(UTC+9) 기준이다.
 */

/** 좌표를 못 받았을 때 쓰는 서울 시청 */
export const SEOUL_CITY_HALL = { lat: 37.5665, lon: 126.978 } as const;

/**
 * 시간대 경계(잠정값, ADR-101 — 화면을 보고 사용자가 조정한다). 이 상수 한 곳만 고치면 된다. 단위 = 분.
 * 아침 = 일출 −30 ~ +90, 낮 = 그 뒤 ~ 일몰 −60, 저녁 = 일몰 −60 ~ +30, 밤 = 그 밖.
 */
export const TOD = {
  morningStartMin: -30, // 일출 기준
  morningEndMin: 90, // 일출 기준
  eveningStartMin: -60, // 일몰 기준
  eveningEndMin: 30, // 일몰 기준
  /** 경계 앞뒤로 색이 섞이는 총 길이(분). 경계를 가운데 두고 ±절반 */
  blendMin: 20,
} as const;

export type TimeOfDay = 'morning' | 'day' | 'evening' | 'night';
export const TIMES_OF_DAY: readonly TimeOfDay[] = ['morning', 'day', 'evening', 'night'];

export const KST_OFFSET_MS = 9 * 3600_000;
const MIN = 60_000;

export interface SunTimes { sunrise: number; sunset: number } // epoch ms

const rad = (d: number): number => (d * Math.PI) / 180;
const deg = (r: number): number => (r * 180) / Math.PI;

/** 그 KST 날짜(y, m=1~12, d)의 일출·일몰(epoch ms). 극지방처럼 해가 뜨지 않거나 지지 않으면 null */
export function sunTimesKst(year: number, month: number, day: number, lat: number, lon: number): SunTimes | null {
  const dayStartUtc = Date.UTC(year, month - 1, day) - KST_OFFSET_MS; // KST 0시
  const noonUtc = dayStartUtc + 12 * 3600_000; // KST 정오로 태양 위치를 구한다
  const jd = noonUtc / 86400_000 + 2440587.5;
  const t = (jd - 2451545) / 36525;
  const l0 = (((280.46646 + t * (36000.76983 + t * 0.0003032)) % 360) + 360) % 360;
  const m = 357.52911 + t * (35999.05029 - 0.0001537 * t);
  const e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t);
  const c = Math.sin(rad(m)) * (1.914602 - t * (0.004817 + 0.000014 * t))
    + Math.sin(rad(2 * m)) * (0.019993 - 0.000101 * t) + Math.sin(rad(3 * m)) * 0.000289;
  const trueLong = l0 + c;
  const omega = 125.04 - 1934.136 * t;
  const app = trueLong - 0.00569 - 0.00478 * Math.sin(rad(omega));
  const obliq = 23 + (26 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60) / 60 + 0.00256 * Math.cos(rad(omega));
  const decl = Math.asin(Math.sin(rad(obliq)) * Math.sin(rad(app)));
  const y = Math.tan(rad(obliq) / 2) ** 2;
  const eqTime = 4 * deg(y * Math.sin(2 * rad(l0)) - 2 * e * Math.sin(rad(m))
    + 4 * e * y * Math.sin(rad(m)) * Math.cos(2 * rad(l0)) - 0.5 * y * y * Math.sin(4 * rad(l0))
    - 1.25 * e * e * Math.sin(2 * rad(m)));
  const cosHa = Math.cos(rad(90.833)) / (Math.cos(rad(lat)) * Math.cos(decl)) - Math.tan(rad(lat)) * Math.tan(decl);
  if (!(cosHa >= -1 && cosHa <= 1)) return null;
  const ha = deg(Math.acos(cosHa));
  const riseUtcMin = 720 - 4 * (lon + ha) - eqTime;
  const setUtcMin = 720 - 4 * (lon - ha) - eqTime;
  const utcMidnight = Date.UTC(year, month - 1, day);
  return { sunrise: utcMidnight + riseUtcMin * MIN, sunset: utcMidnight + setUtcMin * MIN };
}

/** epoch ms → KST 달력 날짜 */
export function kstDate(nowMs: number): { year: number; month: number; day: number } {
  const d = new Date(nowMs + KST_OFFSET_MS);
  return { year: d.getUTCFullYear(), month: d.getUTCMonth() + 1, day: d.getUTCDate() };
}

/** 해가 안 뜨거나 안 지는 날의 대체 일출·일몰(KST 06:00·18:00) */
function fallbackSun(nowMs: number): SunTimes {
  const { year, month, day } = kstDate(nowMs);
  const base = Date.UTC(year, month - 1, day) - KST_OFFSET_MS;
  return { sunrise: base + 6 * 3600_000, sunset: base + 18 * 3600_000 };
}

export function sunTimesAt(nowMs: number, lat: number, lon: number): SunTimes {
  const { year, month, day } = kstDate(nowMs);
  return sunTimesKst(year, month, day, lat, lon) ?? fallbackSun(nowMs);
}

/** 경계를 그대로 적용한(섞지 않은) 시간대 */
export function timeOfDayAt(nowMs: number, lat: number, lon: number): TimeOfDay {
  const { sunrise, sunset } = sunTimesAt(nowMs, lat, lon);
  const m = (nowMs - sunrise) / MIN; // 일출 기준 분
  const s = (nowMs - sunset) / MIN; // 일몰 기준 분
  if (m >= TOD.morningStartMin && m < TOD.morningEndMin) return 'morning';
  if (m >= TOD.morningEndMin && s < TOD.eveningStartMin) return 'day';
  if (s >= TOD.eveningStartMin && s < TOD.eveningEndMin) return 'evening';
  return 'night';
}

/** 화면에 씌우는 색(0xRRGGBB)과 투명도, 밤 불빛 세기(0~1) */
export interface Tone { color: number; alpha: number; light: number }

/** 시간대별 목표 톤. 낮은 그대로(alpha 0). 불빛은 저녁에 켜지기 시작해 밤에 최대 */
export const TONES: Record<TimeOfDay, Tone> = {
  morning: { color: 0xbcd6ff, alpha: 0.12, light: 0.25 },
  day: { color: 0xffffff, alpha: 0, light: 0 },
  evening: { color: 0xff8a3d, alpha: 0.2, light: 0.55 },
  night: { color: 0x070d2e, alpha: 0.66, light: 1 },
};

const smooth = (x: number): number => { const t = Math.min(1, Math.max(0, x)); return t * t * (3 - 2 * t); };

function mix(a: Tone, b: Tone, k: number): Tone {
  const ch = (s: number): number => {
    const ar = (a.color >> s) & 255, br = (b.color >> s) & 255;
    // alpha가 0인 쪽(낮)의 색은 의미가 없으니 상대 색을 그대로 써서 칙칙한 중간색이 생기지 않게 한다
    const from = a.alpha === 0 ? br : ar, to = b.alpha === 0 ? ar : br;
    return Math.round(from + (to - from) * k);
  };
  return { color: (ch(16) << 16) | (ch(8) << 8) | ch(0), alpha: a.alpha + (b.alpha - a.alpha) * k, light: a.light + (b.light - a.light) * k };
}

/** 시각 nowMs의 톤. 경계 ±(blendMin/2)분에 걸쳐 앞뒤 시간대 톤이 서서히 섞인다 */
export function toneAt(nowMs: number, lat: number, lon: number): Tone {
  const { sunrise, sunset } = sunTimesAt(nowMs, lat, lon);
  const half = TOD.blendMin / 2;
  const edges: { at: number; from: TimeOfDay; to: TimeOfDay }[] = [
    { at: sunrise + TOD.morningStartMin * MIN, from: 'night', to: 'morning' },
    { at: sunrise + TOD.morningEndMin * MIN, from: 'morning', to: 'day' },
    { at: sunset + TOD.eveningStartMin * MIN, from: 'day', to: 'evening' },
    { at: sunset + TOD.eveningEndMin * MIN, from: 'evening', to: 'night' },
  ];
  for (const e of edges) {
    const d = (nowMs - e.at) / MIN;
    if (d >= -half && d <= half) return mix(TONES[e.from], TONES[e.to], smooth((d + half) / TOD.blendMin));
  }
  return { ...TONES[timeOfDayAt(nowMs, lat, lon)] };
}

/** 장소 좌표(없으면 서울 시청) */
export interface Coord { lat: number; lon: number }
export function coordOf(center: readonly [number, number] | null | undefined): Coord {
  return center && Number.isFinite(center[0]) && Number.isFinite(center[1]) ? { lat: center[0], lon: center[1] } : { ...SEOUL_CITY_HALL };
}

export function toneOfPhase(p: TimeOfDay): Tone { return { ...TONES[p] }; }

/** 주소 `?tod=` 값을 시간대로 (개발·데모 빌드에서만 쓴다) */
export function parseTod(search: string): TimeOfDay | null {
  const v = new URLSearchParams(search).get('tod');
  return (TIMES_OF_DAY as readonly string[]).includes(v ?? '') ? (v as TimeOfDay) : null;
}
