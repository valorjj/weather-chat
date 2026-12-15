import Phaser from 'phaser';
import {
  CHARACTER, CHARACTER_KINDS, DEFAULT_CHARACTER_KIND, MAP, MAP_COLS, MAP_ROWS, TILE_SIZE, characterFrame, characterKey, characterSitKey, characterSitBackKey, characterSitBackUrl, characterSitUrl, characterUrl, TILESETS, decorKey, decorUrl, familyOfPlace, isCharacterKind, isDecorName, isGroundDecor, mapKeyOfPlace, mapUrlOfPlace, variantDecorNames, type TemplateFamily, wardrobeKey, wardrobeSitKey, wardrobeSitBackKey, wardrobeUrl, CHARACTER_VARIANTS, OFFICE_SUIT_LAYERS, type CharacterKind, type Direction, type WardrobePart,
} from '../assets/manifest';
import { characterVariant, playerVariant } from '../game/characterVariant';
import { MoveSync } from '../game/moveSync';
import { DIR_DELTA, clampBubbleText, dirFromDelta, gridFromGids } from '../game/grid';
import { SEAT_DEPTH_OFFSET, SEAT_RISE_PX, SitIntent, benchBaseTiles, canSitAt, isNorthSeat, northSeatTiles, seatTileFor } from '../game/sit';
import { windowPieces } from '../game/officeWindows';
import { findPath, type Grid, type Tile } from '../game/pathfind';
import { BillboardLabels } from '../ui/billboardLabels';
import { BILLBOARD_H, BILLBOARD_W, billboardFrame, renderBillboard, type BillboardFrame } from '../game/billboard';
import { decideWeather, sameWeather, NO_WEATHER, type WeatherDecision } from '../game/weather';
import { NO_OUTFIT, hairBodyId, headRisePx, layerParts, recommendedKeys, sameOutfit, sanitizeOutfit } from '../game/wardrobe';
import { WeatherFx, prefersReducedMotion } from '../game/weatherFx';
import { GapFx, type GapActor } from '../game/gapFx';
import { NO_GAP_FX, gapDemoFromQuery, gapFxPlan, gapView, type GapFxPlan } from '../game/gapView';
import { Animals } from '../game/animalsFx';
import { NIGHT_LIGHT } from '../game/animals';
import { TodFx } from '../game/todFx';
import { EUL_TABLE_BULB } from '../game/eulNight';
import { HANOK_LANTERN_HEAD } from '../game/hanokNight';
import { coordOf, parseTod } from '../game/timeOfDay';
import { Traffic, crosswalkSpan } from '../game/traffic';
import type { SignalState } from '../game/signal';
import { parseMapFeatures, pointInRect, tileInRect, type MapFeatures } from '../game/mapFeatures';
import { TaxiStand } from '../game/taxi';
import { PlaceSignView } from '../game/placeSignView';
import { DEFAULT_PLACE_SIGN, placeSignInfoOf, type PlaceSignInfo } from '../game/placeSign';
import { lineStyle } from '../game/subwaySign';
import { SHELL_H, SHELL_W, tintShellData } from '../game/subwayTint';
import { SIGN_DEMOS, signDemoFromQuery } from '../game/placeSignDemo';
import { getBoard, getDiary, getPlaces, getPlacesSummary } from '../net/api';
import {
  DEFAULT_PLACE_ID, FALLBACK_TABLE, findPlace, loadLastPlace, loadSessionPlace, loadPlacesTable, placeFromSearch, placeTitle, regionOf, saveLastPlace,
  setCurrentPlace, type PlaceInfo, type PlacesSummary, type PlacesTable,
} from '../net/places';
import { forgetSessionNickname, planStart, rememberNickname, stripTag } from '../net/nickname';
import { getSessionId } from '../net/session';
import { AppearanceSender } from '../net/appearanceSender';
import { loadOutfit, saveOutfit } from '../net/outfit';
import { ensureCollectionKey, loadCarried, peekCollectionKey, saveCarried } from '../net/collectionKey';
import { CARD_CLOSED, NoteBoard, cardDismiss, cardOnRemoved, cardOnTile, cardPin, newsText, rejectText as noteRejectText, writeBlock, type CardState } from '../game/notes';
import { NoteCard, openComposer, type Composer } from '../ui/noteView';
import { NotesLayer } from './notesLayer';
import { placeholderPixels, trinketPosition, trinketTexKey, trinketUrl, TRINKET_SIZE, TRINKET_DISPLAY_PX, isTrinketKey } from '../game/trinkets';
import type { CollectionHooks, GiftHooks } from '../ui/collectionView';
import { RoomSocket } from '../net/ws';
import type { BoardResponse, BoardSnapshot, Dir, NoteInfo as NoteInfoLike, NoteRejectReason, Outfit, Player, PostReportResponse, Role, ServerMessageOf } from '../protocol';
import { Banner } from '../ui/banner';
import { BoardPanel } from '../ui/boardPanel';
import { setupPlaceButton } from '../ui/placeButton';
import { openShareCard, setupCardButton } from '../ui/shareCard';
import { ChatBar } from '../ui/chatBar';
import { ChatLog } from '../ui/chatLog';
import { chatLine, historyToLines, joinNotice, reportNotice } from '../ui/chatLogModel';
import { hideBoot, setBootProgress } from '../ui/bootScreen';
import { focusKind, isModalOpen, isTyping, isTouchPrimary } from '../ui/dom';
import { EntityLabels } from '../ui/entityLabels';
import { loadCharacterColor, loadCharacterKind, saveCharacterColor, saveCharacterKind } from '../net/characterKind';
import { openAppearanceModal, type AppearanceState } from '../ui/appearanceModal';
import { showJoinModal, type JoinModal } from '../ui/joinModal';
import { showPlacePicker, type PlacePicker } from '../ui/placePicker';
import { setupAloneNudge } from '../ui/aloneNudge';
import { aloneNudge, type Together } from '../ui/togetherModel';
import { CHAT_REJECT_MESSAGE, MOOD_LABEL } from '../ui/labels';
import { deliverReportResult } from '../net/reportJob';
import { isReportModalOpen, openReportModal } from '../ui/reportModal';
import { decideShortcut, moveKeyDir } from '../ui/shortcuts';
import { openForecastWindow } from '../ui/forecastWindow';
import { showToast } from '../ui/toast';
import { UsedToast } from '../ui/usedToast';
import { takePendingInvite } from '../net/inviteEntry';
import { openInviteDialog } from '../ui/inviteDialog';
import { setupInviteHud } from '../ui/inviteHud';
import {
  INVITE_HEADING, INVITE_NOTES, NOT_FOUND_TEXT, canKick, closedText, expiringNotice, hostCommandErrorText, loadHostKey, rejectText, roomStateOf, roomTitle, type InviteRoomState,
} from '../ui/inviteModel';
import { addMyReport, detectHits, hitText, loadUsed, myActiveWords, recapText, saveUsed, takeRecap } from '../ui/usedModel';

const STEP_MS = 120;

function safeLocal(): Storage | undefined {
  try { return globalThis.localStorage; } catch { return undefined; }
}

/** 걷기 애니메이션 키: 변형(시트)마다 따로 만든다. hair = 헤어스타일 몸 id(T86, 없으면 기본 머리) */
const walkKey = (kind: CharacterKind, variant: number, dir: Direction, hair?: string | null): string => (hair ? `walk_${hair}_${kind}_${variant}_${dir}` : `walk_${kind}_${variant}_${dir}`);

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
  /** 앉은 방향이 위(북쪽, 사무실 책상·회의 테이블 뒷모습 앉기, ADR-154)인가. 앉았을 때만 의미가 있다 */
  sitBack?: boolean;
  /** 꾸미기 옷차림(ADR-073)과 그 레이어 스프라이트(아래 → 위). 텍스처가 아직 없는 옷은 layers에 없다 */
  outfit: Outfit;
  layers: { part: WardrobePart; key: string; sprite: Phaser.GameObjects.Sprite }[];
  /** 들고 다니는 소품(ADR-167): 서버가 소유를 확인한 key. 그림은 머리 옆에서 둥둥 */
  trinket?: { key: string; sprite: Phaser.GameObjects.Image | null };
  /** 움츠림으로 아래로 내려 그린 px(0이면 보통). 체감 차이 연출(ADR-131) */
  hunch?: number;
}

/** 광장 전광판: 오른쪽 약국 빌딩 윗부분(3칸x1칸 그림). 그림은 빌딩(depth 48) 바로 위에 올린다 (ADR-050) */
// 전광판은 날씨 연출(100_000)보다도 앞에 그린다: 비·눈 톤이 덮지 않게 (2026-12-09 사용자 피드백)
const BILLBOARD_DEPTH = 200_000; // 날씨 연출보다 앞 (ADR-054). 위치·크기는 맵의 billboard 오브젝트 (ADR-088)

const feet = (t: Tile) => ({ x: t.x * TILE_SIZE + TILE_SIZE / 2, y: t.y * TILE_SIZE + TILE_SIZE });

export class PlazaScene extends Phaser.Scene {
  private grid!: Grid;
  private entities = new Map<string, Entity>();
  private benches: Tile[] = [];
  /** 위를 보고 앉는 앉는 칸(뒷모습, 사무실 책상·회의 테이블 ADR-154) */
  private northSeats: Tile[] = [];
  /** 광장에 그린 decor 그림들과 지금 쓰는 맵 키: 장소의 맵 변형이 바뀌면 그림·충돌·벤치만 갈아 끼운다 (ADR-100) */
  private decorImgs: Phaser.GameObjects.Image[] = [];
  private curMapKey: string = MAP.key;
  /** 지금 그려진 바닥·연출 계열(타일셋)과 그 레이어·맵: 계열이 바뀌면(station ↔ alley) 바닥 레이어와 버스·택시를 갈아 끼운다 (R12) */
  private curFamily: TemplateFamily = 'station';
  private tileMap: Phaser.Tilemaps.Tilemap | null = null;
  private mapSeq = 0;
  private fx!: WeatherFx;
  private gapFx!: GapFx;
  private gapPlan: GapFxPlan = NO_GAP_FX; // 체감 차이 연출 계획(다수 의견이 뚜렷할 때만 켜짐, ADR-131)
  private tod!: TodFx;
  private animals!: Animals; // 비둘기·고양이 (T58, ADR-131 2단계)
  private mapObjs: Phaser.Types.Tilemaps.TiledObject[] = [];
  private features!: MapFeatures;
  private placeSignView: PlaceSignView | null = null; // 맵에 place_sign 슬롯이 있을 때만 (R7, ADR-086)
  private traffic!: Traffic;
  private taxiStand: TaxiStand | null = null;
  private weather: WeatherDecision = NO_WEATHER;
  private billboardLabels!: BillboardLabels;
  private billboardTex!: Phaser.Textures.CanvasTexture;
  private billboardFrame: BillboardFrame = billboardFrame(null);

  private labels!: EntityLabels;
  private panel!: BoardPanel;
  private chatBar!: ChatBar;
  // 쪽지(ADR-168): 목록·바닥 그림·펼친 창. 초대 방에서는 서버가 아무것도 보내지 않고 화면도 열지 않는다
  private noteBoard = new NoteBoard();
  private noteLayer!: NotesLayer;
  private noteCard!: NoteCard;
  private noteCardState: CardState = CARD_CLOSED;
  private noteComposer: Composer | null = null;
  private noteComposerTimer: number | undefined;
  private noteSig = ''; // 내 칸·쪽지 목록이 바뀌었을 때만 펼친 창 상태를 다시 계산한다
  private noteVersion = 0;
  private chatLog!: ChatLog;
  private banner!: Banner;
  private joinModal: JoinModal | null = null;
  private picker: PlacePicker | null = null;
  private table: PlacesTable = FALLBACK_TABLE;
  /** 지금 들어가 있거나 들어가려는 장소 (ADR-085). 아직 안 골랐으면 null */
  private place: PlaceInfo | null = null;
  private placeBtn = setupPlaceButton(() => this.openPlaceSwitch()); // 맵 위 장소 버튼 (ADR-108)
  private cardBtn = setupCardButton(() => this.openCard()); // 맵 위 '카드로 보내기' 버튼 (T78, ADR-165). 초대 방에서는 CSS 가 숨긴다
  /** 혼자일 때 안내 띠(ADR-131). 닫은 장소는 이번 접속 동안 다시 띄우지 않는다 */
  private nudge = setupAloneNudge((t) => this.goTogether(t), (t) => this.nudgeDismissed.add(t.place.id));
  private nudgeDismissed = new Set<string>();
  // 초대 방(T75, ADR-160): 토큰·방장 키는 메모리에만 둔다(주소창에서는 이미 지웠다). welcome.invite 로 방 상태가 확정된다
  private invite: { token: string; hostKey: string | null } | null = null;
  private room: InviteRoomState | null = null;
  private nicks = new Map<string, string>();
  private inviteHud = setupInviteHud({ onInfo: () => this.inviteInfo(), onLeave: () => this.goPublic(), onCloseRoom: () => this.confirmCloseRoom() });
  private nudgeSummary: PlacesSummary | null = null;
  private nudgeSummaryAt = 0;
  private nudgeFetching = false;
  private porchBoard: BoardResponse | null = null;
  private lastBoard: BoardSnapshot | null = null;
  private diary = { region: '', at: 0, busy: false }; // 오늘의 체감 기록(ADR-131): 지역이 바뀌거나 30초 넘게 지났을 때만 다시 받는다
  /** 내 제보 단어가 현황판에 올랐는지 기록·알림 (ADR-131 4단계, 이 브라우저에만 저장) */
  private used = loadUsed();
  private usedToast = new UsedToast();
  private usedEntryPending = true; // 첫 입장의 현황판은 토스트 대신 '지난번 제보 N번' 요약으로
  private regionLabel = '';
  /** 내 옷차림(꾸미기 창에서 고르는 즉시 반영, localStorage에 기억). 서버가 outfit을 돌려주면 그 값을 따른다 (ADR-073) */
  private myOutfit: Outfit = { ...NO_OUTFIT };
  /** 들고 다니는 소품(localStorage에 기억). 서버가 소유를 확인해 돌려주는 값을 따른다 */
  private carried: string | null = loadCarried();
  private trinketSender = new AppearanceSender<{ key: string | null }>((v) =>
    this.socket?.send({ type: 'trinket', trinket: v.key, ...(v.key ? { collection_key: peekCollectionKey() ?? undefined } : {}) }));
  private appearanceSender = new AppearanceSender<AppearanceState>((s) =>
    this.socket?.send({ type: 'appearance', kind: s.kind, color: s.color, outfit: s.outfit }));
  /** 옷 레이어 텍스처 지연 로드: 로드 실패한 키는 다시 시도하지 않고 레이어 없이 그린다 */
  private failedTex = new Set<string>();
  private loadingTex = new Set<string>();

  private socket: RoomSocket | null = null;
  private nickname = '';
  private myId = getSessionId();
  private role: Role | null = null;
  private welcomed = false;
  private moveSync = new MoveSync();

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
    const fitCamera = (): void => {
      const zoom = this.scale.width / (MAP_COLS * TILE_SIZE);
      this.cameras.main.setSize(this.scale.width, this.scale.height).setZoom(zoom).centerOn((MAP_COLS * TILE_SIZE) / 2, (MAP_ROWS * TILE_SIZE) / 2);
    };
    fitCamera();
    this.scale.on('resize', fitCamera); // 창 크기에 따른 정수 배율 변경(ADR-099)
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => this.scale.off('resize', fitCamera));
    const map = this.make.tilemap({ key: MAP.key });
    const tileset = map.addTilesetImage(TILESETS.station.name, TILESETS.station.key);
    if (!tileset) throw new Error('tileset not found in map');
    map.createLayer(MAP.layers.ground, tileset, 0, 0);
    // decor: 투명 배경 표지판을 바닥 위에 겹친다. 캐릭터·받침(depth=y ≥ 16)보다 아래에 둔다
    map.createLayer(MAP.layers.decor, tileset, 0, 0)?.setDepth(1);
    this.tileMap = map;
    // collision 레이어는 데이터만 읽고 그리지 않는다(보이지 않게 둠)
    const collision = map.getLayer(MAP.layers.collision);
    if (!collision) throw new Error('collision layer missing');
    this.grid = gridFromGids(collision.data.map((row) => row.map((t) => Math.max(0, t.index))));

    const objs = map.getObjectLayer(MAP.layers.objects)?.objects ?? [];
    this.addDecorImages(objs);
    this.mapObjs = objs;
    this.benches = benchBaseTiles(objs, TILE_SIZE);
    this.northSeats = northSeatTiles(objs, TILE_SIZE);
    this.createAnimations();
    this.load.on('loaderror', (f: Phaser.Loader.File) => { this.failedTex.add(f.key); this.loadingTex.delete(f.key); });
    this.load.on('complete', () => { this.loadingTex.clear(); this.entities.forEach((e) => { this.rebuildLayers(e); this.applyBody(e); this.syncTrinketSprite(e); }); });
    this.features = parseMapFeatures(objs); // 전광판·버스·택시·횡단보도 위치는 맵에서 (ADR-088). 없으면 그 기능은 꺼진다
    if (this.features.billboard) this.createBillboard(this.features.billboard);
    if (this.features.placeSign) {
      this.placeSignView = new PlaceSignView(this, this.features.placeSign);
      void this.placeSignView.set((import.meta.env.DEV ? signDemoFromQuery(window.location.search) : null) ?? DEFAULT_PLACE_SIGN).then(() => this.refreshNightBuilding()); // 장소 정보가 오면(place-changed) 그 장소 판으로
      this.events.on('place-changed', (p: PlaceInfo | null) => this.setPlaceSign(placeSignInfoOf(p, this.table.regions)));
      if ((import.meta.env.DEV && new URLSearchParams(window.location.search).has('signdemo'))) {
        (window as unknown as Record<string, unknown>).__setSign = (key: string) => this.placeSignView?.set(SIGN_DEMOS[key] ?? null).then(() => this.refreshNightBuilding()); // 최악 값 화면 확인용
        const css = document.createElement('style'); // 데모 캡처에서는 입장 창을 숨겨 광장이 보이게 한다(운영 동작 아님)
        css.textContent = '.backdrop{display:none!important}';
        document.head.appendChild(css);
      }
    }
    this.buildTraffic(objs);
    this.fx = new WeatherFx(this, isTouchPrimary() || window.innerWidth < 960);
    this.gapFx = new GapFx(this, isTouchPrimary() || window.innerWidth < 960);
    // 시간대 색 덧씌우기·밤 불빛 (ADR-101). 좌표 = 장소가 속한 지역 중심(없으면 서울 시청)
    this.tod = new TodFx(this, () => coordOf(this.place ? regionOf(this.table, this.place)?.center : null));
    this.refreshNightStatics();
    this.animals = new Animals(this, {
      players: () => [...this.entities.values()].map((e) => e.tile),
      conditions: () => ({ night: this.tod.targetLight >= NIGHT_LIGHT, precip: this.weather.precip }),
      now: () => this.time.now,
      lowPower: isTouchPrimary() || window.innerWidth < 960,
      reduced: prefersReducedMotion(),
    });
    if (import.meta.env.DEV) { // 개발·데모 전용 시간대 강제(?tod=morning|day|evening|night). 운영 빌드에서는 이 블록이 통째로 빠진다
      this.tod.force(parseTod(window.location.search));
      (window as unknown as Record<string, unknown>).__tod = this.tod;
      (window as unknown as Record<string, unknown>).__fx = this.fx; // 날씨 연출과 겹침 확인용(개발 전용)
      (window as unknown as Record<string, unknown>).__gapFx = this.gapFx; // 체감 차이 입자 수 확인용(개발 전용)
      (window as unknown as Record<string, unknown>).__animals = this.animals; // 동물 상태 확인용(개발 전용)
      (window as unknown as Record<string, unknown>).__moveLog = this.moveLog; // 이동 되돌아감 확인용 위치 로그(T64, 개발 전용)
      (window as unknown as Record<string, unknown>).__setTod = (p: string | null) => this.tod.force(p ? parseTod(`?tod=${p}`) : null);
    }

    this.labels = new EntityLabels();
    this.panel = new BoardPanel(() => this.openForecast(), () => this.openPlaceSwitch());
    this.chatLog = new ChatLog((sid) => { this.labels.highlight(sid); });
    this.banner = new Banner();
    this.chatBar = new ChatBar((t) => this.socket?.send({ type: 'chat', text: t }), () => this.openReport(), () => this.openAppearance(), (t) => this.openReport(t), () => this.openNote());
    this.noteLayer = new NotesLayer(this);
    this.noteCard = new NoteCard({
      onLike: (id) => this.sendNoteAction('note_like', id),
      onReport: (id) => this.sendNoteAction('note_report', id),
      onDismiss: () => { this.noteCardState = cardDismiss(this.noteCardState, this.noteUnderMe()?.id ?? null); this.renderNoteCard(); },
    });
    this.panel.setStatus('입장 전');

    // 캔버스가 CSS로 줄어들면(ADR-034) 탭 좌표 변환 배율을 다시 계산한다
    const stageObserver = typeof ResizeObserver !== 'undefined'
      ? new ResizeObserver(() => this.scale.refresh())
      : null;
    stageObserver?.observe(this.game.canvas);

    this.input.on('pointerdown', (p: Phaser.Input.Pointer) => this.onPointer(p));
    this.input.on('pointermove', (p: Phaser.Input.Pointer) => {
      this.input.setDefaultCursor(this.onBillboard(p) || this.animals.hitCat(p.worldX, p.worldY) || this.noteBoard.at(Math.floor(p.worldX / TILE_SIZE), Math.floor(p.worldY / TILE_SIZE)) ? 'var(--cur-hand)' : '');
    });
    window.addEventListener('keydown', this.onKeyDown);
    window.addEventListener('keyup', this.onKeyUp);
    window.addEventListener('blur', this.releaseKeys);
    const nudgeTimer = window.setInterval(() => this.refreshNudge(), 30_000); // 혼자일 때만 실제로 요청한다
    this.events.once('shutdown', () => {
      window.clearInterval(nudgeTimer);
      this.animals.destroy();
      this.gapFx.destroy();
      stageObserver?.disconnect();
      this.appearanceSender.dispose();
      window.removeEventListener('keydown', this.onKeyDown);
      window.removeEventListener('keyup', this.onKeyUp);
      window.removeEventListener('blur', this.releaseKeys);
    });

    void this.begin();
  }

  /** 시작: 장소 표를 불러온 뒤 '장소 고르기 → 닉네임' 흐름으로 (ADR-085). 표를 못 받으면 강남 하나 */
  private async begin(): Promise<void> {
    this.table = await loadPlacesTable(getPlaces);
    const start = planStart();
    const pending = takePendingInvite(); // /?invite=<토큰> 으로 들어옴(주소창에서는 이미 지웠다). 닉네임 창에서 안내를 보여 준 뒤 입장
    if (pending) {
      if (pending.token) this.startInvite(pending.token, start.prefill);
      else this.onInviteRejected(NOT_FOUND_TEXT, false);
      return;
    }
    const last = findPlace(this.table, loadLastPlace());
    const linked = findPlace(this.table, placeFromSearch(location.search));
    const gangnam = findPlace(this.table, DEFAULT_PLACE_ID) ?? this.table.places[0];
    if (start.autoJoin) { // ADR-022: 같은 탭 새로고침은 모달 없이 마지막 장소로 재입장
      this.choosePlace(findPlace(this.table, loadSessionPlace()) ?? last ?? linked ?? gangnam);
      setBootProgress('connect', 0.5);
      this.join(start.autoJoin, loadCharacterKind());
    } else if (linked || this.table.places.length <= 1) { // ?p= 링크(알려진 장소)이거나 고를 곳이 하나뿐이면 닉네임 창으로
      this.choosePlace(linked ?? gangnam);
      this.openJoinModal(start.prefill);
    } else {
      this.openPicker(start.prefill, last?.id ?? null);
    }
  }

  /** 맵 연출 오브젝트(차선·횡단보도·택시 베이)로 버스·택시를 (다시) 만든다. 택시는 TaxiStand가 그린다 (ADR-059).
   * 차도 오브젝트가 없는 맵(alley_market)은 버스·택시가 둘 다 나오지 않는다 (ADR-088). 신호는 Traffic 이 계속 센다(신호등 decor 가 없으면 그냥 안 쓰인다) */
  private buildTraffic(objs: Phaser.Types.Tilemaps.TiledObject[]): void {
    const taxiSlots: { x: number; y: number }[] = [];
    for (const o of objs) {
      if (o.type === 'decor_image' && o.name === 'taxi') taxiSlots.push({ x: o.x ?? 0, y: o.y ?? 0 });
    }
    this.traffic?.destroy();
    this.taxiStand?.destroy();
    this.taxiStand = null;
    const cw = crosswalkSpan(this.features.crosswalk);
    this.traffic = new Traffic(this, this.features.lanes, cw);
    if ((import.meta.env.DEV && new URLSearchParams(window.location.search).has('signdemo'))) (window as unknown as Record<string, unknown>).__traffic = this.traffic; // 신호 최악 값 화면 확인용(시계 바꾸기)
    const westLane = this.features.lanes.find((l) => l.dir === -1);
    if (this.features.taxiBay && westLane) this.taxiStand = new TaxiStand(this, this.traffic, taxiSlots, this.features.taxiBay, westLane, cw);
    else for (const sl of taxiSlots) this.decorImgs.push(this.add.image(sl.x, sl.y, decorKey('taxi')).setOrigin(0, 0).setDepth(sl.y + 32)); // 베이·차선이 없으면 주차한 택시 그림만(장소가 바뀌면 decor 와 함께 지운다)
  }

  /** 맵의 decor_image 오브젝트를 그린다(택시는 TaxiStand가 그리므로 제외). 여러 칸 장식(빌딩·출구·가로등 등)은 왼쪽 위 기준으로 놓고
   * 그림 아래 가장자리 y로 depth 정렬한다: 캐릭터 depth(=발밑 y)가 더 작으면(그림 뒤쪽 칸) 그림에 가려진다 (ADR-046).
   * prop_stand 오브젝트는 광장에 그리지 않는다: 소품은 현황판 '챙기면 좋은 것'에만 보인다 (ADR-048) */
  private addDecorImages(objs: Phaser.Types.Tilemaps.TiledObject[]): void {
    for (const o of objs) {
      if (o.type !== 'decor_image' || o.name === 'taxi' || !isDecorName(o.name)) continue;
      const img = this.add.image(o.x ?? 0, o.y ?? 0, o.name === 'subway_shell' ? this.tintedShell(this.place) : decorKey(o.name)).setOrigin(0, 0);
      img.setDepth(isGroundDecor(o.name) ? 2 : img.y + img.height); // 발밑 띠·골목 담장은 캐릭터 아래 바닥에 깔린다 (ADR-054, R12)
      if (o.name === 'traffic_light') img.setData('signal', true); // 신호 상태에 따라 그림을 바꾼다 (ADR-102)
      img.setData('decor', o.name);
      this.decorImgs.push(img);
    }
    this.refreshNightStatics();
    this.refreshNightBuilding();
    this.applySignalImages(this.traffic?.signal() ?? 'green');
  }

  /** 지하 승강장 껍데기를 장소의 대표 노선색으로 칠한 텍스처 키(R18, ADR-122). 노선색별로 한 번만 칠해 캐시한다. 원본이 아직 없으면 원본 키 */
  private tintedShell(place: PlaceInfo | null): string {
    const base = decorKey('subway_shell');
    const main = place ? placeSignInfoOf(place, this.table.regions).lines?.[0] : undefined;
    const hex = lineStyle(main ?? '').color;
    const key = `subway_shell_${hex.slice(1)}`;
    if (!this.textures.exists(key) && this.textures.exists(base)) {
      const tex = this.textures.createCanvas(key, SHELL_W, SHELL_H);
      if (tex) {
        const ctx = tex.getContext();
        ctx.drawImage(this.textures.get(base).getSourceImage() as CanvasImageSource, 0, 0);
        const data = ctx.getImageData(0, 0, SHELL_W, SHELL_H);
        tintShellData(data.data, SHELL_W, hex);
        ctx.putImageData(data, 0, 0);
        tex.refresh();
      }
    }
    return this.textures.exists(key) ? key : base;
  }

  /** 같은 지하 승강장 맵 안에서 장소(노선)가 바뀌면 껍데기 색만 다시 칠한 텍스처로 바꾼다 */
  private retintSubway(place: PlaceInfo): void {
    if (familyOfPlace(place) !== 'subway') return;
    for (const i of this.decorImgs) if (i.getData('decor') === 'subway_shell') i.setTexture(this.tintedShell(place));
  }

  /** 가로등·신호등 그림에 밤 빛 번짐을 붙인다 (ADR-101). 맵·decor가 바뀔 때마다 다시 */
  private refreshNightStatics(): void {
    if (!this.tod) return;
    const items: { img: Phaser.GameObjects.Image; kind: 'streetlight' | 'signal'; head?: { x: number; y: number } }[] = [];
    for (const i of this.decorImgs) {
      const n = i.getData('decor');
      if (n === 'streetlight') items.push({ img: i, kind: 'streetlight' });
      else if (n === 'hanok_lantern') items.push({ img: i, kind: 'streetlight', head: HANOK_LANTERN_HEAD }); // 청사초롱(hanok_old_town)
      else if (n === 'eul_table') items.push({ img: i, kind: 'streetlight', head: EUL_TABLE_BULB }); // 포장마차 테이블 백열등(alley_market 을지로 변형)
      else if (i.getData('signal')) items.push({ img: i, kind: 'signal' });
    }
    this.tod.setStatics(items);
  }

  /** 빌딩 줄 그림(street_row*·alley_row_v*·park_far_v*·hanok_wall_v*)에 밤 창문 불빛을 붙인다 (ADR-101 ④). 장소(seed)·변형이 바뀔 때마다 다시 */
  private refreshNightBuilding(): void {
    if (!this.tod) return;
    const row = this.decorImgs.find((i) => /^(street_row|alley_row|park_far|hanok_wall|cbd_wall|office_wall)/.test(String(i.getData('decor'))));
    this.tod.setBuilding(row ?? null, this.place?.id ?? '', this.placeSignView?.rect ?? null);
  }

  private lightShown: SignalState | null = null;
  /** 신호등 그림 4곳을 현재 신호(초록·노랑·빨강)에 맞춘다 (ADR-102) */
  private applySignalImages(state: SignalState): void {
    const name = state === 'green' ? 'traffic_light' : state === 'yellow' ? 'traffic_light_y' : 'traffic_light_r';
    for (const i of this.decorImgs) if (i.getData('signal')) i.setTexture(decorKey(name));
    this.lightShown = state;
  }

  /** 장소의 맵(템플릿·변형, ADR-100)이 지금과 다르면 그 맵·decor 그림을 (없으면) 불러와 그림·충돌·벤치를 바꾼다.
   * 같은 계열(station_cross 끼리) 안에서는 바닥·전광판·버스 차선·택시 베이·횡단보도·이름판 슬롯이 같다(서버 테스트가 고정)라 그림·충돌만 갈아 끼운다.
   * 계열이 바뀌면(station ↔ alley_market, R12) 바닥 타일셋 레이어와 버스·택시도 새 맵 것으로 다시 만든다(전광판·이름판 슬롯은 같은 자리). 실패하면 지금 맵을 그대로 둔다 */
  private async showMapFor(place: PlaceInfo): Promise<void> {
    const key = mapKeyOfPlace(place);
    const seq = ++this.mapSeq;
    if (key === this.curMapKey) { this.syncAnimals(); return; } // 같은 맵이어도 장소가 다르면 동물 구성이 다르다
    const family = familyOfPlace(place);
    const tileset = TILESETS[family];
    const needTiles = family !== this.curFamily && !this.textures.exists(tileset.key);
    const sitBack = family === 'office' ? this.officeSitBackFiles() : []; // 사무실 뒷모습 앉은 그림은 입장 전에 미리 받는다(앉을 때 깜빡이지 않게)
    const lacks = [...(this.cache.tilemap.exists(key) ? [] : [key]), ...(needTiles ? [tileset.key] : []), ...variantDecorNames(place).filter((n) => !this.textures.exists(decorKey(n))), ...sitBack.map((f) => f.key)];
    if (lacks.length > 0) {
      for (const f of sitBack) this.load.image(f.key, f.url);
      if (!this.cache.tilemap.exists(key)) this.load.tilemapTiledJSON(key, mapUrlOfPlace(place));
      if (needTiles) this.load.image(tileset.key, tileset.url);
      for (const n of variantDecorNames(place)) if (!this.textures.exists(decorKey(n))) this.load.image(decorKey(n), decorUrl(n));
      await new Promise<void>((resolve) => {
        const done = (): void => { this.load.off('complete', done); resolve(); };
        this.load.on('complete', done);
        if (!this.load.isLoading()) this.load.start();
      });
    }
    if (seq !== this.mapSeq || !this.sys?.isActive()) return; // 그새 다른 장소를 골랐거나 장면이 끝남
    if (!this.cache.tilemap.exists(key) || !this.textures.exists(tileset.key) || !variantDecorNames(place).every((n) => this.textures.exists(decorKey(n)))) return;
    const map = this.make.tilemap({ key });
    const collision = map.getLayer(MAP.layers.collision);
    if (!collision) { map.destroy(); return; }
    const ts = family !== this.curFamily ? map.addTilesetImage(tileset.name, tileset.key) : null;
    if (family !== this.curFamily && !ts) { map.destroy(); return; }
    this.grid = gridFromGids(collision.data.map((row) => row.map((t) => Math.max(0, t.index))));
    const objs = map.getObjectLayer(MAP.layers.objects)?.objects ?? [];
    this.decorImgs.forEach((i) => i.destroy());
    this.decorImgs = [];
    this.addDecorImages(objs);
    this.mapObjs = objs;
    this.benches = benchBaseTiles(objs, TILE_SIZE);
    this.northSeats = northSeatTiles(objs, TILE_SIZE);
    if (ts) { // 계열이 바뀜: 새 맵의 바닥·decor 레이어를 살리고(맵은 지우지 않는다) 옛 맵·레이어를 지운다
      map.createLayer(MAP.layers.ground, ts, 0, 0);
      map.createLayer(MAP.layers.decor, ts, 0, 0)?.setDepth(1);
      this.tileMap?.destroy();
      this.tileMap = map;
      this.curFamily = family;
      this.features = parseMapFeatures(objs);
      this.buildTraffic(objs);
      const indoor = family === 'subway'; // 지하 승강장은 실내라 비·눈·바람 연출과 가로등 번짐이 없고 밤 톤만 약하다(ADR-120)
      const windows = this.features.windows.length ? windowPieces(this.features.windows, [this.features.placeSign, this.features.billboard]) : null; // 사무실(office_floor, T74): 비·눈·하늘·밤 톤은 통창 영역에만
      this.fx.setIndoor(indoor);
      this.fx.setWindows(windows);
      this.tod.setWindows(windows);
      this.refreshGapFx();
      this.tod.setIndoor(indoor);
      if (this.features.placeSign) void this.placeSignView?.setSlots(this.features.placeSign, this.features.entranceSign).then(() => this.refreshNightBuilding()); // 이름판 슬롯·안내판 자리가 맵마다 다르다
    } else {
      if (family === 'cbd') { this.features = parseMapFeatures(objs); this.buildTraffic(objs); } // modern_cbd 는 변형마다 차도가 다르다(B 위쪽 차도만 있음): 같은 계열 안에서도 버스·택시를 새 맵 것으로 다시 만든다
      map.destroy();
    }
    this.curMapKey = key;
    for (const e of this.entities.values()) if (e.sitting) this.sitDown(e); // 맵이 늦게 도착하면 이미 앉아 있던 사람의 앉는 방향(뒷모습)을 새 맵 기준으로 다시 잡는다
    this.syncAnimals();
  }

  /** 사무실 뒷모습 앉은 그림(캐릭터 16종 + 정장 옷 레이어 4장)의 불러올 목록. 이미 있는 것은 뺀다 */
  private officeSitBackFiles(): { key: string; url: string }[] {
    const out: { key: string; url: string }[] = [];
    for (const kind of CHARACTER_KINDS) {
      for (let v = 0; v < CHARACTER_VARIANTS; v++) out.push({ key: characterSitBackKey(kind, v), url: characterSitBackUrl(kind, v) });
      for (const [part, key] of OFFICE_SUIT_LAYERS) out.push({ key: wardrobeSitBackKey(key, kind), url: wardrobeUrl(part, key, kind, 'back') });
    }
    return out.filter((f) => !this.textures.exists(f.key));
  }

  /** 지금 장소·맵으로 동물을 지우고 다시 만든다(장소·템플릿 전환 때 누수 없이 정리). 장소를 아직 안 골랐으면 동물은 없다 */
  private syncAnimals(): void {
    const place = this.place;
    const family = this.curFamily;
    if (!place || family === 'office') { this.animals.rebuild(null); return; } // 사무실(실내)에는 비둘기·고양이가 없다
    this.animals.rebuild({ grid: this.grid, objs: this.mapObjs, family, placeId: place.id, exclude: this.features.crosswalk ? [this.features.crosswalk] : [] });
  }

  /** 장소를 정하고 현황판·예보·현관 현황이 그 지역을 따르게 한다 */
  private choosePlace(place: PlaceInfo): void {
    this.place = place;
    void this.showMapFor(place);
    this.retintSubway(place); // 같은 승강장 맵이면 showMapFor가 일찍 끝나니 노선색만 다시 칠한다
    this.refreshNightBuilding(); // 같은 변형이면 맵을 다시 안 만드니 장소만 바뀌어도 창 고르기를 갱신
    if (!(import.meta.env.DEV && new URLSearchParams(window.location.search).has('signdemo'))) this.setPlaceSign(placeSignInfoOf(place, this.table.regions)); // 장소를 바꾸면(고르기·새로고침 재입장) 이름판도 바로 그 장소 것으로. 입장(welcome) 때만 바꾸면 이전 판이 남는다
    const region = regionOf(this.table, place);
    setCurrentPlace(place, region?.label ?? place.label);
    this.regionLabel = region?.label ?? place.label;
    this.panel.setRegion(region?.label ?? place.label);
    this.placeBtn.setTitle(placeTitle(place));
    this.porchBoard = null;
    this.joinModal?.setPorch(null);
    getBoard().then((b) => {
      if (this.place?.id !== place.id) return; // 그새 다른 장소를 골랐다면 버린다
      this.porchBoard = b;
      this.joinModal?.setPorch(b); // 현관 현황(ADR-070): 모달이 먼저 떴어도 응답이 오면 채운다
      if (!this.welcomed) this.applyBoard(b);
    }).catch(() => undefined);
  }

  /** 1단계 '어디서 만날까요?' (첫 화면). 고르면 닉네임 창으로 */
  private openPicker(prefill: string, lastId: string | null): void {
    this.picker?.close();
    this.picker = showPlacePicker({
      table: this.table,
      lastPlaceId: lastId,
      onPick: (p) => { this.picker?.close(); this.picker = null; this.choosePlace(p); this.openJoinModal(prefill); },
      onEnterInvite: (token) => { this.picker = null; this.startInvite(token, prefill); },
    });
    this.loadSummary(this.picker);
    hideBoot();
  }

  private loadSummary(picker: PlacePicker): void {
    getPlacesSummary().then((s) => { if (this.picker === picker) picker.setSummary(s); }).catch(() => undefined);
  }

  /** 광장 안 '장소 바꾸기': 고르면 연결을 닫고 같은 세션 id 로 새 장소에 다시 join */
  private openPlaceSwitch(): void {
    if (!this.welcomed || isModalOpen() || !this.place) return;
    this.releaseKeys();
    const picker = showPlacePicker({
      table: this.table,
      lastPlaceId: null,
      currentPlaceId: this.place.id,
      cancelable: true,
      onPick: (p) => { picker.close(); this.picker = null; this.switchPlace(p); },
      onEnterInvite: (token) => { this.picker = null; this.switchToInvite(token); },
      onCancel: () => { this.picker = null; },
    });
    this.picker = picker;
    this.loadSummary(picker);
  }

  /**
   * 혼자일 때만 안내 띠를 띄운다(ADR-131). 인원은 WebSocket 이벤트(입장·퇴장)로 이미 알고 있고,
   * 다른 장소 인원은 기존 30초 캐시 API를 30초보다 자주 부르지 않는다(주기 타이머 + 이벤트가 같은 캐시를 공유)
   */
  private refreshNudge(): void {
    const alone = this.welcomed && this.role === 'player' && this.entities.size === 1 && !this.room; // 초대 방에서는 공개 장소를 권하지 않는다
    if (!alone) { this.nudge.hide(); return; }
    if (!this.nudgeFetching && Date.now() - this.nudgeSummaryAt >= 30_000) {
      this.nudgeFetching = true;
      getPlacesSummary().then((s) => { this.nudgeSummary = s; }).catch(() => undefined)
        .finally(() => { this.nudgeFetching = false; this.nudgeSummaryAt = Date.now(); this.refreshNudge(); });
    }
    const t = aloneNudge({
      table: this.table, summary: this.nudgeSummary, myPlaceId: this.place?.id ?? null,
      playersInRoom: this.entities.size, isPlayer: this.role === 'player', dismissed: this.nudgeDismissed,
    });
    if (t) this.nudge.show(t); else this.nudge.hide();
  }

  private goTogether(t: Together): void {
    this.nudge.hide();
    this.switchPlace(t.place);
  }

  private switchPlace(next: PlaceInfo): void {
    this.resetForSwitch();
    this.choosePlace(next);
    saveLastPlace(next.id);
    this.panel.setStatus('연결 중…');
    this.join(stripTag(this.nickname), loadCharacterKind());
  }

  /** 연결·방 상태를 비우고 다음 입장을 준비한다(공개 장소 ↔ 초대 방 어느 쪽으로 옮길 때나 같다) */
  private resetForSwitch(): void {
    this.invite = null;
    this.room = null;
    this.inviteHud.hide();
    this.socket?.detach();
    this.socket = null;
    this.welcomed = false;
    this.role = null;
    this.path = [];
    this.pendingSeat = null;
    this.chatBar.setMode('disabled');
    this.banner.hide();
    this.panel.showPlaceChange(false);
    this.placeBtn.setVisible(false);
    this.cardBtn.setVisible(false);
    this.nudge.hide();
    this.resetNotes();
  }

  // ---------------------------------------------------------------- 초대 방 (T75)

  /** 닉네임을 아직 모를 때(첫 화면): 안내가 든 닉네임 창을 띄운다. 입장하면 join() 이 토큰을 싣는다 */
  private startInvite(token: string, prefill: string): void {
    this.invite = { token, hostKey: loadHostKey(token, safeLocal()) };
    this.joinModal?.close();
    this.joinModal = null;
    this.openJoinModal(prefill);
  }

  /** 광장 안에서 내 초대 방으로 옮긴다(이미 닉네임이 있다) */
  private switchToInvite(token: string): void {
    this.resetForSwitch();
    this.invite = { token, hostKey: loadHostKey(token, safeLocal()) };
    this.panel.setStatus('연결 중…');
    this.join(stripTag(this.nickname), loadCharacterKind());
  }

  /** 공개 광장으로: 마지막 공개 장소(없으면 강남). 닉네임을 이미 입력했으면 바로 입장, 아니면 장소 고르기부터 */
  private goPublic(): void {
    const last = findPlace(this.table, loadLastPlace()) ?? findPlace(this.table, DEFAULT_PLACE_ID) ?? this.table.places[0];
    this.joinModal?.close();
    this.joinModal = null;
    if (this.nickname) { this.switchPlace(last); return; }
    this.resetForSwitch();
    this.openPicker('', last?.id ?? null);
  }

  /** 입장 거절·내보내짐: 사유를 알리고 공개 광장으로 보낸다 */
  private onInviteRejected(text: string, inRoom: boolean): void {
    this.invite = null;
    this.room = null;
    this.inviteHud.hide();
    this.joinModal?.close();
    this.joinModal = null;
    this.chatBar.setMode('disabled');
    this.releaseKeys();
    hideBoot();
    openInviteDialog({
      title: inRoom ? '방에서 나왔어요' : '입장할 수 없어요',
      lines: [text, '공개 광장으로 이동할 수 있어요.'],
      okLabel: '공개 광장으로',
      onOk: () => this.goPublic(),
    });
  }

  private onInviteClosed(reason: string): void {
    this.socket?.detach(); // 서버가 곧 연결을 끊는다: 재접속·'연결이 끊겼어요' 배너가 뜨지 않게 처리기를 뗀다
    this.socket = null;
    this.invite = null;
    this.room = null;
    this.inviteHud.hide();
    this.chatBar.setMode('disabled');
    this.releaseKeys();
    openInviteDialog({ title: '방이 닫혔어요', lines: [closedText(reason), '공개 광장으로 이동해요.'], okLabel: '공개 광장으로', onOk: () => this.goPublic() });
  }

  private inviteInfo(): void {
    openInviteDialog({ title: INVITE_HEADING, lines: INVITE_NOTES, okLabel: '확인', onOk: () => undefined });
  }

  private confirmCloseRoom(): void {
    if (!this.room?.isHost) return;
    openInviteDialog({
      title: '방 닫기', lines: ['방을 지금 닫을까요?', '모두 내보내지고 대화도 사라져요.'],
      okLabel: '방 닫기', cancelLabel: '취소', danger: true, onOk: () => this.socket?.send({ type: 'close_room' }),
    });
  }

  /** 방장이 다른 캐릭터(몸·머리 칸)를 눌렀을 때 내보내기를 한 번 묻는다. 물었으면 true */
  private askKickAt(tile: Tile): boolean {
    for (const e of this.entities.values()) {
      if (!canKick(this.room, e.id, this.myId)) continue;
      if (e.tile.x !== tile.x || (e.tile.y !== tile.y && e.tile.y - 1 !== tile.y)) continue;
      const nick = stripTag(this.nicks.get(e.id) ?? '이 사람');
      openInviteDialog({
        title: '내보내기', lines: [`${nick} 님을 이 방에서 내보낼까요?`, '내보내면 이 방에 다시 들어올 수 없어요.'],
        okLabel: '내보내기', cancelLabel: '취소', danger: true, onOk: () => this.socket?.send({ type: 'kick', session_id: e.id }),
      });
      return true;
    }
    return false;
  }

  /** 입장한 장소의 이름판 데이터로 바꾼다(R7). null이면 판을 내린다. 장소 정보가 없는 옛 서버는 호출하지 않아 강남구 판이 그대로 남는다 */
  setPlaceSign(info: PlaceSignInfo | null): void {
    void this.placeSignView?.set(info).then(() => this.refreshNightBuilding()); // 판이 바뀌면 가려지는 창도 달라진다
  }

  private openJoinModal(prefill: string): JoinModal {
    if (!this.joinModal) {
      const place = this.place;
      const region = place ? regionOf(this.table, place) : null;
      this.joinModal = showJoinModal((nick, kind) => this.join(nick, kind), prefill, this.invite ? {
        title: '초대 방 · 익명 수다방', regionLabel: '', notes: INVITE_NOTES,
        onChange: () => { this.invite = null; this.goPublic(); }, // 닉네임 창의 '바꾸기': 초대 방 대신 공개 광장 고르기로
      } : place ? {
        title: placeTitle(place),
        regionLabel: region?.label ?? place.label,
        onChange: this.table.places.length > 1 ? () => this.backToPicker(prefill) : undefined,
      } : undefined);
      this.joinModal.setPorch(this.porchBoard);
    }
    hideBoot(); // 입장 모달이 떴으니 로딩 화면을 치운다
    return this.joinModal;
  }

  /** 닉네임 창의 '바꾸기': 닉네임 창을 닫고 장소 고르기로 돌아간다 */
  private backToPicker(prefill: string): void {
    this.joinModal?.close();
    this.joinModal = null;
    this.openPicker(prefill, this.place?.id ?? null);
  }

  // ---------------------------------------------------------------- 접속

  private join(nickname: string, character: CharacterKind): void {
    this.nickname = nickname;
    this.joinModal?.setBusy(true, '연결 중…');
    let settled = false; // welcome 또는 join 오류를 받은 뒤의 종료 이벤트는 무시
    this.myOutfit = loadOutfit(character);
    const socket = new RoomSocket({ sessionId: this.myId, nickname, character, color: loadCharacterColor(), outfit: this.myOutfit, placeId: this.invite ? undefined : this.place?.id, invite: this.invite?.token, hostKey: this.invite?.hostKey, trinket: this.invite ? null : this.carried, collectionKey: this.invite ? null : peekCollectionKey() });
    this.socket = socket;

    socket.on('welcome', (m) => { settled = true; this.onWelcome(m); });
    socket.on('error', (m) => {
      const rejected = rejectText(m.code);
      if (rejected) { // 초대 방 입장 거절·내보내짐(없음·만료·닫힘·내보내짐·가득 참). 재접속하지 않는다
        settled = true;
        socket.detach();
        this.socket = null;
        const wasIn = this.welcomed;
        this.welcomed = false;
        // 이미 들어갔던 방이 '없는 링크'가 되면 서버가 다시 시작된 것이다
        this.onInviteRejected(wasIn && m.code === 'invite_not_found' ? '방이 닫혔어요. 서버가 다시 시작됐을 수 있어요.' : rejected, wasIn);
        return;
      }
      if (m.code === 'trinket_not_owned') { this.setCarried(null, false); showToast('가지고 있지 않은 소품이에요.'); return; }
      const hostError = hostCommandErrorText(m.code);
      if (hostError) { showToast(hostError); return; }
      if (!this.welcomed && m.code === 'room_full') { // 입장 전·장소 옮기는 중에 가득 찬 곳: 막다른 배너 대신 다른 장소를 고르게 한다
        settled = true;
        socket.close();
        this.joinModal?.close();
        this.joinModal = null;
        this.openPicker(nickname, null);
        showToast('이곳이 가득 차서 입장할 수 없어요. 다른 장소를 골라 주세요.');
        return;
      }
      if (!this.welcomed && m.code !== 'room_full') {
        settled = true;
        socket.close();
        const invalid = m.code === 'invalid_nickname';
        if (invalid) forgetSessionNickname();
        if (m.code === 'invalid_place') { // 모르는 장소(옛 기억·잘못된 링크): 고르기 창으로
          this.joinModal?.close();
          this.joinModal = null;
          this.openPicker(nickname, null);
          showToast('알 수 없는 장소예요. 다시 골라 주세요.');
          return;
        }
        const msg = invalid
          ? '사용할 수 없는 닉네임이에요. 다른 닉네임을 입력해 주세요.'
          : '입장하지 못했어요. 잠시 후 다시 시도해 주세요.';
        const modal = this.openJoinModal(invalid ? '' : nickname);
        modal.setBusy(false);
        modal.setError(msg);
        return;
      }
      if (m.code === 'room_full') this.fatal('이곳이 가득 차서 입장할 수 없어요.');
      else if (m.code === 'replaced') this.fatal('다른 탭에서 같은 세션으로 접속해 연결이 종료됐어요.');
    });
    socket.on('player_joined', (m) => {
      this.upsertPlayer(m.player);
      this.refreshNudge();
      this.chatLog.add(joinNotice(m.player.nickname, Date.now()));
    });
    socket.on('player_updated', (m) => this.upsertPlayer(m.player));
    socket.on('player_sat', (m) => this.onPlayerSat(m));
    socket.on('sit_rejected', () => { const me = this.entities.get(this.myId); if (me?.sitting) this.standUp(me); });
    socket.on('trinket_rejected', () => showToast('소품은 잠시 뒤에 다시 바꿀 수 있어요.'));
    socket.on('appearance_rejected', () => showToast('외형은 잠시 뒤에 다시 바꿀 수 있어요.'));
    socket.on('player_left', (m) => { this.removeEntity(m.session_id); this.refreshNudge(); });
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
    socket.on('report_result', (m) => deliverReportResult(m)); // 내 제보의 비동기 처리 결과(ADR-175)
    socket.on('board_updated', (m) => this.applyBoard(m.board));
    socket.on('note_added', (m) => this.onNoteAdded(m.note));
    socket.on('note_updated', (m) => this.onNoteUpdated(m.id, m.likes, m.liked));
    socket.on('note_removed', (m) => this.onNoteRemoved(m.id));
    socket.on('note_rejected', (m) => this.onNoteRejected(m.reason, m.id));
    socket.on('note_reported', (m) => { this.noteCard.markReported(m.id); showToast('신고했어요. 여러 사람이 신고하면 쪽지가 숨겨져요', 3500); });
    socket.on('note_news', (m) => showToast(newsText(m.count), 6000));
    socket.on('invite_expiring', (m) => {
      const text = expiringNotice(m.seconds_left);
      this.inviteHud.setWarning(text);
      showToast(text, 6000);
    });
    socket.on('invite_closed', (m) => this.onInviteClosed(m.reason));

    socket.onClose((final) => {
      if (settled && !this.welcomed) return;
      if (!final) {
        this.panel.setStatus('연결이 끊겼어요. 다시 연결하는 중…');
        if (!this.welcomed) this.joinModal?.setBusy(true, '다시 연결하는 중…');
        return;
      }
      if (this.welcomed) this.fatal(this.room ? '서버와 연결이 끊겼어요. 서버 점검·재시작이면 방이 닫혔을 수 있어요.' : '서버와 연결이 끊겼어요.');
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
    this.moveSync.reset();
    hideBoot();
    this.entities.forEach((e) => this.destroyEntity(e));
    this.entities.clear();
    this.labels.clear();
    this.path = [];
    this.joinModal?.close();
    this.joinModal = null;
    // 서버가 알려 준 장소가 기준. 구버전 서버(place 없음)는 강남으로 간주
    const wp = m.place;
    const confirmed = findPlace(this.table, wp?.id) ?? (wp ? { id: wp.id, kind: wp.kind, region: wp.region, label: wp.label, template: wp.template, variant: wp.variant } : null)
      ?? findPlace(this.table, DEFAULT_PLACE_ID) ?? this.place;
    if (confirmed && confirmed.id !== this.place?.id) this.choosePlace(confirmed);
    this.room = roomStateOf(m.invite);
    if (this.room && confirmed) { // 초대 방: 제보·현황판은 방 id(invite:…)가 아니라 고른 실제 장소로 간다(서버가 report_place_id 로 알려 준다)
      setCurrentPlace({ ...confirmed, id: wp?.report_place_id ?? confirmed.id }, regionOf(this.table, confirmed)?.label ?? confirmed.label);
      this.inviteHud.show({ title: roomTitle(wp?.label), expiresAt: m.invite?.expires_at ?? '', isHost: this.room.isHost });
    } else {
      this.inviteHud.hide();
      if (confirmed) saveLastPlace(confirmed.id); // 초대 방은 '마지막 장소'로 기억하지 않는다
    }
    this.events.emit('place-changed', this.place); // 장소 이름판(R7)이 듣는다
    this.panel.showPlaceChange(true);
    this.placeBtn.setVisible(true);
    this.cardBtn.setVisible(true);
    this.nickname = m.you.nickname;
    rememberNickname(m.you.nickname);
    this.myId = m.you.session_id;
    this.role = m.you.role;
    this.chatLog.setMyId(this.myId);
    this.chatLog.reset(historyToLines(m.recent_chat, Date.now()));
    this.chatLog.show(true);
    m.players.forEach((p) => this.upsertPlayer(p));
    this.resetNotes(m.notes);
    this.applyBoard(m.board);
    if (this.usedEntryPending) this.showUsedRecap();
    this.panel.setStatus('연결됨');
    this.applyRole(m.player_count, m.capacity, m.player_count < m.capacity);
    this.refreshNudge();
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

  private applyBoard(rawBoard: BoardSnapshot): void {
    const demo = import.meta.env.DEV ? gapDemoFromQuery(window.location.search) : null; // 개발 전용: ?gapdemo=cold-4-5 로 체감 차이 상태를 강제
    const board = demo ? { ...rawBoard, ...demo } : rawBoard;
    this.lastBoard = board;
    this.refreshGapFx();
    const decision = decideWeather({ moodCounts: board.mood_counts, dominantMood: board.dominant_mood, kma: board.kma });
    if (!sameWeather(decision, this.weather)) this.fx.set(decision);
    this.weather = decision;
    this.panel.update(board, decision, myActiveWords(this.used, board.region_code, Date.now()));
    this.refreshDiary(board.region_code);
    if (this.welcomed) this.checkUsed(board);
    this.billboardFrame = billboardFrame(board.kma);
    this.drawBillboard(this.billboardFrame);
  }

  /** 오늘의 체감 기록을 받아 패널에 그린다. 보드 갱신 흐름에 얹어 같은 지역은 30초에 한 번만 요청(서버도 45초 캐시), 실패하면 이전 그림을 둔다 */
  private refreshDiary(region: string): void {
    const d = this.diary;
    const changed = d.region !== region;
    if (d.busy && !changed) return;
    if (!changed && Date.now() - d.at < 30_000) return;
    if (changed) { d.region = region; this.panel.setDiary(null); }
    d.busy = true;
    d.at = Date.now();
    getDiary(undefined, region).then((r) => {
      if (this.diary.region === region) this.panel.setDiary(r);
    }).catch(() => {
      if (this.diary.region === region) d.at = Date.now() - 20_000; // 10초 뒤쯤 다시 시도
      if (changed && this.diary.region === region) this.panel.setDiary({ region_code: region, date: '', current_slot: '', flow: [], generated_at: '' });
    }).finally(() => { d.busy = false; });
  }

  /** 내 제보 단어가 현황판에 올랐으면 센다. 첫 입장 현황판은 요약용으로만 세고, 이후는 토스트 */
  private checkUsed(board: BoardSnapshot): void {
    const entry = this.usedEntryPending;
    const { state, fresh } = detectHits(this.used, board.region_code, board.top_keywords.map((k) => k.keyword), Date.now(), !entry);
    if (fresh.length) { this.used = state; saveUsed(state); }
    if (entry) return;
    if (fresh.length) this.usedToast.push(hitText(fresh.map((h) => h.word), fresh[0].label)); // 같은 호출의 hit는 모두 같은 지역
  }

  /** 입장 직후 한 번: 마지막 방문 이후 내 제보가 올랐던 횟수 */
  private showUsedRecap(): void {
    this.usedEntryPending = false;
    const { state, count } = takeRecap(this.used, Date.now());
    if (!count) return;
    this.used = state;
    saveUsed(state);
    this.usedToast.push(recapText(count));
  }

  /** 제보 성공: 기록하고, 이미 도착한 현황판에 내 단어가 있으면 바로 알린다(방송이 응답보다 먼저 올 수 있음) */
  private onReported(res: PostReportResponse): void {
    const r = res.result;
    if (res.is_fallback || r.safety_flag || !this.lastBoard) return;
    this.used = addMyReport(this.used, { at: Date.now(), region: this.lastBoard.region_code, label: this.regionLabel || r.region_label, words: r.keywords }, Date.now());
    saveUsed(this.used);
    this.checkUsed(this.lastBoard);
    this.panel.update(this.lastBoard, this.weather, myActiveWords(this.used, this.lastBoard.region_code, Date.now()));
  }

  /** 체감 차이 연출 계획을 다시 정한다(보드가 오거나 실내·실외 맵이 바뀔 때). 승강장은 비·바람만 끈다 */
  private refreshGapFx(): void {
    this.gapPlan = gapFxPlan(gapView(this.lastBoard), this.curFamily === 'subway' || this.curFamily === 'office');
    this.gapFx.set(this.gapPlan);
  }

  /** 캐릭터를 1px 아래로 내려 그려 움츠린 느낌을 낸다(위치·깊이는 그대로, 그림 기준점만 이동). 걷는 중이 아닐 때 가끔 1px 더 떤다 */
  private applyHunch(e: Entity, time: number): void {
    const idle = !e.movingUntil && !e.sitting;
    const off = this.gapPlan.shrink ? 1 + (idle && !prefersReducedMotion() && Math.floor(time / 180) % 7 === 0 ? 1 : 0) : 0;
    if (e.hunch === off) return;
    e.hunch = off;
    for (const sp of [e.sprite, ...e.layers.map((l) => l.sprite)]) sp.setOrigin(0.5, 1 - off / sp.height);
  }

  // ---------------------------------------------------------------- 전광판 (ADR-050)

  private createBillboard(spot: { x: number; y: number }): void {
    this.billboardTex = this.textures.createCanvas('billboard', BILLBOARD_W, BILLBOARD_H)!;
    this.add.image(spot.x, spot.y, 'billboard').setOrigin(0, 0).setDepth(BILLBOARD_DEPTH);
    this.billboardLabels = new BillboardLabels(spot);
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
    const b = this.features.billboard;
    return b !== null && pointInRect(p.worldX, p.worldY, b, 4);
  }

  private openForecast(): void {
    if (isModalOpen()) return;
    openForecastWindow({ onOpen: () => this.releaseKeys(), onGoBoard: () => this.panel.focusKma() });
  }

  /** 지역 날씨 공유 카드(ADR-165). 초대 방은 버튼도 숨기지만 여기서도 막는다 */
  // ---------------------------------------------------------------- 쪽지 (ADR-168)

  private noteUnderMe() {
    const me = this.entities.get(this.myId);
    return me && this.welcomed && !this.room ? this.noteBoard.at(me.tile.x, me.tile.y) : undefined;
  }

  /** 입장·장소 이동·초대 방 전환 때 목록과 창을 비운다(목록이 있으면 새로 그린다) */
  private resetNotes(list?: readonly NoteInfoLike[]): void {
    this.noteLayer?.clear();
    this.noteBoard.reset(list);
    this.noteBoard.all().forEach((n) => this.noteLayer.set(n));
    this.noteCardState = CARD_CLOSED;
    this.noteVersion++;
    this.noteComposer?.close();
    this.noteComposer = null;
    window.clearTimeout(this.noteComposerTimer);
    this.renderNoteCard();
  }

  /** 걷거나 쪽지가 바뀌면 '내가 선 칸의 쪽지'에 맞춰 펼친 창을 연다/닫는다 */
  private syncNoteCard(): void {
    const me = this.entities.get(this.myId);
    const sig = `${me?.tile.x},${me?.tile.y},${this.noteVersion},${this.welcomed}`;
    if (sig === this.noteSig) return;
    this.noteSig = sig;
    const next = cardOnTile(this.noteCardState, this.noteUnderMe()?.id ?? null);
    if (next !== this.noteCardState) { this.noteCardState = next; this.renderNoteCard(); }
  }

  private renderNoteCard(): void {
    const n = this.noteCardState.id === null ? undefined : this.noteBoard.get(this.noteCardState.id);
    if (n) this.noteCard.show(n); else this.noteCard.hide();
  }

  /** 채팅줄의 '쪽지' 버튼: 지금 선 자리에 놓을 수 있는지 먼저 보고 쓰기 창을 연다 */
  private openNote(): void {
    if (isModalOpen()) return;
    const me = this.entities.get(this.myId);
    const why = writeBlock({
      welcomed: this.welcomed, role: this.role, invite: !!this.room, sitting: !!me?.sitting, tile: me?.tile ?? null,
      blocked: (x, y) => this.grid.blocked(x, y), canSit: (x, y) => canSitAt(this.benches, x, y), noteAt: (x, y) => this.noteBoard.at(x, y),
    });
    if (why) { showToast(why); return; }
    this.releaseKeys();
    this.noteComposer = openComposer((text) => this.sendNote(text));
  }

  private sendNote(text: string): void {
    const c = this.noteComposer;
    if (!c) return;
    if (!this.socket?.send({ type: 'note_add', text, collection_key: ensureCollectionKey() })) { c.setError('연결이 끊겨 있어요. 잠시 뒤 다시 해 주세요'); return; }
    c.setBusy(true);
    window.clearTimeout(this.noteComposerTimer);
    this.noteComposerTimer = window.setTimeout(() => this.noteComposer?.setError('응답이 없어요. 잠시 뒤 다시 해 주세요'), 6000);
  }

  private sendNoteAction(type: 'note_like' | 'note_report', id: number): void {
    if (!this.socket?.send({ type, id, collection_key: ensureCollectionKey() })) { this.noteCard.settle(); showToast('연결이 끊겨 있어요'); }
  }

  private onNoteAdded(n: NoteInfoLike): void {
    this.noteBoard.upsert(n);
    this.noteLayer.set(n);
    this.noteVersion++;
    if (n.mine && this.noteComposer) { // 방금 내가 놓았다: 쓰기 창을 닫고, 내가 선 칸이라 창이 저절로 뜨지 않게 한다
      window.clearTimeout(this.noteComposerTimer);
      this.noteComposer.close();
      this.noteComposer = null;
      this.noteCardState = { id: null, pinned: false, dismissed: n.id };
      showToast('쪽지를 놓았어요. 24시간 뒤에 사라져요', 3500);
    }
  }

  private onNoteUpdated(id: number, likes: number, liked?: boolean): void {
    const n = this.noteBoard.setLikes(id, likes, liked);
    if (!n) return;
    this.noteLayer.set(n);
    if (this.noteCardState.id === id) this.noteCard.show(n);
  }

  private onNoteRemoved(id: number): void {
    this.noteBoard.remove(id);
    this.noteLayer.remove(id);
    this.noteVersion++;
    this.noteCardState = cardOnRemoved(this.noteCardState, id);
    this.renderNoteCard();
  }

  private onNoteRejected(reason: NoteRejectReason, id?: number): void {
    const text = noteRejectText(reason);
    if (this.noteComposer) { window.clearTimeout(this.noteComposerTimer); this.noteComposer.setError(text); return; }
    this.noteCard.settle();
    if (id !== undefined && reason === 'not_found') this.onNoteRemoved(id); // 그새 사라진 쪽지
    showToast(text);
  }

  private openCard(): void {
    if (!this.welcomed || !this.place || this.room || isModalOpen()) return;
    void openShareCard({ game: this.game, place: this.place, regionLabel: this.regionLabel, board: this.lastBoard, onOpen: () => this.releaseKeys() });
  }

  private openReport(prefill = ''): void {
    if (!this.welcomed || isModalOpen()) return;
    this.releaseKeys();
    openReportModal(this.nickname, undefined, prefill, (res) => this.onReported(res), this.giftHooks());
  }

  // ---------------------------------------------------------------- 캐릭터

  private createAnimations(): void {
    for (const kind of CHARACTER_KINDS) for (let v = 0; v < CHARACTER.variants; v++) this.defineWalk(kind, v);
  }

  /** 몸 시트 하나(기본 머리 또는 헤어스타일 hair)의 4방향 걷기 애니메이션을 만든다(이미 있으면 건너뜀) */
  private defineWalk(kind: CharacterKind, v: number, hair?: string | null): void {
    for (const dir of CHARACTER.directions) {
      const key = walkKey(kind, v, dir, hair);
      if (this.anims.exists(key)) continue;
      this.anims.create({
        key,
        frames: CHARACTER.walkColumns.map((c) => ({ key: characterKey(kind, v, hair), frame: characterFrame(dir, c) })),
        frameRate: CHARACTER.walkFrameRate,
        repeat: -1,
      });
    }
  }

  /**
   * 지금 이 사람이 쓸 헤어스타일 몸 id(T86, ADR-171). 기본 머리면 null. 스타일 시트(걷기·앉기·뒷앉기 3장)가 아직 없으면 불러오고 그동안은 null(기본 머리)이다.
   * 모자 레이어가 실제로 그려질 때만 '모자용' 변형(포니·똥머리 매듭 없음)을 고른다 — 모자와 몸이 같은 순간에 바뀐다.
   */
  private bodyId(e: Entity): string | null {
    const hatShown = e.layers.some((l) => l.part === 'hat');
    const id = hairBodyId({ hair: e.outfit.hair, hat: hatShown ? e.outfit.hat : null });
    if (!id) return null;
    const keys = [characterKey(e.kind, e.variant, id), characterSitKey(e.kind, e.variant, id), characterSitBackKey(e.kind, e.variant, id)];
    if (keys.some((k) => this.failedTex.has(k))) return null; // 로드 실패: 기본 머리로 그린다
    if (keys.every((k) => this.textures.exists(k))) { this.defineWalk(e.kind, e.variant, id); return id; }
    const sheet = keys[0];
    if (!this.loadingTex.has(sheet)) {
      this.loadingTex.add(sheet);
      this.load.spritesheet(sheet, characterUrl(e.kind, e.variant, id), { frameWidth: CHARACTER.frameWidth, frameHeight: CHARACTER.frameHeight });
      this.load.image(keys[1], characterSitUrl(e.kind, e.variant, id));
      this.load.image(keys[2], characterSitBackUrl(e.kind, e.variant, id));
      if (!this.load.isLoading()) this.load.start();
    }
    return null;
  }

  /** 몸 스프라이트의 텍스처를 지금 상태(앉기·걷기·대기)와 헤어스타일에 맞춘다 */
  private applyBody(e: Entity): void {
    const hair = this.bodyId(e);
    if (e.sitting) e.sprite.setTexture(e.sitBack && this.textures.exists(characterSitBackKey(e.kind, e.variant, hair)) ? characterSitBackKey(e.kind, e.variant, hair) : characterSitKey(e.kind, e.variant, hair));
    else if (e.movingUntil) e.sprite.anims.play(walkKey(e.kind, e.variant, e.dir as Direction, hair), true);
    else {
      e.sprite.anims.stop();
      e.sprite.setTexture(characterKey(e.kind, e.variant, hair), characterFrame(e.dir, CHARACTER.idleColumn));
    }
    this.syncLayers(e);
  }

  private upsertPlayer(p: Player): void {
    const existing = this.entities.get(p.session_id);
    const kind: CharacterKind = isCharacterKind(p.character) ? p.character : DEFAULT_CHARACTER_KIND; // 구버전 서버 응답 대비
    const variant = playerVariant(p);
    const isMe = p.session_id === this.myId;
    // 서버가 outfit을 보낼 때만 따른다(구버전·서버 미지원이면 undefined → 가진 값 유지: 내 것은 로컬 선택, 남의 것은 없음)
    const incoming = p.outfit !== undefined ? sanitizeOutfit(p.outfit, kind) : undefined;
    if (isMe && incoming) this.myOutfit = incoming;
    if (existing) {
      // 빠르게 꾸미는 중(보낼 값이 대기 중)에는 늦게 온 서버 응답으로 내 화면을 되돌리지 않는다
      const locked = isMe && this.appearanceSender.busy;
      const k = locked ? existing.kind : kind;
      const v = locked ? existing.variant : variant;
      const o = locked ? existing.outfit : incoming ?? sanitizeOutfit(existing.outfit, k);
      // 외형만 바뀐 알림(player_updated)은 이동 중인 위치·방향을 건드리지 않는다
      if (existing.kind !== k || existing.variant !== v || !sameOutfit(existing.outfit, o)) this.applyAppearance(existing, k, v, o);
      this.applyIncomingTrinket(existing, p, isMe);
      return;
    }
    const pos = feet({ x: p.x, y: p.y });
    const sprite = this.add.sprite(pos.x, pos.y, characterKey(kind, variant), characterFrame(p.dir, CHARACTER.idleColumn)).setOrigin(0.5, 1);
    const outfit = incoming ?? (isMe ? sanitizeOutfit(this.myOutfit, kind) : { ...NO_OUTFIT });
    const ent: Entity = { id: p.session_id, sprite, tile: { x: p.x, y: p.y }, dir: p.dir, kind, variant, movingUntil: 0, sitting: false, outfit, layers: [] };
    this.entities.set(p.session_id, ent);
    if (p.sitting) this.sitDown(ent);
    this.rebuildLayers(ent);
    this.applyBody(ent);
    this.applyIncomingTrinket(ent, p, isMe);
    this.labels.add(p.session_id, p.nickname, isMe);
    this.nicks.set(p.session_id, p.nickname);
  }

  /** 위치·이동 상태를 유지한 채 텍스처와 걷기 애니메이션만 바꾼다 (ADR-047) */
  private applyAppearance(e: Entity, kind: CharacterKind, variant: number, outfit: Outfit): void {
    e.kind = kind;
    e.variant = variant;
    e.outfit = outfit;
    this.rebuildLayers(e); // 먼저: 모자가 실제로 그려지는지가 몸 시트(모자용 변형)를 고르는 데 쓰인다
    this.applyBody(e);
  }

  // ---------------------------------------------------------------- 옷 레이어 (ADR-073)

  /** 입은 옷마다 몸 위에 겹쳐 그릴 스프라이트를 다시 만든다(하의 → 상의 → 가방 → 모자). 텍스처가 없으면 지연 로드를 요청하고 그 옷은 건너뛴다 */
  private rebuildLayers(e: Entity): void {
    e.layers.forEach((l) => l.sprite.destroy());
    e.layers = [];
    for (const { part, key } of layerParts(e.outfit)) {
      const sheet = wardrobeKey(key, e.kind);
      const sit = wardrobeSitKey(key, e.kind);
      if (this.failedTex.has(sheet) || this.failedTex.has(sit)) continue; // 로드 실패: 레이어 없이 그린다
      if (!this.textures.exists(sheet) || !this.textures.exists(sit)) { this.requestLayerTextures(part, key, e.kind); continue; }
      e.layers.push({ part, key, sprite: this.add.sprite(e.sprite.x, e.sprite.y, sheet, 0).setOrigin(0.5, 1) });
    }
    e.hunch = undefined; // 새 레이어에도 움츠림 기준점을 다시 적용
    this.syncLayers(e);
  }

  private requestLayerTextures(part: WardrobePart, key: string, kind: CharacterKind): void {
    const sheet = wardrobeKey(key, kind);
    const sit = wardrobeSitKey(key, kind);
    if (this.loadingTex.has(sheet)) return;
    this.loadingTex.add(sheet);
    if (!this.textures.exists(sheet)) {
      this.load.spritesheet(sheet, wardrobeUrl(part, key, kind), { frameWidth: CHARACTER.frameWidth, frameHeight: CHARACTER.frameHeight });
    }
    if (!this.textures.exists(sit)) this.load.image(sit, wardrobeUrl(part, key, kind, true));
    if (!this.load.isLoading()) this.load.start();
  }

  /** 레이어를 몸 스프라이트와 같은 위치·프레임·앉기 상태로 맞춘다. 깊이는 몸 바로 위에서 순서대로 쌓는다 */
  private syncLayers(e: Entity): void {
    e.layers.forEach((l, i) => {
      const back = e.sitting && e.sitBack ? wardrobeSitBackKey(l.key, e.kind) : null; // 뒷모습 앉기: 뒷모습 그림이 없는 옷은 숨긴다(앞모습 그림을 뒤집어 쓰지 않는다)
      l.sprite.setVisible(!back || this.textures.exists(back));
      const want = back && this.textures.exists(back) ? back : e.sitting ? wardrobeSitKey(l.key, e.kind) : wardrobeKey(l.key, e.kind);
      if (l.sprite.texture.key !== want) {
        if (e.sitting) l.sprite.setTexture(want);
        else l.sprite.setTexture(want, e.sprite.frame.name);
      } else if (!e.sitting) l.sprite.setFrame(e.sprite.frame.name);
      l.sprite.setPosition(e.sprite.x, e.sprite.y).setDepth(e.sprite.depth + 0.01 * (i + 1));
    });
  }

  private destroyEntity(e: Entity): void {
    this.tweens.killTweensOf(e.sprite);
    e.trinket?.sprite?.destroy();
    e.trinket = undefined;
    e.layers.forEach((l) => l.sprite.destroy());
    e.layers = [];
    e.sprite.destroy();
  }

  /** 오늘 추천 옷: 광장 날씨 판단(제보 다수 → 기상청)과 기상청 체감온도로 정한다 (docs/09 5절 ④) */
  private recommended(): Set<string> {
    const b = this.lastBoard;
    return recommendedKeys({ precip: this.weather.precip, kma: b?.kma, moodCounts: b?.mood_counts, dominantMood: b?.dominant_mood });
  }

  private openAppearance(startTab: 'look' | 'collection' = 'look'): void {
    if (!this.welcomed || this.role === null || isModalOpen() || this.room) return; // 초대 방은 서버가 정장을 강제한다
    this.releaseKeys();
    const me = this.entities.get(this.myId);
    openAppearanceModal(
      {
        kind: me?.kind ?? loadCharacterKind(),
        color: me?.variant ?? loadCharacterColor() ?? characterVariant(this.nickname),
        outfit: me?.outfit ?? this.myOutfit,
      },
      this.recommended(),
      (s) => this.applyMyLook(s),
      { hooks: this.collectionHooks(), startTab },
    );
  }

  // ---------------------------------------------------------------- 보상 소품·수집첩 (ADR-167)

  /** 초대 방(익명)에서는 소품이 보이지 않으므로 들고 다니기 자체를 막는다(서버도 비운다) */
  private collectionHooks(): CollectionHooks {
    return { canCarry: () => !this.room, carried: () => this.carried, setCarried: (k) => this.setCarried(k, true) };
  }

  private giftHooks(): GiftHooks {
    return {
      canCarry: () => !this.room,
      isCarried: (k) => this.carried === k,
      carry: (k) => this.setCarried(k, true),
      openCollection: () => this.openAppearance('collection'), // 제보 창은 보여 주던 쪽에서 먼저 닫는다
    };
  }

  /** 들고 다닐 소품 정하기: 기억하고 내 화면에 먼저 보인 뒤 서버에 보낸다(서버가 소유를 확인해 모두에게 방송) */
  private setCarried(key: string | null, send: boolean): void {
    this.carried = key;
    saveCarried(key);
    this.socket?.setTrinket(key, this.room ? null : peekCollectionKey());
    const me = this.entities.get(this.myId);
    if (me) this.setEntityTrinket(me, key);
    if (send) this.trinketSender.push({ key });
  }

  /** 서버가 보낸 player 의 소품을 따른다. 내 것은 보낼 값이 대기 중이면 되돌리지 않고, 서버가 비웠으면(소유 없음·초대 방) 기억도 비운다 */
  private applyIncomingTrinket(e: Entity, p: Player, isMe: boolean): void {
    if (p.trinket === undefined) return; // 구버전 서버
    const key = isTrinketKey(p.trinket) ? p.trinket : null;
    if (isMe) {
      if (this.trinketSender.busy) return;
      if (key !== this.carried && !this.room) { this.carried = key; saveCarried(key); }
    }
    this.setEntityTrinket(e, key);
  }

  private setEntityTrinket(e: Entity, key: string | null): void {
    if ((e.trinket?.key ?? null) === key) return;
    e.trinket?.sprite?.destroy();
    e.trinket = key ? { key, sprite: null } : undefined;
    this.syncTrinketSprite(e);
  }

  /** 텍스처가 준비돼 있으면 스프라이트를 만든다. 없으면 불러오고, 본 그림 파일이 없으면 코드로 그린 임시 그림을 쓴다 */
  private syncTrinketSprite(e: Entity): void {
    const t = e.trinket;
    if (!t || t.sprite) return;
    const tex = trinketTexKey(t.key);
    if (!this.textures.exists(tex)) {
      if (this.failedTex.has(tex)) this.makePlaceholderTexture(t.key, tex);
      else {
        if (!this.loadingTex.has(tex)) { this.loadingTex.add(tex); this.load.image(tex, trinketUrl(t.key)); if (!this.load.isLoading()) this.load.start(); }
        return;
      }
    }
    t.sprite = this.add.image(e.sprite.x, e.sprite.y, tex).setOrigin(0.5, 0.5).setDisplaySize(TRINKET_DISPLAY_PX, TRINKET_DISPLAY_PX);
  }

  private makePlaceholderTexture(key: string, tex: string): void {
    const c = this.textures.createCanvas(tex, TRINKET_SIZE, TRINKET_SIZE);
    if (!c) return;
    const ctx = c.getContext();
    placeholderPixels(key).forEach((row, y) => row.forEach((color, x) => { if (color) { ctx.fillStyle = color; ctx.fillRect(x, y, 1, 1); } }));
    c.refresh();
  }

  /** 꾸미기 창에서 고른 즉시: 기억하고, 내 화면에 먼저 적용하고, 서버에는 간격을 두어 보낸다(서버 outfit 지원 전에도 내 화면은 바뀐다) */
  private applyMyLook(s: AppearanceState): void {
    saveCharacterKind(s.kind);
    saveCharacterColor(s.color);
    saveOutfit(s.outfit);
    this.myOutfit = s.outfit;
    const me = this.entities.get(this.myId);
    if (me && (me.kind !== s.kind || me.variant !== s.color || !sameOutfit(me.outfit, s.outfit))) this.applyAppearance(me, s.kind, s.color, s.outfit);
    this.socket?.setAppearance(s.kind, s.color, s.outfit);
    this.appearanceSender.push(s);
  }

  /** 벤치에 앉은 모습: 같은 칸에서 그림만 좌석 높이로 올리고 앉은 프레임을 보인다 */
  private sitDown(e: Entity): void {
    this.tweens.killTweensOf(e.sprite);
    const pos = feet(e.tile);
    e.sprite.anims.stop();
    const hair = this.bodyId(e);
    e.sitBack = isNorthSeat(this.northSeats, e.tile.x, e.tile.y) && this.textures.exists(characterSitBackKey(e.kind, e.variant, hair)); // 사무실 책상·회의 테이블은 모니터를 보고 앉는 뒷모습(ADR-154)
    e.sprite.setTexture(e.sitBack ? characterSitBackKey(e.kind, e.variant, hair) : characterSitKey(e.kind, e.variant, hair));
    e.sprite.setPosition(pos.x, pos.y - SEAT_RISE_PX);
    e.sitting = true;
    e.dir = e.sitBack ? 'up' : 'down';
    e.movingUntil = 0;
  }

  /** 일어서기: 원래 칸(벤치 아래)으로 돌아와 대기 프레임 */
  private standUp(e: Entity): void {
    if (!e.sitting) return;
    e.sitting = false;
    e.sitBack = false;
    const pos = feet(e.tile);
    e.sprite.setTexture(characterKey(e.kind, e.variant, this.bodyId(e)), characterFrame(e.dir, CHARACTER.idleColumn));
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
    this.destroyEntity(e);
    this.entities.delete(id);
    this.labels.remove(id);
    this.nicks.delete(id);
  }

  /** 트윈 없이 즉시 위치 설정 (서버 기준 복귀) */
  private teleport(e: Entity, tile: Tile, dir: Dir): void {
    this.tweens.killTweensOf(e.sprite);
    e.sitting = false;
    e.sitBack = false;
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
    e.sprite.anims.play(walkKey(e.kind, e.variant, dir as Direction, this.bodyId(e)), true);
    this.tweens.add({ targets: e.sprite, x: pos.x, y: pos.y, duration: STEP_MS, ease: 'Linear' });
  }

  private onPlayerMoved(m: ServerMessageOf<'player_moved'>): void {
    if (m.session_id === this.myId && this.role === 'player') return; // 낙관적 이동으로 이미 반영
    const e = this.entities.get(m.session_id);
    if (e) this.moveEntity(e, { x: m.x, y: m.y }, m.dir);
  }

  /** 개발 전용 위치 로그: 보낸 이동(s)·서버 거부로 되돌아감(r)·거부 무시(i) */
  private moveLog: { t: number; k: 's' | 'r' | 'i'; x: number; y: number }[] = [];
  private logMove(k: 's' | 'r' | 'i', x: number, y: number): void {
    if (import.meta.env.DEV) this.moveLog.push({ t: Math.round(this.time.now), k, x, y });
  }

  private onMoveRejected(m: ServerMessageOf<'move_rejected'>): void {
    if (!this.moveSync.shouldApply(m.epoch)) { this.logMove('i', m.x, m.y); return; } // 이미 되돌린 거부의 뒤늦은 중복(ADR-135)
    this.logMove('r', m.x, m.y);
    const me = this.entities.get(this.myId);
    this.path = [];
    this.queuedDir = null;
    this.pendingSeat = null;
    if (!me) return;
    // 몇 칸 안이면 순간이동 대신 걸어서 돌아간다(부드러운 보정), 멀면 즉시 서버 위치로
    const dist = Math.abs(me.tile.x - m.x) + Math.abs(me.tile.y - m.y);
    if (dist === 0 || dist > 3) this.teleport(me, { x: m.x, y: m.y }, m.dir);
    else this.moveEntity(me, { x: m.x, y: m.y }, m.dir);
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
    const dir = this.moveDirOf(ev);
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

  /** 방향키 + WASD(ADR-099). keyup은 입력창 포커스가 바뀐 뒤에도 눌림을 풀어야 하므로 문맥을 보지 않는다 */
  private moveDirOf(ev: KeyboardEvent, release = false): Dir | null {
    return moveKeyDir(ev, {
      focus: release ? 'none' : focusKind(),
      modal: release ? 'none' : isModalOpen() ? 'other' : 'none',
    });
  }

  private onKeyUp = (ev: KeyboardEvent): void => {
    const dir = this.moveDirOf(ev, true);
    if (dir) this.held = this.held.filter((d) => d !== dir);
  };

  private releaseKeys = (): void => {
    this.held = [];
    this.queuedDir = null;
  };

  private onPointer(p: Phaser.Input.Pointer): void {
    if (isTyping()) (document.activeElement as HTMLElement).blur();
    if (isModalOpen()) return;
    if (this.animals.hitCat(p.worldX, p.worldY)) { this.animals.petCat(); return; } // 고양이를 누르면 하트 (맵 클릭 이동과 겹치지 않게 여기서 끝낸다)
    if (this.onBillboard(p)) { this.openForecast(); return; } // 전광판을 누르면 시간대별 예보 창(ADR-053)
    if (!this.welcomed) return;
    const tile = { x: Math.floor(p.worldX / TILE_SIZE), y: Math.floor(p.worldY / TILE_SIZE) };
    const me = this.entities.get(this.myId);
    if (me && tile.x === me.tile.x && tile.y === me.tile.y) { this.openAppearance(); return; } // 내 캐릭터를 누르면 꾸미기
    if (this.room?.isHost && this.askKickAt(tile)) return; // 방장: 다른 캐릭터를 누르면 내보내기 확인
    const tapped = this.room ? undefined : this.noteBoard.at(tile.x, tile.y);
    if (tapped) { this.noteCardState = cardPin(this.noteCardState, tapped.id); this.renderNoteCard(); } // 쪽지를 누르면 펼친다(걷기는 그대로 이어진다)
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
    if (!this.socket?.send({ type: 'move', x: target.x, y: target.y, epoch: this.moveSync.current })) { this.path = []; return; }
    if (fromPath) this.path.shift();
    this.logMove('s', target.x, target.y);
    this.lastMoveAt = time;
    this.moveEntity(me, target, dir);
  }

  /** 맵의 횡단보도 사각형 안에 캐릭터가 있으면 버스가 그 앞에서 기다린다 (ADR-058·088) */
  private crosswalkBusy(): boolean {
    const r = this.features.crosswalk;
    if (!r) return false;
    for (const e of this.entities.values()) {
      if (tileInRect(e.tile.x, e.tile.y, r, TILE_SIZE)) return true;
    }
    return false;
  }

  /** 스프라이트 프레임 안 머리 꼭대기 행(이름표·입김 위치). 뒷모습 앉은 그림은 앞모습 앉은 그림보다 2줄 위다 */
  private headTopOf(e: Entity): number {
    return e.sitting ? (e.sitBack ? CHARACTER.sitHeadTop - 2 : CHARACTER.sitHeadTop) : CHARACTER.headTop;
  }

  /** 입김·땀 입자가 나올 캐릭터 목록을 넘기고 움츠림을 적용한다. 연출이 꺼져 있으면 거의 비용이 없다 */
  private updateGapFx(time: number): void {
    const p = this.gapPlan;
    const actors: GapActor[] = [];
    for (const e of this.entities.values()) {
      this.applyHunch(e, time);
      if (p.breath > 0 || p.sweat) {
        actors.push({ id: e.id, x: e.sprite.x, headY: e.sprite.y - (CHARACTER.frameHeight - this.headTopOf(e)), dir: e.dir });
      }
    }
    this.gapFx.update(this.time.now, actors);
  }

  update(time: number, delta: number): void {
    this.stepLocal(time);
    this.syncNoteCard();
    this.fx.update(time, delta);
    this.updateGapFx(time);
    this.animals.update(this.time.now, delta);
    const busy = this.crosswalkBusy();
    this.traffic.update(delta, busy);
    const sig = this.traffic.signal();
    if (sig !== this.lightShown) this.applySignalImages(sig);
    this.taxiStand?.update(delta, busy);
    this.tod.update(delta, Date.now(), [...this.traffic.images(), ...(this.taxiStand?.images() ?? [])], sig);
    this.placeSignView?.setNight(this.tod.light); // 구·시 표지판 밤 반사 (ADR-103)
    for (const e of this.entities.values()) {
      // depth = y (발밑 기준 정렬). 앉으면 벤치 그림(아래 가장자리 = 벤치 앞 칸 윗변) 위에 그린다
      e.sprite.setDepth(e.sitting ? e.tile.y * TILE_SIZE + SEAT_DEPTH_OFFSET : e.sprite.y);
      if (e.movingUntil && time >= e.movingUntil) {
        e.movingUntil = 0;
        e.sprite.anims.stop();
        e.sprite.setFrame(characterFrame(e.dir, CHARACTER.idleColumn));
      }
      this.syncLayers(e);
      // 모자·곱슬/똥머리 같은 헤어스타일은 머리 위로 0~4px 솟는다(HAT_RISE_BY_KEY·HAIR_RISE_BY_KEY, 큰 쪽): 이름표·말풍선이 닿지 않게 올린다
      const hatRise = headRisePx({ hair: e.outfit.hair, hat: e.layers.some((l) => l.part === 'hat') ? e.outfit.hat : null });
      const headTopY = e.sprite.y - (CHARACTER.frameHeight - this.headTopOf(e));
      this.labels.setPosition(e.id, e.sprite.x, headTopY - 2 - hatRise);
      const ts = e.trinket?.sprite;
      if (ts) { // 머리 옆 어깨 높이에서 천천히 둥둥. 걷기·앉기·뒷모습 모두 같은 규칙(이름표·말풍선은 머리 위라 가리지 않는다)
        const pos = trinketPosition(e.sprite.x, headTopY, time, prefersReducedMotion());
        ts.setPosition(pos.x, pos.y).setDepth(e.sprite.depth + 0.5);
      }
    }
  }
}
