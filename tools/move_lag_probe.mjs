#!/usr/bin/env node
// 이동 되돌아감 프로브(T64, ADR-135): 클라이언트 이동 규칙을 흉내 내어 지연 있는 데모 서버에서 되돌아감 횟수를 센다.
// 사용: DEMO_PORT=8103 DEMO_LAG_MS=150 DEMO_JITTER_MS=100 로 데모 서버를 띄운 뒤
//   node tools/move_lag_probe.mjs [old|new] [이동 수=150] [포트=8103]
// old = 거부를 받을 때마다 서버 위치로 되돌림(수정 전), new = epoch 가 더 큰 거부만 적용(수정 후, client/src/game/moveSync.ts 와 같은 규칙)
import { readFileSync } from 'node:fs';
import { randomUUID } from 'node:crypto';

const mode = process.argv[2] ?? 'new';
const total = Number(process.argv[3] ?? 150);
const port = process.argv[4] ?? '8103';
const STEP_MS = 120, FRAME_MS = 1000 / 60;
const map = JSON.parse(readFileSync(new URL('../client/public/assets/maps/gangnam_plaza.json', import.meta.url)));
const col = map.layers.find((l) => l.name === 'collision').data;
const blocked = (x, y) => x < 0 || y < 0 || x >= map.width || y >= map.height || col[y * map.width + x] !== 0;

const ws = new WebSocket(`ws://127.0.0.1:${port}/ws/room`);
const state = { me: null, epoch: 0, dx: 1, dy: 0, sent: 0, rollbacks: 0, back: 0, ignored: 0, serverPos: null };
ws.onopen = () => ws.send(JSON.stringify({ type: 'join', session_id: randomUUID(), nickname: 'probe', character: 'male' }));
ws.onmessage = (ev) => {
  const m = JSON.parse(ev.data);
  if (m.type === 'welcome') { state.id = m.you.session_id; const p = m.players.find((q) => q.session_id === state.id); state.me = { x: p.x, y: p.y }; start(); }
  else if (m.type === 'player_moved' && m.session_id === state.id) state.serverPos = { x: m.x, y: m.y };
  else if (m.type === 'move_rejected') {
    state.serverPos = { x: m.x, y: m.y };
    if (mode === 'new' && !(m.epoch > state.epoch)) { state.ignored++; return; }
    if (m.epoch !== undefined) state.epoch = Math.max(state.epoch, m.epoch);
    const d = Math.abs(state.me.x - m.x) + Math.abs(state.me.y - m.y);
    if (d) { state.rollbacks++; state.back += d; }
    state.me = { x: m.x, y: m.y };
  }
};
function start() {
  const run = (dx, dy) => { let n = 0, x = state.me.x, y = state.me.y; while (!blocked(x + dx, y + dy)) { x += dx; y += dy; n++; } return n; };
  const h = run(1, 0) + run(-1, 0), v = run(0, 1) + run(0, -1);
  if (v > h) { state.dx = 0; state.dy = 1; }  // 더 긴 직선 축으로 왕복
  if (Math.max(h, v) < 6) { console.error('직선 구간이 짧습니다', state.me); process.exit(1); }
  let t = 0, last = -1e9;
  const timer = setInterval(() => {
    t += FRAME_MS;
    if (t - last < STEP_MS) return;
    const nx = state.me.x + state.dx, ny = state.me.y + state.dy;
    if (blocked(nx, ny)) { state.dx = -state.dx; state.dy = -state.dy; return; }
    last = t;
    state.me = { x: nx, y: ny };
    state.sent++;
    ws.send(JSON.stringify({ type: 'move', x: nx, y: ny, epoch: state.epoch }));
    if (state.sent >= total) {
      clearInterval(timer);
      setTimeout(() => {
        const desync = state.serverPos && (state.serverPos.x !== state.me.x || state.serverPos.y !== state.me.y);
        console.log(JSON.stringify({ mode, sent: state.sent, rollbacks: state.rollbacks, rolledBackTiles: state.back, ignoredStale: state.ignored, finalDesync: !!desync }));
        ws.close(); process.exit(0);
      }, 1500);
    }
  }, FRAME_MS);
}
