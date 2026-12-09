import { describe, expect, it } from 'vitest';
// @ts-ignore 클라이언트는 @types/node 없이 빌드한다(테스트에서만 node:fs 사용)
import { readFileSync } from 'node:fs';

const css: string = readFileSync(new URL('../style.css', import.meta.url), 'utf8');
const rule = (sel: string): string => {
  const i = css.indexOf(`${sel} {`);
  expect(i, `${sel} 규칙이 있어야 한다`).toBeGreaterThanOrEqual(0);
  return css.slice(i, css.indexOf('}', i));
};

// 모바일 기록 시트: 리스트가 시트 안에서 줄어들어야(min-height:0) scrollHeight > clientHeight가 되어 스크롤된다
describe('채팅 기록 시트 CSS 계약', () => {
  const list = rule('#chatlog.open #chatlog-list');
  it('리스트가 줄어들고 세로 스크롤된다', () => {
    expect(list).toMatch(/min-height:\s*0/);
    expect(list).toMatch(/overflow-y:\s*auto/);
    expect(list).toMatch(/overscroll-behavior:\s*contain/);
    expect(list).toMatch(/touch-action:\s*pan-y/);
  });
  it('시트가 열리면 뒤 페이지 스크롤을 잠근다', () => {
    expect(css).toMatch(/html\.chatlog-open[^{]*\{[^}]*overflow:\s*hidden/);
  });
});
