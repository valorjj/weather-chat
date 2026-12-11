/** /?invite=<토큰> 진입(T75, ADR-160): 주소창에서 즉시 토큰을 지우고 메모리에만 들고 있는다 */
import { parseInviteUrl } from '../ui/inviteModel';

let pending: { token: string | null } | null = null;

/** 페이지가 뜨자마자 한 번 부른다. invite 값이 있으면(이상해도) 주소에서 지운다. 방장 키는 주소에 없다 */
export function captureInviteFromUrl(win: Pick<Window, 'location' | 'history'> = window): void {
  const r = parseInviteUrl(win.location.href);
  if (!r.present) return;
  try { win.history.replaceState(win.history.state, '', r.clean); } catch { /* 주소를 못 바꿔도 토큰은 메모리로 */ }
  pending = { token: r.token };
}

/** 장면이 시작 흐름에서 한 번 가져간다(이후엔 null) */
export function takePendingInvite(): { token: string | null } | null {
  const p = pending;
  pending = null;
  return p;
}
