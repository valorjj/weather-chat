import { describe, expect, it } from 'vitest';
import gangnam from '../../public/assets/maps/gangnam_plaza.json';
import { BUS_W, crosswalkHold, crosswalkSpan, followHold, isGone, nextGap, startX } from './traffic';
import { parseMapFeatures, type TiledObj } from './mapFeatures';

const raw = gangnam;
const { lanes: LANES, crosswalk } = parseMapFeatures(raw.layers.find((l) => l.name === 'objects')!.objects as TiledObj[]);
const CROSSWALK_X = crosswalkSpan(crosswalk) as [number, number];
const STOP_X = LANES[0].stopX as number;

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
