# LookLib 시스템 아키텍처 계획

## 1. MVP 아키텍처 결정
LookLib MVP는 `모듈러 모놀리식` 구조로 설계한다.

- 프론트엔드: Next.js 기반 웹 앱 1개
- 관리자/고객 구분: 같은 웹 앱 안의 `/admin`, `/tablet` 라우트 그룹
- 백엔드 API: FastAPI 1개
- 데이터베이스: PostgreSQL 1개
- 파일 자산: 로컬 파일 스토리지 우선, 추후 S3 호환 어댑터 가능

이 선택의 이유는 다음과 같다.
- 웹 우선이 고객 태블릿과 QR 진입을 동시에 커버하기 쉽다.
- 관리자와 고객을 논리적으로 분리하면서도 코드와 배포 복잡도를 낮출 수 있다.
- CSV import와 정규화는 Python/FastAPI 쪽이 구현 효율이 높다.
- PostgreSQL은 이벤트 로그와 운영 데이터 모두를 다루기에 충분하다.

## 2. 핵심 모듈
### Catalog 모듈
- 아이템 import
- 원본 이미지 다운로드 및 로컬 저장
- 아이템 조회
- 아이템 태그 정규화
- 수동 보강 메타데이터 저장
- 아이템 위치 데이터 관리
- 재고 상태 관리

### Outfit 모듈
- 코디 생성/수정
- 코디 공개/보관
- 대표 이미지 연결
- 노출 우선순위 관리

### Shopper Exploration 모듈
- 세션 시작
- 코디 피드 조회
- 필터 메타데이터 조회
- 코디 상세 조회
- 아이템 위치 조회
- 관심/평가 이벤트 수집

### Insights 모듈
- 코디별 노출/상세/관심 집계
- 위치 조회 집계
- 태그별 반응 집계
- 간단한 운영용 요약 카드
- 추후 POS 구매 시각 import와 연결 가능한 attribution-ready 리포트

### Ingestion 모듈
- CSV validation
- idempotent upsert
- import 실행 이력 기록

## 3. API 경계
### 관리자 API
- `POST /admin/items/import`
- `GET /admin/items`
- `PATCH /admin/items/{id}`
- `PATCH /admin/items/{id}/status`
- `PATCH /admin/items/{id}/location`
- `GET /admin/outfits`
- `POST /admin/outfits`
- `PATCH /admin/outfits/{id}`
- `POST /admin/outfits/{id}/publish`
- `POST /admin/outfits/{id}/archive`
- `POST /admin/outfits/reorder`
- `GET /admin/insights/summary`

### 고객 API
- `POST /tablet/session/start`
- `GET /tablet/outfits`
- `GET /tablet/outfits/{id}`
- `GET /tablet/items/{id}/location`
- `GET /tablet/filters`
- `POST /tablet/events`

### 내부/운영 API 또는 CLI
- `import-csv`
- `download-catalog-images`
- `import-pos-purchases`
- `seed-demo`
- `reset-demo`

## 4. 세션과 인증
- 관리자: 단순 credential 기반 로그인부터 시작한다.
- 고객: 익명 세션 토큰만 발급한다.
- 고객 계정 시스템은 MVP 범위 밖이다.

## 5. 데이터 흐름
### 카탈로그 입력
1. CSV 업로드 또는 로컬 import 실행
2. 행 검증
3. 원본 이미지 로컬 다운로드
4. 태그 분리 및 온도 파싱
5. 수동 보강 메타데이터 병합
6. 아이템 upsert
7. import 결과 요약 저장

### 코디 운영
1. 관리자가 아이템 선택
2. 코디 메타데이터 작성
3. 공개 상태와 우선순위 설정
4. 고객 피드에 반영

### 고객 탐색
1. 태블릿 세션 시작
2. 코디 피드 조회
3. 필터 적용
4. 상세 열기
5. 아이템 위치 조회
6. 관심/평가 이벤트 저장
7. 관리자 인사이트 집계에서 반영

### 구매 기여도 추정
1. 고객이 특정 아이템 위치를 조회하면 `location_lookup` 이벤트 저장
2. 추후 배치/수동 방식으로 POS 구매 시각 import
3. 동일 매장, 동일 아이템 기준으로 위치 조회 후 30분 이내 구매를 attribution candidate로 계산

## 6. 이벤트 설계
이벤트는 append-only로 저장한다.

필수 이벤트 타입:
- `feed_view`
- `filter_apply`
- `outfit_open`
- `location_lookup`
- `interest`
- `rating`

원칙:
- 이벤트는 수정하지 않는다.
- 세션과 매장, 코디를 가능한 한 함께 기록한다.
- 이벤트 값은 `jsonb`로 두어 초기 유연성을 확보한다.

## 7. 마이그레이션 전략
- Alembic으로 스키마 버전을 관리한다.
- 초기 마이그레이션에는 MVP 핵심 테이블만 포함한다.
- seed와 migration은 분리한다.
- reset은 DB drop/recreate 또는 truncate 후 migration + seed로 결정적 상태를 만든다.

## 8. 로깅 전략
- 모든 앱 로그는 JSON stdout으로 출력한다.
- API 요청에는 request ID를 부여한다.
- import 실행 로그와 이벤트 집계 오류는 별도 카테고리로 남긴다.
- 별도 메시지 큐나 로그 파이프라인은 MVP에 넣지 않는다.

## 9. 외부 의존성 원칙
- 원격 이미지 URL은 ingest 시점 소스일 뿐 런타임 의존성이 아니다.
- AI 이미지 생성은 어댑터 뒤에 둔다.
- AI가 없더라도 수동 업로드 또는 placeholder로 코디 발행이 가능해야 한다.
- POS, ERP, CCTV, 외부 추천 엔진의 실시간 통합은 MVP에 넣지 않는다.

## 10. MVP 적합성 이유
- 비즈니스 의도는 유지하면서 초기 운영 비용을 낮춘다.
- 로컬 재현성, 테스트, 데모 준비가 쉽다.
- 이후 멀티스토어, QR 확장, 외부 스토리지 연동을 붙이기 쉽다.
- 지금 입력 데이터가 빈약해도 제품의 핵심 가설을 검증할 수 있다.
