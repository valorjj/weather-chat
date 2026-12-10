import { describe, expect, it, vi } from 'vitest';
import { getBoard, getKmaForecast, postReport } from './api';
import { setCurrentPlace } from './places';
import { porchIntro } from '../ui/frontPorchModel';

class FakeStorage {
  m = new Map<string, string>();
  getItem(k: string) { return this.m.get(k) ?? null; }
  setItem(k: string, v: string) { this.m.set(k, v); }
}
const ok = () => vi.fn(async () => new Response('{}', { status: 200 }));
const urlOf = (f: ReturnType<typeof ok>) => (f.mock.calls[0] as unknown as [string, RequestInit])[0];

describe('지금 장소를 따르는 API', () => {
  it('장소를 정하기 전엔 옛 요청 그대로(서버 기본 강남)', async () => {
    vi.stubGlobal('sessionStorage', new FakeStorage());
    const f = ok();
    await getBoard(f as unknown as typeof fetch);
    expect(urlOf(f)).toBe('/api/board');
  });

  it('장소를 정하면 board·forecast 는 ?region=, 제보는 place_id 를 싣는다', async () => {
    vi.stubGlobal('sessionStorage', new FakeStorage());
    setCurrentPlace({ id: 'city-suwon', kind: 'city', region: 'GG_SUWON', label: '수원시' }, '수원시');
    const b = ok(); await getBoard(b as unknown as typeof fetch);
    expect(urlOf(b)).toBe('/api/board?region=GG_SUWON');
    const k = ok(); await getKmaForecast(k as unknown as typeof fetch);
    expect(urlOf(k)).toBe('/api/kma/forecast?region=GG_SUWON');
    const p = ok(); await postReport({ nickname: 'a', location_hint: '', text: 'x' }, p as unknown as typeof fetch);
    expect(JSON.parse(String((p.mock.calls[0] as unknown as [string, RequestInit])[1].body)).place_id).toBe('city-suwon');
  });
});

describe('porchIntro', () => {
  it('구·시를 떼고 짧은 이름으로', () => {
    expect(porchIntro('수원시')).toBe('수원에서 지금 느끼는 날씨를 익명으로 한마디');
    expect(porchIntro('동대문구')).toContain('동대문에서');
    expect(porchIntro('중구')).toContain('중구에서');
    expect(porchIntro()).toContain('강남에서');
  });
});
