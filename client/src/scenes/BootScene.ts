import Phaser from 'phaser';
import { CHARACTER, MAP, PROP_ORDER, PROP_SIZE, STAND_KEY, STAND_URL, TILESET, characterKey, characterUrl, propKey, propUrl } from '../assets/manifest';

/** 매니페스트 에셋을 로드한 뒤 PlazaScene으로 넘어간다. */
export class BootScene extends Phaser.Scene {
  constructor() {
    super('BootScene');
  }

  preload(): void {
    this.load.image(TILESET.key, TILESET.url);
    this.load.tilemapTiledJSON(MAP.key, MAP.url);
    for (let v = 0; v < CHARACTER.variants; v++) {
      this.load.spritesheet(characterKey(v), characterUrl(v), {
        frameWidth: CHARACTER.frameWidth,
        frameHeight: CHARACTER.frameHeight,
      });
    }
    for (const p of PROP_ORDER) {
      this.load.spritesheet(propKey(p), propUrl(p), { frameWidth: PROP_SIZE, frameHeight: PROP_SIZE });
    }
    this.load.image(STAND_KEY, STAND_URL);
  }

  create(): void {
    this.scene.start('PlazaScene');
  }
}
