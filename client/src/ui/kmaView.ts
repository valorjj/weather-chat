import type { KmaPrecip, KmaSky, KmaSnapshot, WeatherMood } from '../protocol';
import { MOOD_LABEL } from './labels';

/** 순수 함수 모음: 기상청 카드 문구 (DOM 없음, 테스트 대상) */

export function skyIcon(precip: KmaPrecip, sky: KmaSky | null): string {
  switch (precip) {
    case 'RAIN': return '🌧️';
    case 'SHOWER': case 'DRIZZLE': return '🌦️';
    case 'SNOW': case 'SNOW_FLURRY': case 'RAIN_SNOW': case 'DRIZZLE_SNOW': return '🌨️';
    default: break;
  }
  if (sky === 'CLEAR') return '☀️';
  if (sky === 'PARTLY_CLOUDY') return '⛅';
  if (sky === 'CLOUDY') return '☁️';
  return '🌡️';
}

const PRECIP_LABEL: Record<KmaPrecip, string> = {
  NONE: '강수 없음', RAIN: '비', RAIN_SNOW: '비/눈', SNOW: '눈', SHOWER: '소나기',
  DRIZZLE: '빗방울', DRIZZLE_SNOW: '빗방울·눈', SNOW_FLURRY: '눈날림',
};
const SKY_LABEL: Record<KmaSky, string> = { CLEAR: '맑음', PARTLY_CLOUDY: '구름많음', CLOUDY: '흐림' };

export function skyLabel(k: KmaSnapshot): string {
  if (k.precip !== 'NONE') return PRECIP_LABEL[k.precip];
  return k.sky ? SKY_LABEL[k.sky] : '하늘 정보 없음';
}

export function fmtTemp(v: number | null): string {
  return v === null ? '-' : `${Math.round(v)}°`;
}

export function precipText(k: KmaSnapshot): string {
  if (k.precip === 'NONE' && !k.rain_mm) return '강수 없음';
  const base = PRECIP_LABEL[k.precip];
  return k.rain_mm ? `${base === '강수 없음' ? '강수' : base} ${k.rain_mm < 1 ? '1mm 미만' : `${k.rain_mm}mm`}` : base;
}

export function windText(k: KmaSnapshot): string {
  if (k.wind_speed === null) return '-';
  return `${k.wind_dir_label ?? '바람'} ${k.wind_speed}m/s`;
}

/** 관측 시각: "14시 기준" (KST ISO 문자열에서 시를 그대로 읽는다) */
export function observedLabel(iso: string): string {
  const m = /T(\d{2}):(\d{2})/.exec(iso);
  return m ? `${Number(m[1])}시 기준` : '';
}

const COLD: WeatherMood[] = ['BITING_COLD', 'CHILLY_WIND'];
const WET: WeatherMood[] = ['SUDDEN_RAIN', 'HEAVY_RAIN_WIND', 'SNOW_SLIPPERY'];

/** '기상청 vs 광장 분위기' 한 줄. 광장 분위기(제보 다수결)와 실황을 나란히 둔다. */
export function compareLine(k: KmaSnapshot, mood: WeatherMood): string {
  const feel = k.feels_like_c ?? k.temp_c;
  const kmaPart = feel === null ? '기상청 실황' : `기상청 체감온도 ${fmtTemp(feel)}`;
  if (mood === 'UNCLEAR') return `${kmaPart} · 광장 제보를 기다려요`;
  const plaza = `광장은 '${MOOD_LABEL[mood]}'`;
  let hint = '';
  if (feel !== null && COLD.includes(mood)) hint = feel >= 10 ? ' — 수치보다 춥게 느끼는 중' : ' — 수치와 같은 느낌';
  else if (mood === 'HOT' && feel !== null) hint = feel >= 25 ? ' — 수치와 같은 느낌' : ' — 수치보다 덥게 느끼는 중';
  else if (mood === 'HUMID_STUFFY' && feel !== null) hint = feel >= 25 ? ' — 수치와 같은 느낌' : ' — 수치보다 후텁지근';
  else if (WET.includes(mood)) hint = k.precip === 'NONE' ? ' — 기상청엔 아직 강수 없음' : ' — 기상청도 강수 중';
  return `${kmaPart} · ${plaza}${hint}`;
}
