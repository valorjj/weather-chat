/** 모달 제목 리본의 도트 아이콘(인라인 SVG, 정적 문자열만 사용). ADR-066 */
export type ModalIconKind = 'join' | 'report' | 'look';

const SVG: Record<ModalIconKind, string> = {
  // 깃발(입장)
  join: '<path d="M2 0h1v11H2z" fill="#0a0d13"/><path d="M3 1h7v1h1v1h-1v1H3z" fill="#fff"/><path d="M3 4h7v1H9v1H3z" fill="#cfe6ff" /><path d="M0 11h6v1H0z" fill="#0a0d13"/>',
  // 우산(제보)
  report: '<path d="M4 0h4v1h2v1h1v1h1v3H0V3h1V2h1V1h2z" fill="#0a0d13"/><path d="M4 1h4v1h2v1h1v2H1V3h1V2h2z" fill="#fff"/><path d="M5 6h2v3H6v1H3V8h1v1h1z" fill="#0a0d13"/>',
  // 티셔츠(꾸미기)
  look: '<path d="M3 0h2v1h2V0h2v1h1v1h1v1h1v3h-2V5H9v5H3V5H2v1H0V3h1V2h1V1h1z" fill="#0a0d13"/><path d="M4 1h1v1h2V1h1v1h1v1h1v1H9v6H3V4H2V3h1V2h1z" fill="#fff"/>',
};

/** 아이콘 span(장식용이라 스크린리더에는 숨긴다) */
export function modalIcon(kind: ModalIconKind): HTMLElement {
  const span = document.createElement('span');
  span.className = 'modal-ico';
  span.setAttribute('aria-hidden', 'true');
  span.innerHTML = `<svg viewBox="0 0 12 12" width="18" height="18" shape-rendering="crispEdges" focusable="false">${SVG[kind]}</svg>`;
  return span;
}
