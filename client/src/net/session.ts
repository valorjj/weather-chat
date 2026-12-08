const KEY = 'weather_chat_session_id';

/** sessionStorage 기반 session_id. 같은 탭 새로고침은 같은 세션, 새 탭은 새 세션 (§5.1). */
export function getSessionId(storage: Pick<Storage, 'getItem' | 'setItem'> = sessionStorage): string {
  let id = storage.getItem(KEY);
  if (!id) {
    id = crypto.randomUUID();
    storage.setItem(KEY, id);
  }
  return id;
}
