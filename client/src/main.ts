import Phaser from 'phaser';
import { MAP_COLS, MAP_ROWS, TILE_SIZE } from './assets/manifest';
import { BootScene } from './scenes/BootScene';
import { PlazaScene } from './scenes/PlazaScene';
import './style.css';

new Phaser.Game({
  type: Phaser.AUTO,
  parent: 'game',
  width: MAP_COLS * TILE_SIZE, // 480
  height: MAP_ROWS * TILE_SIZE, // 320
  pixelArt: true,
  roundPixels: true,
  backgroundColor: '#1b1b24',
  scale: { mode: Phaser.Scale.NONE, zoom: 2 }, // 정수 2배 유지, autoCenter 미사용 (ADR-012)
  scene: [BootScene, PlazaScene],
});
