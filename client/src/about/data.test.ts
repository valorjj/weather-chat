import { describe, expect, it } from 'vitest';
import html from '../../about.html?raw';
import { BLOCKS, DECISIONS, LINKS, SCENARIOS, TECH, ZONES } from './data';
import * as resilienceData from './resilienceData';
import * as labData from './labData';
import * as engineData from './engineData';

// 숫자는 문자열로 바꿔 검사한다(측정값 2144 같은 숫자가 포트 패턴에 걸리는 오탐 방지, 글자는 그대로 검사)
const everything = JSON.stringify({ BLOCKS, ZONES, LINKS, SCENARIOS, TECH, DECISIONS, resilienceData, labData, engineData }, (_k, v) => (typeof v === 'number' ? `n${v}` : v));

describe('about 데이터', () => {
  const blockIds = new Set(BLOCKS.map((b) => b.id));
  const linkIds = new Set(LINKS.map((l) => l.id));
  const zoneIds = new Set(ZONES.map((z) => z.id));

  it('id가 중복되지 않는다', () => {
    expect(blockIds.size).toBe(BLOCKS.length);
    expect(linkIds.size).toBe(LINKS.length);
    expect(zoneIds.size).toBe(ZONES.length);
  });

  it('블록은 존재하는 구역에 속하고 구역 안에 들어간다', () => {
    for (const b of BLOCKS) {
      const z = ZONES.find((zz) => zz.id === b.zone);
      expect(z, b.id).toBeDefined();
      expect(b.x).toBeGreaterThanOrEqual(z!.x);
      expect(b.y).toBeGreaterThanOrEqual(z!.y);
      expect(b.x + b.w).toBeLessThanOrEqual(z!.x + z!.w);
      expect(b.y + b.d).toBeLessThanOrEqual(z!.y + z!.d);
    }
  });

  it('연결선 양끝은 존재하는 블록이다', () => {
    for (const l of LINKS) {
      expect(blockIds.has(l.from), l.id).toBe(true);
      expect(blockIds.has(l.to), l.id).toBe(true);
    }
  });

  it('모든 단계가 존재하는 블록·연결선만 참조하고 카드가 채워져 있다', () => {
    expect(SCENARIOS.length).toBeGreaterThanOrEqual(3);
    for (const s of SCENARIOS) {
      expect(s.steps.length).toBeGreaterThan(0);
      for (const [i, step] of s.steps.entries()) {
        const where = `${s.id}#${i + 1}`;
        expect(step.text.length, where).toBeGreaterThan(10);
        expect(step.blocks.length, where).toBeGreaterThan(0);
        for (const id of [...step.blocks, ...(step.warn ?? [])]) expect(blockIds.has(id), `${where} 블록 ${id}`).toBe(true);
        for (const l of step.links) expect(linkIds.has(l.id), `${where} 연결선 ${l.id}`).toBe(true);
        expect(step.card.title, where).not.toBe('');
        expect(step.card.lines.length, where).toBeGreaterThanOrEqual(2);
        expect(step.card.lines.length, where).toBeLessThanOrEqual(3);
      }
    }
  });

  it('공개 금지 문자열(IP·tailnet·호스트명·포트·비밀값)이 없다', () => {
    const banned: RegExp[] = [
      /\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b/,
      /127\.0\.0\.1|localhost/i,
      /:\d{4,5}\b/,
      /<모델서버-호스트>|mac-mini|\.ts\.net|tailnet/i,
      /secret|token|password|api[_-]?key/i,
      /@[\w-]+\.\w+/,
      /valorjj/i,
      /집의|집 PC|집 컴퓨터/,
    ];
    for (const re of banned) expect(everything, String(re)).not.toMatch(re);
  });

  it('about.html 본문에도 금지 문자열·표현이 없다', () => {
    const banned: RegExp[] = [
      /\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b/,
      /127\.0\.0\.1|localhost/i,
      /:\d{4,5}\b/,
      /<모델서버-호스트>|mac-mini|\.ts\.net|tailnet/i,
      /api[_-]?key|password/i,
      /@[\w-]+\.\w/,
      /집의|집 PC|집 컴퓨터/,
      /회사 비밀/,
    ];
    for (const re of banned) expect(html, String(re)).not.toMatch(re);
  });
});
