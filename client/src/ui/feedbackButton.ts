import { byId } from './dom';
import './feedbackButton.css';

const ICON = `<svg viewBox="-1 -1 14 14" width="24" height="24" shape-rendering="crispEdges" aria-hidden="true" focusable="false">
  <path d="M1 1h10v8H8v1H7v1H6v-1H5V9H1z" fill="#ffe27a" stroke="#0a0d13" stroke-width="1" />
  <path d="M3 3h6v1H3zM3 5h6v1H3zM3 7h3v1H3z" fill="#0a0d13" />
</svg>`;

/** 광장 왼쪽 위 '건의함' 버튼. 새 탭으로 /board 를 연다 — 같은 탭으로 가면 초대 방(새로고침=퇴장)에서 튕기므로(ADR-163). /about 링크와 같은 방식 */
export function setupFeedbackButton(): void {
  const a = document.createElement('a');
  a.id = 'feedback-btn';
  a.className = 'px-btn px-feedback';
  a.href = '/board';
  a.target = '_blank';
  a.rel = 'noopener';
  a.setAttribute('aria-label', '건의함 (새 탭)');
  a.title = '건의함: 더 좋아졌으면 하는 점 남기기';
  a.innerHTML = ICON;
  const label = document.createElement('span');
  label.className = 'px-label';
  label.textContent = '건의함';
  a.append(label);
  byId('stage').append(a);
}
