# OCR 모델팩 (Korean OCR Model Pack)

파일변환스튜디오용 한국어 OCR 모델입니다.

Korean OCR model pack for File Converter Studio. The models run fully on-device —
no document is sent to a server.

## 다운로드

[ocr_모델팩.zip (22MB)](https://github.com/bongjoon2/ocr-modelpack/releases/download/v1.0/ocr_.zip)

## 설치

1. 위 링크에서 다운로드
2. 압축 해제
3. `ocr_models` 폴더를 실행 파일(`FileConverter.exe`)과 같은 폴더에 넣기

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
