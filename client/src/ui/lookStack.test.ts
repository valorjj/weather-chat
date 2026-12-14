import { describe, expect, it } from 'vitest';
import { NO_OUTFIT } from '../game/wardrobe';
import { colorSwatchOutfit, lookBackground } from './lookStack';

describe('lookBackground', () => {
  it('옷이 없으면 몸 하나', () => {
    expect(lookBackground('m', 3, NO_OUTFIT)).toBe('url(/assets/characters/m_3.png)');
  });
  it('위에 그릴 것부터: 모자 → 가방 → 상의 → 하의 → 몸', () => {
    const bg = lookBackground('m', 0, { hair: null, top: 'top_padding', bottom: 'bottom_jogger', hat: 'hat_beanie', face: null, bag: 'bag_briefcase' });
    expect(bg.split(', ')).toEqual([
      'url(/assets/wardrobe/hat/hat_beanie_m.png)',
      'url(/assets/wardrobe/bag/bag_briefcase_m.png)',
      'url(/assets/wardrobe/top/top_padding_m.png)',
      'url(/assets/wardrobe/bottom/bottom_jogger_m.png)',
      'url(/assets/characters/m_0.png)',
    ]);
  });
});

describe('colorSwatchOutfit', () => {
  const full = { hair: null, top: 'top_padding', bottom: 'bottom_jogger', hat: 'hat_beanie', face: null, bag: 'bag_briefcase' };
  it('모자만 빼고 나머지는 유지, 원본은 안 바뀐다', () => {
    expect(colorSwatchOutfit(full)).toEqual({ ...full, hat: null });
    expect(full.hat).toBe('hat_beanie');
  });
  it('머리색 썸네일 배경에 모자 그림이 없다', () => {
    const bg = lookBackground('f', 2, colorSwatchOutfit(full));
    expect(bg).not.toContain('hat_beanie');
    expect(bg).toContain('top_padding_f.png');
    expect(bg).toContain('/characters/f_2.png');
  });

  it('헤어스타일이면 그 몸 시트, 모자를 쓴 포니·똥머리는 모자용 변형(T86)', () => {
    expect(lookBackground('f', 3, { ...NO_OUTFIT, hair: 'hair_long' })).toBe('url(/assets/characters/hair_long/f_3.png)');
    expect(lookBackground('f', 2, { ...NO_OUTFIT, hair: 'hair_bun', hat: 'hat_cap' }).split(', ').at(-1)).toBe('url(/assets/characters/hair_bun_hat/f_2.png)');
    expect(lookBackground('f', 2, { ...NO_OUTFIT, hair: 'hair_hippie', hat: 'hat_cap' }).split(', ').at(-1)).toBe('url(/assets/characters/hair_hippie/f_2.png)');
    // 머리색 칸 썸네일은 모자를 빼므로 기본 변형이 아닌 일반 스타일 시트
    expect(lookBackground('f', 2, colorSwatchOutfit({ ...NO_OUTFIT, hair: 'hair_bun', hat: 'hat_cap' }))).toBe('url(/assets/characters/hair_bun/f_2.png)');
  });
});
