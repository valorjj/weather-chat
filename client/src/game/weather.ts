import type { KmaSnapshot, WeatherMood } from '../protocol';

/**
 * 광장 날씨 연출 결정 규칙 (ADR-052, docs/02-architecture.md §4.3). 순수 함수 — Phaser·DOM 없음.
 * 제보 다수 기상(최근 60분 mood_counts)과 기상청 실황(precip·풍속)을 합쳐 '지금 광장에 내릴 날씨'를 정한다.
 */

/** 강수 종류. 진눈깨비·눈날림은 눈으로 그린다 */
export type PrecipFx = 'none' | 'rain' | 'heavy_rain' | 'snow';
export type WeatherSource = 'reports' | 'kma' | 'none';

export interface WeatherDecision {
  precip: PrecipFx;
  /** 바람 연출(잎·먼지, 빗줄기·눈 기울기) */
  windy: boolean;
  /** 판단 근거(현황판 한 줄·테스트용) */
  source: WeatherSource;
  /** '비 (제보 다수)' 같은 한 줄. 효과가 없으면 '' */
  label: string;
}

export const NO_WEATHER: WeatherDecision = { precip: 'none', windy: false, source: 'none', label: '' };

/** 제보를 믿으려면 날씨를 말한 제보(UNCLEAR 제외)가 이 수 이상이어야 한다 */
export const MIN_REPORTS = 2;
/** 기상청 풍속(m/s) 바람 연출 기준 */
export const WIND_MS = 7;
/** 기상청 1시간 강수량(mm) 굵은 비 기준 */
export const HEAVY_RAIN_MM = 10;

/** 연출 대상 분위기별 효과. 나머지 분위기(추위·무난·더위·후텁)는 눈에 보이는 날씨가 없다 */
const MOOD_FX: Partial<Record<WeatherMood, { precip: PrecipFx; windy: boolean }>> = {
  HEAVY_RAIN_WIND: { precip: 'heavy_rain', windy: true },
  SUDDEN_RAIN: { precip: 'rain', windy: false },
  SNOW_SLIPPERY: { precip: 'snow', windy: false },
  CHILLY_WIND: { precip: 'none', windy: true },
};
/** 동률일 때 우선순위(눈에 띄는 쪽 먼저). 서버가 보낸 dominant_mood(가장 최근)가 동률 후보면 그것이 먼저다 */
const TIE_ORDER: WeatherMood[] = ['HEAVY_RAIN_WIND', 'SNOW_SLIPPERY', 'SUDDEN_RAIN', 'CHILLY_WIND'];

export interface WeatherInput {
  moodCounts?: Partial<Record<WeatherMood, number>> | null;
  dominantMood?: WeatherMood | null;
  kma?: KmaSnapshot | null;
}

/** 제보 다수 분위기. 표본이 MIN_REPORTS 미만이거나 최다가 눈에 안 보이는 분위기(무난 등)면 null */
export function reportMood(counts: WeatherInput['moodCounts'], dominant?: WeatherMood | null): WeatherMood | null {
  if (!counts) return null;
  const entries = (Object.entries(counts) as [WeatherMood, number][]).filter(([m, n]) => m !== 'UNCLEAR' && n > 0);
  const total = entries.reduce((s, [, n]) => s + n, 0);
  if (total < MIN_REPORTS) return null;
  const top = Math.max(...entries.map(([, n]) => n));
  const tied = entries.filter(([, n]) => n === top).map(([m]) => m);
  const pick = dominant && tied.includes(dominant)
    ? dominant
    : TIE_ORDER.find((m) => tied.includes(m)) ?? tied[0];
  if (!MOOD_FX[pick] || top < MIN_REPORTS) return null;
  return pick;
}

function kmaPrecipFx(k: KmaSnapshot | null): PrecipFx {
  if (!k) return 'none';
  switch (k.precip) {
    case 'RAIN': case 'SHOWER': case 'DRIZZLE':
      return (k.rain_mm ?? 0) >= HEAVY_RAIN_MM ? 'heavy_rain' : 'rain';
    case 'SNOW': case 'SNOW_FLURRY': case 'RAIN_SNOW': case 'DRIZZLE_SNOW':
      return 'snow';
    default:
      return 'none';
  }
}

const PRECIP_NAME: Record<Exclude<PrecipFx, 'none'>, string> = { rain: '비', heavy_rain: '굵은 비', snow: '눈' };

function describe(precip: PrecipFx, windy: boolean, source: WeatherSource): WeatherDecision {
  const name = precip !== 'none' ? PRECIP_NAME[precip] : '바람';
  const who = source === 'reports' ? '제보 다수' : '기상청';
  return { precip, windy, source, label: `${name}${precip !== 'none' && windy ? '·바람' : ''} (${who})` };
}

export function decideWeather(input: WeatherInput): WeatherDecision {
  const kma = input.kma && !input.kma.stale ? input.kma : null; // 오래된 실황은 믿지 않는다
  const kmaWindy = (kma?.wind_speed ?? 0) >= WIND_MS;

  const mood = reportMood(input.moodCounts, input.dominantMood);
  if (mood) {
    const fx = MOOD_FX[mood]!;
    // 제보가 '바람'뿐이면 기상청 강수가 있어도 보태 그린다. 제보가 비·눈이면 기상청 강풍이 겹칠 때 바람도 더한다
    const precip = fx.precip === 'none' ? kmaPrecipFx(kma) : fx.precip;
    return describe(precip, fx.windy || kmaWindy, 'reports');
  }

  const precip = kmaPrecipFx(kma);
  if (precip === 'none' && !kmaWindy) return NO_WEATHER;
  return describe(precip, kmaWindy, 'kma');
}

export function sameWeather(a: WeatherDecision, b: WeatherDecision): boolean {
  return a.precip === b.precip && a.windy === b.windy;
}
