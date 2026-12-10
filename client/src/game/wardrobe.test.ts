import { describe, expect, it } from 'vitest';
import { WARDROBE_PARTS } from '../assets/manifest';
import type { KmaSnapshot } from '../protocol';
import {
  HAT_RISE_BY_KEY, HAT_RISE_PX, LAYER_ASSETS, LAYER_ORDER, NO_OUTFIT, WARDROBE_ITEMS, hatRisePx, itemsFor, layerParts, recommendedKeys, reportsSayHot, sameOutfit, sanitizeOutfit,
} from './wardrobe';

const kma = (feels: number | null, over: Partial<KmaSnapshot> = {}): KmaSnapshot => ({
  source: '기상청', observed_at: '2026-12-10T14:00:00+09:00', temp_c: feels, feels_like_c: feels,
  rain_mm: 0, precip: 'NONE', sky: 'CLEAR', humidity: 50, wind_speed: 2, wind_dir_deg: 0,
  wind_dir_label: '북풍', temp_min: 0, temp_max: 5, pop: 0, hourly: [],
  fetched_at: '2026-12-10T14:05:00+09:00', stale: false, ...over,
});

describe('옷 목록', () => {
  it('키가 유일하고 부위는 키 접두사와 맞다', () => {
    const keys = WARDROBE_ITEMS.map((i) => i.key);
    expect(new Set(keys).size).toBe(keys.length);
    for (const i of WARDROBE_ITEMS) expect(i.key.startsWith(`${i.part}_`)).toBe(true);
    expect(WARDROBE_ITEMS.map((i) => i.part).every((p) => WARDROBE_PARTS.includes(p))).toBe(true);
  });

  it('09-wardrobe 목록 전체 개수: 상의 7·하의 4·모자 6·가방 5 (기본·없음 제외)', () => {
    const n = (p: string) => WARDROBE_ITEMS.filter((i) => i.part === p).length;
    expect([n('top'), n('bottom'), n('hat'), n('bag')]).toEqual([7, 4, 6, 5]);
  });

  it('에셋 있는 옷만 거른다 — T48 후 목록의 옷이 모두 있음', () => {
    const keys = (part: Parameters<typeof itemsFor>[0], kind: 'm' | 'f') => itemsFor(part, kind).map((i) => i.key);
    expect(keys('top', 'm')).toEqual(['top_suit', 'top_hoodie', 'top_track', 'top_padding', 'top_coat', 'top_tshirt']);
    expect(keys('top', 'f')).toEqual(['top_blazer', 'top_hoodie', 'top_track', 'top_padding', 'top_coat', 'top_tshirt']);
    expect(keys('bottom', 'm')).toEqual(['bottom_slacks', 'bottom_jogger', 'bottom_shorts']);
    expect(keys('bottom', 'f')).toEqual(['bottom_slacks', 'bottom_jogger', 'bottom_skirt']);
    expect(keys('hat', 'f')).toEqual(['hat_cap', 'hat_beanie', 'hat_bucket', 'hat_earmuff', 'hat_fedora', 'hat_trapper']);
    expect(keys('bag', 'm')).toEqual(['bag_backpack', 'bag_cross', 'bag_tote', 'bag_briefcase', 'bag_shopping']);
  });

  it('성별이 안 맞거나 그 성별 에셋 파일이 없으면 거른다', () => {
    const all = Object.fromEntries(WARDROBE_ITEMS.map((i) => [i.key, ['m', 'f'] as const]));
    expect(itemsFor('top', 'm', all).map((i) => i.key)).not.toContain('top_blazer'); // 여 전용
    expect(itemsFor('top', 'f', all).map((i) => i.key)).not.toContain('top_suit'); // 남 전용
    expect(itemsFor('bottom', 'm', all).map((i) => i.key)).not.toContain('bottom_skirt');
    expect(itemsFor('bottom', 'f', all).map((i) => i.key)).not.toContain('bottom_shorts');
    expect(itemsFor('bottom', 'f').map((i) => i.key)).toContain('bottom_jogger'); // T48: 트레이닝 바지 여 에셋 있음
    expect(itemsFor('hat', 'f', all)).toHaveLength(6); // 공용
  });
});

describe('sanitizeOutfit', () => {
  const padding = { ...NO_OUTFIT, top: 'top_padding', bottom: 'bottom_shorts', hat: 'hat_beanie', bag: 'bag_briefcase' };
  it('남자는 그대로 유지', () => {
    expect(sanitizeOutfit(padding, 'm')).toEqual(padding);
  });
  it('성별을 바꾸면 그 성별에 없는 옷은 기본/없음으로 되돌린다', () => {
    expect(sanitizeOutfit(padding, 'f')).toEqual({ top: 'top_padding', bottom: null, hat: 'hat_beanie', bag: 'bag_briefcase' });
  });
  it('알 수 없는 키·엉뚱한 부위·자료형은 null', () => {
    expect(sanitizeOutfit({ top: 'nope', bottom: 'top_padding', hat: 3, bag: {} }, 'm')).toEqual(NO_OUTFIT);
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
  it('아래 → 위: 하의 → 상의 → 가방 → 모자', () => {
    expect(LAYER_ORDER).toEqual(['bottom', 'top', 'bag', 'hat']);
    const all = { top: 'top_padding', bottom: 'bottom_jogger', hat: 'hat_beanie', bag: 'bag_briefcase' };
    expect(layerParts(all).map((l) => l.part)).toEqual(['bottom', 'top', 'bag', 'hat']);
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
  it('체감 25° 이상: 반팔·반바지·치마·야구모자 (경계 25 포함)', () => {
    expect(rec(25)).toEqual(['bottom_shorts', 'bottom_skirt', 'hat_cap', 'top_tshirt']);
  });
  it('비·굵은 비: 버킷햇·후드티, 눈은 해당 없음', () => {
    expect(rec(15, { precip: 'rain' })).toEqual(['hat_bucket', 'top_hoodie']);
    expect(rec(15, { precip: 'heavy_rain' })).toEqual(['hat_bucket', 'top_hoodie']);
    expect(rec(15, { precip: 'snow' })).toEqual([]);
    expect(rec(0, { precip: 'rain' })).toEqual(['hat_beanie', 'hat_bucket', 'top_coat', 'top_hoodie']); // 겹치면 합친다
  });
  it('제보 HOT 다수면 더위 추천 (체감 데이터가 없어도)', () => {
    expect(rec(null, { moodCounts: { HOT: 3 } })).toEqual(['bottom_shorts', 'bottom_skirt', 'hat_cap', 'top_tshirt']);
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
    for (const k of ['top_padding', 'hat_trapper', 'hat_earmuff', 'top_coat', 'hat_beanie', 'top_hoodie', 'hat_bucket', 'top_tshirt', 'bottom_shorts', 'bottom_skirt', 'hat_cap']) {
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
    expect(hatRisePx('hat_fedora')).toBe(HAT_RISE_PX); // 가장 높은 모자
    expect(hatRisePx('hat_unknown')).toBe(HAT_RISE_PX);
  });
});
