# OCR 모델팩 (Korean OCR Model Pack)

한국어 · [English](README.en.md)

파일변환스튜디오용 한국어 OCR 모델입니다.

Korean OCR model pack for File Converter Studio. The models run fully on-device —
no document is sent to a server.

## 다운로드

[ocr_모델팩.zip (22MB)](https://github.com/bongjoon2/ocr-modelpack/releases/download/v1.0/ocr_.zip)

## 설치

1. 위 링크에서 다운로드
2. 압축 해제
3. `ocr_models` 폴더를 실행 파일(`FileConverter.exe`)과 같은 폴더에 넣기

압축 파일 안에서는 `ocr_models`가 상위 폴더 아래에 들어 있습니다. 아래 설치
도구를 쓰면 모델 파일 2개만 골라 원하는 폴더의 `ocr_models/`에 넣어 줍니다
(표준 라이브러리만 사용, 네트워크 접속 없음).

```
python tools/install_modelpack.py ocr_.zip --target <실행 파일이 있는 폴더>
```

- `--dry-run`: 실제로 쓰지 않고 쓸 위치만 확인
- `--force`: 이미 설치된 `ocr_models/`를 교체 (없으면 기존 설치를 건드리지 않음)
- `--expected-sha256 <값>`: 다운로드 파일의 SHA-256이 다르면 추출 전에 중단

v1.0 자산(`ocr_.zip`, 22,355,380바이트)의 SHA-256:

```
992948a5d3cbf48cc1724a02347727bee559e21254aba24dcc0112e537bbb07f
```

```
FileConverter.exe
ocr_models/
  ├── korean_rec.onnx
  └── korean_dict.txt
```

## 구성

| 파일 | 설명 |
|---|---|
| `korean_rec.onnx` | 한국어 텍스트 인식(recognition) 모델 |
| `korean_dict.txt` | 인식 대상 문자 사전 |

## 라이선스

- 모델: PaddleOCR PP-OCRv4 (Apache 2.0)
- 재배포: Apache 2.0 라이선스 하에 가능 — 전문은 [LICENSE](LICENSE) 파일 참조

## 유지보수

이 저장소는 현재도 유지보수 중입니다. 모델 교체나 사전 업데이트가 있으면 릴리스로 공지합니다.

## 검증 도구

모델 파일과 사전이 서로 맞는지 확인할 수 있습니다.

```
pip install onnx onnxruntime numpy
python tools/verify_modelpack.py ocr_models
```

파일 존재 여부, 사전 중복·빈 줄, ONNX 그래프 유효성, 출력 클래스 수와 사전의 정합,
더미 추론 실행까지 검사하고 `RESULT: PASS` 여부를 알려줍니다.

## 평가

SROIE 기준 필드 추출 평가 하네스와 실측 결과는 [docs/evaluation.md](docs/evaluation.md)를
참조하세요.

```bash
python tools/evaluate_sroie.py predictions.jsonl /path/to/sroie/key
```

측정 결과(v5.46, 개발 세트 000–499): 회사명 90.0% · 날짜 83.8% · 합계 75.6%,
필드 평균 정확도 83.1%, 리뷰율 18.1%.

## 도구 테스트

`tools/`의 공개 도구(설치·검증·SROIE 평가) 회귀 테스트는 표준 라이브러리만으로
실행됩니다. 합성 아카이브·폴더를 임시 디렉터리에 만들어 검사하므로 실제 모델
파일은 필요하지 않습니다.

```bash
python -m unittest discover -s tests -v
```
