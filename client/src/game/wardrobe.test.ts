import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest';
import { WARDROBE_PARTS } from '../assets/manifest';
import type { KmaSnapshot } from '../protocol';
import {
  HAIR_RISE_BY_KEY, HAT_RISE_BY_KEY, HAT_RISE_PX, LAYER_ASSETS, LAYER_ORDER, NO_OUTFIT, WARDROBE_ITEMS, hairBodyId, hatRisePx, headRisePx, isSeasonalAvailable, itemsFor, layerParts, recommendedKeys, reportsSayHot, sameOutfit, sanitizeOutfit,
} from './wardrobe';

const kma = (feels: number | null, over: Partial<KmaSnapshot> = {}): KmaSnapshot => ({
  source: '기상청', observed_at: '2026-12-10T14:00:00+09:00', temp_c: feels, feels_like_c: feels,
  rain_mm: 0, precip: 'NONE', sky: 'CLEAR', humidity: 50, wind_speed: 2, wind_dir_deg: 0,
  wind_dir_label: '북풍', temp_min: 0, temp_max: 5, pop: 0, hourly: [],
  fetched_at: '2026-12-10T14:05:00+09:00', stale: false, ...over,
});

// 기본값 `now`를 쓰는 기존 테스트가 실행 날짜(겨울 한정 기간 여부)에 흔들리지 않게 시계를 여름으로 고정한다(Date만)
beforeAll(() => { vi.useFakeTimers({ toFake: ['Date'] }); vi.setSystemTime(new Date('2026-07-01T12:00:00+09:00')); });
afterAll(() => { vi.useRealTimers(); });

const WINTER = new Date('2026-12-15T12:00:00+09:00');

describe('옷 목록', () => {
  it('키가 유일하고 부위는 키 접두사와 맞다', () => {
    const keys = WARDROBE_ITEMS.map((i) => i.key);
    expect(new Set(keys).size).toBe(keys.length);
    for (const i of WARDROBE_ITEMS) expect(i.key.startsWith(`${i.part === 'face' ? 'glasses' : i.part}_`)).toBe(true); // 안경(face)만 키 접두사가 glasses_
    expect(WARDROBE_ITEMS.map((i) => i.part).every((p) => WARDROBE_PARTS.includes(p))).toBe(true);
  });

  it('09-wardrobe 목록 전체 개수: 상의 8·하의 4·모자 8·안경 4·가방 5 (기본·없음 제외, 겨울 한정 3종 포함)', () => {
    const n = (p: string) => WARDROBE_ITEMS.filter((i) => i.part === p).length;
    expect([n('top'), n('bottom'), n('hat'), n('face'), n('bag')]).toEqual([8, 4, 8, 4, 5]);
  });

  it('에셋 있는 옷만 거른다 — T48 후 목록의 옷이 모두 있음', () => {
    const keys = (part: Parameters<typeof itemsFor>[0], kind: 'm' | 'f') => itemsFor(part, kind).map((i) => i.key);
    expect(keys('top', 'm')).toEqual(['top_suit', 'top_hoodie', 'top_track', 'top_padding', 'top_coat', 'top_tshirt']);
    expect(keys('top', 'f')).toEqual(['top_suit', 'top_blazer', 'top_hoodie', 'top_track', 'top_padding', 'top_coat', 'top_tshirt']);
    expect(keys('bottom', 'm')).toEqual(['bottom_slacks', 'bottom_jogger', 'bottom_shorts']);
    expect(keys('bottom', 'f')).toEqual(['bottom_slacks', 'bottom_jogger', 'bottom_skirt']);
    expect(keys('hat', 'f')).toEqual(['hat_cap', 'hat_beanie', 'hat_bucket', 'hat_earmuff', 'hat_fedora', 'hat_trapper']);
    expect(keys('face', 'm')).toEqual(['glasses_round', 'glasses_horn', 'glasses_sun', 'glasses_heart']);
    expect(keys('face', 'f')).toEqual(['glasses_round', 'glasses_horn', 'glasses_sun', 'glasses_heart']); // 남녀 공용
    expect(keys('bag', 'm')).toEqual(['bag_backpack', 'bag_cross', 'bag_tote', 'bag_briefcase', 'bag_shopping']);
  });

  it('성별이 안 맞거나 그 성별 에셋 파일이 없으면 거른다', () => {
    const all = Object.fromEntries(WARDROBE_ITEMS.map((i) => [i.key, ['m', 'f'] as const]));
    expect(itemsFor('top', 'm', all).map((i) => i.key)).not.toContain('top_blazer'); // 여 전용
    expect(itemsFor('top', 'f', all).map((i) => i.key)).toContain('top_suit'); // T74: 여자용 정장(top_suit_f)이 생겼다
    expect(itemsFor('bottom', 'm', all).map((i) => i.key)).not.toContain('bottom_skirt');
    expect(itemsFor('bottom', 'f', all).map((i) => i.key)).not.toContain('bottom_shorts');
    expect(itemsFor('bottom', 'f').map((i) => i.key)).toContain('bottom_jogger'); // T48: 트레이닝 바지 여 에셋 있음
    expect(itemsFor('hat', 'f', all, WINTER)).toHaveLength(8); // 공용(겨울 한정 2종은 기간 안일 때)
    expect(itemsFor('hat', 'f', all)).toHaveLength(6); // 기간 밖(고정 시계 7월)이면 한정 제외
  });
});

describe('sanitizeOutfit', () => {
  const padding = { ...NO_OUTFIT, top: 'top_padding', bottom: 'bottom_shorts', hat: 'hat_beanie', face: null, bag: 'bag_briefcase' };
  it('남자는 그대로 유지', () => {
    expect(sanitizeOutfit(padding, 'm')).toEqual(padding);
  });
  it('성별을 바꾸면 그 성별에 없는 옷은 기본/없음으로 되돌린다', () => {
    expect(sanitizeOutfit(padding, 'f')).toEqual({ hair: null, top: 'top_padding', bottom: null, hat: 'hat_beanie', face: null, bag: 'bag_briefcase' });
  });
  it('알 수 없는 키·엉뚱한 부위·자료형은 null', () => {
    expect(sanitizeOutfit({ hair: null, top: 'nope', bottom: 'top_padding', hat: 3, bag: {} }, 'm')).toEqual(NO_OUTFIT);
    expect(sanitizeOutfit(null, 'm')).toEqual(NO_OUTFIT);
    expect(sanitizeOutfit('x', 'm')).toEqual(NO_OUTFIT);
    expect(sanitizeOutfit(undefined, 'f')).toEqual(NO_OUTFIT);
  });
  it('목록엔 있지만 에셋이 없는 옷은 되돌린다', () => {
    expect(sanitizeOutfit({ ...NO_OUTFIT, top: 'top_suit' }, 'm', {})).toEqual(NO_OUTFIT);
  });
  it('sameOutfit', () => {
    expect(sameOutfit(padding, { ...padding })).toBe(true);
    expect(sameOutfit(padding, NO_OUTFIT)).toBe(false);
  });
});

describe('레이어 순서', () => {
  it('아래 → 위: 하의 → 상의 → 가방 → 안경 → 모자', () => {
    expect(LAYER_ORDER).toEqual(['bottom', 'top', 'bag', 'face', 'hat']);
    const all = { hair: null, top: 'top_padding', bottom: 'bottom_jogger', hat: 'hat_beanie', face: 'glasses_round', bag: 'bag_briefcase' };
    expect(layerParts(all).map((l) => l.part)).toEqual(['bottom', 'top', 'bag', 'face', 'hat']);
    expect(layerParts({ ...NO_OUTFIT, hat: 'hat_beanie', top: 'top_padding' }).map((l) => l.key)).toEqual(['top_padding', 'hat_beanie']);
    expect(layerParts(NO_OUTFIT)).toEqual([]);
  });
});

describe('오늘 추천 (docs/09 5절 ④)', () => {
  const rec = (feels: number | null, extra: Parameters<typeof recommendedKeys>[0] = {}) =>
    [...recommendedKeys({ kma: feels === null ? null : kma(feels), ...extra })].sort();

  it('체감 -10° 이하: 롱패딩·방한 털모자·귀마개·비니 (경계 -10 포함, 사용자 결정 2026-12-10)', () => {
    expect(rec(-31)).toEqual(['hat_beanie', 'hat_earmuff', 'hat_trapper', 'top_padding']);
    expect(rec(-10)).toEqual(['hat_beanie', 'hat_earmuff', 'hat_trapper', 'top_padding']);
  });
  it('체감 -10° 초과 ~ 5° 이하: 롱코트·비니·후드티 (경계 5 포함, -9.9 포함)', () => {
    expect(rec(-9.9)).toEqual(['hat_beanie', 'top_coat', 'top_hoodie']);
    expect(rec(5)).toEqual(['hat_beanie', 'top_coat', 'top_hoodie']);
  });
  it('체감 5° 초과 ~ 25° 미만: 표시 없음', () => {
    expect(rec(5.1)).toEqual([]);
    expect(rec(24.9)).toEqual([]);
  });
  it('체감 25° 이상: 반팔·반바지·치마·야구모자·선글라스 (경계 25 포함)', () => {
    expect(rec(25)).toEqual(['bottom_shorts', 'bottom_skirt', 'glasses_sun', 'hat_cap', 'top_tshirt']);
  });
  it('비·굵은 비: 버킷햇·후드티, 눈은 해당 없음', () => {
    expect(rec(15, { precip: 'rain' })).toEqual(['hat_bucket', 'top_hoodie']);
    expect(rec(15, { precip: 'heavy_rain' })).toEqual(['hat_bucket', 'top_hoodie']);
    expect(rec(15, { precip: 'snow' })).toEqual([]);
    expect(rec(0, { precip: 'rain' })).toEqual(['hat_beanie', 'hat_bucket', 'top_coat', 'top_hoodie']); // 겹치면 합친다
  });
  it('제보 HOT 다수면 더위 추천 (체감 데이터가 없어도)', () => {
    expect(rec(null, { moodCounts: { HOT: 3 } })).toEqual(['bottom_shorts', 'bottom_skirt', 'glasses_sun', 'hat_cap', 'top_tshirt']);
    expect(rec(null, { moodCounts: { HOT: 1 } })).toEqual([]); // 표본 부족
    expect(rec(null, { moodCounts: { HOT: 2, MILD_OK: 3 } })).toEqual([]); // 최다가 아님
  });
  it('데이터 없음·오래된 실황·체감 null이면 추천 없음', () => {
    expect(rec(null)).toEqual([]);
    expect(recommendedKeys({}).size).toBe(0);
    expect(recommendedKeys({ kma: kma(-20, { stale: true }) }).size).toBe(0);
    expect(recommendedKeys({ kma: kma(null) }).size).toBe(0);
  });
  it('추천 키는 모두 옷 목록에 있다', () => {
    const all = recommendedKeys({ kma: kma(-20), precip: 'rain', moodCounts: { HOT: 5 } });
    for (const k of ['top_padding', 'hat_trapper', 'hat_earmuff', 'top_coat', 'hat_beanie', 'top_hoodie', 'hat_bucket', 'top_tshirt', 'bottom_shorts', 'bottom_skirt', 'hat_cap', 'glasses_sun']) {
      expect(WARDROBE_ITEMS.some((i) => i.key === k), k).toBe(true);
    }
    expect(all.size).toBeGreaterThan(0);
  });
  it('reportsSayHot 동률은 dominant_mood가 HOT일 때만', () => {
    expect(reportsSayHot({ HOT: 2, MILD_OK: 2 }, 'HOT')).toBe(true);
    expect(reportsSayHot({ HOT: 2, MILD_OK: 2 }, 'MILD_OK')).toBe(false);
  });
});

describe('모자 솟는 높이 (HAT_RISE_BY_KEY)', () => {
  it('에셋이 있는 모든 모자에 값이 있고, 모르는 모자·모자 없음은 안전하게 처리한다', () => {
    for (const key of Object.keys(LAYER_ASSETS).filter((k) => k.startsWith('hat_'))) expect(HAT_RISE_BY_KEY[key], key).toBeDefined();
    expect(hatRisePx(null)).toBe(0);
    expect(hatRisePx('hat_beanie')).toBe(1);
    expect(hatRisePx('hat_fedora')).toBe(3);
    expect(hatRisePx('hat_reindeer')).toBe(HAT_RISE_PX); // 가장 높은 모자(뿔 4px)
    expect(hatRisePx('hat_unknown')).toBe(HAT_RISE_PX);
  });
});

describe('겨울 한정 옷 기간 판정 (T62, KST 12/1~1/15)', () => {
  const at = (iso: string) => new Date(iso);
  const SEASONAL = ['top_knit', 'hat_santa', 'hat_reindeer'];
  it('한정 옷 3종이 목록에 있고 season이 winter, 나머지는 한정이 아님', () => {
    expect(WARDROBE_ITEMS.filter((i) => i.season === 'winter').map((i) => i.key)).toEqual(SEASONAL);
  });
  it('한정이 아닌 옷은 언제나 true', () => {
    expect(isSeasonalAvailable('top_padding', at('2026-07-01T12:00:00+09:00'))).toBe(true);
    expect(isSeasonalAvailable('모르는_키', at('2026-07-01T12:00:00+09:00'))).toBe(true);
  });
  it.each([
    ['11/30 23:59 KST — 아직 아님', '2026-11-30T23:59:00+09:00', false],
    ['12/1 00:00 KST — 시작', '2026-12-01T00:00:00+09:00', true],
    ['12/31 — 연말', '2026-12-31T23:59:59+09:00', true],
    ['1/1 00:00 KST — 연도 넘김', '2027-01-01T00:00:00+09:00', true],
    ['1/15 23:59 KST — 마지막 순간', '2027-01-15T23:59:59+09:00', true],
    ['1/16 00:00 KST — 끝', '2027-01-16T00:00:00+09:00', false],
    ['한여름', '2027-07-01T12:00:00+09:00', false],
    // 같은 순간을 UTC로 쓴 경계: 11/30 15:00 UTC = 12/1 00:00 KST, 1/15 15:00 UTC = 1/16 00:00 KST
    ['UTC 11/30 14:59 = KST 11/30 23:59', '2026-11-30T14:59:00Z', false],
    ['UTC 11/30 15:00 = KST 12/1 00:00', '2026-11-30T15:00:00Z', true],
    ['UTC 1/15 14:59 = KST 1/15 23:59', '2027-01-15T14:59:00Z', true],
    ['UTC 1/15 15:00 = KST 1/16 00:00', '2027-01-15T15:00:00Z', false],
  ])('%s', (_label, iso, want) => {
    for (const key of SEASONAL) expect(isSeasonalAvailable(key, at(iso)), key).toBe(want);
  });
  it('기간 밖에서는 꾸미기 목록·거르기·그리기 모두 기본으로 돌아간다', () => {
    const worn = { ...NO_OUTFIT, top: 'top_knit', hat: 'hat_santa' };
    const summer = at('2026-07-01T12:00:00+09:00');
    expect(itemsFor('top', 'm', LAYER_ASSETS, summer).map((i) => i.key)).not.toContain('top_knit');
    expect(itemsFor('hat', 'f', LAYER_ASSETS, summer).map((i) => i.key)).not.toContain('hat_reindeer');
    expect(sanitizeOutfit(worn, 'm', LAYER_ASSETS, summer)).toEqual(NO_OUTFIT);
    expect(layerParts(worn, summer)).toEqual([]);
    // 기간 안: 그대로
    expect(itemsFor('top', 'm', LAYER_ASSETS, WINTER).map((i) => i.key)).toContain('top_knit');
    expect(sanitizeOutfit(worn, 'f', LAYER_ASSETS, WINTER)).toEqual(worn);
    expect(layerParts(worn, WINTER).map((l) => l.key)).toEqual(['top_knit', 'hat_santa']);
  });
  it('한정 옷은 오늘 추천에 들어가지 않는다', () => {
    const all = new Set<string>();
    for (const feels of [-20, 0, 30]) recommendedKeys({ kma: kma(feels), precip: 'rain' }).forEach((k) => all.add(k));
    for (const key of SEASONAL) expect(all.has(key)).toBe(false);
  });
});

describe('안경 (T84, ADR-169·170)', () => {
  const GLASSES = ['glasses_round', 'glasses_horn', 'glasses_sun', 'glasses_heart'];
  it('안경 4종이 face 칸에 있고 남녀 에셋이 모두 있다', () => {
    for (const k of GLASSES) {
      expect(WARDROBE_ITEMS.find((i) => i.key === k)?.part, k).toBe('face');
      expect(LAYER_ASSETS[k], k).toEqual(['m', 'f']);
    }
  });
  it('옛 저장값·옛 서버 값(face 없음)은 face=null로 채운다', () => {
    expect(sanitizeOutfit({ hair: null, top: 'top_padding', bottom: null, hat: 'hat_beanie', bag: null }, 'm')).toEqual({ ...NO_OUTFIT, top: 'top_padding', hat: 'hat_beanie' });
    expect(sanitizeOutfit({ face: 'glasses_sun' }, 'f')).toEqual({ ...NO_OUTFIT, face: 'glasses_sun' });
  });
  it('face 칸에 다른 부위 옷, 다른 부위 칸에 안경은 거른다', () => {
    expect(sanitizeOutfit({ face: 'hat_cap', hat: 'glasses_round' }, 'm')).toEqual(NO_OUTFIT);
    expect(sameOutfit({ ...NO_OUTFIT, face: 'glasses_sun' }, NO_OUTFIT)).toBe(false);
  });
  it('안경은 상의·가방 위, 모자 아래에 그린다', () => {
    const worn = { ...NO_OUTFIT, top: 'top_coat', face: 'glasses_horn', hat: 'hat_trapper', bag: 'bag_tote' };
    expect(layerParts(worn).map((l) => l.key)).toEqual(['top_coat', 'bag_tote', 'glasses_horn', 'hat_trapper']);
  });
  it('선글라스만 더운 날 추천, 나머지는 추천 안 함', () => {
    const hot = recommendedKeys({ kma: kma(30) });
    expect(hot.has('glasses_sun')).toBe(true);
    for (const k of ['glasses_round', 'glasses_horn', 'glasses_heart']) expect(hot.has(k), k).toBe(false);
    const all = new Set<string>();
    for (const feels of [-20, 0, 30]) recommendedKeys({ kma: kma(feels), precip: 'rain' }).forEach((k) => all.add(k));
    expect(['glasses_round', 'glasses_horn', 'glasses_heart'].some((k) => all.has(k))).toBe(false);
  });
});

describe('헤어스타일 (T86, ADR-171)', () => {
  it('성별에 맞는 스타일만 고를 수 있고 기본 머리는 null', () => {
    expect(itemsFor('hair', 'm').map((i) => i.key)).toEqual(['hair_buzz', 'hair_side', 'hair_curly']);
    expect(itemsFor('hair', 'f').map((i) => i.key)).toEqual(['hair_pony', 'hair_long', 'hair_bun', 'hair_hippie']);
    expect(NO_OUTFIT.hair).toBeNull();
  });

  it('sanitizeOutfit: 다른 성별·모르는 키·다른 부위 키·hair 없는 옛 값은 기본 머리', () => {
    expect(sanitizeOutfit({ hair: 'hair_curly' }, 'm').hair).toBe('hair_curly');
    expect(sanitizeOutfit({ hair: 'hair_curly' }, 'f').hair).toBeNull();
    expect(sanitizeOutfit({ hair: 'hair_long' }, 'm').hair).toBeNull();
    expect(sanitizeOutfit({ hair: 'hair_nope' }, 'f').hair).toBeNull();
    expect(sanitizeOutfit({ hair: 'hat_cap' }, 'f').hair).toBeNull();
    expect(sanitizeOutfit({ top: 'top_hoodie', bottom: null, hat: null, face: null, bag: null }, 'f')).toEqual({ ...NO_OUTFIT, top: 'top_hoodie' });
  });

  it('머리는 옷 레이어가 아니다(몸 시트 교체)', () => {
    expect(LAYER_ORDER).not.toContain('hair');
    expect(layerParts({ ...NO_OUTFIT, hair: 'hair_long', hat: 'hat_cap' }).map((l) => l.part)).toEqual(['hat']);
  });

  it('hairBodyId: 포니·똥머리만 모자를 쓰면 모자용 변형, 곱슬·히피 등은 그대로', () => {
    expect(hairBodyId(NO_OUTFIT)).toBeNull();
    expect(hairBodyId({ hair: 'hair_bun', hat: null })).toBe('hair_bun');
    expect(hairBodyId({ hair: 'hair_bun', hat: 'hat_cap' })).toBe('hair_bun_hat');
    expect(hairBodyId({ hair: 'hair_pony', hat: 'hat_beanie' })).toBe('hair_pony_hat');
    expect(hairBodyId({ hair: 'hair_hippie', hat: 'hat_cap' })).toBe('hair_hippie');
    expect(hairBodyId({ hair: 'hair_curly', hat: 'hat_fedora' })).toBe('hair_curly');
    expect(hairBodyId({ hair: 'hair_bun', hat: 'hat_santa' }, new Date('2026-07-01T12:00:00+09:00'))).toBe('hair_bun'); // 기간 밖 한정 모자는 안 그려지니 변형도 안 쓴다
  });

  it('headRisePx: 모자와 머리 중 큰 쪽, 모자를 쓰면 지워지는 매듭은 안 센다', () => {
    expect(headRisePx(NO_OUTFIT)).toBe(0);
    expect(headRisePx({ hair: 'hair_bun', hat: null })).toBe(3);
    expect(headRisePx({ hair: 'hair_curly', hat: null })).toBe(2);
    expect(headRisePx({ hair: 'hair_hippie', hat: null })).toBe(1);
    expect(headRisePx({ hair: 'hair_long', hat: null })).toBe(0);
    expect(headRisePx({ hair: null, hat: 'hat_fedora' })).toBe(HAT_RISE_BY_KEY.hat_fedora);
    expect(headRisePx({ hair: 'hair_bun', hat: 'hat_cap' })).toBe(HAT_RISE_BY_KEY.hat_cap); // 똥머리+모자: 모자만
    expect(headRisePx({ hair: 'hair_curly', hat: 'hat_cap' })).toBe(2); // 곱슬은 모자 옆·위로 계속 솟음
    expect(Object.keys(HAIR_RISE_BY_KEY).every((k) => itemsFor('hair', 'm').concat(itemsFor('hair', 'f')).some((i) => i.key === k))).toBe(true);
  });
});
