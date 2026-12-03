# 파이널 프로젝트: 쿠션(CUSHION)

> **정식 주제명:** 딥러닝 기반 실시간 고객 음성 감정 완화 및 상담원 보호 데이터 플랫폼 구축
>
> 상태 (2026-12-01): 기획 확정, 핵심 기술 사전 검증 통과(영어 공개 데이터 기준), 아키텍처 설계 초안 갱신(운영 데이터는 사내에만, 클라우드는 모델 운영용).

## 문서

| 문서 | 내용 |
|---|---|
| [docs/쿠션_계획서.docx](docs/쿠션_계획서.docx) | 계획서 (배경, 근거, 기대 효과, 위험, 목표 지연, 4주 계획) |
| [docs/쿠션_발표자료.html](docs/쿠션_발표자료.html) · [PDF](docs/쿠션_발표자료.pdf) | 발표 자료 |
| [docs/쿠션_AIHub_데이터검토.docx](docs/쿠션_AIHub_데이터검토.docx) | AI Hub 데이터셋 검토 (학습에 쓸 수 있는 데이터와 이유) |
| [docs/architecture.md](docs/architecture.md) | 아키텍처 설계 (하이브리드 구성, Kafka·Flink·PostgreSQL, Databricks 모델 운영) |
| [project-topic-discussion.md](project-topic-discussion.md) | 주제 선정 과정 기록 |

## 한 줄 요약

고객이 전화로 소리를 질러도 상담원 귀에는 덜 화난 목소리로 들리게 바꾸고, 관리자는 대시보드로 상담원별 폭언 노출과 보호 조치 이력을 확인합니다.

## 팀 구성 (4명)

| 역할 | 담당 |
|---|---|
| 데이터 인프라 | Kafka·Flink·PostgreSQL, 모델 지표 집계, Databricks 학습 데이터·재학습 파이프라인 |
| 감정 변환 모델 | 한국어 데이터로 변환 모델 재학습, 음질 개선, 성능 평가 |
| 실시간 음성 | 분노 감지, 음성 입출력, 스트리밍 추론, 지연 최적화 |
| 대시보드·검증 | 관리자 대시보드, 비용 계산기, 체감 스트레스 실험, 시연 |

## 사전 검증 결과

공개 데이터 CREMA-D(영어, 배우 91명)에서 "화남-차분" 1,087쌍으로 변환 모델을 학습하고, 학습에 쓰지 않은 배우 9명으로 평가했습니다.

| 항목 | 결과 |
|---|---|
| 채점용 판별기 정확도 (실제 녹음) | 98.6% |
| 변환 전후 분노 확률 평균 | 0.995 → 0.476 |
| 분노 점수가 내려간 클립 | 108개 중 98% |
| 블라인드 청취 | 18개 중 16개 변환본 선택, 오답 0개, 보류 2개 |
| 처리 속도 (노트북 CPU) | 1초 음성을 약 0.42초에 처리 |

한계: 영어·배우 연기 데이터, 청취자 1명, 강한 고함 일부에서 음질 깨짐, 스트리밍 지연 미측정.

## 실험 기록

| 시도 | 결과 |
|---|---|
| `soften_test.py`: 신호처리(크기 압축, 고음 깎기, 억양 평탄화) | 실패. 볼륨을 맞추면 원본과 차이가 거의 없고, 억양 조절은 기계음이 심함 |
| `knnvc_test.py`: kNN-VC(목소리 주인 바꾸기 모델)로 차분한 녹음 쪽 변환 | 시험만 하고 본선에서 제외. 감정이 아니라 음색을 바꾸는 방식 |
| `evc/`: 직접 학습한 감정 변환 모델 | **통과.** 위 사전 검증 결과 |
| 영어 판별기를 한국어에 적용 | 실패. 같은 문장에서 분노가 중립보다 높게 나온 비율 59% |
| `evc/judge3_full.py`: 한국어 3단계 판별기(분노 / 불안·당황 / 그 외), 전화 음질 통일, 화자 기준선 | **확정(12/3).** 처음 보는 화자에서 분노 84%, 불안·당황 → 분노 오판 2.1%, 그 외 오판 8% |
| `evc/train_ko.py`: 한국어 감정 변환 모델 | 진행 중 |

### evc 실행 순서

```bash
cd 파이널프로젝트
.venv/bin/python evc/extract.py ~/data/cremad ~/data/cremad_feats     # WavLM 특징 추출
.venv/bin/python evc/train.py ~/data/cremad_feats evc/model.pt        # DTW 정렬 + 변환 모델 학습
.venv/bin/python evc/judge.py ~/data/cremad evc/judge.pt              # 채점용 판별기 학습
cd evc && ../.venv/bin/python convert.py ~/data/cremad_feats model.pt judge.pt ../samples/evc
```

- CREMA-D 원본은 `~/data/cremad`에 받습니다(저장소 밖).
- 학습된 가중치(`*.pt`)와 음성 파일(`*.wav`)은 커밋하지 않습니다.
- 채점 결과는 `samples/evc/scores.csv`, 블라인드 청취 정답표는 `samples/evc/blind/key.csv`에 있습니다.

### 한국어 판별기·변환 실행 순서

```bash
cd 파이널프로젝트
.venv/bin/python evc/judge3_phone.py data/models/judge3/cache          # 예비: ETRI·감정 음성합성·119 전화 음질 특징값
.venv/bin/python evc/judge3_full.py data/models/judge3                 # 정식 학습·평가 → judge3_full.pt
.venv/bin/python evc/judge3_ensemble.py data/models/judge3             # ①·② 함께 쓰기 규칙 비교
.venv/bin/python evc/train_ko.py data/models/converter_ko samples/ko   # 한국어 변환 모델 학습·채점
```

- AI Hub 데이터는 `data/full/`의 스크립트로 받습니다(API 키는 `.env`의 `AIHUB_APIKEY`, 커밋 안 함). 팀 저장소 `data-platform/ingest/`에 정리본이 있습니다.
- 평가 원칙: 화자 단위 분할, 판정 기준은 검증 세트로만, 시험은 한 번만. 자세한 결과는 팀 저장소 `models/README.md`.

## 다음 단계

1. 한국어 변환 모델 학습·청취 평가 (진행 중)
2. 실제 상담 폭언(반말·욕설·고함) 시험용 팀원 녹음
3. 1주 차 확인 항목 ([architecture.md 9절](docs/architecture.md#9-1주-차에-확인할-것))
4. 사내 운영·분석 대시보드 도구 확정
