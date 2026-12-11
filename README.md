# 강남역 장사 도우미

강남역 주변 가게 사장님이 이용객 변화에 근거해 행사·영업 계획을 준비할 수 있는 웹 서비스입니다. **2026년 1월 1일~11월 30일, 2호선 강남역 334일**을 분석합니다. 신분당선은 포함하지 않습니다.

## 현재 사용 가능한 기능
- 월별 하루 평균, 요일별 하루 평균, 평일·주말 비교 그래프
- 월별 필터, 날짜 구간의 합계·평균 조회
- 예시 질문과 정해진 질문 형식에 답하는 데이터 조회 모드
- 브라우저 대화 저장·복원·삭제, 일별 CSV 내려받기
- Python FastAPI 서버와 선택적 Gemini 함수 호출 연결 코드

**Vercel에 화면과 Python 서버를 통합 배포했습니다. 새 API 키는 사용자가 Vercel 비밀 설정에 저장했으며, 재배포와 실제 AI 답변 검증을 완료했습니다.** 과제 최종 제출 완료 상태로 표시하지 않습니다.

## 화면 실행
Python 3.12 이상에서:
```bash
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8765
```
브라우저에서 http://127.0.0.1:8765/ 에 접속합니다. 이미 의존성이 설치된 Windows 환경에서는 `start.ps1`을 실행할 수 있습니다.

macOS/Linux는 `.venv/bin/python`을 사용합니다.

## 배포 상태
- 통합 서비스: https://gangnam-shop-assistant.vercel.app/
- 정적 데이터 화면: https://wyuo95.github.io/gangnam-shop-assistant/
- GitHub 저장소: https://github.com/wyuo95/gangnam-shop-assistant
- 2026-12-07 GitHub Pages 배포 성공 및 공개 화면에서 2026년 2월 조회(합계 4,078,932건, 하루 평균 145,676.14건)를 확인했습니다.
`.github/workflows/pages.yml`은 GitHub Pages 설정에서 빌드 소스를 GitHub Actions로 선택하면 `main`에 푸시할 때 `dist/`를 게시합니다. GitHub Pages는 **데이터 화면만** 제공하며 Python 서버·외부 AI는 실행하지 않습니다. Python 서버와 화면은 위 Vercel 주소에 함께 배포했습니다. Pages 주소는 AI 서버를 제공하지 않습니다.

## 데이터 출처와 범위
- 제공: 서울특별시, 교통실 교통기획관 교통정책과
- 이름: [서울시 지하철호선별 역별 승하차 인원 정보 (OA-12914)](https://data.seoul.go.kr/dataList/OA-12914/F/1/datasetView.do)
- 이용 조건: 공식 페이지의 **이용허락범위 제한 없음**, 무료. 원본·가공 자료에 출처를 표기합니다.
- 원본: 같은 데이터셋의 `CARD_SUBWAY_MONTH_202601.csv`~`CARD_SUBWAY_MONTH_202611.csv` 11개
- 2026-12-07 확인 당시 다운로드 가능한 월별 파일의 최신 범위인 **1~11월**을 사용했습니다. 일별 API의 최신 갱신일과 월별 파일의 실제 수록 기간은 다릅니다. 12월을 0건으로 채우거나 2026년 전체라고 표시하지 않습니다.
- 한 사람이 왕복하면 중복 집계됩니다. 승차+하차는 고유 방문자 수, 상권 전체 유동인구, 개별 가게 매출이 아닙니다.
- 원본은 `data/raw/`에 그대로 보존합니다. 파일별 SHA-256은 `data/provenance.json`에 기록합니다.

## 재생성·검증
```bash
node download-data.mjs
python analyze.py
python verify.py
```
다운로더는 이미 받은 원본을 덮어쓰지 않습니다. Python 분석은 표준 라이브러리만 사용합니다. 정제 결과는 `data/gangnam_daily.csv`, 수치 요약은 `data/summary.json`, 화면용 자료는 `dist/dataset.json`입니다. `trend`와 `observations`는 같은 연도의 기존 수동 서술을 유지하므로 원본이 변경되면 재검토해야 합니다.

분석 질문, 정제 기준, 관찰 3개, 한계 3개와 그래프는 [분석 노트](analysis/분석노트.md)를 확인하세요. [기획서](기획서.md), [제작 검증 기록](제작검증기록.md)도 포함합니다.

## AI 연결 준비
서버 환경변수 이름은 `GEMINI_API_KEY`, `GEMINI_MODEL`입니다. **실제 키는 저장소나 브라우저 코드에 넣지 않습니다.** `.env.example`은 이름만 보여주는 예시이며 앱은 `.env`를 자동으로 읽지 않습니다. 실행 환경 또는 배포 설정에서 변수를 지정하세요.

배포 모델 설정은 `gemini-3.5-flash-lite`입니다. 새 키 적용 후 실제 요약 답변과 함수 호출 응답을 확인했습니다. 설정 후 실제 응답·함수 호출·요금 및 한도를 확인해야 합니다. 구현 참고: [Gemini 함수 호출 공식 안내](https://ai.google.dev/gemini-api/docs/function-calling).

## API
- `GET /api/status`: AI 설정 여부
- `GET /api/period?start=2026-03-01&end=2026-03-07`: 양 끝 날짜를 포함한 합계·평균
- `POST /api/chat`: 설정된 경우에만 실제 LLM 호출. 실패 시 오류를 반환합니다.

대화는 현재 브라우저의 localStorage에 저장하며 서버 데이터베이스에는 저장하지 않습니다. 개인 정보나 영업 비밀은 입력하지 마세요.

## 통합 배포 및 키 관리 (2026-12-11)
Vercel에서 이 GitHub 저장소를 Import하고 프로젝트 루트를 저장소 루트로 지정한다. FastAPI 앱은 `app.py`이며 화면은 `dist/`에서 제공한다. `vercel.json`에 실행 시간 60초와 불필요한 원본·테스트 파일의 함수 묶음 제외를 설정했다. 원본 파일은 GitHub에 보존된다.

배포 환경변수에 `GEMINI_API_KEY`와 `GEMINI_MODEL`을 설정한다. 키 값은 GitHub와 문서에 적지 않는다. 모델은 해당 키로 사용할 수 있고 함수 호출을 지원하는 실제 모델 이름을 확인해 지정한다. 설정 모델은 `gemini-3.5-flash-lite`이며 실제 요약·기간 계산·자료 없음·후속 대화 답변을 공개 화면에서 확인했다.

`/api/health`는 서버 상태, `/api/status`는 연결 설정 유무를 반환한다. 설정이 있다는 것만으로 실제 AI 연결 성공을 보장하지 않는다. `/api/chat` 실제 응답까지 확인해야 한다. GitHub 연결 배포 후 main 변경 시 자동 배포되는지도 확인한다.

대화는 브라우저에 저장된다. AI에는 최근 4회 질문의 함수 호출·결과를 포함한 검증 가능한 대화 상태를 전달한다. 상태는 24시간 후 만료되며, 키 또는 모델 변경 시 대화 지우기 후 다시 시작한다. API 실패를 정상 AI 답변으로 위장하지 않는다.

추가 자동 검증: `python -m unittest discover -s tests -v`. 공급자 응답을 대체한 코드 테스트이며 실제 LLM 검증과 구분한다. GitHub Actions에서도 수치 대조·대화 처리·분석 재현을 검사한다.

2026-12-11 첫 Production 배포 성공을 Vercel에서 확인했고 공개 화면에서 2026-03-01~2026-03-07 직접 조회 결과(합계 1,017,418건, 평균 145,345.43건)를 확인했습니다. 키 변경은 GitHub 파일 변경이 아니라 Vercel 비밀 설정 변경입니다. 저장 후 새 배포가 필요하며, 새 키를 반영한 재배포가 완료됐고 실제 AI 답변도 확인했습니다. 키 값은 이 저장소에 포함하지 않습니다.

2026-12-11 실제 AI 확인: 평일·주말 평균 일치, 3월 1~7일 합계 1,017,418건·평균 145,345.43건 및 query_period 호출, 새로 고침 후 후속 대화, 11월 자료 없음 안내를 확인했습니다. 자세한 결과와 남은 과제 항목은 제작검증기록.md에 기록했습니다.

2026-12-11 추가 갱신: 12월 10일 공개된 11월 원본을 추가하여 1~11월 334일로 확대했습니다. 이전 검증의 11월 자료 없음 응답은 당시 1~10월 자료 기준 기록이며 현재는 11월 조회가 가능합니다. 12월은 미포함입니다.
