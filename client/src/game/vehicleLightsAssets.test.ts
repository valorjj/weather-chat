import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { inflateSync } from 'node:zlib';
import { describe, expect, it } from 'vitest';
import { VEHICLE_LIGHTS, closeGaps, paneIndexes } from './vehicleLights';

describe('실제 그림 위에서 불빛 위치 고정 (T63: 2층 버스 바퀴가 켜지던 문제)', () => {
  /** 8비트 RGBA PNG(필터 0~4)를 푼다 */
  function decode(name: string): { w: number; h: number; px: Uint8Array } {
    const b = readFileSync(resolve(__dirname, '../../public/assets/decor', `${name}.png`));
    const w = b.readUInt32BE(16), h = b.readUInt32BE(20);
    const chunks: Buffer[] = [];
    for (let o = 8; o < b.length; ) {
      const len = b.readUInt32BE(o), type = b.toString('ascii', o + 4, o + 8);
      if (type === 'IDAT') chunks.push(b.subarray(o + 8, o + 8 + len));
      o += 12 + len;
    }
    const raw = inflateSync(Buffer.concat(chunks)), stride = w * 4, px = new Uint8Array(h * stride);
    for (let y = 0; y < h; y++) {
      const f = raw[y * (stride + 1)];
      for (let i = 0; i < stride; i++) {
        const v = raw[y * (stride + 1) + 1 + i];
        const a = i >= 4 ? px[y * stride + i - 4] : 0, up = y ? px[(y - 1) * stride + i] : 0, c = i >= 4 && y ? px[(y - 1) * stride + i - 4] : 0;
        const pa = Math.abs(up - c), pb = Math.abs(a - c), pc = Math.abs(a + up - 2 * c);
        const paeth = pa <= pb && pa <= pc ? a : pb <= pc ? up : c;
        px[y * stride + i] = (v + (f === 1 ? a : f === 2 ? up : f === 3 ? (a + up) >> 1 : f === 4 ? paeth : 0)) & 255;
      }
    }
    return { w, h, px };
  }
  /** 바퀴 자리(원본 px 상자: x0,x1,y0,y1). 이 안은 절대 창문 불빛이 되면 안 된다 */
  const WHEELS: Record<string, [number, number, number, number][]> = {
    decor_bus_blue: [[14, 25, 24, 31], [60, 72, 24, 31]],
    decor_bus_green: [[14, 25, 24, 31], [60, 72, 24, 31]],
    decor_bus_red2: [[14, 27, 33, 41], [60, 74, 33, 41]],
    decor_taxi_side: [[3, 18, 26, 31], [30, 45, 26, 31]],
  };
  const inBox = (x: number, y: number, [x0, x1, y0, y1]: [number, number, number, number]): boolean => x >= x0 && x <= x1 && y >= y0 && y <= y1;

  for (const key of Object.keys(WHEELS)) {
    const name = key.replace('decor_', '');
    it(`${name}: 창문 불빛은 바퀴를 건드리지 않는다`, () => {
      const { w, h, px } = decode(name);
      const lit = closeGaps(paneIndexes(px, w, h, VEHICLE_LIGHTS[key].maxY), w, h);
      expect(lit.length).toBeGreaterThan(0);
      for (const i of lit) {
        const x = i % w, y = Math.floor(i / w);
        for (const box of WHEELS[key]) expect(inBox(x, y, box), `${name} (${x},${y}) 바퀴 칸이 창문 불빛으로 켜짐`).toBe(false);
      }
    });
  }

  for (const key of Object.keys(VEHICLE_LIGHTS)) {
    const name = key.replace('decor_', '');
    it(`${name}: 전조등·미등은 차체 칸 위에 있고 바퀴 위가 아니다`, () => {
      const { w, px } = decode(name);
      const spec = VEHICLE_LIGHTS[key];
      for (const l of [...spec.head, ...spec.tail]) {
        expect(px[(l.y * w + l.x) * 4 + 3], `${name} (${l.x},${l.y})는 투명 칸`).toBeGreaterThan(0);
        for (const box of WHEELS[key] ?? []) expect(inBox(l.x, l.y, box), `${name} (${l.x},${l.y})는 바퀴 칸`).toBe(false);
      }
    });
  }
});
