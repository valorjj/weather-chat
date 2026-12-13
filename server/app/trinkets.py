"""제보 보상 소품·수집첩 (ADR-165 C, ADR-167).

카탈로그(항목만 더하면 늘어난다)·뽑기 가중치·열쇠/옮기기 코드 형식이 여기 한 곳에 있다.
클라이언트는 `GET /api/collection` 응답의 catalog 를 쓰므로 표를 따로 두지 않는다.
에셋 키는 `client/public/assets/trinkets/<key>.png`(16x16, docs/06)와 같다.
"""

import hashlib
import hmac
import random
import re
from collections.abc import Collection, Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))


@dataclass(frozen=True)
class Trinket:
    key: str
    name: str
    desc: str
    group: str  # winter | rain | common
    tags: frozenset[str]  # 어울리는 날씨·계절: winter cold rain snow clear hot


def _t(key: str, name: str, desc: str, group: str, *tags: str) -> Trinket:
    return Trinket(key, name, desc, group, frozenset(tags))


_W = ("winter", "cold")
CATALOG: tuple[Trinket, ...] = (
    _t("bungeoppang", "붕어빵", "겨울엔 역시 팥이죠", "winter", *_W),
    _t("sweet_potato", "군고구마", "호호 불어 먹는 달콤함", "winter", *_W),
    _t("hand_warmer", "손난로", "주머니 속 작은 난로", "winter", *_W),
    _t("tangerine", "귤", "까먹다 보면 손이 노래져요", "winter", *_W),
    _t("hoppang", "호빵", "김이 모락모락 나요", "winter", *_W),
    _t("snowman", "눈사람", "작아도 의젓해요", "winter", "winter", "snow"),
    _t("mittens", "털장갑", "손끝까지 포근해요", "winter", *_W),
    _t("hot_cocoa", "핫초코", "마시멜로는 두 개가 정석", "winter", *_W),
    _t("hotteok", "호떡", "달콤한 설탕물 조심!", "winter", *_W),
    _t("fishcake", "어묵꼬치", "국물 한 모금이 필수예요", "winter", *_W),
    _t("raincoat", "노란 우비", "비 오는 날의 병아리", "rain", "rain"),
    _t("rain_boots", "장화", "물웅덩이 밟으러 가요", "rain", "rain"),
    _t("clear_umbrella", "투명 우산", "빗방울 구경하기 좋아요", "rain", "rain"),
    _t("rainbow", "무지개", "비 온 뒤의 선물이에요", "rain", "rain", "clear"),
    _t("snowflake", "눈 결정", "똑같은 건 하나도 없대요", "rain", "snow"),
    _t("rubber_duck", "물웅덩이 오리", "첨벙첨벙 놀러 왔어요", "rain", "rain"),
    _t("coffee", "커피", "오늘도 한 모금 힘내요", "common", "cold"),
    _t("paw_print", "고양이 발도장", "누가 지나갔을까요?", "common"),
    _t("clover", "네잎클로버", "오늘은 왠지 운이 좋아요", "common", "clear"),
    _t("balloon", "풍선", "손을 놓으면 날아가요", "common", "clear"),
    _t("konpeito", "별사탕", "깨물면 별맛이 나요", "common"),
    _t("tiny_pot", "작은 화분", "물 주는 걸 잊지 말아요", "common", "clear"),
    _t("lucky_coin", "행운 동전", "던지지 말고 간직해요", "common"),
    _t("paper_plane", "종이비행기", "멀리멀리 날아가요", "common", "clear"),
    _t("kitten", "아기고양이", "골골송 들려드려요", "common"),
    _t("puppy", "강아지", "꼬리가 먼저 인사해요", "common"),
    _t("hamster", "햄스터", "볼에 행복을 저장 중", "common"),
    _t("chick", "병아리", "삐약, 오늘도 말랑해요", "common"),
    _t("bunny", "토끼", "귀 쫑긋, 제보 들었어요", "common"),
    _t("penguin", "펭귄", "뒤뚱뒤뚱 마중 나왔어요", "common", "cold", "snow"),
    _t("teddy_bear", "곰인형", "안아주면 따뜻해져요", "common", "cold"),
    _t("goldfish_bowl", "금붕어", "동글동글 헤엄치는 중", "common"),
    _t("hedgehog", "고슴도치", "가시는 있어도 순해요", "common"),
    _t("frog", "개구리", "비 소식엔 제일 신나요", "common", "rain"),
    _t("ladybug", "무당벌레", "손끝에 앉은 행운", "common"),
    _t("butterfly", "나비", "살랑, 봄바람 타고 왔어요", "common", "clear"),
    _t("strawberry", "딸기", "새콤달콤 빨갛게 익었어요", "common"),
    _t("cupcake", "컵케이크", "작은 축하 한 입", "common"),
    _t("donut", "도넛", "가운데 구멍까지 달콤해요", "common"),
    _t("kimbap", "김밥", "소풍 가는 날의 단짝", "common"),
    _t("tteokbokki", "떡볶이", "매콤하게 기분 전환", "common"),
    _t("ice_cream", "아이스크림", "녹기 전에 한 입", "common", "hot"),
    _t("macaron", "마카롱", "파스텔빛 한 입 선물", "common"),
    _t("pudding", "푸딩", "흔들흔들 탱글탱글", "common"),
    _t("dalgona", "달고나", "별 모양 안 깨지게 조심", "common"),
    _t("strawberry_milk", "딸기우유", "분홍빛 달콤 충전", "common"),
    _t("candy", "사탕", "주머니 속 작은 행복", "common"),
    _t("cherry", "체리", "둘이 붙어 다니는 단짝", "common"),
    _t("music_box", "오르골", "뚜껑 열면 발레리나가 빙글", "common"),
    _t("snow_globe", "스노우볼", "흔들면 눈이 내려요", "common", "winter", "snow"),
    _t("love_letter", "연애편지", "두근두근 봉인된 마음", "common"),
    _t("crown", "왕관", "오늘은 내가 광장의 주인공", "common"),
    _t("ribbon", "리본", "어디에 달아도 예뻐요", "common"),
    _t("gem", "보석", "반짝반짝 빛나는 발견", "common"),
    _t("magic_wand", "마법봉", "휘리릭, 기분이 좋아져라", "common"),
    _t("hourglass", "모래시계", "천천히, 쉬어가는 시간", "common"),
    _t("old_key", "낡은열쇠", "어디 문을 여는 걸까요", "common"),
    _t("bell", "종", "딸랑, 좋은 소식이 온대요", "common"),
    _t("crystal_ball", "수정구슬", "내일 날씨가 보일 듯 말 듯", "common"),
    _t("mushroom", "버섯", "빨간 모자 쓴 숲속 친구", "common"),
    _t("cactus", "선인장", "물 안 줘도 씩씩해요", "common"),
    _t("sunflower", "해바라기", "해만 보고 쑥쑥 자라요", "common", "clear", "hot"),
    _t("moon", "달", "오늘 밤도 포근하게", "common"),
    _t("shooting_star", "별똥별", "소원 빌 시간, 지금이에요", "common"),
    _t("cloud_buddy", "구름이", "둥실둥실 따라왔어요", "common", "rain"),
    _t("sun_face", "해님", "방긋, 맑은 날이 좋아요", "common", "clear", "hot"),
    _t("little_ghost", "꼬마유령", "무섭지 않아요, 부끄러워요", "common"),
    _t("lantern", "등불", "깜깜한 밤길도 환하게", "common"),
    _t("rocket", "로켓", "3, 2, 1, 별까지 출발", "common"),
    _t("dice", "주사위", "오늘의 운은 어떨까요", "common"),
    _t("paper_crane", "종이학", "천 마리째 소원 접는 중", "common"),
    _t("kite", "연", "바람 타고 높이높이", "common", "clear"),
)
BY_KEY: dict[str, Trinket] = {t.key: t for t in CATALOG}

OWNED_FACTOR = 0.25  # 이미 가진 소품의 가중치 배수
MATCH_FACTOR = 4.0  # 오늘 날씨·계절에 맞는 소품
OFF_SEASON_FACTOR = 0.1  # 겨울 묶음인데 겨울도 춥지도 않은 날

DONE_MESSAGE = "오늘 선물은 다 받았어요, 내일 또 만나요"


def public_dict(t: Trinket) -> dict:
    return {"key": t.key, "name": t.name, "desc": t.desc, "group": t.group}


def kst_day(now: int) -> str:
    """하루(KST 00:00 경계) 문자열 YYYY-MM-DD."""
    return datetime.fromtimestamp(now, KST).strftime("%Y-%m-%d")


_RAIN_PRECIP = frozenset({"RAIN", "RAIN_SNOW", "SHOWER", "DRIZZLE", "DRIZZLE_SNOW"})
_SNOW_PRECIP = frozenset({"SNOW", "RAIN_SNOW", "DRIZZLE_SNOW", "SNOW_FLURRY"})
_COLD_MOODS = frozenset({"BITING_COLD", "CHILLY_WIND"})
_RAIN_MOODS = frozenset({"SUDDEN_RAIN", "HEAVY_RAIN_WIND"})


def weather_tags(now: int, kma, mood: str | None) -> frozenset[str]:
    """오늘 계절 + 지역 기상청 실황(없으면 생략) + 제보 분위기에서 맞춤 태그를 만든다."""
    tags: set[str] = set()
    if datetime.fromtimestamp(now, KST).month in (12, 1, 2):
        tags.add("winter")
    if mood in _COLD_MOODS:
        tags.add("cold")
    elif mood in _RAIN_MOODS:
        tags.add("rain")
    elif mood == "SNOW_SLIPPERY":
        tags.update(("snow", "cold"))
    elif mood == "HOT":
        tags.add("hot")
    if kma is not None:
        precip = getattr(kma, "precip", "NONE")
        if precip in _RAIN_PRECIP:
            tags.add("rain")
        if precip in _SNOW_PRECIP:
            tags.add("snow")
        temp = getattr(kma, "temp_c", None)
        if temp is not None:
            if temp <= 5:
                tags.add("cold")
            elif temp >= 28:
                tags.add("hot")
        if precip == "NONE" and getattr(kma, "sky", None) == "CLEAR":
            tags.add("clear")
    return frozenset(tags)


def weights(owned: Collection[str], ctx: frozenset[str]) -> list[float]:
    out = []
    for t in CATALOG:
        w = 1.0
        if t.tags & ctx:
            w *= MATCH_FACTOR
        elif t.group == "winter":
            w *= OFF_SEASON_FACTOR
        if t.key in owned:
            w *= OWNED_FACTOR
        out.append(w)
    return out


def pick(rng: random.Random, owned: Collection[str], ctx: frozenset[str]) -> str:
    return rng.choices(CATALOG, weights=weights(owned, ctx))[0].key


# ---- 열쇠·옮기기 코드 ----
KEY_RE = re.compile(r"^[A-Za-z0-9_-]{43,64}$")  # 클라이언트가 32바이트를 base64url 로


def valid_key(value: object) -> bool:
    return isinstance(value, str) and KEY_RE.fullmatch(value) is not None


# 사람이 옮겨 적기 쉬운 형식: 낱말-4자-4자-낱말. 낱말 64개(6비트)×2 + 32문자 8칸(40비트) = 52비트.
_CODE_WORDS = (
    "KIWI MANGO PEACH LEMON MELON GRAPE BERRY APPLE PLUM FIG CHERRY OLIVE "
    "FROST SNOW RAIN CLOUD BREEZE STORM SUNNY MIST DEW HAZE GUST WAVE "
    "MAPLE PINE BIRCH WILLOW CLOVER MOSS FERN LILAC DAISY TULIP IRIS ROSE "
    "PANDA KOALA OTTER RABBIT FOX DEER ROBIN SWAN FINCH WREN LARK DUCK "
    "COCOA HONEY MOCHA BUTTER CREAM SUGAR MINT PEPPER LATTE TOAST "
    "STAR MOON COMET ORBIT EMBER SPARK"
).split()
assert len(_CODE_WORDS) == 64 and len(set(_CODE_WORDS)) == 64
_CODE_ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"  # Crockford base32(I L O U 제외)
_WORD_ALT = "|".join(_CODE_WORDS)
_CODE_RE = re.compile(
    rf"^({_WORD_ALT})-([{_CODE_ALPHABET}]{{4}})-([{_CODE_ALPHABET}]{{4}})-({_WORD_ALT})$"
)
_CODE_FIX = str.maketrans({"O": "0", "I": "1", "L": "1", "U": "V"})


def code_from_digest(d: bytes) -> str:
    """32바이트 해시 → 낱말-4자-4자-낱말 (앞 7바이트 = 52비트 사용)."""
    bits = int.from_bytes(d[2:7], "big")  # 40비트
    chars = [_CODE_ALPHABET[(bits >> (5 * i)) & 31] for i in range(8)]
    a, b = "".join(chars[:4]), "".join(chars[4:])
    return f"{_CODE_WORDS[d[0] & 63]}-{a}-{b}-{_CODE_WORDS[d[1] & 63]}"


def normalize_code(raw: object) -> str | None:
    """공백·소문자·헷갈리는 글자(O/0, I·L/1)를 바로잡는다. 형식이 틀리면 None."""
    if not isinstance(raw, str) or len(raw) > 64:
        return None
    parts = re.split(r"[\s\-_]+", raw.strip().upper())
    if len(parts) != 4:
        return None
    parts[1], parts[2] = parts[1].translate(_CODE_FIX), parts[2].translate(_CODE_FIX)
    code = "-".join(parts)
    return code if _CODE_RE.fullmatch(code) else None


class Hasher:
    """열쇠·옮기기 코드·접속(IP)을 해시로만 저장하기 위한 도구. 소금은 서버 비밀값에서 파생."""

    def __init__(self, secret: bytes) -> None:
        self._salt = hashlib.sha256(b"trinkets-v1:" + secret).digest()

    def _h(self, kind: bytes, value: str) -> str:
        return hmac.new(self._salt, kind + value.encode(), hashlib.sha256).hexdigest()

    def key(self, key: str) -> str:
        return self._h(b"key:", key)

    def code(self, code: str) -> str:
        """코드 자체의 해시(옮기기 입력 때 찾는 용도)."""
        return self._h(b"code:", code)

    def derive_code(self, collection_id: int, version: int) -> str:
        """'내 코드'는 저장하지 않고 (수집첩, 발급 번호)와 서버 비밀값에서 다시 계산한다.
        서버 비밀값 없이는 추측할 수 없고, 새로 받으면 번호가 올라가 옛 코드는 값이 달라진다."""
        d = hmac.new(
            self._salt, f"mycode:{collection_id}:{version}".encode(), hashlib.sha256
        ).digest()
        return code_from_digest(d)

    def note(self, key: str) -> str:
        """쪽지용 '사람' 식별자: 열쇠에서 파생하되 수집첩과 연결되지 않는 별도 해시."""
        return self._h(b"note:", key)

    def ip(self, ip: str) -> str:
        return self._h(b"ip:", ip.strip())[:24]


def known(keys: Iterable[str]) -> list[str]:
    return [k for k in keys if k in BY_KEY]
