/**
 * 내 이동의 서버 확인(ADR-135). 클라이언트는 낙관적으로 먼저 걷고, 서버가 거부하면 서버 위치로 되돌린다.
 * 지연이 있으면 거부 하나 뒤에 이미 보낸 이동들의 거부(같은 옛 위치)가 줄줄이 도착해,
 * 되돌린 뒤 새로 걷는 중인 캐릭터를 또 뒤로 끌어당긴다. 서버는 거부마다 epoch를 올리고
 * 이동 메시지에 실린 epoch가 옛것이면 버리므로, 클라이언트는 더 큰 epoch의 거부만 적용하면 된다.
 */
export class MoveSync {
  private epoch = 0;

  /** 입장(재접속 포함)마다 서버가 새 연결의 epoch를 0으로 시작한다 */
  reset(): void {
    this.epoch = 0;
  }

  /** move 메시지에 실을 값 */
  get current(): number {
    return this.epoch;
  }

  /** move_rejected를 받았을 때 서버 위치로 되돌려야 하면 true. epoch가 없으면(옛 서버) 항상 되돌린다 */
  shouldApply(rejectEpoch: number | undefined): boolean {
    if (rejectEpoch === undefined) return true;
    if (rejectEpoch <= this.epoch) return false; // 이미 되돌린 거부의 뒤늦은 짝
    this.epoch = rejectEpoch;
    return true;
  }
}
