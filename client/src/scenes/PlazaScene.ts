import Phaser from 'phaser';
import {
  CHARACTER, CHARACTER_KINDS, DEFAULT_CHARACTER_KIND, MAP, MAP_COLS, MAP_ROWS, TILE_SIZE, characterFrame, characterKey, characterSitKey, decorKey, isCharacterKind, isDecorName, type CharacterKind, type Direction,
} from '../assets/manifest';
import { characterVariant, playerVariant } from '../game/characterVariant';
import { DIR_DELTA, clampBubbleText, dirFromDelta, gridFromGids } from '../game/grid';
import { SEAT_DEPTH_OFFSET, SEAT_RISE_PX, SitIntent, benchBaseTiles, canSitAt, seatTileFor } from '../game/sit';
import { findPath, type Grid, type Tile } from '../game/pathfind';
import { BillboardLabels } from '../ui/billboardLabels';
import { BILLBOARD_H, BILLBOARD_W, billboardFrame, renderBillboard, type BillboardFrame } from '../game/billboard';
import { decideWeather, sameWeather, NO_WEATHER, type WeatherDecision } from '../game/weather';
import { WeatherFx } from '../game/weatherFx';
import { Traffic } from '../game/traffic';
import { TaxiStand } from '../game/taxi';
import { getBoard } from '../net/api';
import { forgetSessionNickname, planStart, rememberNickname } from '../net/nickname';
import { getSessionId } from '../net/session';
import { RoomSocket } from '../net/ws';
import type { BoardResponse, BoardSnapshot, Dir, Player, Role, ServerMessageOf } from '../protocol';
import { Banner } from '../ui/banner';
import { BoardPanel } from '../ui/boardPanel';
import { ChatBar } from '../ui/chatBar';
import { ChatLog } from '../ui/chatLog';
import { chatLine, historyToLines, joinNotice, reportNotice } from '../ui/chatLogModel';
import { hideBoot, setBootProgress } from '../ui/bootScreen';
import { focusKind, isModalOpen, isTyping, isTouchPrimary } from '../ui/dom';
import { EntityLabels } from '../ui/entityLabels';
import { loadCharacterColor, loadCharacterKind, saveCharacterColor, saveCharacterKind } from '../net/characterKind';
import { openAppearanceModal } from '../ui/appearanceModal';
import { showJoinModal, type JoinModal } from '../ui/joinModal';
import { CHAT_REJECT_MESSAGE, MOOD_LABEL } from '../ui/labels';
import { isReportModalOpen, openReportModal } from '../ui/reportModal';
import { decideShortcut } from '../ui/shortcuts';
import { openForecastWindow } from '../ui/forecastWindow';
import { showToast } from '../ui/toast';

const STEP_MS = 120;
const KEY_DIRS: Record<string, Dir> = {
  ArrowUp: 'up', ArrowDown: 'down', ArrowLeft: 'left', ArrowRight: 'right',
};

/** 걷기 애니메이션 키: 변형(시트)마다 따로 만든다 */
const walkKey = (kind: CharacterKind, variant: number, dir: Direction): string => `walk_${kind}_${variant}_${dir}`;

interface Entity {
  id: string;
  sprite: Phaser.GameObjects.Sprite;
  tile: Tile;
  dir: Dir;
  /** 캐릭터 종류(입장 때 선택, ADR-041)와 색 변형(표시 이름의 태그로 결정, ADR-035) */
  kind: CharacterKind;
  variant: number;
  /** 이 시각(Phaser time, ms)까지 이동 트윈 중 */
  movingUntil: number;
  /** 벤치에 앉은 상태(ADR-048). 논리 칸(tile)은 벤치 바로 아래 그대로이고 그림만 좌석 위치로 올린다 */
  sitting: boolean;
}

/** 광장 전광판: 오른쪽 약국 빌딩 윗부분(3칸x1칸 그림). 그림은 빌딩(depth 48) 바로 위에 올린다 (ADR-050) */
// 전광판은 날씨 연출(100_000)보다도 앞에 그린다: 비·눈 톤이 덮지 않게 (2026-12-09 사용자 피드백)
const BILLBOARD = { x: 362, y: 2, depth: 200_000 }; // 약국 지붕 위 간판 자리 (ADR-054)

const feet = (t: Tile) => ({ x: t.x * TILE_SIZE + TILE_SIZE / 2, y: t.y * TILE_SIZE + TILE_SIZE });

export class PlazaScene extends Phaser.Scene {
  private grid!: Grid;
  private entities = new Map<string, Entity>();
  private benches: Tile[] = [];
  private fx!: WeatherFx;
  private traffic!: Traffic;
  private taxiStand!: TaxiStand;
  private weather: WeatherDecision = NO_WEATHER;
  private billboardLabels!: BillboardLabels;
  private billboardTex!: Phaser.Textures.CanvasTexture;
  private billboardFrame: BillboardFrame = billboardFrame(null);

  private labels!: EntityLabels;
  private panel!: BoardPanel;
  private chatBar!: ChatBar;
  private chatLog!: ChatLog;
  private banner!: Banner;
  private joinModal: JoinModal | null = null;
  private porchBoard: BoardResponse | null = null;

  private socket: RoomSocket | null = null;
  private nickname = '';
  private myId = getSessionId();
  private role: Role | null = null;
  private welcomed = false;

  // 입력 상태
  private held: Dir[] = [];
  private queuedDir: Dir | null = null;
  private path: Tile[] = [];
  private lastMoveAt = -Infinity;
  private sitIntent = new SitIntent();
  /** 터치: 벤치를 눌러 그 앞 칸까지 걸어간 뒤 앉으려는 좌석 칸 */
  private pendingSeat: Tile | null = null;

  constructor() {
    super('PlazaScene');
  }

  create(): void {
    // 내부 해상도가 원본(480x320)의 정수 배이므로 카메라를 그만큼 확대해 지도 전체를 채운다(ADR-034)
    const zoom = this.scale.width / (MAP_COLS * TILE_SIZE);
    this.cameras.main.setZoom(zoom).centerOn((MAP_COLS * TILE_SIZE) / 2, (MAP_ROWS * TILE_SIZE) / 2);
    const map = this.make.tilemap({ key: MAP.key });
    const tileset = map.addTilesetImage(MAP.tilesetName, 'tiles');
    if (!tileset) throw new Error('tileset not found in map');
    map.createLayer(MAP.layers.ground, tileset, 0, 0);
    // decor: 투명 배경 표지판을 바닥 위에 겹친다. 캐릭터·받침(depth=y ≥ 16)보다 아래에 둔다
    map.createLayer(MAP.layers.decor, tileset, 0, 0)?.setDepth(1);
    // collision 레이어는 데이터만 읽고 그리지 않는다(보이지 않게 둠)
    const collision = map.getLayer(MAP.layers.collision);
    if (!collision) throw new Error('collision layer missing');
    this.grid = gridFromGids(collision.data.map((row) => row.map((t) => Math.max(0, t.index))));

    const objs = map.getObjectLayer(MAP.layers.objects)?.objects ?? [];
    const taxiSlots: { x: number; y: number }[] = [];
    for (const o of objs) {
      if (o.type === 'decor_image' && o.name === 'taxi') { taxiSlots.push({ x: o.x ?? 0, y: o.y ?? 0 }); continue; } // 택시는 TaxiStand가 그린다 (ADR-059)
      if (o.type === 'decor_image' && isDecorName(o.name)) {
        // 여러 칸 장식(빌딩·출구·가로등 등): 왼쪽 위 기준으로 놓고 그림 아래 가장자리 y로 depth 정렬한다.
        // 캐릭터 depth(=발밑 y)가 더 작으면(그림 뒤쪽 칸) 그림에 가려진다 (ADR-046)
        const img = this.add.image(o.x ?? 0, o.y ?? 0, decorKey(o.name)).setOrigin(0, 0);
        img.setDepth(o.name === 'foot_strip' ? 2 : img.y + img.height); // 발밑 띠는 캐릭터 아래 바닥에 깔린다 (ADR-054)
      }
      // prop_stand 오브젝트는 광장에 그리지 않는다: 소품은 현황판 '챙기면 좋은 것'에만 보인다 (ADR-048)
    }
    this.benches = benchBaseTiles(objs, TILE_SIZE);
    this.createAnimations();
    this.createBillboard();
    this.traffic = new Traffic(this);
    this.taxiStand = new TaxiStand(this, this.traffic, taxiSlots);
    this.fx = new WeatherFx(this, isTouchPrimary() || window.innerWidth < 960);

    this.labels = new EntityLabels();
    this.panel = new BoardPanel(() => this.openForecast());
    this.chatLog = new ChatLog((sid) => { this.labels.highlight(sid); });
    this.banner = new Banner();
    this.chatBar = new ChatBar((t) => this.socket?.send({ type: 'chat', text: t }), () => this.openReport(), () => this.openAppearance());
    this.panel.setStatus('입장 전');
    getBoard().then((b) => {
      this.porchBoard = b;
      this.joinModal?.setPorch(b); // 현관 현황(ADR-070): 모달이 먼저 떴어도 응답이 오면 채운다
      if (!this.welcomed) this.applyBoard(b);
    }).catch(() => undefined);

    // 캔버스가 CSS로 줄어들면(ADR-034) 탭 좌표 변환 배율을 다시 계산한다
    const stageObserver = typeof ResizeObserver !== 'undefined'
      ? new ResizeObserver(() => this.scale.refresh())
      : null;
    stageObserver?.observe(this.game.canvas);

    this.input.on('pointerdown', (p: Phaser.Input.Pointer) => this.onPointer(p));
    this.input.on('pointermove', (p: Phaser.Input.Pointer) => {
      this.input.setDefaultCursor(this.onBillboard(p) ? 'pointer' : '');
    });
    window.addEventListener('keydown', this.onKeyDown);
    window.addEventListener('keyup', this.onKeyUp);
    window.addEventListener('blur', this.releaseKeys);
    this.events.once('shutdown', () => {
      stageObserver?.disconnect();
      window.removeEventListener('keydown', this.onKeyDown);
      window.removeEventListener('keyup', this.onKeyUp);
      window.removeEventListener('blur', this.releaseKeys);
    });

    const start = planStart();
    if (start.autoJoin) { setBootProgress('connect', 0.5); this.join(start.autoJoin, loadCharacterKind()); } // ADR-022: 같은 탭 새로고침은 모달 없이 재입장
    else this.openJoinModal(start.prefill);
  }

  private openJoinModal(prefill: string): JoinModal {
    if (!this.joinModal) {
      this.joinModal = showJoinModal((nick, kind) => this.join(nick, kind), prefill);
      this.joinModal.setPorch(this.porchBoard);
    }
    hideBoot(); // 입장 모달이 떴으니 로딩 화면을 치운다
    return this.joinModal;
  }

  // ---------------------------------------------------------------- 접속

  private join(nickname: string, character: CharacterKind): void {
    this.nickname = nickname;
    this.joinModal?.setBusy(true, '연결 중…');
    let settled = false; // welcome 또는 join 오류를 받은 뒤의 종료 이벤트는 무시
    const socket = new RoomSocket({ sessionId: this.myId, nickname, character, color: loadCharacterColor() });
    this.socket = socket;

    socket.on('welcome', (m) => { settled = true; this.onWelcome(m); });
    socket.on('error', (m) => {
      if (!this.welcomed && m.code !== 'room_full') {
        settled = true;
        socket.close();
        const invalid = m.code === 'invalid_nickname';
        if (invalid) forgetSessionNickname();
        const msg = invalid
          ? '사용할 수 없는 닉네임이에요. 다른 닉네임을 입력해 주세요.'
          : '입장하지 못했어요. 잠시 후 다시 시도해 주세요.';
        const modal = this.openJoinModal(invalid ? '' : nickname);
        modal.setBusy(false);
        modal.setError(msg);
        return;
      }
      if (m.code === 'room_full') this.fatal('광장이 가득 차서 입장할 수 없어요.');
      else if (m.code === 'replaced') this.fatal('다른 탭에서 같은 세션으로 접속해 연결이 종료됐어요.');
    });
    socket.on('player_joined', (m) => {
      this.upsertPlayer(m.player);
      this.chatLog.add(joinNotice(m.player.nickname, Date.now()));
    });
    socket.on('player_updated', (m) => this.upsertPlayer(m.player));
    socket.on('player_sat', (m) => this.onPlayerSat(m));
    socket.on('sit_rejected', () => { const me = this.entities.get(this.myId); if (me?.sitting) this.standUp(me); });
    socket.on('appearance_rejected', () => showToast('외형은 잠시 뒤에 다시 바꿀 수 있어요.'));
    socket.on('player_left', (m) => this.removeEntity(m.session_id));
    socket.on('player_moved', (m) => this.onPlayerMoved(m));
    socket.on('move_rejected', (m) => this.onMoveRejected(m));
    socket.on('chat', (m) => {
      this.labels.showBubble(m.session_id, clampBubbleText(m.text));
      this.chatLog.add(chatLine(m, Date.now()));
    });
    socket.on('chat_rejected', (m) => showToast(CHAT_REJECT_MESSAGE[m.reason] ?? '채팅을 보내지 못했어요'));
    socket.on('capacity', (m) => this.showSpectatorBanner(m.player_count, m.capacity, m.seat_available));
    socket.on('promoted', (m) => this.onPromoted(m));
    socket.on('promote_rejected', (m) =>
      showToast(m.reason === 'full' ? '방금 자리가 찼어요. 조금 뒤에 다시 시도해 주세요.' : '이미 입장한 상태예요.'));
    socket.on('report_added', (m) => {
      this.applyBoard(m.board);
      this.chatLog.add(reportNotice(m.report.nickname, MOOD_LABEL[m.report.weather_mood] ?? '', m.report.summary_line, Date.now()));
    });
    socket.on('board_updated', (m) => this.applyBoard(m.board));

    socket.onClose((final) => {
      if (settled && !this.welcomed) return;
      if (!final) {
        this.panel.setStatus('연결이 끊겼어요. 다시 연결하는 중…');
        if (!this.welcomed) this.joinModal?.setBusy(true, '다시 연결하는 중…');
        return;
      }
      if (this.welcomed) this.fatal('서버와 연결이 끊겼어요.');
      else {
        const modal = this.openJoinModal(nickname);
        modal.setBusy(false);
        modal.setError('서버에 연결할 수 없어요. 서버가 켜져 있는지 확인해 주세요.');
      }
    });
    socket.onOpen(() => this.panel.setStatus('연결됨'));
    socket.connect();
  }

  private fatal(message: string): void {
    hideBoot();
    this.panel.setStatus('연결 종료');
    this.banner.showFatal(message);
    this.chatBar.setMode('disabled');
    this.releaseKeys();
  }

  private onWelcome(m: ServerMessageOf<'welcome'>): void {
    // 재접속 시 상태를 서버 기준으로 다시 만든다
    this.welcomed = true;
    hideBoot();
    this.entities.forEach((e) => e.sprite.destroy());
    this.entities.clear();
    this.labels.clear();
    this.path = [];
    this.joinModal?.close();
    this.joinModal = null;
    this.nickname = m.you.nickname;
    rememberNickname(m.you.nickname);
    this.myId = m.you.session_id;
    this.role = m.you.role;
    this.chatLog.setMyId(this.myId);
    this.chatLog.reset(historyToLines(m.recent_chat, Date.now()));
    this.chatLog.show(true);
    m.players.forEach((p) => this.upsertPlayer(p));
    this.applyBoard(m.board);
    this.panel.setStatus('연결됨');
    this.applyRole(m.player_count, m.capacity, m.player_count < m.capacity);
    // 터치 기기에는 키보드 안내가 없으므로 첫 입장 때 한 번만 조작법을 알려 준다
    if (this.role === 'player' && isTouchPrimary() && !this.touchHintShown) {
      this.touchHintShown = true;
      showToast('지도를 눌러 움직이고, 오른쪽 아래 우산 버튼으로 날씨를 알려 주세요.', 4000);
    }
  }
  private touchHintShown = false;

  private applyRole(playerCount: number, capacity: number, seat: boolean): void {
    if (this.role === 'player') {
      this.chatBar.setMode('player');
      this.banner.hide();
    } else {
      this.chatBar.setMode('spectator');
      this.showSpectatorBanner(playerCount, capacity, seat);
    }
  }

  private showSpectatorBanner(count: number, capacity: number, seat: boolean): void {
    if (this.role !== 'spectator') return;
    this.banner.showSpectator(count, capacity, seat, () => this.socket?.send({ type: 'promote' }));
  }

  private onPromoted(m: ServerMessageOf<'promoted'>): void {
    this.role = m.you.role;
    this.upsertPlayer(m.player);
    this.chatBar.setMode('player');
    this.banner.hide();
    showToast(isTouchPrimary()
      ? '입장했어요! 지도를 눌러 움직이고, 오른쪽 아래 우산 버튼으로 날씨를 알려 주세요.'
      : '입장했어요! 방향키나 클릭으로 움직여 보세요.', isTouchPrimary() ? 4000 : 2500);
  }

  // ---------------------------------------------------------------- 보드·소품

  private applyBoard(board: BoardSnapshot): void {
    const decision = decideWeather({ moodCounts: board.mood_counts, dominantMood: board.dominant_mood, kma: board.kma });
    if (!sameWeather(decision, this.weather)) this.fx.set(decision);
    this.weather = decision;
    this.panel.update(board, decision);
    this.billboardFrame = billboardFrame(board.kma);
    this.drawBillboard(this.billboardFrame);
  }

  // ---------------------------------------------------------------- 전광판 (ADR-050)

  private createBillboard(): void {
    this.billboardTex = this.textures.createCanvas('billboard', BILLBOARD_W, BILLBOARD_H)!;
    this.add.image(BILLBOARD.x, BILLBOARD.y, 'billboard').setOrigin(0, 0).setDepth(BILLBOARD.depth);
    this.billboardLabels = new BillboardLabels(BILLBOARD);
    this.drawBillboard(this.billboardFrame);
  }

  private drawBillboard(frame: BillboardFrame): void {
    if (!this.billboardTex) return;
    const ctx = this.billboardTex.getContext();
    ctx.clearRect(0, 0, BILLBOARD_W, BILLBOARD_H);
    for (const [x, y, c] of renderBillboard(frame)) { ctx.fillStyle = c; ctx.fillRect(x, y, 1, 1); }
    this.billboardTex.refresh();
    this.billboardLabels?.set(frame);
  }


  /** 전광판 탭 판정은 터치를 위해 사방 4px 넉넉하게 */
  private onBillboard(p: Phaser.Input.Pointer): boolean {
    return p.worldX >= BILLBOARD.x - 4 && p.worldX < BILLBOARD.x + BILLBOARD_W + 4
      && p.worldY >= BILLBOARD.y - 4 && p.worldY < BILLBOARD.y + BILLBOARD_H + 4;
  }

  private openForecast(): void {
    if (isModalOpen()) return;
    openForecastWindow({ onOpen: () => this.releaseKeys(), onGoBoard: () => this.panel.focusKma() });
  }

  private openReport(): void {
    if (!this.welcomed || isModalOpen()) return;
    this.releaseKeys();
    openReportModal(this.nickname);
  }

  // ---------------------------------------------------------------- 캐릭터

  private createAnimations(): void {
    for (const kind of CHARACTER_KINDS) {
      for (let v = 0; v < CHARACTER.variants; v++) {
        for (const dir of CHARACTER.directions) {
          const key = walkKey(kind, v, dir);
          if (this.anims.exists(key)) continue;
          this.anims.create({
            key,
            frames: CHARACTER.walkColumns.map((c) => ({ key: characterKey(kind, v), frame: characterFrame(dir, c) })),
            frameRate: CHARACTER.walkFrameRate,
            repeat: -1,
          });
        }
      }
    }
  }

  private upsertPlayer(p: Player): void {
    const existing = this.entities.get(p.session_id);
    const kind: CharacterKind = isCharacterKind(p.character) ? p.character : DEFAULT_CHARACTER_KIND; // 구버전 서버 응답 대비
    const variant = playerVariant(p);
    if (existing) {
      // 외형만 바뀐 알림(player_updated)은 이동 중인 위치·방향을 건드리지 않는다
      if (existing.kind !== kind || existing.variant !== variant) this.applyAppearance(existing, kind, variant);
      return;
    }
    const pos = feet({ x: p.x, y: p.y });
    const sprite = this.add.sprite(pos.x, pos.y, characterKey(kind, variant), characterFrame(p.dir, CHARACTER.idleColumn)).setOrigin(0.5, 1);
    const ent: Entity = { id: p.session_id, sprite, tile: { x: p.x, y: p.y }, dir: p.dir, kind, variant, movingUntil: 0, sitting: false };
    this.entities.set(p.session_id, ent);
    if (p.sitting) this.sitDown(ent);
    this.labels.add(p.session_id, p.nickname, p.session_id === this.myId);
  }

  /** 위치·이동 상태를 유지한 채 텍스처와 걷기 애니메이션만 바꾼다 (ADR-047) */
  private applyAppearance(e: Entity, kind: CharacterKind, variant: number): void {
    e.kind = kind;
    e.variant = variant;
    if (e.sitting) e.sprite.setTexture(characterSitKey(kind, variant));
    else if (e.movingUntil) e.sprite.anims.play(walkKey(kind, variant, e.dir as Direction), true);
    else {
      e.sprite.anims.stop();
      e.sprite.setTexture(characterKey(kind, variant), characterFrame(e.dir, CHARACTER.idleColumn));
    }
  }

  private openAppearance(): void {
    if (!this.welcomed || this.role === null || isModalOpen()) return;
    this.releaseKeys();
    const me = this.entities.get(this.myId);
    openAppearanceModal(
      { kind: me?.kind ?? loadCharacterKind(), color: me?.variant ?? loadCharacterColor() ?? characterVariant(this.nickname) },
      (kind, color) => {
        saveCharacterKind(kind);
        saveCharacterColor(color);
        this.socket?.setAppearance(kind, color);
        this.socket?.send({ type: 'appearance', kind, color });
      },
    );
  }

  /** 벤치에 앉은 모습: 같은 칸에서 그림만 좌석 높이로 올리고 앉은 프레임을 보인다 */
  private sitDown(e: Entity): void {
    this.tweens.killTweensOf(e.sprite);
    const pos = feet(e.tile);
    e.sprite.anims.stop();
    e.sprite.setTexture(characterSitKey(e.kind, e.variant));
    e.sprite.setPosition(pos.x, pos.y - SEAT_RISE_PX);
    e.sitting = true;
    e.dir = 'down';
    e.movingUntil = 0;
  }

  /** 일어서기: 원래 칸(벤치 아래)으로 돌아와 대기 프레임 */
  private standUp(e: Entity): void {
    if (!e.sitting) return;
    e.sitting = false;
    const pos = feet(e.tile);
    e.sprite.setTexture(characterKey(e.kind, e.variant), characterFrame(e.dir, CHARACTER.idleColumn));
    e.sprite.setPosition(pos.x, pos.y);
  }

  private onPlayerSat(m: ServerMessageOf<'player_sat'>): void {
    const e = this.entities.get(m.session_id);
    if (!e || e.sitting === m.sitting) return;
    if (m.sitting) {
      if (e.tile.x !== m.x || e.tile.y !== m.y) this.teleport(e, { x: m.x, y: m.y }, m.dir);
      this.sitDown(e);
    } else this.standUp(e);
  }

  private requestSit(me: Entity): void {
    if (me.sitting || this.role !== 'player' || !canSitAt(this.benches, me.tile.x, me.tile.y)) return;
    if (!this.socket?.send({ type: 'sit', sitting: true })) return;
    this.sitIntent.reset();
    this.path = [];
    this.pendingSeat = null;
    this.sitDown(me);
  }

  private removeEntity(id: string): void {
    const e = this.entities.get(id);
    if (!e) return;
    this.tweens.killTweensOf(e.sprite);
    e.sprite.destroy();
    this.entities.delete(id);
    this.labels.remove(id);
  }

  /** 트윈 없이 즉시 위치 설정 (서버 기준 복귀) */
  private teleport(e: Entity, tile: Tile, dir: Dir): void {
    this.tweens.killTweensOf(e.sprite);
    e.sitting = false;
    const pos = feet(tile);
    e.sprite.setPosition(pos.x, pos.y);
    e.tile = { ...tile };
    e.dir = dir;
    e.movingUntil = 0;
    e.sprite.anims.stop();
    e.sprite.setFrame(characterFrame(dir, CHARACTER.idleColumn));
  }

  /** 120ms 트윈 + 방향별 걷기 애니메이션 */
  private moveEntity(e: Entity, tile: Tile, dir: Dir): void {
    this.standUp(e); // 앉아 있었다면 원래 칸에서 일어난 뒤 걷는다
    this.tweens.killTweensOf(e.sprite);
    const pos = feet(tile);
    e.tile = { ...tile };
    e.dir = dir;
    e.movingUntil = this.time.now + STEP_MS;
    e.sprite.anims.play(walkKey(e.kind, e.variant, dir as Direction), true);
    this.tweens.add({ targets: e.sprite, x: pos.x, y: pos.y, duration: STEP_MS, ease: 'Linear' });
  }

  private onPlayerMoved(m: ServerMessageOf<'player_moved'>): void {
    if (m.session_id === this.myId && this.role === 'player') return; // 낙관적 이동으로 이미 반영
    const e = this.entities.get(m.session_id);
    if (e) this.moveEntity(e, { x: m.x, y: m.y }, m.dir);
  }

  private onMoveRejected(m: ServerMessageOf<'move_rejected'>): void {
    const me = this.entities.get(this.myId);
    this.path = [];
    this.queuedDir = null;
    this.pendingSeat = null;
    if (me) this.teleport(me, { x: m.x, y: m.y }, m.dir);
  }

  // ---------------------------------------------------------------- 입력

  private inputBlocked(): boolean {
    return isModalOpen() || isTyping();
  }

  private onKeyDown = (ev: KeyboardEvent): void => {
    // 단축키(ADR-038): / 채팅, Cmd·Ctrl·Alt+Enter 제보, Esc 입력 해제. 모달 안의 Esc·제출은 reportModal이 처리
    const act = decideShortcut(ev, {
      touch: isTouchPrimary(),
      welcomed: this.welcomed,
      role: this.welcomed ? this.role : null,
      focus: focusKind(),
      modal: isReportModalOpen() ? 'report' : isModalOpen() ? 'other' : 'none',
    });
    if (act === 'focus-chat') { ev.preventDefault(); this.chatBar.focus(); return; }
    if (act === 'open-report') { ev.preventDefault(); this.openReport(); return; }
    if (act === 'open-forecast') { ev.preventDefault(); this.openForecast(); return; }
    if (act === 'blur-input') { ev.preventDefault(); (document.activeElement as HTMLElement).blur(); return; }
    if (this.inputBlocked() || !this.welcomed) return;
    const dir = KEY_DIRS[ev.key];
    if (dir) {
      ev.preventDefault();
      if (!ev.repeat) {
        this.held = this.held.filter((d) => d !== dir).concat(dir);
        this.queuedDir = dir;
        this.path = [];
      }
      return;
    }
    if (ev.key === ' ' && !ev.repeat) {
      ev.preventDefault();
      if (this.entities.get(this.myId)) this.openReport(); // 게시판은 없앴다: 스페이스로 바로 제보 (ADR-055)
    } else if (ev.key === 'Enter' && this.role === 'player') {
      ev.preventDefault();
      this.chatBar.focus();
    }
  };

  private onKeyUp = (ev: KeyboardEvent): void => {
    const dir = KEY_DIRS[ev.key];
    if (dir) this.held = this.held.filter((d) => d !== dir);
  };

  private releaseKeys = (): void => {
    this.held = [];
    this.queuedDir = null;
  };

  private onPointer(p: Phaser.Input.Pointer): void {
    if (isTyping()) (document.activeElement as HTMLElement).blur();
    if (isModalOpen()) return;
    if (this.onBillboard(p)) { this.openForecast(); return; } // 전광판을 누르면 시간대별 예보 창(ADR-053)
    if (!this.welcomed) return;
    const tile = { x: Math.floor(p.worldX / TILE_SIZE), y: Math.floor(p.worldY / TILE_SIZE) };
    const me = this.entities.get(this.myId);
    if (me && tile.x === me.tile.x && tile.y === me.tile.y) { this.openAppearance(); return; } // 내 캐릭터를 누르면 꾸미기
    if (this.role !== 'player' || !me) return;
    this.pendingSeat = null;
    const bench = this.benches.find((b) => b.x === tile.x && b.y === tile.y);
    if (bench) {
      // 벤치를 누르면 그 앞 칸까지 걸어가 앉는다(터치용, ADR-048)
      const seat = seatTileFor(bench);
      if (me.tile.x === seat.x && me.tile.y === seat.y) { this.requestSit(me); return; }
      this.path = findPath(this.grid, me.tile, seat);
      if (this.path.length) this.pendingSeat = seat;
      return;
    }
    this.path = findPath(this.grid, me.tile, tile);
  }

  /** 120ms마다 한 타일: 키 입력 우선, 없으면 클릭 경로 */
  private stepLocal(time: number): void {
    const me = this.entities.get(this.myId);
    if (!me || this.role !== 'player' || this.inputBlocked()) return;
    if (time - this.lastMoveAt < STEP_MS) return;

    if (this.pendingSeat && !this.path.length) {
      // 터치: 벤치 앞 칸에 도착했으면 앉는다
      const seat = this.pendingSeat;
      this.pendingSeat = null;
      if (me.tile.x === seat.x && me.tile.y === seat.y && time >= me.movingUntil) { this.requestSit(me); return; }
    }

    let dir: Dir | null = this.queuedDir ?? this.held[this.held.length - 1] ?? null;
    this.queuedDir = null;
    let fromPath = false;
    if (!dir && this.path.length) {
      const next = this.path[0];
      dir = dirFromDelta(next.x - me.tile.x, next.y - me.tile.y);
      fromPath = true;
      if (!dir) { this.path = []; return; } // 어긋남(서버 복귀 등): 경로 취소
    }
    if (!dir) return;
    if (dir !== 'up') this.sitIntent.reset();
    const wasSitting = me.sitting;
    if (me.sitting) {
      if (dir === 'up') { this.queuedDir = null; return; } // 앉은 채 벤치 쪽 키는 그대로 앉아 있는다
      this.standUp(me);
    }

    const d = DIR_DELTA[dir];
    const target = { x: me.tile.x + d.x, y: me.tile.y + d.y };
    if (this.grid.blocked(target.x, target.y)) {
      // 벽: 이동하지 않고 그 방향을 바라본다
      if (fromPath) this.path = [];
      if (dir === 'up' && !fromPath && canSitAt(this.benches, me.tile.x, me.tile.y) && this.sitIntent.blockedUp(time)) {
        this.requestSit(me); // 벤치 쪽(위) 방향키를 계속 누르면 앉는다
        return;
      }
      if (wasSitting) this.socket?.send({ type: 'sit', sitting: false }); // 막힌 쪽으로는 못 걷지만 일어서기는 알린다
      me.dir = dir;
      if (time >= me.movingUntil) me.sprite.setFrame(characterFrame(dir, CHARACTER.idleColumn));
      return;
    }
    if (!this.socket?.send({ type: 'move', x: target.x, y: target.y })) { this.path = []; return; }
    if (fromPath) this.path.shift();
    this.lastMoveAt = time;
    this.moveEntity(me, target, dir);
  }

  /** 횡단보도(13~16열, 차도 12~16행)에 캐릭터가 있으면 버스가 그 앞에서 기다린다 (ADR-058) */
  private crosswalkBusy(): boolean {
    for (const e of this.entities.values()) {
      if (e.tile.x >= 13 && e.tile.x <= 16 && e.tile.y >= 12 && e.tile.y <= 16) return true;
    }
    return false;
  }

  update(time: number, delta: number): void {
    this.stepLocal(time);
    this.fx.update(time, delta);
    const busy = this.crosswalkBusy();
    this.traffic.update(delta, busy);
    this.taxiStand.update(delta, busy);
    for (const e of this.entities.values()) {
      // depth = y (발밑 기준 정렬). 앉으면 벤치 그림(아래 가장자리 = 벤치 앞 칸 윗변) 위에 그린다
      e.sprite.setDepth(e.sitting ? e.tile.y * TILE_SIZE + SEAT_DEPTH_OFFSET : e.sprite.y);
      if (e.movingUntil && time >= e.movingUntil) {
        e.movingUntil = 0;
        e.sprite.anims.stop();
        e.sprite.setFrame(characterFrame(e.dir, CHARACTER.idleColumn));
      }
      this.labels.setPosition(e.id, e.sprite.x, e.sprite.y - (CHARACTER.frameHeight - (e.sitting ? CHARACTER.sitHeadTop : CHARACTER.headTop)) - 2);
    }
  }
}
