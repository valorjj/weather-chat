#!/usr/bin/env python3
"""방 WebSocket 부하 점검 (로컬 데모 서버 전용 — 공개 사이트에 쓰지 말 것).

가상 사용자 N명이 입장해 120ms마다 이동, 가끔 채팅. 이동·채팅 왕복 지연과 끊김·오류를 측정한다.
서버 CPU·메모리는 --pid 로 주어진 프로세스를 `ps` 로 5초마다 샘플링한다.

  cd server && uv run python ../tools/demo_server.py &            # 8081
  cd server && uv run python ../tools/loadtest_room.py --pid <데모서버 PID> --users 25 --seconds 180
"""

import argparse
import asyncio
import json
import random
import statistics
import subprocess
import time
import uuid

import websockets

DIRS = [(0, -1), (0, 1), (-1, 0), (1, 0)]


def pct(xs: list[float], p: float) -> float:
    if not xs:
        return float("nan")
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(len(xs) * p))]


class Stats:
    def __init__(self) -> None:
        self.move_ms: list[float] = []
        self.chat_ms: list[float] = []
        self.moves_sent = 0
        self.moves_rejected = 0
        self.chats_sent = 0
        self.chats_rejected = 0
        self.roles: dict[str, int] = {}
        self.errors: list[str] = []
        self.dropped = 0
        self.msgs_received = 0


async def user(idx: int, url: str, stop_at: float, st: Stats, move_ms: int, chat_every: float):
    sid = str(uuid.uuid4())
    nick = f"load{idx}"
    try:
        async with websockets.connect(url, max_size=None) as ws:
            await ws.send(json.dumps({"type": "join", "session_id": sid, "nickname": nick}))
            welcome = json.loads(await ws.recv())
            if welcome["type"] != "welcome":
                st.errors.append(f"u{idx}: welcome 대신 {welcome}")
                return
            role = welcome["you"]["role"]
            st.roles[role] = st.roles.get(role, 0) + 1
            me = next((p for p in welcome["players"] if p["session_id"] == sid), None)
            pos = [me["x"], me["y"]] if me else [0, 0]
            pending_move: dict[tuple[int, int], float] = {}
            pending_chat: list[float] = []
            nick_disp = welcome["you"]["nickname"]

            async def reader():
                async for raw in ws:
                    st.msgs_received += 1
                    m = json.loads(raw)
                    t = m["type"]
                    if t == "player_moved" and m["session_id"] == sid:
                        sent = pending_move.pop((m["x"], m["y"]), None)
                        pos[:] = [m["x"], m["y"]]
                        if sent:
                            st.move_ms.append((time.perf_counter() - sent) * 1000)
                    elif t == "move_rejected":
                        st.moves_rejected += 1
                        pos[:] = [m["x"], m["y"]]
                        pending_move.clear()
                    elif t == "chat" and m["nickname"] == nick_disp and pending_chat:
                        st.chat_ms.append((time.perf_counter() - pending_chat.pop(0)) * 1000)
                    elif t == "chat_rejected":
                        st.chats_rejected += 1
                        if pending_chat:
                            pending_chat.pop(0)
                    elif t == "error":
                        st.errors.append(f"u{idx}: {m.get('code')}")

            rtask = asyncio.create_task(reader())
            next_chat = time.perf_counter() + random.uniform(2, chat_every)
            try:
                while time.perf_counter() < stop_at and not rtask.done():
                    now = time.perf_counter()
                    if role == "player":
                        dx, dy = random.choice(DIRS)
                        x, y = pos[0] + dx, pos[1] + dy
                        pending_move[(x, y)] = now
                        st.moves_sent += 1
                        await ws.send(json.dumps({"type": "move", "x": x, "y": y}))
                        if now >= next_chat:
                            pending_chat.append(now)
                            st.chats_sent += 1
                            await ws.send(json.dumps({"type": "chat", "text": "부하 테스트 안녕"}))
                            next_chat = now + random.uniform(chat_every / 2, chat_every * 1.5)
                    await asyncio.sleep(move_ms / 1000)
                    for k in [k for k, v in pending_move.items() if now - v > 2]:
                        pending_move.pop(k, None)  # 정체된 pending(거절·누락) 정리
                if rtask.done() and time.perf_counter() < stop_at:
                    st.dropped += 1
                    st.errors.append(f"u{idx}: 서버가 연결을 끊음")
            finally:
                rtask.cancel()
    except Exception as e:
        st.dropped += 1
        st.errors.append(f"u{idx}: {type(e).__name__}: {e}")


async def sampler(pid: int, stop_at: float, out: list[tuple[float, float]]):
    while time.perf_counter() < stop_at:
        r = subprocess.run(
            ["ps", "-o", "%cpu=,rss=", "-p", str(pid)], capture_output=True, text=True
        )
        if r.stdout.strip():
            cpu, rss = r.stdout.split()
            out.append((float(cpu), int(rss) / 1024))
        await asyncio.sleep(5)


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="ws://127.0.0.1:8081/ws/room")
    ap.add_argument("--users", type=int, default=25)
    ap.add_argument("--seconds", type=int, default=180)
    ap.add_argument("--move-ms", type=int, default=120)
    ap.add_argument("--chat-every", type=float, default=20.0)
    ap.add_argument("--pid", type=int, default=0)
    a = ap.parse_args()
    if "127.0.0.1" not in a.url and "localhost" not in a.url:
        raise SystemExit("로컬 데모 서버에만 부하를 줍니다 (공개 사이트 금지)")
    st, samples = Stats(), []
    stop_at = time.perf_counter() + a.seconds
    tasks = []
    for i in range(a.users):
        tasks.append(asyncio.create_task(user(i, a.url, stop_at, st, a.move_ms, a.chat_every)))
        await asyncio.sleep(0.05)  # 순서대로 입장 → 앞 정원만큼이 player
    if a.pid:
        tasks.append(asyncio.create_task(sampler(a.pid, stop_at, samples)))
    await asyncio.gather(*tasks)
    print(
        json.dumps(
            {
                "roles": st.roles,
                "moves_sent": st.moves_sent,
                "moves_rejected": st.moves_rejected,
                "chats_sent": st.chats_sent,
                "chats_rejected": st.chats_rejected,
                "dropped": st.dropped,
                "n_errors": len(st.errors),
                "errors": st.errors[:10],
                "msgs_received": st.msgs_received,
            },
            ensure_ascii=False,
        )
    )
    for name, xs in (("move", st.move_ms), ("chat", st.chat_ms)):
        if xs:
            print(
                f"{name} RTT ms: n={len(xs)} p50={statistics.median(xs):.1f} "
                f"p95={pct(xs, 0.95):.1f} p99={pct(xs, 0.99):.1f} max={max(xs):.1f}"
            )
    if samples:
        cpus, rss = [s[0] for s in samples], [s[1] for s in samples]
        print(
            f"server CPU% avg={statistics.mean(cpus):.1f} max={max(cpus):.1f} | "
            f"RSS MB start={rss[0]:.0f} end={rss[-1]:.0f} max={max(rss):.0f}"
        )


if __name__ == "__main__":
    asyncio.run(main())
