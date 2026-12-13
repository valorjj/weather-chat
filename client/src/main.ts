import Phaser from 'phaser';
import { loadGameFont } from './assets/fonts';
import { captureInviteFromUrl } from './net/inviteEntry';
import { MAP_COLS, MAP_ROWS, TILE_SIZE } from './assets/manifest';
import { pickViewZoom } from './game/viewScale';
import { failBoot, setBootProgress } from './ui/bootScreen';
import { BootScene } from './scenes/BootScene';
import { PlazaScene } from './scenes/PlazaScene';
import { setupFeedbackButton } from './ui/feedbackButton';
import { setupMusic } from './ui/music';
import './style.css';
import './ui/cursor.css';
import './ui/usedToast.css';
import './ui/collection.css';

// 초대 링크(/?invite=토큰)는 가장 먼저 주소창에서 지운다(토큰은 메모리에만, ADR-160)
captureInviteFromUrl();

// 폰트 로딩이 끝난 뒤 씬을 시작한다. 실패해도 시스템 폰트로 계속 진행 (ADR-031)
// 내부 해상도를 정수 배(넓은 화면 2배, 좁은 화면 3배)로 키우고 PlazaScene에서 카메라 줌으로 맞춘다.
// 좁은 화면에서는 이 캔버스를 CSS로 폭에 맞춰 부드럽게 줄인다(ADR-012·033). autoCenter 미사용
// 넓은 화면(960px~)은 현황판·채팅줄을 뺀 공간에 맞는 가장 큰 정수 배율(2~4), 휴대폰은 3배 (ADR-099)
const currentZoom = (): number => pickViewZoom(window.innerWidth, window.innerHeight);
let renderZoom = currentZoom();
/** CSS가 캔버스·채팅줄·현황판 크기를 이 값으로 잡는다(휴대폰 폭 규칙은 CSS가 따로 덮는다) */
const applyZoomVar = (z: number): void => { document.documentElement.style.setProperty('--zoom', String(z)); };
applyZoomVar(renderZoom);
setupMusic();
setupFeedbackButton();
setBootProgress('font', 0);
void loadGameFont().then(() => {
  setBootProgress('assets', 0);
  const game = new Phaser.Game({
  type: Phaser.AUTO,
  parent: 'game',
  width: MAP_COLS * TILE_SIZE * renderZoom, // 960 또는 1440
  height: MAP_ROWS * TILE_SIZE * renderZoom, // 640 또는 960
  pixelArt: true,
  roundPixels: true,
  backgroundColor: '#1b1b24',
  scale: { mode: Phaser.Scale.NONE, zoom: 1 },
  scene: [BootScene, PlazaScene],
  });
  // 창 크기가 바뀌면 배율을 다시 계산(디바운스). 캔버스 내부 해상도만 바꾸고 PlazaScene이 'resize'로 카메라 줌을 맞춘다
  let timer: number | undefined;
  window.addEventListener('resize', () => {
    window.clearTimeout(timer);
    timer = window.setTimeout(() => {
      const z = currentZoom();
      if (z === renderZoom) return;
      renderZoom = z;
      applyZoomVar(z);
      game.scale.resize(MAP_COLS * TILE_SIZE * z, MAP_ROWS * TILE_SIZE * z);
    }, 150);
  });
  return game;
}).catch(() => failBoot('시작하지 못했어요. 새로고침해 주세요.'));
