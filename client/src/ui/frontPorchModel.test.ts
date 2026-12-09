import { describe, expect, it } from 'vitest';
import { porchStatus } from './frontPorchModel';

describe('porchStatus', () => {
  it('인원과 분위기를 함께 보여 준다', () => {
    expect(porchStatus({ player_count: 3, dominant_mood: 'CHILLY_WIND' })).toBe('지금 3명 · 분위기: 쌀쌀한 바람');
  });
  it('분위기를 모르면(UNCLEAR) 인원만', () => {
    expect(porchStatus({ player_count: 2, dominant_mood: 'UNCLEAR' })).toBe('지금 2명');
  });
  it('인원 필드가 없으면(구버전 서버) 분위기만', () => {
    expect(porchStatus({ dominant_mood: 'HOT' })).toBe('분위기: 더워요');
  });
  it('0명이면 어색한 "0명" 대신 문구', () => {
    expect(porchStatus({ player_count: 0, dominant_mood: 'MILD_OK' })).toBe('지금 광장이 비어 있어요 · 분위기: 무난해요');
  });
  it('데이터가 없거나 알 수 없는 값이면 null', () => {
    expect(porchStatus(null)).toBeNull();
    expect(porchStatus(undefined)).toBeNull();
    expect(porchStatus({ dominant_mood: 'UNCLEAR' })).toBeNull();
    expect(porchStatus({ player_count: NaN, dominant_mood: 'UNCLEAR' })).toBeNull();
    expect(porchStatus({ dominant_mood: 'WHATEVER' as never })).toBeNull();
  });
});
