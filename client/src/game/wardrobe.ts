import { WARDROBE_PARTS, type CharacterKind, type WardrobePart } from '../assets/manifest';
import type { KmaSnapshot, Outfit, WeatherMood } from '../protocol';
import { MIN_REPORTS, type PrecipFx } from './weather';

/**
 * 꾸미기 옷 목록·겹쳐 그리기 순서·'오늘 추천' 규칙 (ADR-073, docs/09-wardrobe.md). 순수 함수 — Phaser·DOM 없음.
 * 새 옷은 ① WARDROBE_ITEMS에 이미 있으면 에셋 파일을 `public/assets/wardrobe/`에 넣고 LAYER_ASSETS에 한 줄만 더하면
 * 꾸미기 창에 나타난다(wardrobe.test.ts가 폴더와 LAYER_ASSETS가 어긋나면 실패시킨다). ② 목록에 없으면 WARDROBE_ITEMS에도 한 줄.
 */

export type { WardrobePart };
export type ItemSex = CharacterKind | 'both';
/** 어울리는 날씨(09-wardrobe 표의 열): 무난·쌀쌀·추움·매우 추움·더움·비 */
export type WeatherTag = 'mild' | 'chilly' | 'cold' | 'freezing' | 'hot' | 'rain';

export interface WardrobeItem {
  part: WardrobePart;
  key: string;
  name: string;
  /** 대상 성별. 모자·가방은 'both'(그림은 공용이지만 에셋 파일은 몸마다 `_m`·`_f`) */
  sex: ItemSex;
  weather: readonly WeatherTag[];
  /** 계절 한정 옷이면 그 계절(기간 밖에서는 못 고르고 입고 있어도 기본으로 돌아간다, isSeasonalAvailable) */
  season?: 'winter';
}

const item = (part: WardrobePart, key: string, name: string, sex: ItemSex, weather: WeatherTag[], season?: 'winter'): WardrobeItem =>
  season ? { part, key, name, sex, weather, season } : { part, key, name, sex, weather };

/** 09-wardrobe 2절 목록 전체(기본·없음 제외: 기본 옷·없음은 key=null로 표현한다) */
export const WARDROBE_ITEMS: readonly WardrobeItem[] = [
  // 헤어스타일(T86, ADR-169·171): 옷 레이어가 아니라 몸 시트를 통째로 바꾼다(`characters/<키>/`). 기본 머리 = null. 남 3·여 4
  item('hair', 'hair_buzz', '스포츠머리', 'm', []),
  item('hair', 'hair_side', '가르마 머리', 'm', []),
  item('hair', 'hair_curly', '곱슬 펌', 'm', []),
  item('hair', 'hair_pony', '포니테일', 'f', []),
  item('hair', 'hair_long', '긴 생머리', 'f', []),
  item('hair', 'hair_bun', '똥머리', 'f', []),
  item('hair', 'hair_hippie', '히피펌', 'f', []),
  item('top', 'top_suit', '양복 재킷', 'both', ['mild']), // 여자용(top_suit_f)은 T74: 초대 방 정장을 맞추려 분홍 블레이저를 남색으로 칠해 만들었다(tools/build_office_sit_back.py)
  item('top', 'top_blazer', '블레이저', 'f', ['mild']),
  item('top', 'top_hoodie', '후드티', 'both', ['chilly']),
  item('top', 'top_track', '운동복 집업', 'both', ['chilly', 'mild']),
  item('top', 'top_padding', '롱패딩', 'both', ['cold']),
  item('top', 'top_coat', '롱코트', 'both', ['cold', 'chilly']),
  item('top', 'top_tshirt', '반팔 티', 'both', ['hot']),
  item('bottom', 'bottom_slacks', '정장 바지', 'both', ['mild']),
  item('bottom', 'bottom_jogger', '트레이닝 바지', 'both', ['chilly', 'mild']),
  item('bottom', 'bottom_shorts', '반바지', 'm', ['hot']),
  item('bottom', 'bottom_skirt', '치마', 'f', ['mild', 'hot']),
  item('hat', 'hat_cap', '야구모자', 'both', ['mild', 'hot']),
  item('hat', 'hat_beanie', '비니', 'both', ['cold']),
  item('hat', 'hat_bucket', '버킷햇', 'both', ['hot', 'rain']),
  item('hat', 'hat_earmuff', '귀마개', 'both', ['cold']),
  item('hat', 'hat_fedora', '중절모', 'both', ['mild']),
  item('hat', 'hat_trapper', '방한 털모자', 'both', ['freezing']),
  // 안경(T84, ADR-169·170): 코드로 그린 도트, 남녀 공용. 선글라스만 더운 날 추천(맑음 정보는 광장 날씨 판단에 없어 '더움'만 쓴다)
  item('face', 'glasses_round', '둥근 안경', 'both', ['mild']),
  item('face', 'glasses_horn', '뿔테 안경', 'both', ['mild']),
  item('face', 'glasses_sun', '선글라스', 'both', ['hot']),
  item('face', 'glasses_heart', '하트 선글라스', 'both', []),
  item('bag', 'bag_backpack', '백팩', 'both', []),
  item('bag', 'bag_cross', '크로스백', 'both', []),
  item('bag', 'bag_tote', '에코백', 'both', []),
  item('bag', 'bag_briefcase', '서류가방', 'both', []),
  item('bag', 'bag_shopping', '쇼핑백', 'both', []),
  // 겨울 한정(ADR-131 4단계, T62): 한국 시각 12/1~1/15. 날씨 연결(오늘 추천)에는 넣지 않는다
  item('top', 'top_knit', '겨울 니트 스웨터', 'both', [], 'winter'),
  item('hat', 'hat_santa', '산타 모자', 'both', [], 'winter'),
  item('hat', 'hat_reindeer', '루돌프 머리띠', 'both', [], 'winter'),
];

/** 에셋 파일이 실제로 있는 옷 → 있는 성별. 파일을 추가하면 여기에 한 줄 더한다(폴더와 같은지 wardrobe.test.ts가 검사). */
export const LAYER_ASSETS: Readonly<Record<string, readonly CharacterKind[]>> = {
  hair_buzz: ['m'],
  hair_side: ['m'],
  hair_curly: ['m'],
  hair_pony: ['f'],
  hair_long: ['f'],
  hair_bun: ['f'],
  hair_hippie: ['f'],
  top_suit: ['m', 'f'],
  top_blazer: ['f'],
  top_hoodie: ['m', 'f'],
  top_track: ['m', 'f'],
  top_padding: ['m', 'f'],
  top_coat: ['m', 'f'],
  top_tshirt: ['m', 'f'],
  top_knit: ['m', 'f'],
  bottom_slacks: ['m', 'f'],
  bottom_jogger: ['m', 'f'],
  bottom_skirt: ['f'],
  bottom_shorts: ['m'],
  hat_cap: ['m', 'f'],
  hat_beanie: ['m', 'f'],
  hat_bucket: ['m', 'f'],
  hat_earmuff: ['m', 'f'],
  hat_fedora: ['m', 'f'],
  hat_trapper: ['m', 'f'],
  hat_santa: ['m', 'f'],
  hat_reindeer: ['m', 'f'],
  glasses_round: ['m', 'f'],
  glasses_horn: ['m', 'f'],
  glasses_sun: ['m', 'f'],
  glasses_heart: ['m', 'f'],
  bag_backpack: ['m', 'f'],
  bag_cross: ['m', 'f'],
  bag_tote: ['m', 'f'],
  bag_briefcase: ['m', 'f'],
  bag_shopping: ['m', 'f'],
};

/** 기본(상의·하의)·없음(모자·가방) 칸의 한글 이름 */
export const DEFAULT_NAME: Record<WardrobePart, string> = { hair: '기본', top: '기본', bottom: '기본', hat: '없음', face: '없음', bag: '없음' };
export const PART_NAME: Record<WardrobePart, string> = { hair: '머리', top: '상의', bottom: '하의', hat: '모자', face: '안경', bag: '가방' };

/** 겹쳐 그리는 순서(아래 → 위): 몸(헤어스타일은 몸 시트 자체라 레이어가 아니다) → 하의 → 상의 → 가방 → 안경 → 모자 (docs/09 3절). 안경은 앞머리·상의 위, 모자 아래 */
export const LAYER_ORDER: readonly WardrobePart[] = ['bottom', 'top', 'bag', 'face', 'hat'];

/**
 * 모자가 머리 꼭대기보다 위로 솟는 높이(px). 이름표·말풍선 위치 보정용 — 새 모자를 만들면 다시 잰다.
 * 잰 방법: 몸 대기·걷기·앉기 프레임마다 (몸 머리 꼭대기 y − 모자 레이어 맨 위 y)의 최댓값(T47, tools/build_wardrobe_pixellab.py 산출물 기준).
 */
export const HAT_RISE_BY_KEY: Readonly<Record<string, number>> = {
  hat_beanie: 1,
  hat_cap: 1,
  hat_bucket: 1,
  hat_earmuff: 0,
  hat_fedora: 3,
  hat_trapper: 1,
  hat_santa: 3,
  hat_reindeer: 4,
};
/** 가장 높이 솟는 모자(루돌프 머리띠)의 높이 — 모르는 모자는 이 값으로 안전하게 올린다 */
export const HAT_RISE_PX = Math.max(...Object.values(HAT_RISE_BY_KEY));
/** 이 모자가 머리 위로 솟는 높이(px) */
export const hatRisePx = (key: string | null | undefined): number => (key ? (HAT_RISE_BY_KEY[key] ?? HAT_RISE_PX) : 0);

// ---------------------------------------------------------------- 헤어스타일 (T86, ADR-171)

/** 모자를 쓰면 기본 머리 꼭대기 위로 솟은 매듭을 지운 몸 시트(`<스타일>_hat`)를 쓰는 스타일(ADR-169-7 C안). 그 밖의 스타일은 모자를 그대로 얹는다(A안) */
export const HAIR_CLIPPED_BY_HAT: ReadonlySet<string> = new Set(['hair_pony', 'hair_bun']);
/** 헤어스타일이 기본 머리 꼭대기보다 위로 솟는 높이(px, 대기·걷기·앉기 중 최댓값, build_report.json `rise`·실측). 이름표·말풍선 보정용 — 없는 스타일은 0 */
export const HAIR_RISE_BY_KEY: Readonly<Record<string, number>> = { hair_curly: 2, hair_pony: 2, hair_bun: 3, hair_hippie: 1 };

/** 몸 시트 폴더 이름: 기본 머리 null, 스타일은 키, 모자를 쓴 clipped 스타일은 `<키>_hat` */
export function hairBodyId(outfit: Pick<Outfit, 'hair' | 'hat'>, now: Date = seasonNow()): string | null {
  const hair = outfit.hair;
  if (!hair) return null;
  const hatOn = !!outfit.hat && isSeasonalAvailable(outfit.hat, now);
  return hatOn && HAIR_CLIPPED_BY_HAT.has(hair) ? `${hair}_hat` : hair;
}

/**
 * 머리·모자가 기본 머리 꼭대기 위로 솟는 높이(px): 이름표·말풍선 보정. 둘 다 기본 머리 꼭대기에서 재므로 더하지 않고 큰 쪽(실측: 곱슬+산타 3·루돌프 4, 똥머리+모자 = 모자).
 * 모자를 쓰면 지워지는 스타일(포니·똥머리)의 매듭은 세지 않는다.
 */
export function headRisePx(outfit: Pick<Outfit, 'hair' | 'hat'>, now: Date = seasonNow()): number {
  const hat = outfit.hat && isSeasonalAvailable(outfit.hat, now) ? outfit.hat : null;
  const hair = outfit.hair && !(hat && HAIR_CLIPPED_BY_HAT.has(outfit.hair)) ? (HAIR_RISE_BY_KEY[outfit.hair] ?? 0) : 0;
  return Math.max(hat ? hatRisePx(hat) : 0, hair);
}

// ---------------------------------------------------------------- 계절 한정 (ADR-131 4단계, docs/09-wardrobe.md)

const KST_OFFSET_MS = 9 * 3600 * 1000;

/**
 * 계절 한정 옷을 지금 고르고 입을 수 있는가. 한정 옷이 아니면 항상 true.
 * 겨울: 한국 시각(KST) 12월 1일 00:00 ~ 1월 15일 23:59:59 (연도를 넘는 기간). 서버 `room/wardrobe.py`의 is_seasonal_available과 같은 판정.
 */
export function isSeasonalAvailable(key: string, now: Date = seasonNow()): boolean {
  const season = BY_KEY.get(key)?.season;
  if (!season) return true;
  const kst = new Date(now.getTime() + KST_OFFSET_MS); // UTC getter로 읽으면 KST 날짜
  const month = kst.getUTCMonth() + 1;
  const day = kst.getUTCDate();
  return month === 12 || (month === 1 && day <= 15);
}

/** 판정에 쓰는 지금 시각. 개발 서버에서만 ?season=on|off 로 기간 안(12/15)·밖(7/1)을 강제한다 — 운영 빌드에서는 이 블록이 통째로 빠진다 */
export function seasonNow(): Date {
  if (import.meta.env.DEV && typeof window !== 'undefined' && window.location) {
    const v = new URLSearchParams(window.location.search).get('season');
    if (v === 'on') return new Date('2026-12-15T12:00:00+09:00');
    if (v === 'off') return new Date('2026-07-01T12:00:00+09:00');
  }
  return new Date();
}

export const NO_OUTFIT: Outfit = { hair: null, top: null, bottom: null, hat: null, face: null, bag: null };

const BY_KEY = new Map(WARDROBE_ITEMS.map((i) => [i.key, i]));

export const itemByKey = (key: string): WardrobeItem | undefined => BY_KEY.get(key);

/** 그 성별로 입을 수 있고(성별 대상) 에셋도 있고 계절 한정이면 기간 안인 옷 */
export function isWearable(it: WardrobeItem, kind: CharacterKind, assets: Readonly<Record<string, readonly CharacterKind[]>> = LAYER_ASSETS, now: Date = seasonNow()): boolean {
  return (it.sex === 'both' || it.sex === kind) && (assets[it.key]?.includes(kind) ?? false) && isSeasonalAvailable(it.key, now);
}

/** 꾸미기 창에 보일 옷(기본·없음 제외). 에셋 없는 옷·다른 성별 옷·기간 밖 한정 옷은 거른다 */
export function itemsFor(part: WardrobePart, kind: CharacterKind, assets: Readonly<Record<string, readonly CharacterKind[]>> = LAYER_ASSETS, now: Date = seasonNow()): WardrobeItem[] {
  return WARDROBE_ITEMS.filter((i) => i.part === part && isWearable(i, kind, assets, now));
}

/** 알 수 없는 값·다른 성별 옷·에셋 없는 옷·기간 밖 한정 옷은 기본/없음(null)으로 되돌린다. 서버·localStorage 값은 믿지 않는다 */
export function sanitizeOutfit(raw: unknown, kind: CharacterKind, assets: Readonly<Record<string, readonly CharacterKind[]>> = LAYER_ASSETS, now: Date = seasonNow()): Outfit {
  const out: Outfit = { ...NO_OUTFIT };
  if (typeof raw !== 'object' || raw === null) return out;
  const r = raw as Record<string, unknown>;
  for (const part of WARDROBE_PARTS) {
    const key = r[part];
    const it = typeof key === 'string' ? BY_KEY.get(key) : undefined;
    if (it && it.part === part && isWearable(it, kind, assets, now)) out[part] = it.key;
  }
  return out;
}

export function sameOutfit(a: Outfit, b: Outfit): boolean {
  return WARDROBE_PARTS.every((p) => a[p] === b[p]);
}

/** 몸 위에 그릴 레이어(아래 → 위). 입고 있는 것만(기간이 지난 한정 옷은 그리지 않는다 — 자정을 넘겨 계속 접속한 사람도 기본 옷으로 보인다) */
export function layerParts(outfit: Outfit, now: Date = seasonNow()): { part: WardrobePart; key: string }[] {
  return LAYER_ORDER.flatMap((part) => (outfit[part] && isSeasonalAvailable(outfit[part]!, now) ? [{ part, key: outfit[part]! }] : []));
}

// ---------------------------------------------------------------- 오늘 추천 (docs/09 5절 ④)

/** 체감온도 경계(°C). 이하/이상 포함 여부는 recommendedKeys 주석 참고 */
export const TEMP_FREEZING = -10;
export const TEMP_COLD = 5;
export const TEMP_HOT = 25;

const REC_FREEZING = ['top_padding', 'hat_trapper', 'hat_earmuff', 'hat_beanie'];
const REC_COLD = ['top_coat', 'hat_beanie', 'top_hoodie'];
const REC_RAIN = ['hat_bucket', 'top_hoodie'];
const REC_HOT = ['top_tshirt', 'bottom_shorts', 'bottom_skirt', 'hat_cap', 'glasses_sun'];

export interface RecommendInput {
  /** 광장 날씨 판단(decideWeather)의 강수. 비·굵은 비만 쓴다 */
  precip?: PrecipFx | null;
  /** 기상청 실황: 체감온도를 쓴다. 오래된(stale) 값은 믿지 않는다 */
  kma?: KmaSnapshot | null;
  /** 제보 분위기 집계. HOT이 다수면 더위로 본다 */
  moodCounts?: Partial<Record<WeatherMood, number>> | null;
  dominantMood?: WeatherMood | null;
}

/** 제보 다수가 HOT인가: 표본 MIN_REPORTS건 이상, HOT이 최다(동률이면 dominant_mood가 HOT일 때만) */
export function reportsSayHot(counts: RecommendInput['moodCounts'], dominant?: WeatherMood | null): boolean {
  if (!counts) return false;
  const entries = (Object.entries(counts) as [WeatherMood, number][]).filter(([m, n]) => m !== 'UNCLEAR' && n > 0);
  const total = entries.reduce((s, [, n]) => s + n, 0);
  const hot = counts.HOT ?? 0;
  if (total < MIN_REPORTS || hot < MIN_REPORTS) return false;
  const top = Math.max(...entries.map(([, n]) => n));
  if (hot < top) return false;
  const tied = entries.filter(([, n]) => n === top).map(([m]) => m);
  return tied.length === 1 || dominant === 'HOT';
}

/**
 * '오늘 추천' 옷 키 집합. 규칙(체감온도 °C, 서로 겹치면 합친다):
 * - 체감 -10 이하 → 롱패딩·방한 털모자·귀마개
 * - 체감 -10 초과 ~ 5 이하 → 롱코트·비니·후드티
 * - 비·굵은 비 → 버킷햇·후드티
 * - 체감 25 이상 또는 제보 HOT 다수 → 반팔·반바지·치마·야구모자·선글라스
 * - 그 외·데이터 없음 → 빈 집합(표시 없음)
 * 에셋이 없는 옷은 꾸미기 창 목록에 없으므로 배지도 자연히 안 보인다.
 */
export function recommendedKeys(input: RecommendInput): Set<string> {
  const out = new Set<string>();
  const kma = input.kma && !input.kma.stale ? input.kma : null;
  const feels = kma?.feels_like_c;
  if (typeof feels === 'number' && Number.isFinite(feels)) {
    if (feels <= TEMP_FREEZING) REC_FREEZING.forEach((k) => out.add(k));
    else if (feels <= TEMP_COLD) REC_COLD.forEach((k) => out.add(k));
  }
  if (input.precip === 'rain' || input.precip === 'heavy_rain') REC_RAIN.forEach((k) => out.add(k));
  const hot = (typeof feels === 'number' && feels >= TEMP_HOT) || reportsSayHot(input.moodCounts, input.dominantMood);
  if (hot) REC_HOT.forEach((k) => out.add(k));
  return out;
}
