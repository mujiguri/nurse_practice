# 나만의 술기 연습 앱

간호대학생이 핵심기본간호술 실습시험을 혼자 준비할 때 쓰는 자가 연습 기록 웹 앱.
대본을 올리고 → 대본을 보며 술기를 하고 → 타이머로 시간을 재고 → 회차마다 실수한 단계를 기록한다.
기록이 쌓이면 자주 실수하는 단계가 대본에 표시되고 그래프로 보인다.

**파이썬 코드는 `app.py` 하나에 다 들어 있다.** `templates/`와 `static/`은 화면(HTML·CSS·JS)이다.

## 실행 방법

- **맥:** `실행하기.command` 더블클릭. 브라우저가 저절로 열린다.
- **터미널:** 이 폴더에서 아래 명령을 실행하고, 브라우저에서 `http://127.0.0.1:5050` 을 연다.

```bash
python3 app.py
```

- 끌 때는 터미널 창에서 Control + C.
- 필요한 라이브러리: `flask`, `pandas`, `matplotlib` (`pip install -r requirements.txt`)

## 화면

| 주소 | 화면 | 하는 일 |
|---|---|---|
| `/` | 내 술기 | 술기 목록(회독 수, 성공 횟수, 최근 연습일, 자주 실수하는 단계), 새 대본 추가 |
| `/skill/술기명` | 술기 하나 | 대본(실수 횟수·메모 표시, 기계 음성으로 듣기) / 지난 회차 / 메모 / 통계 그래프 |
| `/practice/술기명` | 연습 준비 | 준비물 체크 |
| `/practice/술기명/run` | 연습 중 | 큰 글씨 대본, 타이머(시작·잠깐 멈춤), 기계 음성 |
| `/review/기록번호` | 회차 기록 | 실수한 단계 체크, 메모 → 저장하면 결과 판정 |
| `/result/기록번호` | 결과 | 성공 여부, 스티커, 새로 얻은 배지 |
| `/edit/술기명` | 대본 편집 | 대본 글 붙여 넣기(자동으로 칸에 나눠 담기), 술기명·제한시간·준비물·단계 고치기 |
| `/print/술기명` | 인쇄 | 준비물·메모·체크 칸을 골라 인쇄하거나 PDF로 저장 |
| `/stickers` | 스티커판 | 모은 스티커, 배지 |
| `/settings` | 설정 | 테마, 폰트, 대본 글자 크기, 기계 음성 빠르기 |

- **성공 기준:** 제한시간 안에 끝내고 실수한 단계가 0개 → 스티커 1장 (10% 확률로 희귀 스티커)

## app.py의 구성

| 번호 | 내용 | 주요 함수 |
|---|---|---|
| 1 | 작은 도구 함수 | `to_number`, `time_text`, `join_numbers`, `split_numbers` |
| 2 | 대본 해석과 txt 파일 | `split_number`, `parse_script`, `read_script`, `save_script` |
| 3 | CSV 읽기·쓰기 | `read_table`, `write_table`, `add_row`, `load_settings` |
| 4 | 결과 판정, 스티커, 배지 | `judge`, `give_sticker`, `earned_badges` |
| 5 | 실수 단계 분석 | `count_missed`, `top_missed`, `log_views`, `split_memos` |
| 6 | 통계와 그래프 | `skill_summary`, `draw_time_chart`, `draw_missed_chart` |
| 7 | 화면 연결 (Flask) | `@app.route`가 붙은 함수들 |

1~6번이 핵심 로직이고 수업에서 배운 내용으로 썼다. 7번은 주소마다 1~6번 함수를 불러 값을 준비하고 화면에 넘기는 일만 한다.

## 버튼을 누르면 일어나는 일

```
버튼 누름 (HTML 폼) → app.py의 @app.route 함수가 받음 → 1~6번 함수가 계산
→ txt·CSV 파일에 저장 → 다음 화면 주소로 이동 → 그 화면을 다시 그림
```

예) 연습을 끝내고 기록하기

1. 연습 화면에서 "시작"을 누르면 `timer.js`가 시간을 재고(잠깐 멈춘 시간은 뺀다), 잰 초를 폼의 숨은 칸에 적어 둔다.
2. "연습 끝"을 누르면 그 초가 `practice_finish` 함수로 가고, `add_row`가 `practice_log.csv`에 한 줄을 더한다.
3. 기록 화면에서 실수한 단계를 체크하고 저장하면 `review_save`가 `judge`로 성공·시간초과·실수를 정하고, 성공이면 `give_sticker`로 스티커를 뽑아 그 줄을 고친다.
4. 술기 화면을 열 때마다 `count_missed`가 CSV를 다시 읽어 단계별 실수 횟수를 세고, 통계 탭에서는 pandas로 요약하고 matplotlib으로 그래프를 그린다.

## 파일 구성

```
app.py                  파이썬 코드 전부 (제출하는 파일)
templates/              화면 HTML 11개 (base.html이 공통 틀)
static/style.css        화면 모양
static/timer.js         타이머: 시작 / 잠깐 멈춤 / 계속
static/voice.js         기계 음성으로 대본을 한 단계씩 읽기
static/editor.js        대본 편집 화면의 단계 줄: 위로 / 아래로 / 추가 / 삭제
data/script_○○.txt      대본 (예시 3개 포함)
data/practice_log.csv   회차별 연습 기록 (연습하면 자동 생성)
data/memos.csv          메모 (메모를 쓰면 자동 생성)
data/settings.csv       설정 (설정을 바꾸면 자동 생성)
_보관/                  예전 버전들. 제출할 때는 뺀다
```

가지고 있는 대본 txt 파일은 이름을 `script_술기이름.txt`로 바꿔 `data` 폴더에 넣어도 목록에 나온다.

## 대본 txt 형식

```
술기명: 근육주사
제한시간: 8

[준비물]
- 투약 카드
- 알코올 솜, 마른 솜

[대본]
1. 손위생을 한다.
2. 대상자를 확인한다.
"성함과 생년월일을 말씀해 주시겠어요?"
```

- 단계는 `1.` 또는 `1)`처럼 번호를 붙인다. 번호 없는 줄(대사)은 바로 앞 단계에 이어 붙는다.
- `#`으로 시작하는 줄은 무시된다.
- `data`의 예시 대본 3개는 시연용이므로, 학교에서 받은 대본으로 바꿔서 쓴다.

## 수업에서 배운 내용이 쓰인 곳 (발표·보고서용)

| 배운 내용 | 쓰인 곳 |
|---|---|
| 조건문·반복문 (4장) | `judge` 결과 판정, 목록을 도는 `for`, `continue` |
| 문자열 처리 (5장) | `parse_script`, `split_number`, `to_number` — `strip`, `split`, `find`, `startswith`, `endswith`, `isdigit`, `replace`, `join`, 슬라이싱 |
| 리스트 (6장) | 준비물·단계 리스트, 기록(딕셔너리의 리스트), `append`, `pop`, `sort`, `reverse`, 슬라이싱(`logs[:number]`) |
| 튜플·셋·딕셔너리 (7장) | 배지 목록(튜플), `earned_badges`의 셋과 차집합(새로 얻은 배지), `count_missed`의 딕셔너리와 `get`, `items` |
| 함수 (8장) | 기능마다 함수로 분리, 값 두 개 돌려주기(`split_number`, `split_memos`), `lambda`로 정렬(`top_missed`) |
| 모듈 (9장) | `random`(스티커 뽑기), `time`, `os`, `if __name__ == "__main__":` |
| 파일 처리·CSV (10장) | `with open`으로 txt 읽기·쓰기, `csv.reader`·`csv.writer`로 기록 읽기·쓰기 |
| pandas·matplotlib (11~12장) | `load_frame`의 `pd.read_csv`, `skill_summary`의 조건으로 행 고르기·`mean`·`min`·`max`, `plt.plot`, `plt.bar`, `plt.title`, `plt.legend`, `plt.rc` |

## 강의자료에 없어서 한 줄씩 설명을 붙여 둔 것

| 쓴 것 | 한 줄 설명 |
|---|---|
| Flask (`@app.route`, `render_template`, `request.form`, `redirect`, `url_for`) | 브라우저가 어떤 주소를 열면 그 주소가 붙은 파이썬 함수를 불러 주는 라이브러리. 함수는 값을 HTML 화면에 채워 돌려주거나, 폼에서 온 입력값을 꺼내 저장한 뒤 다음 주소로 보낸다 |
| HTML 템플릿 (`templates/`) | 화면의 뼈대. `{{ 값 }}` 자리에 파이썬이 넘긴 값이 들어가고 `{% for %}`로 목록을 반복해서 찍는다 |
| CSS, JavaScript (`static/`) | 화면의 색·크기·배치와, 화면 안에서 바로 움직이는 세 가지(타이머, 기계 음성, 편집 화면의 줄 옮기기). 받은 값을 판정·저장하는 일은 파이썬이 한다 |
| `os.listdir`, `os.remove`, `os.mkdir` | 폴더 안 파일 이름 목록, 파일 지우기, 폴더 만들기 |
| `os.chdir(os.path.dirname(os.path.abspath(__file__)))` | 어느 폴더에서 실행해도 `app.py`가 있는 폴더를 기준으로 파일을 찾게 한다 |
| `os.name` | 윈도우면 `"nt"`. 그래프 한글 글꼴을 윈도우·맥에 맞게 고르려고 쓴다 |
| `time.strftime`, `time.time` | 지금 날짜·시각을 글자로 만든다 / 지금 시각을 숫자로 준다 (수업에서는 `time.sleep`을 배움) |
| `matplotlib.use("Agg")`, `plt.figure`, `plt.savefig`, `plt.close` | 그래프를 창에 띄우는 `plt.show()` 대신 그림 파일로 저장해서 화면에 넣는다 |
| `plt.xticks`, `plt.yticks` | 그래프의 눈금 |
