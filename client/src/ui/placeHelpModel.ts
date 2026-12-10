/** 장소 안내 창(T71, ADR-150)의 문구·열기/닫기 규칙. DOM 없이 시험할 수 있게 입출력(HelpIO)을 주입받는다 */
export type HelpIconKey = 'office' | 'subway' | 'house' | 'cloud' | 'bubble' | 'pin';

export interface HelpRow { icon: HelpIconKey; title: string; text: string }

/** 줄 이름은 실제 UI와 같아야 한다: 탭 '오피스 지구'·'지하철역'·'서울 구'·'경기 시', 버튼 '같이 가기'·'내 위치로', 패널 제목 '강남구 체감날씨' */
export const PLACE_HELP_TITLE = '장소 안내';
export const PLACE_HELP_ROWS: HelpRow[] = [
  { icon: 'office', title: '오피스 지구', text: '회사 앞 광장이에요. 점심·퇴근길에 모여요.' },
  { icon: 'subway', title: '지하철역', text: '지하 승강장이에요. 오가며 잠깐 들러요.' },
  { icon: 'house', title: '서울 구 · 경기 시', text: '동네 광장이에요.' },
  { icon: 'cloud', title: '날씨는 같은 구·시끼리 함께 봐요.', text: "강남·테헤란로, 강남역, 강남구 어디서 제보해도 '강남구 체감날씨'에 모여요." },
  { icon: 'bubble', title: '사람과 채팅은 장소마다 따로예요.', text: "사람이 있는 곳은 '같이 가기'로 찾아요." },
  { icon: 'pin', title: '내 위치로', text: '가장 가까운 지상 광장으로 이동해요. 위치는 저장하거나 보내지 않아요.' },
];

export interface HelpIO {
  show(): void;
  hide(): void;
  focusInside(): void;
  focusOpener(): void;
}

export interface HelpController {
  isOpen(): boolean;
  open(): void;
  /** 닫고 (?) 버튼으로 포커스를 돌린다 */
  close(): void;
  /** 포커스 이동 없이 정리(장소 고르기 창이 통째로 닫힐 때) */
  dispose(): void;
  /** 열려 있을 때 키를 처리했으면 true (Esc는 안내 창만 닫는다, Tab은 안에 가둔다) */
  handleKey(key: string): boolean;
}

export function createHelpController(io: HelpIO): HelpController {
  let open = false;
  const ctl: HelpController = {
    isOpen: () => open,
    open() { if (open) return; open = true; io.show(); io.focusInside(); },
    close() { if (!open) return; open = false; io.hide(); io.focusOpener(); },
    dispose() { if (!open) return; open = false; io.hide(); },
    handleKey(key) {
      if (!open) return false;
      if (key === 'Escape') { ctl.close(); return true; }
      if (key === 'Tab') { io.focusInside(); return true; }
      return false;
    },
  };
  return ctl;
}
