/**
 * 외형 메시지 보내기 속도 조절. 서버는 appearance를 1초에 1회만 받으므로(APPEARANCE_MIN_INTERVAL_MS),
 * 꾸미기 창에서 빠르게 눌러도 거부되지 않게 간격을 두고 마지막 값만 보낸다(앞쪽 값은 건너뛴다).
 */
export const APPEARANCE_SEND_GAP_MS = 1100;

export class AppearanceSender<T> {
  private lastAt = -Infinity;
  private timer: unknown = null;
  private latest: T | null = null;

  constructor(
    private send: (value: T) => void,
    private now: () => number = () => Date.now(),
    private setTimer: (fn: () => void, ms: number) => unknown = (fn, ms) => setTimeout(fn, ms),
    private clearTimer: (h: unknown) => void = (h) => clearTimeout(h as ReturnType<typeof setTimeout>),
    private gap = APPEARANCE_SEND_GAP_MS,
  ) {}

  /** 보낼 값이 대기 중인가(서버 응답이 아직 최신 값이 아닐 수 있다) */
  get busy(): boolean {
    return this.timer !== null;
  }

  push(value: T): void {
    this.latest = value;
    if (this.timer !== null) return; // 이미 예약됨: 최신 값으로 덮어쓰기만
    const wait = this.lastAt + this.gap - this.now();
    if (wait <= 0) this.flush();
    else this.timer = this.setTimer(() => { this.timer = null; this.flush(); }, wait);
  }

  private flush(): void {
    if (this.latest === null) return;
    const v = this.latest;
    this.latest = null;
    this.lastAt = this.now();
    this.send(v);
  }

  dispose(): void {
    if (this.timer !== null) this.clearTimer(this.timer);
    this.timer = null;
    this.latest = null;
  }
}
