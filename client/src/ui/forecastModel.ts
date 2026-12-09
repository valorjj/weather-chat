import type { KmaForecast, KmaForecastDay, KmaForecastHour, KmaPrecip, KmaSky } from '../protocol';

/** 시간대별 예보 창의 순수 로직(DOM 없음, 테스트 대상). ADR-053 */

export type ForecastTab = 'today' | 'tomorrow';
export const TABS: ForecastTab[] = ['today', 'tomorrow'];
export const TAB_LABEL: Record<ForecastTab, string> = { today: '오늘', tomorrow: '내일' };

export type ForecastIconKey = 'sun' | 'moon' | 'partly' | 'partlyNight' | 'cloud' | 'rain' | 'shower' | 'snow' | 'sleet' | 'unknown';

/** 서울 월별 대략 일출·일몰(시, 소수). 밤 아이콘(달)을 고르는 데만 쓴다 */
const SUN: [rise: number, set: number][] = [
  [7.7, 17.6], [7.3, 18.2], [6.7, 18.7], [6.0, 19.2], [5.4, 19.6], [5.2, 19.9],
  [5.4, 19.8], [5.8, 19.3], [6.2, 18.6], [6.7, 17.9], [7.2, 17.3], [7.6, 17.3],
];

/** hour: 0~23, month: 1~12. 그 시각의 한가운데(hour+0.5)가 일출 전이거나 일몰 후면 밤 */
export function isNightHour(hour: number, month: number): boolean {
  const [rise, set] = SUN[Math.min(11, Math.max(0, month - 1))];
  const t = hour + 0.5;
  return t < rise || t >= set;
}

export function forecastIconKey(precip: KmaPrecip, sky: KmaSky | null, night: boolean): ForecastIconKey {
  switch (precip) {
    case 'RAIN': case 'DRIZZLE': return 'rain';
    case 'SHOWER': return 'shower';
    case 'SNOW': case 'SNOW_FLURRY': return 'snow';
    case 'RAIN_SNOW': case 'DRIZZLE_SNOW': return 'sleet';
    default: break;
  }
  if (sky === 'CLEAR') return night ? 'moon' : 'sun';
  if (sky === 'PARTLY_CLOUDY') return night ? 'partlyNight' : 'partly';
  if (sky === 'CLOUDY') return 'cloud';
  return 'unknown';
}

export const ICON_LABEL: Record<ForecastIconKey, string> = {
  sun: '맑음', moon: '맑음(밤)', partly: '구름많음', partlyNight: '구름많음(밤)', cloud: '흐림',
  rain: '비', shower: '소나기', snow: '눈', sleet: '비/눈', unknown: '정보 없음',
};

const ISO_RE = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/;

/** KST ISO 문자열에서 시(0~23)를 그대로 읽는다. 해석 못 하면 null */
export function hourOf(iso: string): number | null {
  const m = ISO_RE.exec(iso);
  return m ? Number(m[4]) : null;
}
export function monthOf(iso: string): number {
  const m = ISO_RE.exec(iso);
  return m ? Number(m[2]) : 1;
}
/** 'HH:MM' (발표 시각 표기용) */
export function clockOf(iso: string | null): string {
  const m = iso ? ISO_RE.exec(iso) : null;
  return m ? `${m[4]}:${m[5]}` : '';
}

const DOW = ['일', '월', '화', '수', '목', '금', '토'];
/** '2026-12-09' → '12/9 수' */
export function dateLabel(date: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(date);
  if (!m) return date;
  const dow = new Date(Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]))).getUTCDay();
  return `${Number(m[2])}/${Number(m[3])} ${DOW[dow]}`;
}

/** 지금(epoch ms)의 KST 날짜 'YYYY-MM-DD'와 시 */
export function kstNow(nowMs: number): { date: string; hour: number } {
  const d = new Date(nowMs + 9 * 3600_000);
  return { date: d.toISOString().slice(0, 10), hour: d.getUTCHours() };
}

/** 탭에 해당하는 날. 캐시가 오래돼 날짜가 어긋나면 해당 날이 없을 수 있다(null) */
export function pickDay(f: KmaForecast | null, tab: ForecastTab, nowMs: number): KmaForecastDay | null {
  if (!f?.available) return null;
  const want = tab === 'today' ? kstNow(nowMs).date : kstNow(nowMs + 24 * 3600_000).date;
  return f.days.find((d) => d.date === want && d.hours.length > 0) ?? null;
}

export function availableTabs(f: KmaForecast | null, nowMs: number): ForecastTab[] {
  return TABS.filter((t) => pickDay(f, t, nowMs) !== null);
}

/** ←→ 로 탭 이동. 양 끝에서는 그대로 */
export function stepTab(tab: ForecastTab, key: string): ForecastTab {
  const i = TABS.indexOf(tab);
  if (key === 'ArrowLeft') return TABS[Math.max(0, i - 1)];
  if (key === 'ArrowRight') return TABS[Math.min(TABS.length - 1, i + 1)];
  return tab;
}

/** 처음 보여 줄 탭: 오늘 데이터가 있으면 오늘, 없으면 내일 */
export function initialTab(f: KmaForecast | null, nowMs: number): ForecastTab {
  return pickDay(f, 'today', nowMs) ? 'today' : 'tomorrow';
}

/** 현재 시각 칸의 색인 (오늘 탭에서만, 없으면 -1) */
export function currentIndex(day: KmaForecastDay, nowMs: number): number {
  const { date, hour } = kstNow(nowMs);
  if (day.date !== date) return -1;
  return day.hours.findIndex((h) => hourOf(h.time) === hour);
}

export function hourIcon(h: KmaForecastHour): ForecastIconKey {
  const hr = hourOf(h.time) ?? 12;
  return forecastIconKey(h.precip, h.sky, isNightHour(hr, monthOf(h.time)));
}

// ---------------------------------------------------------------- 요약

export interface DaySummary {
  min: number | null;
  max: number | null;
  maxPop: number | null;
  icon: ForecastIconKey;
  label: string;
}

/** 대표 하늘: 비·눈이 한 번이라도 있으면 가장 많이 나온 강수, 없으면 낮 시간대(6~20시)에서 가장 많은 하늘 */
export function daySummary(day: KmaForecastDay): DaySummary {
  const temps = day.hours.map((h) => h.temp_c).filter((v): v is number => v !== null);
  const min = day.temp_min ?? (temps.length ? Math.min(...temps) : null);
  const max = day.temp_max ?? (temps.length ? Math.max(...temps) : null);
  const pops = day.hours.map((h) => h.pop).filter((v): v is number => v !== null);
  const counts = new Map<ForecastIconKey, number>();
  const wet = day.hours.filter((h) => h.precip !== 'NONE');
  const dayHours = day.hours.filter((h) => { const hr = hourOf(h.time) ?? 12; return hr >= 6 && hr <= 20; });
  const pool = wet.length ? wet : dayHours.length ? dayHours : day.hours;
  for (const h of pool) {
    const k = forecastIconKey(h.precip, h.sky, false); // 대표는 낮 아이콘
    counts.set(k, (counts.get(k) ?? 0) + 1);
  }
  let icon: ForecastIconKey = 'unknown';
  let best = 0;
  for (const [k, n] of counts) if (n > best) { icon = k; best = n; }
  return { min, max, maxPop: pops.length ? Math.max(...pops) : null, icon, label: ICON_LABEL[icon] };
}

// ---------------------------------------------------------------- 표시 문자열 (도트 숫자 글꼴이 그리는 글자만)

export function fmtDeg(v: number | null): string {
  return v === null ? '-' : `${Math.round(v)}°`;
}

/** 1시간 강수량: 0 → '-', 1mm 미만(0.1) → '<1', 그 밖은 소수 한 자리(.0 생략) */
export function fmtAmount(v: number | null): string {
  if (v === null || v <= 0) return '-';
  if (v < 1) return '<1';
  return String(Math.round(v * 10) / 10);
}

/** 눈이면 적설(cm), 아니면 강수량(mm) */
export function amountOf(h: KmaForecastHour): { text: string; unit: 'mm' | 'cm' } {
  const snowy = h.precip === 'SNOW' || h.precip === 'SNOW_FLURRY';
  if (snowy && (h.snow_cm ?? 0) > 0) return { text: fmtAmount(h.snow_cm), unit: 'cm' };
  return { text: fmtAmount(h.rain_mm), unit: 'mm' };
}

export function fmtWind(v: number | null): string {
  return v === null ? '-' : String(Math.round(v * 10) / 10);
}

/** 바람 화살표: VEC은 '불어오는 방향'이므로 반대쪽(불어 가는 방향)을 가리킨다. 0=북, 1=북동 … 7=북서 */
export function windArrowIndex(deg: number | null): number | null {
  if (deg === null || !Number.isFinite(deg)) return null;
  return Math.round(((((deg + 180) % 360) + 360) % 360) / 45) % 8;
}

export function popBarFill(pop: number | null, segments: number): number {
  if (pop === null) return 0;
  return Math.max(0, Math.min(segments, Math.round((pop / 100) * segments)));
}

// ---------------------------------------------------------------- 기온 선 그래프 (논리 픽셀 좌표)

/** 기온 → y(논리 픽셀, 위가 높은 기온). 값이 거의 같아도 납작해지지 않게 최소 6도 범위를 둔다 */
export function scaleTemps(temps: (number | null)[], height: number, pad = 3): (number | null)[] {
  const vals = temps.filter((v): v is number => v !== null);
  if (!vals.length) return temps.map(() => null);
  let lo = Math.min(...vals);
  let hi = Math.max(...vals);
  if (hi - lo < 6) { const mid = (hi + lo) / 2; lo = mid - 3; hi = mid + 3; }
  const span = hi - lo;
  return temps.map((t) => (t === null ? null : Math.round(pad + ((hi - t) / span) * (height - 1 - pad * 2))));
}

/** 계단식 선: 칸마다 가로 한 줄(굵기 thick), 칸 경계는 두 줄 폭으로 세로로 잇는다. 값이 없는 칸은 비운다 */
export function stepLinePixels(ys: (number | null)[], cellW: number, thick = 2): [number, number][] {
  const out: [number, number][] = [];
  ys.forEach((y, i) => {
    if (y === null) return;
    const x0 = i * cellW;
    for (let x = x0 + 1; x < x0 + cellW - 1; x++) for (let t = 0; t < thick; t++) out.push([x, y + t]);
    const next = ys[i + 1];
    if (next === null || next === undefined) return;
    const a = Math.min(y, next);
    const b = Math.max(y, next) + thick - 1;
    for (let yy = a; yy <= b; yy++) { out.push([x0 + cellW - 1, yy]); out.push([x0 + cellW, yy]); }
  });
  return out;
}

// ---------------------------------------------------------------- 문구

export function footerText(f: KmaForecast): string {
  const at = clockOf(f.announced_at);
  const base = at ? `출처: 기상청 · 발표 ${at}` : '출처: 기상청';
  return f.stale ? `${base} · ⚠ 업데이트 지연` : base;
}

/** 데이터를 못 보여 줄 때의 안내. f가 null이면 불러오기 실패 */
export function emptyMessage(f: KmaForecast | null): string {
  if (f === null) return '예보를 불러오지 못했어요. 잠시 뒤 다시 시도해 주세요.';
  if (f.reason === 'disabled') return '지금은 기상청 예보를 쓰지 않고 있어요.';
  if (f.reason === 'pending') return '예보를 받아 오는 중이에요. 잠시 뒤 다시 열어 주세요.';
  return '아직 받은 시간대별 예보가 없어요.';
}

/** 칸 하나를 읽어 주는 문구(스크린리더용) */
export function hourAria(h: KmaForecastHour): string {
  const hr = hourOf(h.time);
  const parts = [hr === null ? '' : `${hr}시`, ICON_LABEL[hourIcon(h)], `기온 ${fmtDeg(h.temp_c)}`];
  if (h.pop !== null) parts.push(`강수확률 ${h.pop}%`);
  const a = amountOf(h);
  if (a.text !== '-') parts.push(`강수 ${a.text}${a.unit}`);
  if (h.wind_speed !== null) parts.push(`바람 ${fmtWind(h.wind_speed)}m/s`);
  return parts.filter(Boolean).join(', ');
}
