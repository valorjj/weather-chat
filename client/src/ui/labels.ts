import type { GearProp, WeatherMood } from '../protocol';

export const MOOD_LABEL: Record<WeatherMood, string> = {
  BITING_COLD: '살을 에는 추위',
  CHILLY_WIND: '쌀쌀한 바람',
  MILD_OK: '무난해요',
  HOT: '더워요',
  HUMID_STUFFY: '후텁지근해요',
  SUDDEN_RAIN: '갑작스러운 비',
  HEAVY_RAIN_WIND: '비바람',
  SNOW_SLIPPERY: '눈·빙판길',
  UNCLEAR: '아직 모르겠어요',
};

export const PROP_LABEL: Record<GearProp, string> = {
  NONE: '없음',
  UMBRELLA: '우산',
  MUFFLER: '목도리',
  GLOVES: '장갑',
  LIGHT_JACKET: '얇은 겉옷',
  HEAVY_COAT: '두꺼운 외투',
  MASK_OR_TISSUE: '마스크/휴지',
};

export const CHAT_REJECT_MESSAGE: Record<string, string> = {
  banned: '쓸 수 없는 표현이 들어 있어요',
  rate_limited: '조금 천천히 말해 주세요',
  spectator: '관람 중에는 채팅할 수 없어요',
  invalid: '1~40자로 입력해 주세요',
};
