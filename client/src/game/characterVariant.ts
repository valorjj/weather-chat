import { CHARACTER_VARIANTS } from '../assets/manifest';

const TAG = /#([0-9a-fA-F]{4})$/;

/**
 * 표시 이름 → 캐릭터 색 변형(0 ~ CHARACTER_VARIANTS-1). 순수 함수이며 같은 이름은 항상 같은 값이다 (ADR-035).
 * 서버가 붙인 `닉네임#a1b2` 태그(ADR-029)의 4자리 16진수를 쓰고, 태그가 없으면 이름 전체의 FNV-1a 해시를 쓴다.
 */
export function characterVariant(displayName: string): number {
  const m = TAG.exec(displayName);
  if (m) return parseInt(m[1], 16) % CHARACTER_VARIANTS;
  let h = 0x811c9dc5;
  for (let i = 0; i < displayName.length; i++) {
    h ^= displayName.charCodeAt(i);
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  return h % CHARACTER_VARIANTS;
}

/** 서버가 정한 옷 색(0~7)이 있으면 그것을, 없으면 닉네임 태그로 자동 (ADR-035·047) */
export function playerVariant(p: { nickname: string; color?: number | null }): number {
  return Number.isInteger(p.color) && p.color! >= 0 && p.color! < CHARACTER_VARIANTS ? p.color! : characterVariant(p.nickname);
}
