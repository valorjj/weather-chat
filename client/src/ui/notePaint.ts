import type { Pixels } from '../game/notePixels';

/** 도트 비트맵 → canvas(원본 크기). 화면에서 키우는 것은 CSS(image-rendering: pixelated)가 한다 */
export function paintPixels(px: Pixels): HTMLCanvasElement {
  const c = document.createElement('canvas');
  c.width = px[0]?.length ?? 1;
  c.height = px.length || 1;
  const g = c.getContext('2d');
  if (g) {
    px.forEach((row, y) => row.forEach((color, x) => {
      if (!color) return;
      g.fillStyle = color;
      g.fillRect(x, y, 1, 1);
    }));
  }
  return c;
}

/** 버튼 안에 넣는 도트 그림(정수 배율, 스크린리더에는 숨김) */
export function pixelIcon(px: Pixels, scale: number): HTMLCanvasElement {
  const c = paintPixels(px);
  c.className = 'note-px';
  // 휴대폰 CSS의 `canvas { width: 100% !important }`(게임 캔버스용)를 이기려면 인라인도 important여야 한다
  c.style.setProperty('width', `${c.width * scale}px`, 'important');
  c.style.setProperty('height', `${c.height * scale}px`, 'important');
  c.setAttribute('aria-hidden', 'true');
  return c;
}
