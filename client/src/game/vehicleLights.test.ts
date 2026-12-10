import { describe, expect, it } from 'vitest';
import { VEHICLE_LIGHTS, closeGaps, facing, isPane, lampX, paneIndexes } from './vehicleLights';

describe('차량 밤 불빛 계산', () => {
  it('유리 색(회청색)만 창문으로 본다', () => {
    expect(isPane(0x3f, 0x48, 0x64, 255)).toBe(true); // 파랑 버스 유리
    expect(isPane(0x4d, 0x62, 0x7c, 255)).toBe(true); // 초록 버스 유리
    expect(isPane(0xd3, 0x22, 0x28, 255)).toBe(false); // 빨간 차체
    expect(isPane(0x02, 0x7d, 0xf5, 255)).toBe(false); // 파란 차체
    expect(isPane(0x3f, 0x48, 0x64, 0)).toBe(false); // 투명
  });
  it('maxY 아래(바퀴)는 제외하고 창문 칸만 모은다', () => {
    const w = 2, h = 3;
    const px = [0x3f, 0x48, 0x64, 255];
    const none = [0, 0, 0, 0];
    const data = new Uint8ClampedArray([...px, ...none, ...none, ...px, ...px, ...none]);
    expect(paneIndexes(data, w, h, 2)).toEqual([0, 3]); // 3번째 줄(y=2)의 창문색은 제외
  });
  it('뒤집으면 불빛 x가 거울상이고 비추는 방향이 반대', () => {
    expect(lampX({ x: 90, y: 25 }, 96, false)).toBe(90);
    expect(lampX({ x: 90, y: 25 }, 96, true)).toBe(5);
    expect(facing(false)).toBe(1);
    expect(facing(true)).toBe(-1);
  });
  it('모든 운행 차량 그림에 불빛 표가 있다', () => {
    for (const k of ['decor_bus_blue', 'decor_bus_green', 'decor_bus_red2', 'decor_taxi_side']) {
      expect(VEHICLE_LIGHTS[k].head.length).toBeGreaterThan(0);
      expect(VEHICLE_LIGHTS[k].tail.length).toBeGreaterThan(0);
    }
  });
  it('창문 사이 작은 틈은 메우고 큰 틈(문)은 둔다', () => {
    // 한 줄 10칸: 칸 1,2 창 · 3 틈 · 4 창 · 7~8 틈 · 9 창
    expect(closeGaps([1, 2, 4, 9], 10, 1, 2)).toEqual([1, 2, 3, 4, 9]);
  });
});
