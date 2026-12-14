import { characterUrl, wardrobeUrl, type CharacterKind } from '../assets/manifest';
import { hairBodyId, layerParts } from '../game/wardrobe';
import type { Outfit } from '../protocol';

/**
 * 꾸미기 창 썸네일·미리보기용 CSS `background-image` 값. 정면 대기 프레임(시트 왼쪽 위 칸)을 쓰고,
 * 위에 그릴 것부터(모자 → 안경 → 가방 → 상의 → 하의 → 몸) 나열한다. 순수 함수. 그림이 로드되지 않으면 그 겹만 안 보인다.
 */
export function lookBackground(kind: CharacterKind, color: number, outfit: Outfit): string {
  const urls = layerParts(outfit)
    .reverse() // layerParts는 아래→위, CSS 배경은 첫 값이 맨 위
    .map(({ part, key }) => `url(${wardrobeUrl(part, key, kind)})`);
  return [...urls, `url(${characterUrl(kind, color, hairBodyId(outfit))})`].join(', '); // 헤어스타일이면 그 몸 시트(모자용 변형 포함, T86)
}

/** 머리색 칸 썸네일에 쓸 옷차림: 모자가 머리를 가려 색 구분이 안 되므로 모자만 뺀다(나머지 옷은 그대로) */
export function colorSwatchOutfit(outfit: Outfit): Outfit {
  return { ...outfit, hat: null };
}
