import { byId } from './dom';
import { bgmUrl, fadeStep, MUSIC_FADE_MS, MUSIC_VOLUME, pickBgmKey, readMusicPref, writeMusicPref } from './musicModel';
import './music.css';

const ICON = `<svg viewBox="-1 -1 14 12" width="28" height="24" shape-rendering="crispEdges" aria-hidden="true" focusable="false">
  <path class="mu-note" d="M4 1h6v7H9v1H8V8h1V3H5v5H4v1H3V8H2V7h2z" stroke="#0a0d13" stroke-width="1" />
  <path class="mu-slash" d="M1 9L11 0" fill="none" shape-rendering="geometricPrecision" />
</svg>`;

/** 배경음악 켜기/끄기 버튼을 #stage 에 붙인다. 오디오는 처음 켤 때 만들어 그때 내려받는다(ADR-105) */
export function setupMusic(): void {
  const stage = byId('stage');
  let wanted = readMusicPref();
  let audio: HTMLAudioElement | null = null;
  let fadeTimer: number | undefined;

  const btn = document.createElement('button');
  btn.id = 'music-btn';
  btn.type = 'button';
  btn.className = 'px-btn px-music';
  btn.innerHTML = ICON;
  const sync = (): void => {
    btn.setAttribute('aria-pressed', String(wanted));
    btn.setAttribute('aria-label', wanted ? '배경음악 끄기' : '배경음악 켜기');
    btn.title = wanted ? '배경음악 끄기' : '배경음악 켜기';
  };
  sync();
  stage.append(btn);

  const stopFade = (): void => { window.clearInterval(fadeTimer); fadeTimer = undefined; };
  const fadeTo = (a: HTMLAudioElement, target: number, done?: () => void): void => {
    stopFade();
    const step = (50 / MUSIC_FADE_MS) * MUSIC_VOLUME;
    fadeTimer = window.setInterval(() => {
      a.volume = fadeStep(a.volume, target, step);
      if (a.volume === target) { stopFade(); done?.(); }
    }, 50);
  };

  let armed = false;
  /** 브라우저 자동 재생 제한: 켜짐으로 기억됐거나 재생이 막히면 다음 사용자 동작 뒤에 시작한다 */
  const armGesture = (): void => {
    if (armed) return;
    armed = true;
    const go = (e: Event): void => {
      if (e.target instanceof Node && btn.contains(e.target)) return; // 버튼 자체 클릭은 토글이 처리
      window.removeEventListener('pointerdown', go, true);
      window.removeEventListener('keydown', go, true);
      armed = false;
      if (wanted) start();
    };
    window.addEventListener('pointerdown', go, true);
    window.addEventListener('keydown', go, true);
  };

  function start(): void {
    if (!audio) {
      audio = new Audio();
      audio.preload = 'none';
      audio.loop = true;
      audio.src = bgmUrl(pickBgmKey());
    }
    const a = audio;
    a.volume = a.paused ? 0 : a.volume;
    a.play().then(() => { if (wanted) fadeTo(a, MUSIC_VOLUME); else a.pause(); })
      .catch(() => { if (wanted) armGesture(); }); // 자동 재생 막힘·로드 실패: 다음 동작에 다시 시도
  }
  function stop(): void {
    const a = audio;
    if (!a || a.paused) { stopFade(); return; }
    fadeTo(a, 0, () => a.pause());
  }

  btn.addEventListener('click', () => {
    wanted = !wanted;
    writeMusicPref(wanted);
    sync();
    if (wanted) start(); else stop();
  });

  document.addEventListener('visibilitychange', () => {
    if (document.hidden) { stopFade(); audio?.pause(); }
    else if (wanted && audio) start();
  });

  if (wanted) armGesture();
}
