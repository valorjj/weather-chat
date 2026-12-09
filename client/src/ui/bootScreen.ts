/** index.html의 첫 로딩 화면(#boot)을 제어한다. 요소가 없으면(테스트 등) 모두 무시한다. (ADR-038) */

export type BootStage = 'font' | 'assets' | 'connect';

/** 단계별 진행 구간(전체 막대 %). 폰트 0~25, 에셋 25~90, 접속 90~100 */
const RANGE: Record<BootStage, [number, number]> = {
  font: [4, 25],
  assets: [25, 90],
  connect: [90, 100],
};
const LABEL: Record<BootStage, string> = {
  font: '폰트 불러오는 중…',
  assets: '그림 불러오는 중…',
  connect: '광장에 접속하는 중…',
};

/** 단계 안의 진행도(0~1)를 전체 막대 퍼센트로 바꾼다. 범위를 벗어난 값은 잘라 낸다 */
export function bootPercent(stage: BootStage, fraction: number): number {
  const [a, b] = RANGE[stage];
  const f = Number.isFinite(fraction) ? Math.min(1, Math.max(0, fraction)) : 0;
  return Math.round(a + (b - a) * f);
}

export function setBootProgress(stage: BootStage, fraction = 0): void {
  const fill = document.getElementById('boot-fill');
  const msg = document.getElementById('boot-msg');
  if (fill) fill.style.width = `${bootPercent(stage, fraction)}%`;
  if (msg) msg.textContent = LABEL[stage];
}

/** 로딩 화면을 부드럽게 치운다. 여러 번 불러도 안전 */
export function hideBoot(): void {
  const b = document.getElementById('boot');
  if (!b || b.classList.contains('done')) return;
  b.classList.remove('failed');
  b.classList.add('done');
  window.setTimeout(() => b.remove(), 400);
}

/** 로딩 실패: 막대를 붉게 바꾸고 안내 + 새로고침 버튼을 보인다(화면이 영원히 남지 않게) */
export function failBoot(message: string): void {
  const b = document.getElementById('boot');
  if (!b || b.classList.contains('done')) return;
  b.classList.add('failed');
  const msg = document.getElementById('boot-msg');
  if (msg) msg.textContent = message;
}
