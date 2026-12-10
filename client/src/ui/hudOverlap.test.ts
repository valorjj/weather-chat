import { describe, expect, it } from 'vitest';
// @ts-ignore 클라이언트는 @types/node 없이 빌드한다(테스트에서만 node:fs 사용)
import { readFileSync, readdirSync } from 'node:fs';

/**
 * T55: 모바일(<960px) 왼쪽 위 버튼(꾸미기·음악·장소·건의함)이 맵 위 장소 이름판·기온 전광판을 가리지 않는지.
 * 버튼 자리는 CSS 파일에서, 이름판·전광판 자리는 실제 맵 json(place_sign·billboard)에서 읽어 폭별로 계산한다.
 */
const read = (rel: string): string => readFileSync(new URL(rel, import.meta.url), 'utf8');
interface R { x: number; y: number; w: number; h: number }

const MOBILE = '@media (max-width: 959px)';
/** 모바일 미디어 블록 안의 `sel { ... left: Npx; top: Npx; ... }` 에서 버튼 사각형을 만든다 */
function mobileButton(css: string, sel: string): R {
  const m = css.slice(css.indexOf(MOBILE));
  const body = m.slice(m.indexOf(`${sel} {`), m.indexOf('}', m.indexOf(`${sel} {`)));
  const px = (prop: string): number => {
    const v = new RegExp(`${prop}:\\s*(\\d+)px`).exec(body);
    expect(v, `${sel} ${prop}`).not.toBeNull();
    return Number(v![1]);
  };
  const min = (prop: string): number => Number(new RegExp(`${prop}:\\s*(\\d+)px`).exec(body)?.[1] ?? 0);
  return { x: px('left'), y: px('top'), w: Math.max(min('min-width'), 44), h: min('min-height') };
}
const buttons: Record<string, R> = {
  look: mobileButton(read('../style.css'), '.px-look'),
  music: mobileButton(read('./music.css'), '.px-btn.px-music'),
  place: mobileButton(read('./placeButton.css'), '.px-btn.px-place'),
  feedback: mobileButton(read('./feedbackButton.css'), '.px-btn.px-feedback'),
};

const mapDir = new URL('../../public/assets/maps/', import.meta.url);
interface Obj { type?: string; name?: string; x: number; y: number; width: number; height: number }
const maps = (readdirSync(mapDir) as string[]).filter((f) => f.endsWith('.json')).map((f) => {
  const j = JSON.parse(readFileSync(new URL(f, mapDir), 'utf8')) as { layers: { type: string; objects?: Obj[] }[] };
  const objs = j.layers.flatMap((l) => (l.type === 'objectgroup' ? l.objects ?? [] : []));
  const find = (t: string): R => {
    const o = objs.find((q) => (q.type ?? q.name) === t)!;
    return { x: o.x, y: o.y, w: o.width, h: o.height };
  };
  return { f, sign: find('place_sign'), billboard: find('billboard') };
});

/** 지하 승강장 이름판 실제 크기(subwaySign PLATE_W x PILL_H)를 슬롯 가운데에 놓은 사각형 */
const plateIn = (s: R): R => ({ x: s.x + Math.floor((s.w - 244) / 2), y: s.y + s.h - 50, w: 244, h: 50 });

const hit = (a: R, b: R): boolean => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

/** 화면 폭·높이 → 광장 스테이지 폭(style.css: #main max-width = 높이 x 1.5) 과 월드→화면 배율 */
const stageOf = (vw: number, vh: number): { w: number; z: number } => {
  const w = Math.min(vw, vh * 1.5);
  return { w, z: w / 480 };
};
const scaled = (r: R, z: number): R => ({ x: r.x * z, y: r.y * z, w: r.w * z, h: r.h * z });

// 폭 360·375·414, 가로 모드 812x375, 모바일 상한 959
const VIEWS: [number, number][] = [[360, 740], [375, 667], [414, 896], [812, 375], [959, 1200]];

describe('모바일 HUD 버튼 vs 이름판·전광판 (T55)', () => {
  it('버튼 터치 영역은 44px 이상(ADR-037)', () => {
    for (const [k, b] of Object.entries(buttons)) { expect(b.w, k).toBeGreaterThanOrEqual(44); expect(b.h, k).toBeGreaterThanOrEqual(44); }
  });
  it('버튼끼리 겹치지 않는다', () => {
    const list = Object.entries(buttons);
    for (let i = 0; i < list.length; i++) for (let j = i + 1; j < list.length; j++) expect(hit(list[i][1], list[j][1]), `${list[i][0]}/${list[j][0]}`).toBe(false);
  });
  it('맵 13개: 이름판 슬롯·승강장 이름판이 전광판과 안 겹친다', () => {
    expect(maps.length).toBeGreaterThanOrEqual(13);
    for (const m of maps) {
      expect(hit(m.sign, m.billboard), m.f).toBe(false);
      expect(hit(plateIn(m.sign), m.billboard), m.f).toBe(false);
    }
  });
  for (const [vw, vh] of VIEWS) {
    it(`${vw}x${vh}: 버튼이 이름판 슬롯·승강장 이름판을 가리지 않는다`, () => {
      const { z } = stageOf(vw, vh);
      for (const m of maps) {
        for (const [k, b] of Object.entries(buttons)) {
          expect(hit(b, scaled(m.sign, z)), `${m.f} ${k} vs 슬롯`).toBe(false);
          expect(hit(b, scaled(plateIn(m.sign), z)), `${m.f} ${k} vs 승강장 판`).toBe(false);
        }
      }
    });
    it(`${vw}x${vh}: 버튼 줄이 아래 채팅 3줄 미리보기(≤600px)와 안 겹친다`, () => {
      const { w } = stageOf(vw, vh);
      if (w > 600) return;
      const stageH = w / 1.5;
      for (const [k, b] of Object.entries(buttons)) expect(b.y + b.h, k).toBeLessThanOrEqual(stageH - 6 - 54);
    });
  }
});
