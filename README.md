# AgentLab

> LLM 에이전트를 실행하고, 기록하고, 비교·평가하는 테스트베드

현재 상태: **4단계 진행 중** (실행 루프 완료, 실행 API 예정)

## 주요 기능 (계획)

- **에이전트 관리**: 시스템 프롬프트, 모델, 사용할 도구 조합을 저장하고 관리
- **도구 레지스트리**: Python 함수를 LLM이 호출할 수 있는 도구로 등록
- **실행 트레이스**: LLM과 도구 사이의 호출 과정을 단계별로 실시간 확인 (SSE)
- **평가(Eval)**: 같은 테스트 세트로 여러 에이전트·모델을 돌려 성공률, 지연, 비용 비교
- **프로바이더 추상화**: Mock / Ollama / Claude / OpenAI를 설정만으로 교체

## 기술 스택

| 영역 | 기술 |
|---|---|
| Frontend | React 19, TypeScript, Vite |
| Backend | Python 3.12, FastAPI, Pydantic, SQLAlchemy, Alembic |
| DB | PostgreSQL 18 (Docker) |
| Tooling | uv, pytest, Ruff, Vitest, Oxlint, Docker, Git / GitHub |

## 아키텍처

```text
[React + TS (Vite)]  ──REST / SSE──▶  [FastAPI]
                                         ├─ Agent Runner (LLM ↔ 도구 반복 루프)
                                         │    ├─ LLM Provider: Mock | Ollama | Claude | OpenAI
                                         │    └─ Tools: 계산기, SQL 조회, 웹검색 등
                                         └─ SQLAlchemy ──▶ [PostgreSQL]
```
## API

| 메서드 | 경로 | 설명 |
|---|---|---|
| `GET` | `/api/health` | 서버와 DB 상태 확인 |
| `POST` | `/api/agents` | 에이전트 생성 (이름이 겹치면 409) |
| `GET` | `/api/agents?offset=0&limit=20` | 목록 조회 (id 순, `limit` 최대 100) |
| `GET` | `/api/agents/{id}` | 단건 조회 (없으면 404) |
| `PATCH` | `/api/agents/{id}` | 보낸 필드만 수정 |
| `DELETE` | `/api/agents/{id}` | 삭제 (성공하면 204) |

## 로컬에서 실행하기

필요한 도구: 
- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- Node.js 22+
- [Docker Desktop](https://www.docker.com/products/docker-desktop/)

### 백엔드

```bash
docker compose up -d
cd backend
uv sync
uv run alembic upgrade head
uv run fastapi dev app/main.py
```

- API: http://localhost:8000
- API 문서(Swagger): http://localhost:8000/docs

### 프론트엔드

백엔드를 먼저 켜요. 화면의 /api 요청은 백엔드(8000)로 넘어가요.

```bash
cd frontend
npm install
npm run dev
```

- 화면: http://localhost:5173

### 실행 루프 돌려 보기

DB 없이, 가짜 LLM(Mock)으로 에이전트 실행 루프를 터미널에서 돌려 봐요.

```bash
cd backend
uv run python -m app.runner.loop "계산: (2 + 3) * 4"
```

### 테스트

백엔드 (PostgreSQL이 켜져 있어야 해요):

```bash
docker compose up -d
cd backend
uv run pytest
```

프론트엔드:

```bash
cd frontend
npm test
```

### DB 마이그레이션

모델(`app/models`)을 바꾼 뒤에는 마이그레이션을 만들고 적용해요.

```bash
cd backend
uv run alembic revision --autogenerate -m "변경 내용을 영어로"
uv run alembic upgrade head
```

## 로드맵

- [x] 0. 개발 환경 + GitHub 레포
- [x] 1. FastAPI 헬스체크 + 에이전트 CRUD (SQLite)
- [x] 2. PostgreSQL + 마이그레이션(Alembic) + 테스트
- [x] 3. React 화면: 에이전트 목록 / 생성
- [ ] 4. Mock LLM + 도구 + 에이전트 실행 루프
- [ ] 5. 실제 LLM 연결 + 실시간 트레이스 UI
- [ ] 6. 평가(Eval) 러너 + 대시보드
- [ ] 7. Docker Compose, GitHub Actions CI
