import { describe, expect, it } from 'vitest';
import gangnam from '../../public/assets/maps/gangnam_plaza.json';
import { BUS_H, BUS_ROTATION, BUS_W, busKindAt, busTopY, crosswalkHold, crosswalkSpan, followHold, isGone, nextGap, startX } from './traffic';
import { parseMapFeatures, type TiledObj } from './mapFeatures';

const raw = gangnam;
const { lanes: LANES, crosswalk } = parseMapFeatures(raw.layers.find((l) => l.name === 'objects')!.objects as TiledObj[]);
const CROSSWALK_X = crosswalkSpan(crosswalk) as [number, number];
const STOP_X = LANES[0].stopX as number;

describe('bus kinds (ADR-098)', () => {
  it('rotates blue, green, red double-decker evenly', () => {
    const names = Array.from({ length: 9 }, (_, i) => busKindAt(i).name);
    for (const n of ['bus_blue', 'bus_green', 'bus_red2']) expect(names.filter((x) => x === n)).toHaveLength(3);
    expect(busKindAt(-1).name).toBe(BUS_ROTATION[BUS_ROTATION.length - 1].name);
  });
  it('tall bus keeps the same bottom line and stays on the road + sidewalk edge', () => {
    for (const l of LANES) {
      const tall = BUS_ROTATION.find((b) => b.h === 48)!;
      expect(busTopY(l.y, tall.h) + tall.h).toBe(l.y + BUS_H);
      expect(busTopY(l.y, 32)).toBe(l.y);
      expect(busTopY(l.y, tall.h)).toBeGreaterThanOrEqual(11 * 16); // 위 보도 한 줄까지만 겹침
    }
  });
});

describe('traffic', () => {
  it('buses start off-screen and are gone once past the other edge', () => {
    expect(startX(1)).toBe(-BUS_W);
    expect(isGone(startX(1), 1)).toBe(false);
    expect(isGone(480, 1)).toBe(true);
    expect(startX(-1)).toBe(480);
    expect(isGone(-BUS_W, -1)).toBe(true);
    expect(isGone(100, -1)).toBe(false);
  });
  it('lanes sit on the road rows and gap stays in range', () => {
    for (const l of LANES) {
      expect(l.y).toBeGreaterThanOrEqual(12 * 16);
      expect(l.y + 32).toBeLessThanOrEqual(17 * 16);
      expect(nextGap(l, 0)).toBe(l.gapMs[0]);
      expect(nextGap(l, 1)).toBe(l.gapMs[1]);
    }
  });
  it('west-bound bus waits before the crosswalk only while someone is on it', () => {
    const x = CROSSWALK_X[1] + 2;
    expect(crosswalkHold(x, -1, -1, true, CROSSWALK_X)).toBe(true);
    expect(crosswalkHold(x, -1, -1, false, CROSSWALK_X)).toBe(false);
    expect(crosswalkHold(CROSSWALK_X[1] - 10, -1, -1, true, CROSSWALK_X)).toBe(false); // 이미 들어간 버스는 계속 간다
    expect(crosswalkHold(CROSSWALK_X[1] + 100, -1, -1, true, CROSSWALK_X)).toBe(false); // 아직 멀다
  });
  it('east-bound bus holds with its front edge before the crosswalk', () => {
    const x = CROSSWALK_X[0] - BUS_W - 2;
    expect(crosswalkHold(x, 1, 1, true, CROSSWALK_X)).toBe(true);
    expect(crosswalkHold(CROSSWALK_X[0] - BUS_W - 80, 1, 1, true, CROSSWALK_X)).toBe(false);
    expect(crosswalkHold(x + 20, 1, 1, true, CROSSWALK_X)).toBe(false);
  });
  it('keeps a gap behind the lead bus and the stop point lies right of the crosswalk', () => {
    expect(followHold(200, -1, null)).toBe(false);
    expect(followHold(300, -1, 300 - BUS_W - 5)).toBe(true);
    expect(followHold(300, -1, 300 - BUS_W - 50)).toBe(false);
    expect(followHold(0, 1, BUS_W + 5)).toBe(true);
    expect(STOP_X).toBeGreaterThan(CROSSWALK_X[1]);
  });
  it('no crosswalk on the map means buses never hold for it', () => {
    expect(crosswalkHold(CROSSWALK_X[1] + 2, -1, -1, true, null)).toBe(false);
  });
  it('followHold takes vehicle widths into account', () => {
    expect(followHold(300, -1, 300 - 48 - 5, BUS_W, 48)).toBe(true);
    expect(followHold(300, -1, 300 - 48 - 30, BUS_W, 48)).toBe(false);
  });
});

describe('signal stop with queue (ADR-102)', () => {
  // 서쪽 진행 차선 시뮬레이션: 빨간불 동안 버스 여러 대가 정지선(횡단보도 오른쪽 끝) 앞에 줄을 서도 겹치지 않는다
  it('queued buses stop at the line without overlapping, then leave on green', async () => {
    const { signalAdvance } = await import('./signal');
    const lane = LANES[0];
    const xs = [400, 480, 560]; // 앞에서부터
    const frame = (state: 'red' | 'green'): void => {
      xs.forEach((x, i) => {
        const lead = i === 0 ? null : xs[i - 1];
        if (followHold(x, lane.dir, lead)) return;
        xs[i] = signalAdvance(x, lane.dir, -lane.speed / 60, BUS_W, state, CROSSWALK_X);
      });
    };
    for (let i = 0; i < 60 * 12; i++) frame('red');
    expect(xs[0]).toBe(CROSSWALK_X[1]);
    for (let i = 1; i < xs.length; i++) expect(xs[i] - (xs[i - 1] + BUS_W)).toBeGreaterThanOrEqual(9); // 겹치지 않음(간격 ≥ 약 10)
    const before = [...xs];
    for (let i = 0; i < 60 * 2; i++) frame('green');
    xs.forEach((x, i) => expect(x).toBeLessThan(before[i]));
  });
});
