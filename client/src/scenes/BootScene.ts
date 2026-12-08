import Phaser from 'phaser';
import { CHARACTER, MAP, PROP_ORDER, PROP_SIZE, TILESET, propKey, propUrl } from '../assets/manifest';

/** T6: 매니페스트 에셋을 로드하고 맵(ground)만 그린다. 씬 로직은 T7. */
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
  }

  create(): void {
    const map = this.make.tilemap({ key: MAP.key });
    const tileset = map.addTilesetImage(MAP.tilesetName, TILESET.key);
    if (!tileset) throw new Error('tileset not found in map');
    map.createLayer(MAP.layers.ground, tileset, 0, 0);
  }
}
