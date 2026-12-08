import { formatRelativeTime } from '../game/time';
import { propKey, propUrl, PROP_ORDER } from '../assets/manifest';
import type { BoardSnapshot, GearProp, RecentReport } from '../protocol';
import { byId, el } from './dom';
import { MOOD_LABEL, PROP_LABEL } from './labels';

const BADGE_SCALE = 3; // 16px 원본 → 48px (정수 배율, pixelated)

/** 우측 현황판 패널 (DOM). update(board)로 전체 갱신 */
export class BoardPanel {
  private mood = byId('board-mood');
  private keywords = byId('board-keywords');
  private props = byId('board-props');
  private reports = byId('board-reports');
  private status = byId('conn-status');
  private last: BoardSnapshot | null = null;

  constructor() {
    // 상대 시간 표시를 주기적으로 갱신
    window.setInterval(() => { if (this.last) this.renderReports(this.last.recent_reports); }, 30_000);
  }

  setStatus(message: string): void { this.status.textContent = message; }

  update(board: BoardSnapshot): void {
    this.last = board;
    this.mood.textContent = MOOD_LABEL[board.dominant_mood];
    this.mood.dataset.mood = board.dominant_mood;

    this.keywords.replaceChildren(
      ...(board.top_keywords.length
        ? board.top_keywords.map((k) => el('li', { class: 'chip', text: `${k.keyword} ${k.count}` }))
        : [el('li', { class: 'empty', text: '아직 키워드가 없어요' })]),
    );

    const active = PROP_ORDER.filter((p) => board.active_props.includes(p));
    this.props.replaceChildren(
      ...(active.length ? active.map((p) => this.badge(p, board)) : [el('li', { class: 'empty', text: '활성 소품이 없어요' })]),
    );
    this.renderReports(board.recent_reports);
  }

  private badge(p: Exclude<GearProp, 'NONE'>, board: BoardSnapshot): HTMLElement {
    const img = el('img', {
      class: 'badge-img',
      attrs: { src: propUrl(p), alt: PROP_LABEL[p], width: String(16 * BADGE_SCALE), height: String(16 * BADGE_SCALE), 'data-key': propKey(p) },
    });
    const n = board.prop_reporter_counts[p];
    return el('li', { class: 'badge', attrs: { title: `${PROP_LABEL[p]}${n ? ` · ${n}명` : ''}` } }, [
      img, el('span', { text: PROP_LABEL[p] }),
    ]);
  }

  private renderReports(list: RecentReport[]): void {
    const now = Date.now();
    this.reports.replaceChildren(
      ...(list.length
        ? list.map((r) => el('li', { class: 'report' }, [
          el('div', { class: 'report-head' }, [
            el('strong', { text: r.nickname }),
            el('span', { class: 'time', text: formatRelativeTime(r.created_at, now) }),
          ]),
          el('div', { class: 'report-mood', text: MOOD_LABEL[r.weather_mood] }),
          el('div', { text: r.summary_line }),
        ]))
        : [el('li', { class: 'empty', text: '아직 제보가 없어요' })]),
    );
  }
}
