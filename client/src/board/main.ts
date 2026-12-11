import { el } from '../ui/dom';
import * as api from './api';
import {
  BODY_MAX, CATEGORIES, COMMENT_MAX, type Category, type Comment, groupComments, NICK_MAX, type Post,
  relativeTime, STATUSES, type Status, statusLabel, categoryLabel, TITLE_MAX, validateComment, validatePost,
  parseAdminKey, errorMessage,
} from './model';
import { LOCK_CLOSED, LOCK_OPEN } from './lock';
import './board.css';
import '../ui/cursor.css';

// 관리자 키: 주소의 #key=<값> 을 이 브라우저에 저장하고 곧바로 주소창에서 지운다 (방문 기록·공유 링크에 남지 않게)
function takeAdminKey(): boolean {
  if (!location.hash.startsWith('#key=')) return false;
  const key = parseAdminKey(location.hash);
  if (key) api.storeKey(key);
  history.replaceState(null, '', location.pathname + location.search);
  return key !== null;
}
takeAdminKey();
window.addEventListener('hashchange', () => { if (takeAdminKey()) location.reload(); }); // 이미 열린 페이지에서 키 주소를 붙여 넣은 경우

const THUMB = '<svg viewBox="0 0 10 10" width="16" height="16" shape-rendering="crispEdges" aria-hidden="true" focusable="false"><path fill="currentColor" d="M0 4h2v6H0zM3 4h1V3h1V1h1V0h1v1h1v3h3v1h-1v1h1v1H9v1h1v1H8v1H3z"/></svg>';
const nowSec = (): number => Math.floor(Date.now() / 1000);

let isAdmin = false;
let toastTimer: number | undefined;
function toast(message: string): void {
  const t = document.getElementById('toast')!;
  t.textContent = message;
  t.hidden = false;
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => { t.hidden = true; }, 2800);
}
const failText = (e: unknown): string => (e instanceof api.ApiError ? e.message : errorMessage(null));

function pxBtn(text: string, onClick: () => void, cls = ''): HTMLButtonElement {
  const b = el('button', { class: `px-btn ${cls}`.trim(), text, attrs: { type: 'button' } });
  b.addEventListener('click', onClick);
  return b;
}

function chip(text: string, cls = ''): HTMLElement {
  return el('span', { class: `chip ${cls}`.trim(), text });
}

function nameLine(nickname: string, admin: boolean): HTMLElement {
  const s = el('span', { class: 'who' });
  if (nickname) s.append(el('span', { class: 'nick', text: nickname }));
  if (admin) s.append(el('span', { class: 'admin-badge', text: '(관리자)' }));
  return s;
}

/** 라디오처럼 하나만 고르는 칩 묶음 */
function chipGroup<T extends string>(options: { key: T; label: string }[], value: T, onChange: (v: T) => void): HTMLElement {
  const box = el('div', { class: 'chips', attrs: { role: 'radiogroup' } });
  const btns = options.map((o) => {
    const b = el('button', { class: 'chip pick', text: o.label, attrs: { type: 'button', role: 'radio', 'aria-checked': String(o.key === value) } });
    b.addEventListener('click', () => {
      btns.forEach((x) => x.setAttribute('aria-checked', String(x === b)));
      onChange(o.key);
    });
    return b;
  });
  box.append(...btns);
  return box;
}

interface TextField { wrap: HTMLElement; input: HTMLInputElement | HTMLTextAreaElement }
function textField(label: string, max: number, multiline: boolean, initial = '', hint = ''): TextField {
  const input = multiline ? el('textarea', { attrs: { rows: '4' } }) : el('input', { attrs: { type: 'text', autocomplete: 'off' } });
  input.maxLength = max;
  input.value = initial;
  const count = el('span', { class: 'count' });
  const sync = (): void => { count.textContent = `${input.value.length}/${max}`; count.classList.toggle('full', input.value.length >= max); };
  input.addEventListener('input', sync);
  sync();
  const head = el('span', { class: 'lab' }, [el('span', { text: label }), count]);
  const wrap = el('label', { class: 'field' }, [head, input]);
  if (hint) wrap.append(el('span', { class: 'hint', text: hint }));
  return { wrap, input };
}

function passwordField(label = '비밀번호 (숫자 4자리)', hint = '수정·삭제·비밀글 열기에 필요해요'): TextField {
  const input = el('input', { class: 'pw', attrs: { type: 'password', inputmode: 'numeric', pattern: '[0-9]*', autocomplete: 'off', maxlength: '4' } });
  input.addEventListener('input', () => { input.value = input.value.replace(/\D/g, '').slice(0, 4); });
  const wrap = el('label', { class: 'field pwf' }, [el('span', { class: 'lab', text: label }), input]);
  if (hint) wrap.append(el('span', { class: 'hint', text: hint }));
  return { wrap, input };
}

/** 도트 자물쇠 체크 칸. 진짜 checkbox 를 화면 밖으로 두어 키보드·스크린리더로 조작한다. */
function secretCheck(): { wrap: HTMLElement; input: HTMLInputElement } {
  const input = el('input', { class: 'sr-only', attrs: { type: 'checkbox' } });
  const icons = el('span', { class: 'lock-box' });
  icons.innerHTML = LOCK_OPEN + LOCK_CLOSED;
  const hint = el('span', { class: 'hint', text: '쓴 사람과 관리자만 볼 수 있어요' });
  const wrap = el('label', { class: 'secret-check' }, [input, icons, el('span', { class: 'secret-text' }, [el('span', { class: 'secret-name', text: '비밀글로 올리기' }), hint])]);
  return { wrap, input };
}

/** 폼 하단: 오류 줄 + 버튼들. 보내는 동안 버튼을 잠근다. */
function formFooter(submitLabel: string, run: () => Promise<void> | string | null, onCancel?: () => void) {
  const err = el('p', { class: 'err', attrs: { role: 'alert' } });
  const submit = el('button', { class: 'px-btn px-yellow', text: submitLabel, attrs: { type: 'submit' } });
  const row = el('div', { class: 'row end' });
  if (onCancel) row.append(pxBtn('취소', onCancel));
  row.append(submit);
  const handler = async (): Promise<void> => {
    err.textContent = '';
    const r = run();
    if (typeof r === 'string') { err.textContent = r; return; }
    if (r === null) return;
    submit.disabled = true;
    try { await r; } catch (e) { err.textContent = failText(e); } finally { submit.disabled = false; }
  };
  return { err, row, handler };
}

function postForm(opts: {
  initial?: Post; withNickname: boolean; submitLabel: string; cancel?: () => void;
  onSubmit: (v: { category: Category; title: string; body: string; nickname: string; password: string; is_secret: boolean }) => Promise<void>;
}): HTMLFormElement {
  let category: Category = opts.initial?.category ?? 'feature';
  const title = textField('제목', TITLE_MAX, false, opts.initial?.title ?? '');
  const body = textField('내용', BODY_MAX, true, opts.initial?.body ?? '');
  const nick = textField('닉네임 (선택)', NICK_MAX, false, '', "비우면 '익명#a1b2'처럼 붙어요");
  const pw = passwordField();
  const secret = secretCheck();
  const foot = formFooter(opts.submitLabel, () => {
    const v = { category, title: title.input.value, body: body.input.value, nickname: nick.input.value, password: pw.input.value };
    const bad = validatePost(v);
    if (bad) return bad;
    return opts.onSubmit({ ...v, title: v.title.trim(), body: v.body.trim(), nickname: v.nickname.trim(), is_secret: secret.input.checked });
  }, opts.cancel);
  const form = el('form', { class: 'form', attrs: { novalidate: '' } }, [
    el('div', { class: 'lab', text: '분류' }), chipGroup(CATEGORIES, category, (k) => { category = k; }),
    title.wrap, body.wrap,
  ]);
  if (!opts.initial) form.append(secret.wrap); // 수정할 때는 공개 여부를 바꿀 수 없다
  form.append(el('div', { class: 'pair' }, opts.withNickname ? [nick.wrap, pw.wrap] : [pw.wrap]), foot.err, foot.row);
  form.addEventListener('submit', (e) => { e.preventDefault(); void foot.handler(); });
  return form;
}

function commentForm(opts: {
  withNickname: boolean; submitLabel: string; initial?: string; placeholder?: string; cancel?: () => void;
  onSubmit: (v: { body: string; nickname: string; password: string }) => Promise<void>;
}): HTMLFormElement {
  const body = textField(opts.placeholder ?? '댓글', COMMENT_MAX, true, opts.initial ?? '');
  (body.input as HTMLTextAreaElement).rows = 3;
  const nick = textField('닉네임 (선택)', NICK_MAX, false);
  const pw = passwordField('비밀번호 (숫자 4자리)', '');
  const foot = formFooter(opts.submitLabel, () => {
    const v = { body: body.input.value.trim(), nickname: nick.input.value.trim(), password: pw.input.value };
    return validateComment(v) ?? opts.onSubmit(v);
  }, opts.cancel);
  const form = el('form', { class: 'form small', attrs: { novalidate: '' } }, [body.wrap]);
  form.append(el('div', { class: 'pair' }, opts.withNickname ? [nick.wrap, pw.wrap] : [pw.wrap]), foot.err, foot.row);
  form.addEventListener('submit', (e) => { e.preventDefault(); void foot.handler(); });
  return form;
}

/** 삭제처럼 비밀번호만 묻는 한 줄 폼 */
function passwordAsk(label: string, onSubmit: (pw: string) => Promise<void>, cancel: () => void, fieldLabel = '비밀번호 (숫자 4자리)'): HTMLFormElement {
  const pw = passwordField(fieldLabel, '');
  const foot = formFooter(label, () => (/^\d{4}$/.test(pw.input.value) ? onSubmit(pw.input.value) : '비밀번호는 숫자 4자리예요.'), cancel);
  const form = el('form', { class: 'form small ask', attrs: { novalidate: '' } }, [pw.wrap, foot.err, foot.row]);
  form.addEventListener('submit', (e) => { e.preventDefault(); void foot.handler(); });
  return form;
}

// ---------------- 댓글 ----------------
function commentView(c: Comment, isReply: boolean, ctx: { reload: () => Promise<void>; postId: number; postPassword?: string }): HTMLElement {
  const masked = c.hidden && !isAdmin;
  const li = el('li', { class: `cm${isReply ? ' reply' : ''}${c.hidden ? ' is-hidden' : ''}` });
  const text = masked ? '관리자가 숨긴 댓글입니다' : c.deleted ? '삭제된 댓글입니다' : c.body;
  const meta = el('div', { class: 'cm-meta' });
  if (!masked && !c.deleted) meta.append(nameLine(c.nickname, c.is_admin), el('span', { class: 'time', text: relativeTime(c.created_at, nowSec()) + (c.edited ? ' · 수정됨' : '') }));
  if (c.hidden && isAdmin) meta.append(chip('숨김', 'tag-hidden'));
  li.append(meta, el('p', { class: `cm-body${masked || c.deleted ? ' gone' : ''}`, text }));
  const slot = el('div', { class: 'slot' });
  const close = (): void => slot.replaceChildren();
  const acts = el('div', { class: 'acts' });
  if (!isReply && !masked) {
    acts.append(pxBtn('답글', () => slot.replaceChildren(commentForm({
      withNickname: true, submitLabel: '답글 달기', placeholder: '답글', cancel: close,
      onSubmit: async (v) => { await api.createComment(ctx.postId, { ...v, parent_id: c.id, post_password: ctx.postPassword }); toast('답글을 달았어요'); await ctx.reload(); },
    })), 'mini'));
  }
  if (!masked && !c.deleted) {
    acts.append(
      pxBtn('수정', () => slot.replaceChildren(commentForm({
        withNickname: false, submitLabel: '수정하기', initial: c.body, cancel: close,
        onSubmit: async (v) => { await api.editComment(c.id, v.body, v.password); toast('수정했어요'); await ctx.reload(); },
      })), 'mini'),
      pxBtn('삭제', () => slot.replaceChildren(passwordAsk('삭제하기', async (pw) => { await api.deleteComment(c.id, pw); toast('삭제했어요'); await ctx.reload(); }, close)), 'mini'),
    );
  }
  if (isAdmin) {
    acts.append(pxBtn(c.hidden ? '숨김 해제' : '숨기기', () => {
      void api.setHidden('comment', c.id, !c.hidden).then(ctx.reload, (e) => toast(failText(e)));
    }, 'mini warn'));
  }
  li.append(acts, slot);
  return li;
}

// ---------------- 카드 ----------------
/** 이 탭에서 연 비밀글의 글 비밀번호(새로고침하면 사라진다. 저장하지 않는다) */
const openedPw = new Map<number, string>();
function postCard(initial: Post, onGone: (id: number) => void): HTMLElement {
  let post = initial;
  let open = false;
  let secretPw: string | undefined = openedPw.get(initial.id); // 비밀글을 연 비밀번호: 이 탭 메모리에만
  const gated = (): boolean => post.locked && !post.deleted;
  const root = el('article', { class: `note step tone-${post.id % 4}` });
  const face = el('div', { class: 'face' });
  const head = el('button', { class: 'head', attrs: { type: 'button', 'aria-expanded': 'false' } });
  const detail = el('div', { class: 'detail' });
  detail.hidden = true;
  face.append(head, detail);
  root.append(el('span', { class: 'pin', attrs: { 'aria-hidden': 'true' } }), face);

  const renderHead = (): void => {
    root.classList.toggle('is-hidden', post.hidden);
    root.classList.toggle('is-done', post.status === 'done');
    root.classList.toggle('open', open);
    const chips = el('div', { class: 'chips' }, [chip(categoryLabel(post.category), 'cat')]);
    if (post.status !== 'received') chips.append(chip(statusLabel(post.status), `st st-${post.status}`));
    if (post.is_secret && !gated() && !post.deleted) {
      const tag = chip('', 'tag-secret');
      tag.innerHTML = LOCK_OPEN;
      tag.append('비밀글');
      chips.append(tag);
    }
    if (post.hidden && isAdmin) chips.append(chip('숨김', 'tag-hidden'));
    const meta = el('div', { class: 'meta' });
    if (!post.deleted) {
      if (!gated()) meta.append(nameLine(post.nickname, post.is_admin));
      meta.append(el('span', { class: 'time', text: relativeTime(post.created_at, nowSec()) }));
    }
    if (!post.is_secret) {
      const likes = el('span', { class: 'stat' });
      likes.innerHTML = THUMB;
      likes.append(String(post.likes));
      meta.append(likes);
    }
    if (!gated()) meta.append(el('span', { class: 'stat', text: `댓글 ${post.comment_count}` }));
    const title = el('h3', { class: `title${post.deleted ? ' gone' : ''}`, text: post.deleted ? '삭제된 글입니다' : post.title });
    if (gated()) {
      title.className = 'title secret-title';
      title.innerHTML = LOCK_CLOSED;
      title.append(el('span', { text: '비밀글이에요' }));
    }
    head.replaceChildren(chips, title);
    if (!open && !post.deleted && !gated()) head.append(el('p', { class: 'preview', text: post.body }));
    head.append(meta);
    head.setAttribute('aria-expanded', String(open));
  };

  type Detail = { post: Post; comments: Comment[]; admin: boolean };
  /** 비밀글은 연 비밀번호가 있으면 그걸로 다시 연다(관리자는 글 요청만으로 전부 온다). 지워진 글은 404 라 일반 조회로. */
  const fetchDetail = async (): Promise<Detail> => {
    if (post.is_secret && !isAdmin && secretPw) {
      try { return await api.unlockPost(post.id, secretPw); } catch (e) { if (!(e instanceof api.ApiError) || e.status !== 404) throw e; }
    }
    return api.getPost(post.id);
  };
  const show = (j: Detail): void => {
    isAdmin = j.admin;
    post = j.post;
    renderHead();
    if (gated()) renderLocked(); else renderDetail(j.comments);
  };
  const renderLocked = (): void => {
    const slot = el('div', { class: 'slot' });
    slot.append(passwordAsk('열기', async (pw) => {
      const j = await api.unlockPost(post.id, pw);
      secretPw = pw; openedPw.set(post.id, pw);
      show(j);
    }, () => { open = false; detail.hidden = true; renderHead(); head.focus(); }, '글 비밀번호 (숫자 4자리)'));
    detail.replaceChildren(el('p', { class: 'hint', text: '쓴 사람만 열 수 있어요. 글을 쓸 때 정한 비밀번호를 넣어 주세요.' }), slot);
  };

  const renderDetail = (comments: Comment[]): void => {
    const slot = el('div', { class: 'slot' });
    const closeSlot = (): void => slot.replaceChildren();
    const refresh = async (): Promise<void> => show(await fetchDetail());
    const postPassword = isAdmin ? undefined : secretPw;
    const parts: HTMLElement[] = [];
    if (!post.deleted) parts.push(el('p', { class: 'full-body', text: post.body }));
    if (post.edited) parts.push(el('p', { class: 'hint', text: '(수정됨)' }));

    const acts = el('div', { class: 'acts' });
    const like = el('button', { class: 'px-btn like', attrs: { type: 'button', 'aria-pressed': String(post.liked) } });
    const syncLike = (): void => { like.innerHTML = THUMB; like.append(` 공감 ${post.likes}`); like.setAttribute('aria-pressed', String(post.liked)); };
    syncLike();
    like.disabled = post.deleted;
    like.hidden = post.is_secret; // 비밀글에는 공감을 받지 않는다
    like.addEventListener('click', () => {
      like.disabled = true;
      api.likePost(post.id).then((r) => { post = { ...post, liked: r.liked, likes: r.likes }; syncLike(); renderHead(); }, (e) => toast(failText(e)))
        .finally(() => { like.disabled = false; });
    });
    acts.append(like);
    if (!post.deleted) {
      acts.append(
        pxBtn('수정', () => slot.replaceChildren(postForm({
          initial: post, withNickname: false, submitLabel: '수정하기', cancel: closeSlot,
          onSubmit: async (v) => { await api.editPost(post.id, v); toast('수정했어요'); await refresh(); },
        })), 'mini'),
        pxBtn('삭제', () => slot.replaceChildren(passwordAsk('삭제하기', async (pw) => { await api.deletePost(post.id, pw); toast('삭제했어요'); await refresh(); }, closeSlot)), 'mini'),
      );
    }
    parts.push(acts);

    if (isAdmin) {
      const sel = el('select', { class: 'status-sel', attrs: { 'aria-label': '글 상태' } });
      for (const s of STATUSES) sel.append(el('option', { text: s.label, attrs: { value: s.key } }));
      sel.value = post.status;
      sel.addEventListener('change', () => {
        api.setStatus(post.id, sel.value as Status).then(refresh, (e) => toast(failText(e)));
      });
      parts.push(el('div', { class: 'acts admin-acts' }, [
        el('span', { class: 'lab', text: '관리자' }), sel,
        pxBtn(post.hidden ? '글 숨김 해제' : '글 숨기기', () => {
          api.setHidden('post', post.id, !post.hidden).then(refresh, (e) => toast(failText(e)));
        }, 'mini warn'),
      ]));
    }
    parts.push(slot);

    const list = el('ul', { class: 'comments' });
    for (const g of groupComments(comments)) {
      const li = commentView(g.top, false, { reload: refresh, postId: post.id, postPassword });
      if (g.replies.length) li.append(el('ul', { class: 'replies' }, g.replies.map((r) => commentView(r, true, { reload: refresh, postId: post.id, postPassword }))));
      list.append(li);
    }
    parts.push(el('h4', { class: 'sec', text: `댓글 ${comments.filter((c) => !c.hidden || isAdmin).length}` }), list);
    parts.push(commentForm({
      withNickname: true, submitLabel: '댓글 달기',
      onSubmit: async (v) => { await api.createComment(post.id, { ...v, parent_id: null, post_password: postPassword }); toast('댓글을 달았어요'); await refresh(); },
    }));
    parts.push(pxBtn('접기', () => { open = false; detail.hidden = true; renderHead(); head.focus(); }, 'mini close'));
    detail.replaceChildren(...parts);
  };

  head.addEventListener('click', () => {
    open = !open;
    detail.hidden = !open;
    renderHead();
    if (!open) return;
    detail.replaceChildren(el('p', { class: 'hint', text: '불러오는 중…' }));
    fetchDetail().then(show, (e) => {
      if (e instanceof api.ApiError && e.status === 404) { onGone(post.id); return; }
      if (e instanceof api.ApiError && e.status === 403 && secretPw) { secretPw = undefined; openedPw.delete(post.id); renderLocked(); return; }
      detail.replaceChildren(el('p', { class: 'err', text: failText(e) }));
    });
  });
  renderHead();
  return root;
}

// ---------------- 목록·글쓰기 ----------------
const listEl = document.getElementById('list')!;
const moreEl = document.getElementById('more') as HTMLButtonElement;
const stateEl = document.getElementById('state')!;
const adminNote = document.getElementById('admin-note')!;
let filterCat: Category | null = null;
let doneOnly = false;
let cursor: number | undefined;
let loading = false;

function setAdmin(v: boolean): void { isAdmin = v; adminNote.hidden = !v; }

async function load(reset: boolean): Promise<void> {
  if (loading) return;
  loading = true;
  moreEl.disabled = true;
  if (reset) { cursor = undefined; listEl.replaceChildren(); stateEl.textContent = '불러오는 중…'; }
  try {
    const j = await api.listPosts({ before: cursor, category: filterCat, status: doneOnly ? 'done' : null });
    setAdmin(j.admin);
    stateEl.textContent = '';
    const gone = (id: number): void => { document.getElementById(`post-${id}`)?.remove(); };
    for (const p of j.posts) {
      const c = postCard(p, gone);
      c.id = `post-${p.id}`;
      listEl.append(c);
    }
    cursor = j.posts.at(-1)?.id ?? cursor;
    moreEl.hidden = !j.has_more;
    if (!listEl.childElementCount) stateEl.textContent = doneOnly || filterCat ? '이 조건에 맞는 글이 아직 없어요.' : '아직 글이 없어요. 첫 건의를 남겨 보세요!';
  } catch (e) {
    stateEl.textContent = failText(e);
    moreEl.hidden = true;
  } finally {
    loading = false;
    moreEl.disabled = false;
  }
}

moreEl.addEventListener('click', () => { void load(false); });

// 걸러 보기
const filterBox = document.getElementById('filters')!;
const filterBtns: HTMLButtonElement[] = [];
function filterButton(label: string, active: () => boolean, onClick: () => void, cls = ''): void {
  const b = el('button', { class: `chip pick ${cls}`.trim(), text: label, attrs: { type: 'button', 'aria-pressed': String(active()) } });
  b.addEventListener('click', () => { onClick(); filterBtns.forEach((x) => x.dispatchEvent(new Event('sync'))); void load(true); });
  b.addEventListener('sync', () => b.setAttribute('aria-pressed', String(active())));
  filterBtns.push(b);
  filterBox.append(b);
}
filterButton('전체', () => filterCat === null, () => { filterCat = null; });
for (const c of CATEGORIES) filterButton(c.label, () => filterCat === c.key, () => { filterCat = c.key; });
filterButton('반영됨만', () => doneOnly, () => { doneOnly = !doneOnly; }, 'done-filter');

// 글쓰기: 올리면 폼을 새로 만들어 비운다
const composer = document.getElementById('composer')!;
function mountComposer(): void {
  composer.replaceChildren(postForm({
    withNickname: true, submitLabel: '올리기',
    onSubmit: async (v) => {
      const made = await api.createPost(v);
      if (made.post.is_secret) openedPw.set(made.post.id, v.password); // 방금 쓴 사람은 이 탭에서 바로 열 수 있다
      mountComposer();
      toast('건의를 올렸어요. 고마워요!');
      filterCat = null; doneOnly = false;
      filterBtns.forEach((x) => x.dispatchEvent(new Event('sync')));
      await load(true);
    },
  }));
}
mountComposer();

void load(true);
