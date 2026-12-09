/** docs/02-architecture.md §3 / §5.2 와 1:1 */
export type RegionCode = 'SEOUL_GANGNAM';

export type WeatherMood =
  | 'BITING_COLD' | 'CHILLY_WIND' | 'MILD_OK' | 'HUMID_STUFFY'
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

export interface RecentReport {
  report_id: number;
  nickname: string;
  weather_mood: WeatherMood;
  summary_line: string;
  board_callout: string;
  gear_props: GearProp[];
  created_at: string; // ISO8601 UTC
}

export interface BoardSnapshot {
  region_code: RegionCode;
  window_minutes: number;
  top_keywords: { keyword: string; count: number }[];
  active_props: GearProp[];
  prop_reporter_counts: Partial<Record<GearProp, number>>;
  recent_reports: RecentReport[];
  dominant_mood: WeatherMood;
  generated_at: string;
}

export type Dir = 'up' | 'down' | 'left' | 'right';
export type Role = 'player' | 'spectator';
/** 캐릭터 종류: 남 m · 여 f (ADR-041). 서버 허용값과 같다. */
export type CharacterKind = 'm' | 'f';

export interface Player {
  session_id: string;
  nickname: string;
  x: number;
  y: number;
  dir: Dir;
  character: CharacterKind;
  /** 옷 색 0~7. null이면 닉네임 태그로 자동(ADR-035). 구버전 서버는 필드가 없을 수 있다 */
  color?: number | null;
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
}

export interface PostReportResponse {
  report_id: number;
  result: WeatherReportHarnessOutput;
  is_fallback: boolean;
}

export interface CooldownResponse {
  detail: 'cooldown';
  retry_after_seconds: number;
}

export interface HealthResponse {
  status: 'ok';
  llm_provider: 'mock' | 'vllm';
}
