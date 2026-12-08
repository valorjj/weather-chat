import { describe, expect, it } from 'vitest';
import { spectatorMessage } from './banner';

describe('spectatorMessage', () => {
  it('announces a free seat with the server capacity', () => {
    expect(spectatorMessage(1, 2, true)).toBe('빈자리가 생겼어요 (1/2) — 지금 입장할 수 있어요');
    expect(spectatorMessage(7, 8, true)).toContain('(7/8)');
  });
  it('says the room is full otherwise', () => {
    expect(spectatorMessage(2, 2, false)).toBe('정원이 가득 찼어요 (2/2) — 지켜보는 중');
  });
});
