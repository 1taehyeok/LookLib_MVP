# LookLib 데이터 모델 계획

## 1. 입력 데이터 요약
현재 CSV는 270행, 10개 컬럼으로 구성된다.

| 컬럼 | 의미 | 처리 방식 |
| --- | --- | --- |
| `item_id` | 원본 아이템 식별자 | 보존 |
| `category` | 대분류 (`top`, `bottom`, `outer`) | 보존 |
| `sub_category` | 세부 분류 | 보존 |
| `gender` | 대상 성별 | 보존 |
| `fit` | 실루엣/핏 | 보존 |
| `color_tone` | 색조 | 보존 |
| `mood` | 세미콜론 분리 분위기 태그 | 정규화 |
| `url` | 이미지 URL | 보존 |
| `temperature_range` | `[min,max]` 형식 온도 범위 | 파생 |
| `TPO` | 세미콜론 분리 상황 태그 | 정규화 |

## 2. 유지, 제거, 파생 원칙
### 유지
- 원본 CSV 컬럼은 모두 import provenance 관점에서 유지한다.
- 원본 URL과 원본 태그 문자열은 원천 추적을 위해 보관한다.

### 제거
- 물리적으로 삭제할 컬럼은 없다.
- 단, `mood`, `TPO`, `temperature_range`는 앱의 주 사용 모델에서 직접 쓰지 않고 정규화/파싱한 값으로 사용한다.

### 파생
- `source_image_url`
- `local_image_path`
- `image_download_status`
- `downloaded_at`
- `temperature_min_c`
- `temperature_max_c`
- `season_bucket`
- `normalized_mood_tags`
- `normalized_tpo_tags`
- `source_row_hash`
- `display_zone`
- `display_rack`
- `display_note`
- `manual_metadata`

## 3. MVP 핵심 엔티티
### stores
파일럿은 단일 매장으로 시작하지만 스키마는 store-scoped로 잡는다.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `id` | UUID | 내부 식별자 |
| `name` | text | 매장명 |
| `status` | enum | `active`, `inactive` |
| `created_at` | timestamptz | 생성 시각 |

### items
원본 카탈로그 아이템.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `id` | UUID | 내부 식별자 |
| `store_id` | UUID | 소속 매장 |
| `source_item_id` | text | CSV의 `item_id` |
| `category` | enum | `top`, `bottom`, `outer` |
| `sub_category` | text | 세부 카테고리 |
| `gender` | enum | `male`, `female`, `unisex` |
| `fit` | text | 핏 |
| `color_tone` | text | 색조 |
| `source_image_url` | text | 원본 이미지 URL |
| `local_image_path` | text nullable | 로컬 저장 이미지 경로 |
| `image_download_status` | enum | `pending`, `downloaded`, `failed` |
| `downloaded_at` | timestamptz nullable | 다운로드 완료 시각 |
| `temperature_min_c` | int | 최소 권장 기온 |
| `temperature_max_c` | int | 최대 권장 기온 |
| `season_bucket` | text | 예: `spring_fall`, `summer`, `winter` |
| `display_zone` | text nullable | 매장 구역 |
| `display_rack` | text nullable | 랙/코너 식별값 |
| `display_note` | text nullable | 위치 설명 메모 |
| `manual_metadata` | jsonb | 수동 보강 메타데이터 |
| `is_active` | boolean | 운영 여부 |
| `source_row_hash` | text | idempotent import용 |
| `created_at` | timestamptz | 생성 시각 |
| `updated_at` | timestamptz | 수정 시각 |

### tags
`mood`, `TPO` 정규화용 공통 태그 테이블.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `id` | UUID | 내부 식별자 |
| `kind` | enum | `mood`, `tpo` |
| `slug` | text | 정규화된 값 |
| `label` | text | 표시용 값 |

### item_tags
아이템과 태그 연결.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `item_id` | UUID | 아이템 |
| `tag_id` | UUID | 태그 |

### outfits
LookLib의 핵심 운영 단위.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `id` | UUID | 내부 식별자 |
| `store_id` | UUID | 소속 매장 |
| `title` | text | 관리자용 코디명 |
| `hero_image_path` | text nullable | 대표 이미지 경로 또는 placeholder 참조 |
| `summary_tags` | text[] | 빠른 탐색용 캐시 태그 |
| `status` | enum | `draft`, `published`, `archived` |
| `priority_rank` | int | 노출 우선순위 |
| `metadata` | jsonb | 유연한 공개 메타데이터 |
| `created_by` | text nullable | 작성자 메모 수준 |
| `created_at` | timestamptz | 생성 시각 |
| `updated_at` | timestamptz | 수정 시각 |
| `published_at` | timestamptz nullable | 공개 시각 |

### outfit_items
코디 구성 관계. MVP에서는 역할 제한을 둔다.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `outfit_id` | UUID | 코디 |
| `item_id` | UUID | 아이템 |
| `role` | enum | `top`, `bottom`, `outer` |
| `sort_order` | int | 표시 순서 |

규칙:
- `top` 1개 필수
- `bottom` 1개 필수
- `outer` 0~1개 선택

### outfit_tags
코디에 직접 부여하는 탐색용 태그.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `outfit_id` | UUID | 코디 |
| `tag_id` | UUID | 태그 |

### store_item_statuses
실시간 재고 연동 대신 수동 상태만 관리한다.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `item_id` | UUID | 아이템 |
| `availability_status` | enum | `available`, `low`, `out` |
| `note` | text nullable | 메모 |
| `updated_at` | timestamptz | 수정 시각 |

### shopper_sessions
고객 익명 세션.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `id` | UUID | 세션 ID |
| `store_id` | UUID | 매장 |
| `channel` | enum | `tablet`, `qr_web` |
| `started_at` | timestamptz | 시작 시각 |
| `ended_at` | timestamptz nullable | 종료 시각 |

### interaction_events
MVP 분석의 기준 데이터.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `id` | UUID | 이벤트 ID |
| `session_id` | UUID | 세션 |
| `store_id` | UUID | 매장 |
| `outfit_id` | UUID nullable | 대상 코디 |
| `item_id` | UUID nullable | 대상 아이템 |
| `event_type` | enum | `feed_view`, `filter_apply`, `outfit_open`, `location_lookup`, `interest`, `rating` |
| `event_value` | jsonb | 평점, 필터 값, 위치 스냅샷 등 |
| `occurred_at` | timestamptz | 발생 시각 |

### pos_purchase_events
실시간 POS 연동은 제외하지만, 파일럿 KPI 계산을 위해 나중에 배치/수동 import할 구매 기록을 수용하는 확장 테이블이다.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `id` | UUID | 구매 이벤트 ID |
| `store_id` | UUID | 매장 |
| `source_receipt_id` | text nullable | POS 영수증 식별자 |
| `item_id` | UUID nullable | 내부 아이템 연결값 |
| `source_item_id` | text nullable | 외부 아이템 식별자 |
| `purchased_at` | timestamptz | 구매 시각 |
| `imported_at` | timestamptz | 수집 시각 |
| `source_payload` | jsonb | 원본 POS 페이로드 |

### ingestion_runs
import 추적용.

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `id` | UUID | 실행 ID |
| `source_name` | text | 예: `cralwling.csv` |
| `started_at` | timestamptz | 시작 |
| `finished_at` | timestamptz nullable | 종료 |
| `status` | enum | `running`, `succeeded`, `failed` |
| `inserted_count` | int | 신규 수 |
| `updated_count` | int | 갱신 수 |
| `downloaded_asset_count` | int | 이미지 다운로드 수 |
| `error_summary` | text nullable | 오류 요약 |

## 4. 정규화 규칙
- `mood`, `TPO`는 세미콜론 분리 후 trim, 소문자 slug화한다.
- 동일 slug는 태그 하나로 합친다.
- `temperature_range`는 정규식으로 파싱하고 정수 2개로 저장한다.
- `category`는 허용값 외 입력을 거부한다.
- `source_item_id + source_row_hash + store_id` 조합으로 idempotent import를 보장한다.
- 위치 조회 이벤트는 `item_id`와 당시 노출한 위치 정보를 함께 기록한다.

## 5. 왜 이렇게 단순화하는가
- 원본 데이터에는 코디, 재고 수량, 가격, 판매 정보가 없다.
- 원본 데이터에는 실사용 가능한 매장 이미지 자산도 없으므로 런타임 전용 로컬 자산화가 필요하다.
- 따라서 MVP의 가치는 `정교한 추천`보다 `운영 가능한 코디 구조`와 `측정 가능한 탐색 이벤트`에서 나온다.
- 고객 계정을 도입하지 않아도 세션 단위 분석은 가능하다.
- 구매 기여도는 실시간 POS가 아니라 `위치 조회 로그 + 나중에 import된 구매 시각`으로 우선 추정한다.

## 6. 구현 시 검증 포인트
- 270행 전체가 누락 없이 import 되는가
- 태그 분리가 안정적인가
- 카테고리 규칙이 코디 구성 제약과 맞는가
- 동일 CSV 재실행 시 중복 아이템이 생기지 않는가
- 코디별 집계가 이벤트 테이블만으로 충분히 계산되는가
- 이미지가 로컬 경로 기준으로 안정적으로 참조되는가
- `location_lookup`와 추후 POS 구매 시각 비교가 가능한 키 구조인가
