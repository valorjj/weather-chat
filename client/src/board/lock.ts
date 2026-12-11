/** 비밀글 자물쇠 도트 아이콘(ADR-164). 코드로 그린 SVG, 잠김/열림 두 상태. 크레딧 0 */
const SHACKLE = '#8a8f9c';
const BODY = '#f2b632';
const EDGE = '#2a1a0d';

function icon(shackle: string, cls: string): string {
  return `<svg class="${cls}" viewBox="-1 -1 12 14" width="18" height="21" shape-rendering="crispEdges" aria-hidden="true" focusable="false">`
    + `<path d="${shackle}" fill="${SHACKLE}" stroke="${EDGE}" stroke-width="1"/>`
    + `<path d="M0 5h10v7H0z" fill="${BODY}" stroke="${EDGE}" stroke-width="1"/>`
    + `<path d="M4 7h2v3H4z" fill="${EDGE}"/></svg>`;
}

export const LOCK_CLOSED = icon('M2 4V1h6v3H6V2H4v2z', 'lock lock-closed');
export const LOCK_OPEN = icon('M6 4V1h2v3z', 'lock lock-open');
