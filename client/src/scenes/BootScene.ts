import Phaser from 'phaser';
import { failBoot, setBootProgress } from '../ui/bootScreen';
import { ANIMAL, catSheetKey, catSheetUrl, CHARACTER, DECOR_NAMES, decorKey, decorUrl, CHARACTER_KINDS, MAP, PROP_ORDER, PROP_SIZE, TILESET, characterKey, characterSitKey, characterSitUrl, characterUrl, propKey, propUrl } from '../assets/manifest';

/** 매니페스트 에셋을 로드한 뒤 PlazaScene으로 넘어간다. */
export class BootScene extends Phaser.Scene {
  private failed: string[] = [];

  constructor() {
    super('BootScene');
  }

  preload(): void {
    // 실제 로딩 진행도를 첫 로딩 화면 막대에 반영한다(ADR-038)
    this.failed = [];
    this.load.on('progress', (v: number) => setBootProgress('assets', v));
    this.load.on('loaderror', (file: Phaser.Loader.File) => this.failed.push(file.key));
    this.load.image(TILESET.key, TILESET.url);
    this.load.tilemapTiledJSON(MAP.key, MAP.url);
    for (const n of DECOR_NAMES) this.load.image(decorKey(n), decorUrl(n));
    for (const kind of CHARACTER_KINDS) {
      for (let v = 0; v < CHARACTER.variants; v++) {
        this.load.spritesheet(characterKey(kind, v), characterUrl(kind, v), {
          frameWidth: CHARACTER.frameWidth,
          frameHeight: CHARACTER.frameHeight,
        });
        this.load.image(characterSitKey(kind, v), characterSitUrl(kind, v)); // 벤치에 앉은 자세 (ADR-048)
      }
    }
    this.load.spritesheet(ANIMAL.pigeon.key, ANIMAL.pigeon.url, { frameWidth: ANIMAL.pigeon.frameWidth, frameHeight: ANIMAL.pigeon.frameHeight }); // 광장 동물 (T58)
    for (const coat of ANIMAL.cat.coats) this.load.spritesheet(catSheetKey(coat), catSheetUrl(coat), { frameWidth: ANIMAL.cat.frameWidth, frameHeight: ANIMAL.cat.frameHeight });
    for (const p of PROP_ORDER) {
      this.load.spritesheet(propKey(p), propUrl(p), { frameWidth: PROP_SIZE, frameHeight: PROP_SIZE });
    }
  }

  create(): void {
    if (this.failed.length > 0) {
      // 에셋이 빠진 채로 시작하면 광장 장면이 깨지므로, 안내와 새로고침 버튼을 보인다
      failBoot('그림을 불러오지 못했어요. 새로고침해 주세요.');
      return;
    }
    setBootProgress('connect', 0);
    this.scene.start('PlazaScene');
  }
}
