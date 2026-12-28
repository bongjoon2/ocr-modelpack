# SROIE 평가 (Evaluation)

한국어 · [English](evaluation.en.md)

이 저장소에 포함된 평가 하네스(`tools/evaluate_sroie.py`)로 측정한 결과입니다.
하네스는 예측 파일과 SROIE 정답(key) 파일을 받아 필드별 정확도·리뷰율·
무음 오류율을 계산합니다. 채점 규칙(회사명·날짜·합계 판정 기준)은 하네스
파일 상단에 문서화되어 있습니다.

## 하네스 사용법

```bash
python tools/evaluate_sroie.py predictions.jsonl /path/to/sroie/key
python tools/evaluate_sroie.py predictions.jsonl /path/to/sroie/key --json-out summary.json
```

- `predictions.jsonl`: 이미지별 예측 1행 (형식: `{"n": 0, "company": "...",
  "date": "...", "total": "...", "review": {"company": false, ...}}`).
- SROIE 정답 key 파일(`<n:03d>.json`)은 이 저장소에 포함되어 있지 않습니다.
  SROIE 데이터셋을 공식 경로로 받아 `--key-dir`에 지정하세요.
- 추출기·모델은 이 저장소에 포함되어 있지 않습니다. 하네스는 어떤
  OCR + 필드 추출 파이프라인의 예측 파일이든 채점합니다.

## 실측 결과

측정 조건: 내부 파이프라인 v5.46, SROIE 개발 세트 000–499번 이미지,
PP-OCRv6 OCR 라인 입력. 정답 필드가 비어 있는 이미지는 해당 필드에서
제외합니다(합계 필드 n=499인 이유).

| field | n | correct | accuracy | review | review rate | silent errors | silent rate |
|---|---|---|---|---|---|---|---|
| company | 500 | 450 | 90.0% | 101 | 20.2% | 13 | 2.6% |
| date | 500 | 419 | 83.8% | 63 | 12.6% | 18 | 3.6% |
| total | 499 | 377 | 75.6% | 107 | 21.4% | 64 | 12.8% |
| **field average** | 1499 | 1246 | 83.1% | 271 | 18.1% | 95 | 6.3% |
| **all three correct** | 499 | 281 | 56.3% | | | | |

- 목표: 필드 정확도 90%, 리뷰율 15% 이하. 현재 회사명 필드만 정확도
  목표에 도달했고, 날짜·합계 필드와 리뷰율은 목표에 미달합니다.
- silent errors(틀렸는데 리뷰 대상으로도 잡히지 않은 경우)가 가장 많은
  필드는 합계(64건, 12.8%)입니다.
- 이 표의 수치는 위 측정 조건에서 실제로 측정한 값만 담고 있습니다.
  측정하지 않은 조건의 값은 비워 두며, 추정값으로 채우지 않습니다.

## 재현

위 표는 `tools/evaluate_sroie.py`로 재현할 수 있습니다. 같은 예측 파일과
정답 파일을 넣으면 같은 요약이 나옵니다.
