import { ApiError, postReport } from '../net/api';
import { formatCountdown } from '../game/time';
import { stripTag } from '../net/nickname';
import type { PostReportResponse } from '../protocol';
import { byId, el, focusKind, isTouchPrimary, modalClosed, modalOpened } from './dom';
import { MOOD_LABEL } from './labels';
import { giftView, type GiftHooks } from './collectionView';
import { modalIcon } from './modalIcons';
import { decideShortcut } from './shortcuts';

export const HINT_MAX = 30;
export const TEXT_MAX = 120;
const RESULT_AUTO_CLOSE_MS = 8000;
const REPORT_COOLDOWN_MS = 5 * 60 * 1000;

/** 429로 받은 쿨다운 종료 시각(ms). 모달을 다시 열어도 유지 */
let cooldownUntil = 0;
let isOpen = false;

export function isReportModalOpen(): boolean { return isOpen; }

/** 쿨다운이 남은 초(없으면 0). 채팅 → 제보 버튼이 남은 시간을 보여 주는 데 쓴다 (ADR-097) */
export function reportCooldownLeft(): number { return Math.max(0, Math.ceil((cooldownUntil - Date.now()) / 1000)); }

/** 제보 모달 (관람자도 사용 가능). 이미 열려 있으면 무시 */
export function openReportModal(nickname: string, post: typeof postReport = postReport, prefill = '', onReported?: (res: PostReportResponse) => void, gift?: GiftHooks): void {
  if (isOpen) return;
  isOpen = true;
  modalOpened();

  const hint = el('input', {
    class: 'field',
    attrs: { type: 'text', maxlength: String(HINT_MAX), placeholder: '예: 11번 출구 앞 (선택)', autocomplete: 'off', 'aria-label': '위치 힌트' },
  });
  const hintCount = el('span', { class: 'counter', text: `0/${HINT_MAX}` });
  const text = el('textarea', {
    class: 'field',
    attrs: { maxlength: String(TEXT_MAX), rows: '4', placeholder: '지금 느끼는 날씨를 알려 주세요', 'aria-label': '체감날씨 본문' },
  });
  const textCount = el('span', { class: 'counter', text: `0/${TEXT_MAX}` });
  const error = el('p', { class: 'form-error', attrs: { role: 'alert' } });
  const submit = el('button', { class: 'px-btn px-yellow', text: '제보하기', attrs: { type: 'submit' } });
  const cancel = el('button', { class: 'px-btn', text: '닫기', attrs: { type: 'button' } });
  const form = el('form', { class: 'modal wide m-report' }, [
    el('h2', {}, [modalIcon('report'), '체감날씨 제보']),
    el('p', { class: 'muted', text: `${nickname} 님으로 제보해요. 5분에 한 번 제보할 수 있어요.` }),
    el('label', {}, [el('span', { text: '위치 힌트 ' }), hintCount, hint]),
    el('label', {}, [el('span', { text: '본문 ' }), textCount, text]),
    error,
    el('div', { class: 'row end' }, [cancel, submit]),
  ]);
  const backdrop = el('div', { class: 'backdrop' }, [form]);
  byId('modal-root').append(backdrop);

  let tick: number | undefined;
  let autoClose: number | undefined;

  const close = (): void => {
    window.clearInterval(tick);
    window.clearTimeout(autoClose);
    window.removeEventListener('keydown', onKey, true);
    backdrop.remove();
    isOpen = false;
    modalClosed();
  };
  const onKey = (ev: KeyboardEvent): void => {
    if (ev.key === 'Escape') { close(); return; }
    // Cmd/Ctrl/Alt+Enter: 입력란에 포커스가 있으면 제출. 쿨다운·처리 중이면 버튼이 비활성이라 click이 무시된다
    const act = decideShortcut(ev, { touch: isTouchPrimary(), welcomed: true, role: null, focus: focusKind(), modal: 'report' });
    if (act === 'submit-report') { ev.preventDefault(); submit.click(); }
  };
  window.addEventListener('keydown', onKey, true);
  cancel.addEventListener('click', close);
  backdrop.addEventListener('mousedown', (ev) => { if (ev.target === backdrop) close(); });

  hint.addEventListener('input', () => { hintCount.textContent = `${Array.from(hint.value).length}/${HINT_MAX}`; });
  text.addEventListener('input', () => { textCount.textContent = `${Array.from(text.value).length}/${TEXT_MAX}`; });

  if (prefill) {
    text.value = Array.from(prefill).slice(0, TEXT_MAX).join('');
    textCount.textContent = `${Array.from(text.value).length}/${TEXT_MAX}`;
  }

  const startCooldownUi = (): void => {
    window.clearInterval(tick);
    const update = (): void => {
      const left = (cooldownUntil - Date.now()) / 1000;
      if (left <= 0) {
        window.clearInterval(tick);
        error.textContent = '';
        submit.disabled = false;
        submit.textContent = '제보하기';
        return;
      }
      submit.disabled = true;
      submit.textContent = `${formatCountdown(left)} 후 가능`;
      error.textContent = `제보는 5분에 한 번만 할 수 있어요. 남은 시간 ${formatCountdown(left)}`;
    };
    update();
    tick = window.setInterval(update, 500);
  };
  if (cooldownUntil > Date.now()) startCooldownUi();

  form.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    const body = text.value.trim();
    if (!body) { error.textContent = '본문을 입력해 주세요.'; return; }
    error.textContent = '';
    submit.disabled = true;
    submit.textContent = '정리 중…';
    try {
      const res = await post({ nickname: stripTag(nickname), location_hint: hint.value.trim(), text: body });
      cooldownUntil = Date.now() + REPORT_COOLDOWN_MS; // 접수되면 서버도 5분 쿨다운을 건다. 채팅 → 제보 버튼이 남은 시간을 알 수 있게 미리 기억
      showResult(res);
      try { onReported?.(res); } catch { /* 알림 기록 실패가 제보 결과 화면을 막지 않게 */ }
    } catch (e) {
      submit.disabled = false;
      submit.textContent = '제보하기';
      if (e instanceof ApiError && e.retryAfterSeconds !== null) {
        cooldownUntil = Date.now() + e.retryAfterSeconds * 1000;
        startCooldownUi();
      } else if (e instanceof ApiError && e.status === 429) {
        error.textContent = '요청이 너무 잦아요. 10초쯤 뒤에 다시 시도해 주세요.';
      } else if (e instanceof ApiError && e.status === 422) {
        error.textContent = '입력을 확인해 주세요. 쓸 수 없는 표현이 있거나 글자 수가 맞지 않아요.';
      } else {
        error.textContent = '서버에 연결할 수 없어요. 잠시 후 다시 시도해 주세요.';
      }
    }
  });

  function showResult(res: PostReportResponse): void {
    const r = res.result;
    const done = el('button', { class: 'px-btn px-yellow', text: '확인', attrs: { type: 'button' } });
    done.addEventListener('click', close);
    const card = el('div', { class: 'modal wide m-report result' }, [
      el('h2', {}, [modalIcon('report'), res.is_fallback ? '정리 도우미가 쉬는 중이에요' : '제보가 접수됐어요']),
      ...(res.is_fallback
        ? [el('p', { class: 'muted', text: '지금은 정리 도우미가 쉬고 있어서 현황판에는 반영되지 않았어요. 잠시 뒤 다시 제보해 주세요.' })]
        : [
          el('p', { class: 'mood-chip', text: MOOD_LABEL[r.weather_mood] }),
          el('p', { class: 'summary', text: r.summary_line }),
          el('p', { class: 'callout', text: r.board_callout }),
        ]),
      ...(res.reward && gift ? [giftView(res.reward, { ...gift, openCollection: () => { close(); gift.openCollection(); } })] : []), // 선물 상자(ADR-167): 열어 보는 동안은 자동으로 닫지 않는다
      el('div', { class: 'row end' }, [done]),
    ]);
    form.replaceWith(card);
    if (res.reward && gift) return; // 선물 상자가 포커스를 가져간다
    done.focus();
    autoClose = window.setTimeout(close, RESULT_AUTO_CLOSE_MS);
  }

  text.focus();
}
