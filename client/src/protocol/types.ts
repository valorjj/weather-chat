/** docs/02-architecture.md §3 / §5.2 와 1:1 */
/** 지역 코드: 'SEOUL_GANGNAM' 같은 SEOUL_*·GG_* (docs/10-regions.md). 표는 서버가 주는 /api/places */
export type RegionCode = string;

/** welcome.place (ADR-080). 구버전 서버에는 없다 → 강남으로 간주 */
export interface WelcomePlace { id: string; label: string; kind: string; region: string; template?: string; variant?: number; /** 초대 방 전용: 제보에 쓰는 실제 장소 id(ADR-152). 방 id(invite:…)로는 제보할 수 없다 */ report_place_id?: string }

/** welcome.invite: 초대 방일 때만 있다. expires_at 은 ISO UTC */
export interface WelcomeInvite { expires_at: string; is_host: boolean }

export type WeatherMood =
  | 'BITING_COLD' | 'CHILLY_WIND' | 'MILD_OK' | 'HOT' | 'HUMID_STUFFY'
  | 'SUDDEN_RAIN' | 'HEAVY_RAIN_WIND' | 'SNOW_SLIPPERY' | 'UNCLEAR';

export type ForecastGap =
  | 'MUCH_COLDER_THAN_FORECAST' | 'COLDER_THAN_FORECAST' | 'MATCHES_FORECAST'
  | 'WARMER_OR_HUMIDER_THAN_FORECAST' | 'UNEXPECTED_PRECIPITATION_OR_WIND';

export type GearProp =
  | 'NONE' | 'UMBRELLA' | 'MUFFLER' | 'GLOVES' | 'LIGHT_JACKET' | 'HEAVY_COAT' | 'MASK_OR_TISSUE';

export interface WeatherReportHarnessOutput {
  region_code: RegionCode;
  region_label: string;
  weather_mood: WeatherMood;
  forecast_gap: ForecastGap;
  summary_line: string;
  keywords: string[];
  gear_props: GearProp[];
  board_callout: string;
  safety_flag: boolean;
}

/** 채팅 기록 한 줄 (welcome.recent_chat, ADR-051). ts = ISO8601 UTC */
export interface ChatEntry {
  ts: string;
  session_id: string;
  nickname: string;
  text: string;
}

export interface RecentReport {
  report_id: number;
  nickname: string;
  weather_mood: WeatherMood;
  summary_line: string;
  board_callout: string;
  gear_props: GearProp[];
  created_at: string; // ISO8601 UTC
}

/** 기상청 실황 (ADR-050, docs/02-architecture.md §5.6). 서버가 정규화한 값만 온다. */
export type KmaPrecip =
  | 'NONE' | 'RAIN' | 'RAIN_SNOW' | 'SNOW' | 'SHOWER' | 'DRIZZLE' | 'DRIZZLE_SNOW' | 'SNOW_FLURRY';
export type KmaSky = 'CLEAR' | 'PARTLY_CLOUDY' | 'CLOUDY';
export interface KmaHourly { time: string; sky: KmaSky | null; precip: KmaPrecip; temp_c: number | null }
export interface KmaSnapshot {
  source: string;
  observed_at: string;
  temp_c: number | null;
  feels_like_c: number | null;
  rain_mm: number | null;
  precip: KmaPrecip;
  sky: KmaSky | null;
  humidity: number | null;
  wind_speed: number | null;
  wind_dir_deg: number | null;
  wind_dir_label: string | null;
  temp_min: number | null;
  temp_max: number | null;
  pop: number | null;
  hourly: KmaHourly[];
  fetched_at: string;
  stale: boolean;
}

/** 시간대별 예보 (ADR-053, GET /api/kma/forecast). 오늘·내일 1시간 간격 */
export interface KmaForecastHour {
  time: string; // KST ISO 정시
  sky: KmaSky | null;
  precip: KmaPrecip;
  temp_c: number | null;
  pop: number | null;
  rain_mm: number | null;
  snow_cm: number | null;
  humidity: number | null;
  wind_speed: number | null;
  wind_dir_deg: number | null;
  src: 'short' | 'ultra';
}
export interface KmaForecastDay { date: string; temp_min: number | null; temp_max: number | null; hours: KmaForecastHour[] }
export interface KmaForecast {
  source: string;
  available: boolean;
  /** available=false 일 때: disabled(기능 꺼짐) | pending(수집 전) | no_data */
  reason: string | null;
  announced_at: string | null;
  fetched_at: string | null;
  stale: boolean;
  days: KmaForecastDay[];
}

export interface BoardSnapshot {
  region_code: RegionCode;
  window_minutes: number;
  top_keywords: { keyword: string; count: number }[];
  active_props: GearProp[];
  prop_reporter_counts: Partial<Record<GearProp, number>>;
  recent_reports: RecentReport[];
  dominant_mood: WeatherMood;
  /** 60분 윈도우 분위기별 제보 수(UNCLEAR 제외, 날씨 연출용 ADR-052). 구버전 서버에는 없다 */
  mood_counts?: Partial<Record<WeatherMood, number>>;
  /** 60분 윈도우 forecast_gap별 제보 수(원값, ADR-131). 구버전 서버에는 없다 */
  gap_counts?: Partial<Record<ForecastGap, number>>;
  /** 뚜렷한 다수 의견(표본 2건 이상·최다 50% 이상). 더 추움은 COLDER/MUCH_COLDER. 아니면 'UNCLEAR'. 구버전 서버에는 없다 */
  dominant_gap?: ForecastGap | 'UNCLEAR';
  generated_at: string;
  /** 기상청 실황. 비활성·아직 수집 전이면 null (구버전 서버에는 필드 자체가 없다) */
  kma?: KmaSnapshot | null;
}

/** `GET /api/board` 응답: BoardSnapshot + 입장 전 '현관' 표시용 읽기 전용 필드(ADR-070). 구버전 서버에는 없다 */
export interface BoardResponse extends BoardSnapshot {
  player_count?: number;
  capacity?: number;
}

/** `GET /api/diary` 응답: 오늘(한국 시각) 시간대별 대표 체감의 흐름(ADR-131). 구버전 서버에는 없는 경로(404) */
export interface DiaryGroup {
  slots: string[]; // DAWN|MORNING|DAY|EVENING|NIGHT, 시간 순(이어진 같은 무드는 합쳐짐)
  mood: WeatherMood;
  keyword: string | null;
  count: number;
  faint: boolean; // 표본이 적다(1건)
}
export interface DiaryResponse {
  region_code: RegionCode;
  date: string;
  current_slot: string;
  flow: DiaryGroup[];
  generated_at: string;
}

export type Dir = 'up' | 'down' | 'left' | 'right';
export type Role = 'player' | 'spectator';
/** 캐릭터 종류: 남 m · 여 f (ADR-041). 서버 허용값과 같다. */
export type CharacterKind = 'm' | 'f';

/** 꾸미기 옷차림(ADR-073): 부위별 옷 키. 기본 옷(상의·하의)·없음(모자·가방)은 null. 서버 지원은 다음 단계라 구버전 서버에는 필드가 없다 */
export interface Outfit {
  /** 헤어스타일(T86). 구버전 서버·저장값에는 없을 수 있다 — sanitizeOutfit이 null(기본 머리)로 채운다 */
  hair: string | null;
  top: string | null;
  bottom: string | null;
  hat: string | null;
  /** 안경(T84). 구버전 서버·저장값에는 없을 수 있다 — sanitizeOutfit이 null로 채운다 */
  face: string | null;
  bag: string | null;
}

/** 바닥에 놓인 쪽지(ADR-168). 쓴 사람 정보는 없다(mine 은 '내가 쓴 것인가'뿐) */
export interface NoteInfo {
  id: number;
  x: number;
  y: number;
  text: string;
  likes: number;
  mine: boolean;
  liked: boolean;
  created_at: number; // 서버 시각(초)
}

export interface Player {
  session_id: string;
  nickname: string;
  x: number;
  y: number;
  dir: Dir;
  character: CharacterKind;
  /** 옷 색 0~7. null이면 닉네임 태그로 자동(ADR-035). 구버전 서버는 필드가 없을 수 있다 */
  color?: number | null;
  /** 벤치에 앉은 상태 (ADR-048). 구버전 서버는 필드가 없을 수 있다 */
  sitting?: boolean;
  /** 꾸미기 옷차림(ADR-073). 없으면 클라이언트가 가진 값을 유지한다(구버전 서버) */
  outfit?: Outfit | null;
  /** 들고 다니는 소품 key(ADR-167). 없으면 빈손. 초대 방에서는 서버가 항상 비운다. 구버전 서버는 필드가 없다 */
  trinket?: string | null;
}

export interface You {
  session_id: string;
  nickname: string;
  role: Role;
  character: CharacterKind;
}

// ---- REST (§5.2)
export interface PostReportRequest {
  nickname: string;
  location_hint: string;
  text: string;
  /** 없으면 서버가 강남 광장으로 (구버전 호환) */
  place_id?: string;
}

/** 제보 보상 소품·수집첩 (ADR-167). 서버 카탈로그 한 줄 */
export interface TrinketInfo { key: string; name: string; desc: string; group: 'winter' | 'rain' | 'common' }

/** 제보 응답의 보상. 열쇠가 없거나 정상 접수가 아니면 응답에 없다(null) */
export type RewardInfo =
  | { status: 'granted'; trinket: TrinketInfo; is_new: boolean; granted_today: number; daily_limit: number; owned_count: number; total: number }
  | { status: 'daily_done'; message: string; granted_today: number; daily_limit: number; owned_count: number; total: number };

/** GET /api/collection */
export interface CollectionResponse {
  catalog: TrinketInfo[];
  owned: Record<string, { count: number; first_at: number }>;
  owned_count: number;
  total: number;
  granted_today: number;
  daily_limit: number;
}

export interface PostReportResponse {
  report_id: number;
  result: WeatherReportHarnessOutput;
  is_fallback: boolean;
  reward?: RewardInfo | null;
}

/** 202: 큐에 접수됨(ADR-174·175). 결과는 WS report_result 또는 폴링으로 온다 */
export interface PostReportAccepted {
  job_id: string;
  /** 미처리 작업 중 내 순번(1 = 다음 차례) */
  position: number;
}

/** POST /api/reports 는 201(바로 처리됨) 또는 202(접수됨) */
export type PostReportOutcome = PostReportResponse | PostReportAccepted;

/** GET /api/reports/jobs/{job_id} */
export type ReportJobPoll =
  | { status: 'pending' }
  | { status: 'failed' }
  | { status: 'done'; report_id: number; result: WeatherReportHarnessOutput; is_fallback: boolean; reward?: RewardInfo | null };

export interface CooldownResponse {
  detail: 'cooldown';
  retry_after_seconds: number;
}

export interface HealthResponse {
  status: 'ok';
  llm_provider: 'mock' | 'vllm';
}
