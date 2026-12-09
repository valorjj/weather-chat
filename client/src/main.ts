import Phaser from 'phaser';
import { loadGameFont } from './assets/fonts';
import { MAP_COLS, MAP_ROWS, TILE_SIZE } from './assets/manifest';
import { BootScene } from './scenes/BootScene';
import { PlazaScene } from './scenes/PlazaScene';
import './style.css';

// 폰트 로딩이 끝난 뒤 씬을 시작한다. 실패해도 시스템 폰트로 계속 진행 (ADR-031)
void loadGameFont().then(() => new Phaser.Game({
  type: Phaser.AUTO,
  parent: 'game',
  width: MAP_COLS * TILE_SIZE, // 480
  height: MAP_ROWS * TILE_SIZE, // 320
  pixelArt: true,
  roundPixels: true,
  backgroundColor: '#1b1b24',
  scale: { mode: Phaser.Scale.NONE, zoom: 2 }, // 정수 2배 유지, autoCenter 미사용 (ADR-012)
  scene: [BootScene, PlazaScene],
}));
