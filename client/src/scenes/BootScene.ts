import Phaser from 'phaser';
import { CHARACTER, MAP, PROP_ORDER, PROP_SIZE, STAND_KEY, STAND_URL, TILESET, propKey, propUrl } from '../assets/manifest';

/** 매니페스트 에셋을 로드한 뒤 PlazaScene으로 넘어간다. */
export class BootScene extends Phaser.Scene {
  constructor() {
    super('BootScene');
  }

  preload(): void {
    this.load.image(TILESET.key, TILESET.url);
    this.load.tilemapTiledJSON(MAP.key, MAP.url);
    this.load.spritesheet(CHARACTER.key, CHARACTER.url, {
      frameWidth: CHARACTER.frameWidth,
      frameHeight: CHARACTER.frameHeight,
    });
    for (const p of PROP_ORDER) {
      this.load.spritesheet(propKey(p), propUrl(p), { frameWidth: PROP_SIZE, frameHeight: PROP_SIZE });
    }
    this.load.image(STAND_KEY, STAND_URL);
  }

  create(): void {
    this.scene.start('PlazaScene');
  }
}
