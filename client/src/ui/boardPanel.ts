import { formatRelativeTime } from '../game/time';
import { propKey, propUrl, PROP_ORDER } from '../assets/manifest';
import type { BoardSnapshot, DiaryResponse, GearProp, RecentReport } from '../protocol';
import { byId, el } from './dom';
import { NO_WEATHER, type WeatherDecision } from '../game/weather';
import { MOOD_LABEL, PROP_LABEL } from './labels';
import {
  compareLine, fmtTemp, observedLabel, precipText, skyLabel, windText,
} from './kmaView';
import { normWord } from './usedModel';
import { gapCardModel } from '../game/gapView';
import { DIARY_EMPTY_HINT, DIARY_LOADING, diaryView } from './diaryModel';
import { iconCanvas, sectionIconCanvas, type SectionIconKey } from './pixelDraw';
import { keywordBar, kmaIconKey, propsPanelModel, KEYWORD_BAR_CELLS, SECTION_STYLE, type SectionKey } from './panelModel';

const BADGE_SCALE = 3; // 16px 원본 → 48px (정수 배율, pixelated)

/** 우측 현황판 패널 (DOM). update(board)로 전체 갱신 */
export class BoardPanel {
  private mood = byId('board-mood');
  private keywords = byId('board-keywords');
  private props = byId('board-props');
  private reports = byId('board-reports');
  private status = byId('conn-status');
  private kma = byId('board-kma');
  private gap = byId('board-gap');
  private diary = byId('board-diary');
  private regionLabel = '';
  private last: BoardSnapshot | null = null;
  private weatherLine = byId('board-weather');

  constructor(private onOpenForecast: () => void = () => undefined, onChangePlace: () => void = () => undefined) {
    byId('place-change').addEventListener('click', () => onChangePlace());
    // 상대 시간 표시를 주기적으로 갱신
    window.setInterval(() => { if (this.last) this.renderReports(this.last.recent_reports); }, 30_000);
    this.decorateSections();
    this.renderKma(null);
    this.renderGap(null);
    this.setDiary(null);
  }

  /** 섹션 제목을 색 리본 + 도트 아이콘으로 꾸민다 (ADR-055). 리본 색은 CSS 변수 --sec / --sec-fg */
  private decorateSections(): void {
    document.querySelectorAll<HTMLElement>('#panel section[data-sec]').forEach((sec) => {
      const key = sec.dataset.sec as SectionKey;
      const st = SECTION_STYLE[key];
      sec.style.setProperty('--sec', st.bg);
      sec.style.setProperty('--sec-fg', st.fg);
      const h2 = sec.querySelector('h2');
      if (!h2) return;
      const icon = sectionIconCanvas(key as SectionIconKey, 2);
      icon.classList.add('rpg-ico');
      h2.prepend(icon);
    });
  }

  /** 빈 상태: 흐린 도트 아이콘 + 한 줄 */
  private empty(text: string, tag: 'li' | 'div' = 'li'): HTMLElement {
    const ico = iconCanvas('unknown', 3);
    ico.classList.add('rpg-empty-ico');
    return el(tag, { class: 'rpg-empty' }, [ico, el('span', { text })]);
  }

  setStatus(message: string): void { this.status.textContent = message; }

  /** 광장에 들어간 동안만 '장소 바꾸기'를 보인다 */
  showPlaceChange(visible: boolean): void { byId('place-change').hidden = !visible; }

  /** 지역 이름(강남구·수원시…)으로 패널 제목과 기상청 카드 제목을 바꾼다 */
  setRegion(label: string): void {
    byId('panel-title').textContent = `${label} 체감날씨`;
    byId('kma-title').textContent = `기상청 실황 · ${label}`;
    this.regionLabel = label;
  }

  /** 전광판 클릭: 기상청 카드로 스크롤하고 잠깐 강조 (reduced-motion이면 부드러운 스크롤 없이) */
  focusKma(): void {
    const smooth = !window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    this.kma.scrollIntoView({ behavior: smooth ? 'smooth' : 'auto', block: 'nearest' });
    this.kma.classList.remove('flash');
    void this.kma.offsetWidth; // 애니메이션 재시작
    this.kma.classList.add('flash');
    window.setTimeout(() => this.kma.classList.remove('flash'), 1600);
  }

  update(board: BoardSnapshot, weather: WeatherDecision = NO_WEATHER, mine: ReadonlySet<string> = new Set()): void {
    this.last = board;
    this.weatherLine.textContent = weather.label ? `지금 날씨: ${weather.label}` : '지금 날씨: 맑음';
    this.renderKma(board);
    this.renderGap(board);
    this.mood.textContent = MOOD_LABEL[board.dominant_mood];
    this.mood.dataset.mood = board.dominant_mood;

    this.keywords.replaceChildren(
      ...(board.top_keywords.length ? this.keywordSlots(board.top_keywords, mine) : [this.empty('아직 키워드가 없어요')]),
    );

    const pm = propsPanelModel(PROP_ORDER, board.active_props);
    this.props.replaceChildren(
      ...pm.active.map((p) => this.badge(p, board)),
      ...(pm.inactive.length ? [this.ghostRow(pm.inactive)] : []),
      ...(pm.hint ? [el('li', { class: 'props-hint', text: pm.hint })] : []),
    );
    this.renderReports(board.recent_reports);
  }

  /** 기상청 실황 카드. 데이터가 없으면 '정보 없음', 마지막 성공이 오래됐으면 '지연' 표시 */
  private renderKma(board: BoardSnapshot | null): void {
    const k = board?.kma;
    this.kma.classList.toggle('stale', !!k?.stale);
    if (!k || k.temp_c === null) {
      this.kma.replaceChildren(this.empty('기상청 정보 없음', 'div'));
      return;
    }
    const range = k.temp_min !== null && k.temp_max !== null ? `오늘 ${fmtTemp(k.temp_min)} / ${fmtTemp(k.temp_max)}` : '';
    const pop = k.pop !== null ? `강수확률 ${k.pop}%` : '';
    const cell = (label: string, value: string): HTMLElement =>
      el('div', { class: 'kma-cell' }, [el('span', { class: 'k', text: label }), el('span', { text: value })]);
    this.kma.replaceChildren(
      el('div', { class: 'kma-main' }, [
        this.kmaIcon(k),
        el('div', { class: 'kma-tempbox' }, [
          el('span', { class: 'kma-temp', text: fmtTemp(k.temp_c) }),
          el('span', { class: 'kma-tlabel', text: '기온' }),
        ]),
        el('div', { class: 'kma-sub' }, [
          el('div', { text: skyLabel(k) }),
          el('div', { class: 'muted kma-feel', text: k.feels_like_c !== null ? `체감온도 ${fmtTemp(k.feels_like_c)}` : '' }),
        ]),
      ]),
      el('div', { class: 'kma-grid' }, [
        cell('강수', precipText(k)),
        cell('바람', windText(k)),
        cell('습도', k.humidity !== null ? `${k.humidity}%` : '-'),
        cell('오늘', [range.replace('오늘 ', ''), pop].filter(Boolean).join(' · ') || '-'),
      ]),
      el('div', { class: 'kma-compare', text: compareLine(k, board?.dominant_mood ?? 'UNCLEAR') }),
      this.forecastButton(),
      el('div', { class: 'kma-foot muted' }, [
        el('span', { text: k.stale ? '⚠ 업데이트 지연 중' : observedLabel(k.observed_at) }),
        el('span', { text: '출처: 기상청' }),
      ]),
    );
  }

  /** 오늘의 체감 기록(ADR-131): null 이면 불러오는 중, 흐름이 비면 첫 제보 권유, 있으면 시간대 칩을 → 로 잇는다 */
  setDiary(d: DiaryResponse | null): void {
    const v = diaryView(d, this.regionLabel || '이 지역');
    this.diary.dataset.state = v.state;
    if (v.state === 'loading') { this.diary.replaceChildren(el('div', { class: 'diary-note', text: DIARY_LOADING })); return; }
    if (v.state === 'empty') { this.diary.replaceChildren(this.empty(DIARY_EMPTY_HINT, 'div')); return; }
    const flow = el('ol', { class: 'diary-flow', attrs: { 'aria-label': v.line } });
    v.chips.forEach((c, i) => {
      const chip = el('li', { class: `diary-chip${c.now ? ' now' : ''}${c.faint ? ' faint' : ''}`, attrs: { title: c.title } }, [
        el('span', { class: 'diary-time', text: c.now ? `${c.time} · 지금` : c.time }),
        el('span', { class: 'diary-mood', text: c.mood }),
        ...(c.word ? [el('span', { class: 'diary-word', text: c.word })] : []),
      ]);
      flow.append(chip);
      if (i < v.chips.length - 1) flow.append(el('li', { class: 'diary-arrow', text: '→', attrs: { 'aria-hidden': 'true' } }));
    });
    this.diary.replaceChildren(flow);
  }

  /** 체감 차이 카드(ADR-131): 기상청 체감 vs 사람들. 뚜렷한 다수일 때만 문구+막대, 아니면 안내 한 줄 */
  private renderGap(board: BoardSnapshot | null): void {
    const k = board?.kma;
    const m = gapCardModel(board, k ? k.feels_like_c ?? k.temp_c : null);
    this.gap.dataset.state = m.state;
    this.gap.dataset.kind = m.kind;
    if (m.state !== 'clear') {
      this.gap.replaceChildren(el('div', { class: 'gap-kma', text: m.kma }), el('div', { class: 'gap-note', text: m.people }));
      return;
    }
    const cells = Array.from({ length: KEYWORD_BAR_CELLS }, (_, c) => el('i', { class: c < Math.round(m.share * KEYWORD_BAR_CELLS) ? 'on' : '' }));
    this.gap.replaceChildren(
      el('div', { class: 'gap-kma', text: m.kma }),
      el('div', { class: 'gap-people', text: m.people }),
      el('div', { class: 'gap-meter' }, [
        el('span', { class: 'slot-bar', attrs: { 'aria-hidden': 'true' } }, cells),
        el('span', { class: 'gap-count', text: m.count }),
      ]),
    );
  }

  private kmaIcon(k: NonNullable<BoardSnapshot['kma']>): HTMLElement {
    const ico = iconCanvas(kmaIconKey(k), 4);
    ico.classList.add('kma-icon');
    return ico;
  }

  /** 키워드 = 아이템 칸(슬롯): 순위 칸 · 말 · ■ 막대(최다=가득 8칸) · 횟수 */
  private keywordSlots(list: BoardSnapshot['top_keywords'], mine: ReadonlySet<string>): HTMLElement[] {
    const max = Math.max(...list.map((k) => k.count));
    return list.map((k, i) => {
      const fill = keywordBar(k.count, max);
      const cells = Array.from({ length: KEYWORD_BAR_CELLS }, (_, c) => el('i', { class: c < fill ? 'on' : '' }));
      return el('li', { class: 'slot', attrs: { title: `${k.keyword} ${k.count}회` } }, [
        el('span', { class: 'slot-rank', text: String(i + 1), attrs: { 'aria-hidden': 'true' } }),
        el('span', { class: 'slot-word', text: k.keyword }),
        ...(mine.has(normWord(k.keyword)) ? [el('span', { class: 'slot-mine', text: '★', attrs: { title: '내가 말한 단어', 'aria-label': '내가 말한 단어' } })] : []),
        el('span', { class: 'slot-bar', attrs: { 'aria-hidden': 'true' } }, cells),
        el('span', { class: 'slot-count', text: String(k.count) }),
      ]);
    });
  }

  private forecastButton(): HTMLElement {
    const b = el('button', { class: 'btn small kma-fc-btn', text: '시간대별 예보', attrs: { type: 'button' } });
    b.addEventListener('click', () => { b.blur(); this.onOpenForecast(); });
    return b;
  }

  /** 아직 켜지지 않은 소품: 흐린(회색·반투명) 작은 도트 아이콘. 이름은 alt/title로 */
  private ghostRow(list: Exclude<GearProp, 'NONE'>[]): HTMLElement {
    const imgs = list.map((p) => el('img', {
      class: 'prop-ghost',
      attrs: { src: propUrl(p), alt: PROP_LABEL[p], title: `${PROP_LABEL[p]} (아직 안 켜짐)`, width: '32', height: '32', 'data-key': propKey(p) },
    }));
    return el('li', { class: 'props-ghosts' }, imgs);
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
        : [this.empty('아직 제보가 없어요')]),
    );
  }
}
