# LookLib 저장소 구조 계획

## 목표
- 관리자와 고객 흐름은 분리한다.
- 데이터 계약과 스키마는 공유한다.
- 로컬에서 부팅, 시드, 테스트, 리셋이 한 세트로 동작해야 한다.
- 아직은 MVP이므로 저장소 구조도 과도하게 쪼개지지 않는다.

## 제안 구조
```text
LookLib/
  apps/
    api/
    web/
  packages/
    contracts/
    db/
    ui/
    test-utils/
  tests/
    fixtures/
    e2e/
  storage/
    catalog-images/
  infra/
    docker/
  input/
  output/
```

## 디렉터리 역할
### `apps/api`
- FastAPI 애플리케이션
- 관리자/고객 API 엔드포인트
- import, insights, session event 처리

### `apps/web`
- Next.js 애플리케이션
- `/admin` 라우트 그룹
- `/tablet` 라우트 그룹
- 공통 레이아웃과 디자인 토큰 관리

### `packages/contracts`
- API 요청/응답 타입
- 프론트/백엔드 공용 enum
- 이벤트 타입 정의

### `packages/db`
- ORM 모델
- Alembic 설정
- seed/reset 유틸
- import 정규화 유틸

### `packages/ui`
- 공용 UI 컴포넌트
- 로고 헤더, 카드, 태그, 상태 배지
- 관리자/고객 공통 스타일 변수

### `packages/test-utils`
- 테스트 데이터 빌더
- 로컬 fixture helper
- E2E seed helper

### `tests/fixtures`
- 로컬 이미지 fixture
- deterministic seed payload
- CSV 테스트 샘플

### `tests/e2e`
- 관리자 플로우 E2E
- 고객 태블릿 플로우 E2E

### `storage/catalog-images`
- 크롤링 URL에서 내려받은 로컬 카탈로그 이미지 저장 위치
- 런타임과 데모는 원격 URL 대신 이 경로를 우선 참조

### `infra/docker`
- PostgreSQL용 docker compose
- 로컬 개발 환경 문서

## 왜 `apps/web` 하나로 잡는가
- 관리자와 고객이 완전히 다른 UX를 가져도 배포는 함께 단순화할 수 있다.
- 인증, 브랜딩, 공통 타입을 중복 없이 관리할 수 있다.
- 초기 MVP에서는 `admin-web`, `tablet-web` 두 저장소로 나누는 이점보다 복잡도가 더 크다.

## 추후 분리 기준
아래 상황이 오면 웹 앱 분리를 검토한다.
- 관리자와 고객의 배포 주기가 크게 달라질 때
- 고객용 화면이 PWA 강화나 별도 배포 최적화가 필요할 때
- 조직이 프론트엔드 팀을 역할별로 분리할 때

## 구현 전 고정할 명령 체계
저장소는 아래 명령을 나중에 제공해야 한다.
- `dev`
- `db:migrate`
- `db:seed`
- `db:reset`
- `catalog:import`
- `catalog:download-images`
- `pos:import-fixture`
- `test:api`
- `test:web`
- `test:e2e`
