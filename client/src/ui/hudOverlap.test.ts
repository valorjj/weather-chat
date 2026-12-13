import { describe, expect, it } from 'vitest';
// @ts-ignore 클라이언트는 @types/node 없이 빌드한다(테스트에서만 node:fs 사용)
import { readFileSync } from 'node:fs';

/**
 * T56: 모바일(<960px) HUD 버튼(꾸미기·음악·건의함·장소)은 맵(캔버스) 위가 아니라 캔버스 바로 위 띠에 있다.
 * 좌표는 #stage(=캔버스) 왼쪽 위가 원점이라 띠 안의 버튼은 top 이 음수다. 버튼 자리는 CSS 파일에서 읽는다.
 */
const read = (rel: string): string => readFileSync(new URL(rel, import.meta.url), 'utf8');
interface R { x: number; y: number; w: number; h: number }

const MOBILE = '@media (max-width: 959px)';
/** 모바일 미디어 블록 안의 `sel { ... left: Npx; top: -Npx; ... }` 에서 버튼 사각형을 만든다 */
function mobileButton(css: string, sel: string): R {
  const m = css.slice(css.indexOf(MOBILE));
  const body = m.slice(m.indexOf(`${sel} {`), m.indexOf('}', m.indexOf(`${sel} {`)));
  const px = (prop: string): number => {
    const v = new RegExp(`${prop}:\\s*(-?\\d+)px`).exec(body);
    expect(v, `${sel} ${prop}`).not.toBeNull();
    return Number(v![1]);
  };
  const min = (prop: string): number => Number(new RegExp(`${prop}:\\s*(\\d+)px`).exec(body)?.[1] ?? 0);
  return { x: px('left'), y: px('top'), w: Math.max(min('min-width'), 44), h: min('min-height') };
}
const style = read('../style.css');
const buttons: Record<string, R> = {
  look: mobileButton(style, '.px-look'),
  music: mobileButton(read('./music.css'), '.px-btn.px-music'),
  place: mobileButton(read('./placeButton.css'), '.px-btn.px-place'),
  feedback: mobileButton(read('./feedbackButton.css'), '.px-btn.px-feedback'),
  card: mobileButton(read('./shareCard.css'), '.px-btn.px-card'),
};
const HUD_H = Number(/--hud-h:\s*(\d+)px/.exec(style)?.[1]);

const hit = (a: R, b: R): boolean => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
/** 화면 폭·높이 → 스테이지(캔버스) 폭: #main max-width = (높이 - 띠) x 1.5 */
const stageW = (vw: number, vh: number): number => Math.min(vw, (vh - HUD_H) * 1.5);

// 폭 360·375·414, 가로 모드 812x375, 모바일 상한 959
const VIEWS: [number, number][] = [[360, 740], [375, 667], [414, 896], [812, 375], [959, 1200]];

describe('모바일 HUD 띠: 버튼은 맵 밖 (T56)', () => {
  it('띠 높이를 CSS에서 읽는다', () => { expect(HUD_H).toBeGreaterThanOrEqual(44); });
  it('버튼 터치 영역은 44px 이상(ADR-037)', () => {
    for (const [k, b] of Object.entries(buttons)) { expect(b.w, k).toBeGreaterThanOrEqual(44); expect(b.h, k).toBeGreaterThanOrEqual(44); }
  });
  it('버튼끼리 겹치지 않는다', () => {
    const list = Object.entries(buttons);
    for (let i = 0; i < list.length; i++) for (let j = i + 1; j < list.length; j++) expect(hit(list[i][1], list[j][1]), `${list[i][0]}/${list[j][0]}`).toBe(false);
  });
  it('버튼은 띠 안에 있다(캔버스 위, 띠 위로 안 나감)', () => {
    for (const [k, b] of Object.entries(buttons)) { expect(b.y, k).toBeGreaterThanOrEqual(-HUD_H); expect(b.y + b.h, k).toBeLessThanOrEqual(0); }
  });
  for (const [vw, vh] of VIEWS) {
    it(`${vw}x${vh}: 버튼 사각형이 캔버스 사각형과 겹치지 않고 가로로도 띠 안`, () => {
      const w = stageW(vw, vh);
      const canvas: R = { x: 0, y: 0, w, h: w / 1.5 };
      for (const [k, b] of Object.entries(buttons)) {
        expect(hit(b, canvas), k).toBe(false);
        expect(b.x + b.w, k).toBeLessThanOrEqual(w);
      }
    });
  }
});

describe('혼자일 때 안내 띠(ADR-131): 모바일 HUD 띠 안, 버튼 오른쪽 빈 곳', () => {
  const css = read('./aloneNudge.css');
  const m = css.slice(css.indexOf(MOBILE));
  const body = m.slice(m.indexOf('.alone-nudge {'), m.indexOf('}', m.indexOf('.alone-nudge {')));
  const px = (prop: string): number => Number(new RegExp(`${prop}:\\s*(-?\\d+)px`).exec(body)?.[1]);
  const nudge: R = { x: px('left'), y: px('top'), w: 100, h: px('height') };
  it('버튼과 안 겹치고 띠 안에 있다', () => {
    for (const [k, b] of Object.entries(buttons)) expect(hit(b, nudge), k).toBe(false);
    expect(nudge.y).toBeGreaterThanOrEqual(-HUD_H);
    expect(nudge.y + nudge.h).toBeLessThanOrEqual(0);
  });
  it('가장 오른쪽 버튼 오른쪽에서 시작한다', () => {
    expect(nudge.x).toBeGreaterThanOrEqual(Math.max(...Object.values(buttons).map((b) => b.x + b.w)));
  });
});
