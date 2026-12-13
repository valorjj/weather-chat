import type Phaser from 'phaser';
import { FONT } from '../assets/manifest';
import { placeTitle, type PlaceInfo } from '../net/places';
import type { BoardSnapshot } from '../protocol';
import { byId, el, modalClosed, modalOpened } from './dom';
import { cardFileName, cardLink, cardText, fitText, fitWords, shareText, type CardText } from './shareCardModel';
import { showToast } from './toast';
import './shareCard.css';

/**
 * 지역 날씨 공유 카드(T78, ADR-165). 지금 광장 캔버스(맵·밤낮·날씨·캐릭터)를 찍어 아래에 도트 날씨 띠를 붙인 PNG 를 브라우저에서 만든다(서버 변경 없음).
 * 다른 사람 닉네임·말풍선은 캔버스가 아니라 DOM 오버레이(EntityLabels)라서 캡처에 들어가지 않는다. 채팅 기록 창 등 DOM UI 도 마찬가지.
 */

const MAP_W = 480; // 맵 원본 크기. 카드는 정수 2배(960x640)
const MAP_H = 320;
const SCALE = 2;
const W = MAP_W * SCALE;
const STRIP_H = 346;
const PAD = 36;
const C = { bg: '#151922', edge: '#0a0d13', mid: '#2f3442', amber: '#ffcf5a', text: '#e8edf7', muted: '#8b95aa', cyan: '#6fd8ff' };

const ICON = `<svg viewBox="-1 -1 14 12" width="26" height="22" shape-rendering="crispEdges" aria-hidden="true" focusable="false">
  <path d="M0 0h12v10H0z" fill="#f4f0e6" stroke="#0a0d13" stroke-width="1" />
  <path d="M2 1h8v6H2z" fill="#6cb6ff" />
  <path d="M2 7V6h2V5h1V4h1v1h1V3h1v1h1v1h1v2z" fill="#3f8f4f" />
  <path d="M8 2h2v1H8z" fill="#ffe27a" />
  <path d="M2 8h5v1H2z" fill="#8b95aa" />
</svg>`;

export interface CardButton { setVisible(visible: boolean): void }

/** 맵 위 버튼 줄의 '카드' 버튼(건의함 버튼 아래). 입장 전에는 숨기고, 초대 방에서는 CSS(body.in-invite)가 숨긴다 */
export function setupCardButton(onClick: () => void): CardButton {
  const btn = document.createElement('button');
  btn.id = 'card-btn';
  btn.type = 'button';
  btn.className = 'px-btn px-card';
  btn.hidden = true;
  btn.setAttribute('aria-label', '카드로 보내기: 지금 날씨를 그림 카드로 만들어요');
  btn.title = '카드로 보내기: 지금 날씨를 그림 카드로';
  btn.innerHTML = ICON;
  const label = document.createElement('span');
  label.className = 'px-label';
  label.textContent = '카드';
  btn.append(label);
  btn.addEventListener('click', onClick);
  byId('stage').append(btn);
  return { setVisible: (v) => { btn.hidden = !v; } };
}

/** 지금 Phaser 화면을 한 장 찍는다. 숨겨진 탭처럼 그림이 안 그려지면 3초 뒤 포기(null) */
export function snapshotScene(game: Phaser.Game): Promise<HTMLImageElement | null> {
  return new Promise((resolve) => {
    const timer = window.setTimeout(() => resolve(null), 3000);
    game.renderer.snapshot((img) => { window.clearTimeout(timer); resolve(img instanceof HTMLImageElement ? img : null); });
  });
}

const font = (px: number): string => `${px}px ${FONT.family}, sans-serif`;

/** 장면 + 날씨 띠를 canvas 에 그린다. 장면은 먼저 원본(480x320)으로 줄였다가(휴대폰 3배 화면도 같은 결과) 정수 2배로 뻥튀기해 도트가 뭉개지지 않는다 */
export function renderCard(scene: CanvasImageSource | null, t: CardText): HTMLCanvasElement {
  const canvas = document.createElement('canvas');
  canvas.width = W;
  canvas.height = MAP_H * SCALE + STRIP_H;
  const ctx = canvas.getContext('2d');
  if (!ctx) return canvas;
  ctx.fillStyle = C.bg;
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  if (scene) {
    const small = document.createElement('canvas');
    small.width = MAP_W;
    small.height = MAP_H;
    const sctx = small.getContext('2d');
    if (sctx) {
      sctx.imageSmoothingEnabled = true;
      sctx.imageSmoothingQuality = 'high';
      sctx.drawImage(scene, 0, 0, MAP_W, MAP_H);
      ctx.imageSmoothingEnabled = false;
      ctx.drawImage(small, 0, 0, W, MAP_H * SCALE);
    }
  }
  const top = MAP_H * SCALE;
  ctx.fillStyle = C.edge; ctx.fillRect(0, top, W, 4);
  ctx.fillStyle = C.amber; ctx.fillRect(0, top + 4, W, 4);
  ctx.textBaseline = 'top';
  const measure = (text: string, size: number): number => { ctx.font = font(size); return ctx.measureText(text).width; };
  const maxW = W - PAD * 2;
  const y0 = top + 8;
  const put = (text: string, size: number, y: number, color: string, align: CanvasTextAlign = 'left'): void => {
    ctx.font = font(size);
    ctx.fillStyle = color;
    ctx.textAlign = align;
    ctx.fillText(text, align === 'right' ? W - PAD : PAD, y0 + y);
  };
  const title = fitText(measure, t.title, maxW, [48, 36, 24]);
  put(title.text, title.size, 22, C.amber);
  const sub = fitText(measure, t.sub, maxW, [24, 12]);
  put(sub.text, sub.size, 84, C.muted);
  ctx.fillStyle = C.mid; ctx.fillRect(PAD, y0 + 124, maxW, 4);
  const w = fitText(measure, t.weather, maxW, [36, 24]);
  put(w.text, w.size, 142, C.text);
  const m = fitText(measure, t.mood, maxW, [36, 24]);
  put(m.text, m.size, 192, C.text);
  if (t.words.length) put(fitWords((s) => measure(s, 36), t.wordsLabel, t.words, maxW), 36, 242, C.cyan);
  else put(t.wordsEmpty, 36, 242, C.muted);
  put(t.footer, 24, 294, C.muted, 'right');
  ctx.textAlign = 'left';
  return canvas;
}

const toBlob = (c: HTMLCanvasElement): Promise<Blob | null> => new Promise((r) => c.toBlob(r, 'image/png'));

export interface ShareCardOptions {
  game: Phaser.Game;
  place: PlaceInfo;
  regionLabel: string;
  board: BoardSnapshot | null;
  /** 창이 뜨기 직전(게임 키 해제 등) */
  onOpen?: () => void;
}

let open = false;

/** 카드를 만들어 미리보기 창을 연다. 휴대폰(Web Share 파일 공유 가능)은 '보내기', 그 밖에는 '이미지 저장'·'링크 복사' */
export async function openShareCard(o: ShareCardOptions): Promise<void> {
  if (open) return;
  open = true;
  try {
    const now = Date.now();
    const scene = await snapshotScene(o.game);
    const text = cardText({ place: placeTitle(o.place), region: o.regionLabel, board: o.board, nowMs: now, host: location.host });
    const blob = await toBlob(renderCard(scene, text));
    if (!blob) throw new Error('png');
    showModal(blob, text, cardLink(location.origin, o.place.id), cardFileName(o.place.id, now), o.onOpen);
  } catch {
    open = false;
    showToast('카드를 만들지 못했어요. 잠시 뒤 다시 눌러 주세요.');
  }
}

function showModal(blob: Blob, text: CardText, link: string, fileName: string, onOpen?: () => void): void {
  onOpen?.();
  const url = URL.createObjectURL(blob);
  const file = new File([blob], fileName, { type: 'image/png' });
  const canShareFile = typeof navigator.canShare === 'function' && typeof navigator.share === 'function' && navigator.canShare({ files: [file] });
  const opener = document.activeElement instanceof HTMLElement ? document.activeElement : null;

  const status = el('p', { class: 'card-status', attrs: { 'aria-live': 'polite' } });
  const say = (s: string): void => { status.textContent = s; };
  const closeBtn = el('button', { class: 'place-x', text: '✕', attrs: { type: 'button', 'aria-label': '닫기', title: '닫기 (Esc)' } });
  const img = el('img', { class: 'card-img', attrs: { src: url, alt: `${text.title} 날씨 카드 미리보기`, width: String(W), draggable: 'false' } });
  const mkBtn = (cls: string, label: string): HTMLButtonElement => el('button', { class: `px-btn ${cls}`, text: label, attrs: { type: 'button' } });
  const shareBtn = mkBtn('px-blue card-share', '보내기');
  const saveBtn = mkBtn('px-yellow', '이미지 저장');
  const copyBtn = mkBtn('card-copy', '링크 복사');
  const actions = el('div', { class: 'card-actions' }, [...(canShareFile ? [shareBtn] : []), saveBtn, copyBtn]);
  const ico = el('span', { class: 'modal-ico', attrs: { 'aria-hidden': 'true' } });
  ico.innerHTML = ICON; // 위에 둔 고정 SVG 문자열(사용자 입력 아님)
  const dialog = el('div', { class: 'modal m-card', attrs: { role: 'dialog', 'aria-modal': 'true', 'aria-label': '날씨 카드', tabindex: '-1' } }, [
    el('h2', {}, [ico, '날씨 카드']),
    closeBtn, img, actions, status,
  ]);
  const backdrop = el('div', { class: 'backdrop card-backdrop' }, [dialog]);

  const close = (): void => {
    document.removeEventListener('keydown', onKey, true);
    backdrop.remove();
    URL.revokeObjectURL(url);
    modalClosed();
    open = false;
    opener?.focus();
  };
  const onKey = (ev: KeyboardEvent): void => {
    if (ev.key === 'Escape') { ev.preventDefault(); ev.stopPropagation(); close(); }
  };
  closeBtn.addEventListener('click', close);
  backdrop.addEventListener('click', (ev) => { if (ev.target === backdrop) close(); });
  shareBtn.addEventListener('click', () => {
    navigator.share({ files: [file], text: shareText(text, link) }).catch((e: unknown) => {
      if (!(e instanceof DOMException && e.name === 'AbortError')) say('공유하지 못했어요. 이미지 저장을 써 주세요.');
    });
  });
  saveBtn.addEventListener('click', () => {
    const a = el('a', { attrs: { href: url, download: fileName } });
    document.body.append(a);
    a.click();
    a.remove();
    say('이미지를 저장했어요.');
  });
  copyBtn.addEventListener('click', () => {
    const fallback = (): void => { say(`복사하지 못했어요. 직접 복사해 주세요: ${link}`); };
    if (navigator.clipboard?.writeText) navigator.clipboard.writeText(link).then(() => say('링크를 복사했어요.'), fallback);
    else fallback();
  });

  byId('modal-root').append(backdrop);
  modalOpened();
  document.addEventListener('keydown', onKey, true);
  dialog.focus();
}
