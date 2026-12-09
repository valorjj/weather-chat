import Phaser from 'phaser';
import { loadGameFont } from './assets/fonts';
import { MAP_COLS, MAP_ROWS, TILE_SIZE } from './assets/manifest';
import { pickZoom } from './game/viewScale';
import { failBoot, setBootProgress } from './ui/bootScreen';
import { BootScene } from './scenes/BootScene';
import { PlazaScene } from './scenes/PlazaScene';
import './style.css';

// 폰트 로딩이 끝난 뒤 씬을 시작한다. 실패해도 시스템 폰트로 계속 진행 (ADR-031)
// 내부 해상도를 정수 배(넓은 화면 2배, 좁은 화면 3배)로 키우고 PlazaScene에서 카메라 줌으로 맞춘다.
// 좁은 화면에서는 이 캔버스를 CSS로 폭에 맞춰 부드럽게 줄인다(ADR-012·033). autoCenter 미사용
const RENDER_ZOOM = pickZoom(window.innerWidth);
setBootProgress('font', 0);
void loadGameFont().then(() => {
  setBootProgress('assets', 0);
  return new Phaser.Game({
  type: Phaser.AUTO,
  parent: 'game',
  width: MAP_COLS * TILE_SIZE * RENDER_ZOOM, // 960 또는 1440
  height: MAP_ROWS * TILE_SIZE * RENDER_ZOOM, // 640 또는 960
  pixelArt: true,
  roundPixels: true,
  backgroundColor: '#1b1b24',
  scale: { mode: Phaser.Scale.NONE, zoom: 1 },
  scene: [BootScene, PlazaScene],
  });
}).catch(() => failBoot('시작하지 못했어요. 새로고침해 주세요.'));
