/** 초대 방 안의 상단 띠(T75): 방 이름·남은 시간·안내·나가기·(방장) 방 닫기. 광장 위에 겹친 DOM */
import { byId, el } from './dom';
import { formatRemaining, secondsLeft, WIDEST_REMAINING } from './inviteModel';
import './inviteHud.css';

export interface InviteHudHandlers {
  onInfo(): void;
  onLeave(): void;
  onCloseRoom(): void;
}

export interface InviteHud {
  show(o: { title: string; expiresAt: string; isHost: boolean }): void;
  hide(): void;
  /** 방장 권한이 바뀌었을 때(재입장 등) */
  setHost(isHost: boolean): void;
  /** 만료 직전 알림 줄(없으면 지운다) */
  setWarning(text: string | null): void;
}

export function setupInviteHud(h: InviteHudHandlers, now: () => number = Date.now): InviteHud {
  const title = el('b', { class: 'ih-title', attrs: { 'data-role': 'invite-title' } });
  const time = el('span', { class: 'ih-time', attrs: { 'data-role': 'invite-time' } });
  time.style.setProperty('--ih-w', `${WIDEST_REMAINING.length}ch`);
  const info = el('button', { class: 'px-btn ih-btn', text: '안내', attrs: { type: 'button', 'aria-label': '초대 방 안내' } });
  const leave = el('button', { class: 'px-btn ih-btn', text: '나가기', attrs: { type: 'button', 'aria-label': '공개 광장으로 나가기' } });
  const close = el('button', { class: 'px-btn px-red ih-btn', text: '방 닫기', attrs: { type: 'button', 'aria-label': '방 닫기(모두 내보내기)' } });
  const warn = el('p', { class: 'ih-warn', attrs: { role: 'status' } });
  warn.hidden = true;
  const root = el('div', { class: 'invite-hud', attrs: { id: 'invite-hud', role: 'region', 'aria-label': '초대 방' } }, [
    el('div', { class: 'ih-row' }, [el('span', { class: 'ih-tag', text: '초대 방' }), title]),
    el('div', { class: 'ih-row ih-bar' }, [el('span', { class: 'ih-left' }, [el('span', { class: 'ih-k', text: '남은 시간' }), time]), el('span', { class: 'ih-btns' }, [info, close, leave])]),
    warn,
  ]);
  root.hidden = true;
  // 좁은 화면에서는 맵(창밖 날씨·윗줄 책상)을 가리지 않도록 광장 바로 아래 흐름에 둔다
  const narrow = window.matchMedia('(max-width: 959px)');
  const mount = () => (narrow.matches ? byId('stage').after(root) : byId('stage').append(root));
  mount();
  narrow.addEventListener('change', mount);
  info.addEventListener('click', () => h.onInfo());
  leave.addEventListener('click', () => h.onLeave());
  close.addEventListener('click', () => h.onCloseRoom());

  let timer: number | undefined;
  let expiresAt = '';
  const tick = (): void => { time.textContent = formatRemaining(secondsLeft(expiresAt, now())); };
  const stop = (): void => { window.clearInterval(timer); timer = undefined; };

  return {
    show(o) {
      stop();
      expiresAt = o.expiresAt;
      title.textContent = o.title;
      close.hidden = !o.isHost;
      warn.hidden = true;
      tick();
      timer = window.setInterval(tick, 1000);
      root.hidden = false;
      document.body.classList.add('in-invite');
    },
    hide() { stop(); root.hidden = true; document.body.classList.remove('in-invite'); },
    setHost(isHost) { close.hidden = !isHost; },
    setWarning(text) { warn.textContent = text ?? ''; warn.hidden = !text; },
  };
}

