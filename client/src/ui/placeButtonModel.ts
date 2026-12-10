/** 맵 위 장소 버튼의 글자·접근성 이름 (ADR-108) */
export function placeButtonLabel(title: string): { text: string; aria: string } {
  const t = title.trim() || '장소';
  return { text: t, aria: `장소 바꾸기 (지금: ${t})` };
}
