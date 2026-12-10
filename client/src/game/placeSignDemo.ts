import type { PlaceSignInfo } from './placeSign';

/**
 * 이름판 최악 값 화면 확인용 데모 값(R7). `?signdemo=<키>`로 열면 PlazaScene이 그 판을 건다(키 `all`은 목록).
 * 운영 동작에는 영향 없음 — 쿼리가 있을 때만 쓴다. 실제 장소 데이터(regions.json)와 별개의 가짜 값이다.
 */
export const SIGN_DEMOS: Record<string, PlaceSignInfo> = {
  gangnam: { type: 'station', text: '강남', en: 'Gangnam', lines: ['2', '신분당'], prev: '역삼', next: '교대' },
  ddp: { type: 'station', text: '동대문역사문화공원', en: 'Dongdaemun History & Culture Park', lines: ['2', '4', '5', '신분당', '9'], prev: '신당', next: '충무로' },
  isu: { type: 'station', text: '총신대입구(이수)', en: 'Chongshin Univ. (Isu)', lines: ['4', '7'], prev: '동작', next: '남성' },
  dmc: { type: 'station', text: '디지털미디어시티', en: 'Digital Media City', lines: ['6', '경의중앙', '공항철도'], prev: '증산', next: '월드컵경기장' },
  gu_yeongdeungpo: { type: 'gu', text: '영등포구', en: 'Yeongdeungpo-gu', group: 'seoul', livingArea: 'sw' },
  gu_seodaemun: { type: 'gu', text: '서대문구', en: 'Seodaemun-gu', group: 'seoul', livingArea: 'nw' },
  gu_dongdaemun: { type: 'gu', text: '동대문구', en: 'Dongdaemun-gu', group: 'seoul', livingArea: 'ne' },
  gu_jung: { type: 'gu', text: '중구', en: 'Jung-gu', group: 'seoul', livingArea: 'downtown' },
  gu_gangnam: { type: 'gu', text: '강남구', en: 'Gangnam-gu', group: 'seoul', livingArea: 'se' },
  gu_seocho: { type: 'gu', text: '서초구', en: 'Seocho-gu', group: 'seoul', livingArea: 'se' },
  gu_geumcheon: { type: 'gu', text: '금천구', en: 'Geumcheon-gu', group: 'seoul', livingArea: 'sw' },
  plaque_gwanghwamun: { type: 'gu', text: '광화문·종로', en: 'Gwanghwamun', group: 'seoul', livingArea: 'downtown', plaque: 'wood' },
  plaque_pangyo: { type: 'gu', text: '판교 테크노밸리', en: 'Pangyo Techno', group: 'seoul', livingArea: 'se', plaque: 'wood' },
  plaque_ink_gasan: { type: 'gu', text: '가산 디지털단지', en: 'Gasan Digital', group: 'seoul', livingArea: 'sw', plaque: 'ink' },
  plaque_ink_teheran: { type: 'gu', text: '강남·테헤란로', en: 'Teheran-ro', group: 'seoul', livingArea: 'se', plaque: 'ink' },
  city_gwacheon: { type: 'city', text: '과천시', en: 'Gwacheon-si', group: 'gyeonggi', livingArea: null },
  city_bucheon: { type: 'city', text: '부천시', en: 'Bucheon-si', group: 'gyeonggi', livingArea: null },
  city_siheung: { type: 'city', text: '시흥시', en: 'Siheung-si', group: 'gyeonggi', livingArea: null },
  city_gwangmyeong: { type: 'city', text: '광명시', en: 'Gwangmyeong-si', group: 'gyeonggi', livingArea: null },
};

export function signDemoFromQuery(search: string): PlaceSignInfo | null {
  const key = new URLSearchParams(search).get('signdemo');
  return key ? SIGN_DEMOS[key] ?? null : null;
}
