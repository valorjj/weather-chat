<div align="center">

# 체감날씨

**weather-chat**

지금 밖이 어떤지, 그 동네 사람들의 한 줄로 확인하는 2D 도트 광장

[![CI](https://github.com/valorjj/weather-chat/actions/workflows/ci.yml/badge.svg)](https://github.com/valorjj/weather-chat/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[**운영 사이트**](https://weather.markflowing.com) · [**어떻게 만들었나요**](https://weather.markflowing.com/about)

<sub>A pixel-art plaza where people share how the weather actually feels. An LLM turns each free-form line into structured data. Built solo as a portfolio project.</sub>

</div>

<br>

<p align="center">
  <img src="docs/images/plaza.png" alt="체감날씨 광장 화면: 캐릭터와 말풍선, 현황판" width="900">
</p>

## 어떤 서비스인가요

예보는 "맑음 18도"라고 하는데, 막상 나가 보면 바람이 매섭거나 후텁지근할 때가 있어요. 출퇴근길에 "지금 밖이 어때요?" 하고 묻고 싶은데 물어볼 곳이 마땅치 않았어요.

체감날씨는 그 질문을 받는 작은 광장이에요. 동네마다 광장이 하나씩 있고(서울 25개 구, 경기 12개 시, 지하철역, 업무지구), 사람들이 남긴 한 줄이 말풍선과 현황판으로 바로 보여요.

## 이렇게 써요

- **동네 광장에 입장해요.** 장소를 고르고 닉네임만 정하면 바로 들어가요. 가입은 없어요.
- **캐릭터를 꾸며요.** 옷을 골라 입고 광장을 걸어 다녀요.
- **한 줄로 제보해요.** "바람 불어서 체감 영하 같아요"처럼 편하게 쓰면 말풍선이 되고, 현황판의 단어 통계에 쌓여요.
- **기상청 실황과 나란히 봐요.** 숫자로 본 날씨와 사람들이 느낀 날씨의 차이를 한눈에 볼 수 있어요.
- **익명 수다방을 열어요.** 초대 링크를 받은 사람끼리만 들어오는 방이에요. 채팅은 저장하지 않아요.

## 만들면서 고민한 것

### 자유로운 한 줄을 언제나 같은 모양으로

사람들은 "으아 쪄죽겠다"처럼 아무렇게나 써요. 이걸 서비스가 쓸 수 있는 데이터로 바꾸는 일이 가장 어려웠어요. 모델 앞뒤로 입력 검사, 개인정보 가리기, 정해진 선택지만 답하게 하는 JSON 스키마, 검증과 교정까지 **8겹**을 두었어요. 실제 모델에 문장 29개를 보내 보는 점검에서 기대한 분위기와 일치한 비율은 **96%**(27/28)예요.

[/about에서 자세히 →](https://weather.markflowing.com/about#room-b2)

### GPU 한 장으로 몰릴 때 버티기

모델 서버는 GPU 한 장이라 사람이 몰리면 줄이 길어져요. 제보를 먼저 받아 두고(바로 접수 응답) 별도 워커가 처리하게 했고, 모델 앞에는 **동시 8건 · 대기 16건** 제한을 뒀어요. 넘치거나 늦어지면 규칙 기반 정리기로 넘겨서 화면은 계속 움직여요. 실제로 큰 트래픽을 받아 본 건 아니고, 몰릴 때를 설계하고 부하를 걸어 측정했어요.

[/about에서 자세히 →](https://weather.markflowing.com/about#room-b4)

### 재 보고 고치기

"동시 8건이 정말 버틸까?"를 감으로 정하지 않고 vLLM 실험 4개로 쟀어요. 그중 하나가 prefix caching을 꺼 보는 실험이에요. 끄면 실제로 동시에 처리되는 요청이 **8건에서 2건**으로 줄고, 모델이 늦어 규칙 정리기로 넘어간 비율은 0%에서 50%가 됐어요. 설정값보다 GPU 기억 공간이 진짜 한계라는 걸 숫자로 확인했어요. 또 AI가 쓰는 답에서 서버가 어차피 정하는 지역 항목을 빼면 빨라지는 걸 확인하고 서비스에 적용한 뒤 다시 쟀더니, 같은 날 전후로 응답 시간이 17~21% 줄었어요.

[/about에서 자세히 →](https://weather.markflowing.com/about#room-b5)

### 멈춰도 열려 있는 광장

2026년 12월 모델 서버가 약 10시간 멈춘 적이 있어요. 그동안에도 광장은 열려 있었고, 제보는 규칙 정리기가 받아 냈어요. 원인을 찾아 자동 재시작 설정을 고치고, 그래도 외부 감시가 이 사고를 못 잡는다는 남은 한계까지 있는 그대로 적어 두었어요.

[/about에서 자세히 →](https://weather.markflowing.com/about#room-b6)

### 기계가 매번 확인하게

코드를 올릴 때마다 GitHub Actions가 서버·클라이언트 검사와 테스트를 자동으로 돌려요. 테스트는 모델 서버 없이도 돌아가고, 2026년 12월 기준 **1,853건**(서버 956 + 클라이언트 897)이에요. 배포는 일부러 사람이 직접 해요.

[/about에서 자세히 →](https://weather.markflowing.com/about#room-b3)

## 화면 몇 장 더

<table>
  <tr>
    <td width="50%"><img src="docs/images/about-basement.png" alt="소개 페이지의 지하 기계실 입구와 층별 안내판"></td>
    <td width="50%"><img src="client/public/assets/about/vllm-kv-cache.png" alt="Grafana로 본 vLLM KV 캐시 사용률"></td>
  </tr>
  <tr>
    <td align="center"><sub>/about의 지하 기계실 입구와 층별 안내판</sub></td>
    <td align="center"><sub>Grafana로 본 GPU 기억 공간(KV 캐시) 사용률</sub></td>
  </tr>
</table>

## 사용한 기술

![FastAPI](https://img.shields.io/badge/FastAPI-009688)
![Redis](https://img.shields.io/badge/Redis-DC382D)
![SQLite](https://img.shields.io/badge/SQLite-003B57)
![Phaser 3](https://img.shields.io/badge/Phaser_3-8A2BE2)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6)
![vLLM](https://img.shields.io/badge/vLLM-Qwen3--4B_FP8-30A2FF)
![Prometheus](https://img.shields.io/badge/Prometheus-E6522C)
![Grafana](https://img.shields.io/badge/Grafana-F46800)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF)

## 직접 돌려 보기

<details>
<summary>GPU 없이 Mock 모델로 내 컴퓨터에서 띄우기</summary>

모델 서버가 없어도 같은 형식의 결과를 내는 Mock이 있어서 전체 흐름을 볼 수 있어요. [uv](https://docs.astral.sh/uv/)와 Node.js가 필요하고, Redis는 필요 없어요.

```bash
# 터미널 1: 서버
cd server
uv sync
WC_USE_FAKE_REDIS=true uv run uvicorn app.main:app --host 127.0.0.1 --port 8080
```

```bash
# 터미널 2: 클라이언트 (http://localhost:5173)
cd client
npm install
npm run dev
```

테스트는 모델 서버 없이 돌아가요.

```bash
cd server && uv run pytest -q && cd ../client && npm test
```

</details>

## 만든 방식

기획부터 개발까지 혼자 했고, 개발에는 Claude Code를 썼어요. 설계와 리뷰를 맡는 세션과 구현을 맡는 세션으로 역할을 나눠서 일했어요.

## 라이선스와 출처

- 코드와 문서는 MIT예요. [LICENSE](LICENSE)
- 캐릭터·맵·소품 등 그림은 저작권자에게 있고 무단 복제·재배포를 금지해요. [ASSETS-LICENSE.md](ASSETS-LICENSE.md)
- 글꼴은 Galmuri11(SIL OFL 1.1)이고, 날씨 데이터는 기상청 공공데이터예요. 그 밖의 자료는 [CREDITS.md](client/public/assets/CREDITS.md)에 있어요.
