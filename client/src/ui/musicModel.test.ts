import { describe, expect, it } from 'vitest';
import { BGM_FILES } from '../assets/manifest';
import { bgmUrl, fadeStep, MUSIC_VOLUME, pickBgmKey, readMusicPref, writeMusicPref } from './musicModel';

describe('musicModel', () => {
  it('지금은 늘 bgm_calm 이고 파일 경로가 있다', () => {
    expect(pickBgmKey()).toBe('bgm_calm');
    expect(pickBgmKey({ weather: 'RAIN' })).toBe('bgm_calm');
    expect(bgmUrl('bgm_calm')).toBe(BGM_FILES.bgm_calm);
    expect(bgmUrl('bgm_calm')).toBe('/assets/audio/bgm_calm.mp3');
  });
  it('기본 볼륨은 30%', () => { expect(MUSIC_VOLUME).toBe(0.3); });
  it('fadeStep 은 목표를 넘지 않고 0~1 안', () => {
    expect(fadeStep(0, 0.3, 0.1)).toBeCloseTo(0.1);
    expect(fadeStep(0.25, 0.3, 0.1)).toBe(0.3);
    expect(fadeStep(0.3, 0, 0.1)).toBeCloseTo(0.2);
    expect(fadeStep(0.05, 0, 0.1)).toBe(0);
    expect(fadeStep(0.5, 0.5, 0.1)).toBe(0.5);
  });
  it('기억은 기본 꺼짐, 저장 실패에도 던지지 않는다', () => {
    const mem: Record<string, string> = {};
    const store = { getItem: (k: string) => mem[k] ?? null, setItem: (k: string, v: string) => { mem[k] = v; } };
    expect(readMusicPref(store)).toBe(false);
    writeMusicPref(true, store);
    expect(readMusicPref(store)).toBe(true);
    writeMusicPref(false, store);
    expect(readMusicPref(store)).toBe(false);
    const broken = { getItem: () => { throw new Error('x'); }, setItem: () => { throw new Error('x'); } };
    expect(readMusicPref(broken)).toBe(false);
    expect(() => writeMusicPref(true, broken)).not.toThrow();
    expect(readMusicPref(null)).toBe(false);
  });
});
