import type Phaser from 'phaser';
import { TILE_SIZE } from '../assets/manifest';
import { heartText } from '../game/notes';
import { labelPixels, notePixels } from '../game/notePixels';
import type { NoteInfo } from '../protocol';
import { paintPixels } from '../ui/notePaint';

/** 바닥 쪽지(depth 3: 캐릭터·소품 아래, 바닥 장식 위)와 하트 숫자 표(depth 1000: 캐릭터가 서 있어도 보인다, 날씨 연출 아래) */
const NOTE_DEPTH = 3;
const LABEL_DEPTH = 1000;

interface Item { img: Phaser.GameObjects.Image; heart: Phaser.GameObjects.Image | null; likes: number; mine: boolean }

export class NotesLayer {
  private items = new Map<number, Item>();

  constructor(private scene: Phaser.Scene) {}

  private texture(key: string, make: () => HTMLCanvasElement): string {
    if (!this.scene.textures.exists(key)) this.scene.textures.addCanvas(key, make());
    return key;
  }

  /** 새로 놓이거나 바뀐 쪽지(공감 수·내 쪽지 색)를 반영한다 */
  set(n: NoteInfo): void {
    let it = this.items.get(n.id);
    const noteKey = this.texture(n.mine ? 'note:mine' : 'note:other', () => paintPixels(notePixels(n.mine)));
    if (!it) {
      const img = this.scene.add.image(n.x * TILE_SIZE, n.y * TILE_SIZE, noteKey).setOrigin(0, 0).setDepth(NOTE_DEPTH);
      it = { img, heart: null, likes: -1, mine: n.mine };
      this.items.set(n.id, it);
    } else if (it.mine !== n.mine) {
      it.img.setTexture(noteKey);
      it.mine = n.mine;
    }
    if (it.likes === n.likes) return;
    it.likes = n.likes;
    const text = heartText(n.likes);
    if (!text) { it.heart?.destroy(); it.heart = null; return; }
    const key = this.texture(`noteheart:${text}`, () => paintPixels(labelPixels(text)));
    if (it.heart) it.heart.setTexture(key);
    else it.heart = this.scene.add.image(n.x * TILE_SIZE + TILE_SIZE / 2, n.y * TILE_SIZE + 6, key).setOrigin(0.5, 1).setDepth(LABEL_DEPTH);
  }

  remove(id: number): void {
    const it = this.items.get(id);
    if (!it) return;
    it.img.destroy();
    it.heart?.destroy();
    this.items.delete(id);
  }

  clear(): void {
    this.items.forEach((_, id) => this.remove(id));
  }

  /** 지금 화면에 그려진 쪽지 수(시험·확인용) */
  get count(): number { return this.items.size; }
}
