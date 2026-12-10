import { describe, expect, it } from 'vitest';
import { placeButtonLabel } from './placeButtonModel';

describe('placeButtonLabel', () => {
  it('이름과 aria-label', () => {
    expect(placeButtonLabel('강남구')).toEqual({ text: '강남구', aria: '장소 바꾸기 (지금: 강남구)' });
    expect(placeButtonLabel('역삼역').aria).toBe('장소 바꾸기 (지금: 역삼역)');
  });
  it('빈 이름은 장소로', () => {
    expect(placeButtonLabel('  ').text).toBe('장소');
  });
});
