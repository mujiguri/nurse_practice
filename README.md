# 나만의 술기 연습 앱

간호대학생이 핵심기본간호술 실습시험을 혼자 준비할 때 쓰는 연습 기록 웹 앱.
대본을 보면서 타이머로 시간을 재고, 실수한 순간 그 단계를 누르면 누른 시각이 찍힌다.
회차마다 걸린 시간과 실수한 단계가 남고, 자주 실수하는 단계가 대본에 표시되고 그래프로 보인다.

파이썬 코드는 `app.py` 하나(약 580줄)에 다 들어 있다. `templates/`와 `static/`은 화면이다.

## 실행

- 맥: `실행하기.command` 더블클릭. 브라우저가 저절로 열린다.
- 터미널: 이 폴더에서 아래 명령을 실행하고 브라우저에서 `http://127.0.0.1:5050` 을 연다.

```bash
python3 app.py
```

- 끌 때는 터미널 창에서 Control + C
- 필요한 라이브러리: `flask`, `pandas`, `matplotlib` (`pip install -r requirements.txt`)
- 같은 와이파이에 있는 폰에서는 `http://컴퓨터IP:5050` 으로 연다.

## 화면

| 주소 | 화면 | 하는 일 |
|---|---|---|
| `/` | 홈 | 과목 카드, 전체 보기, 대본 검색, 새 대본 |
| `/subject/과목` | 과목 | 그 과목의 대본 카드, 대본 검색, 과목 색 고르기 |
| `/skill/술기명` | 술기 | 대본(준비물 체크, 단계별 실수 횟수, 대본 듣기, 가리고 외우기), 구두 지식 문답, 대본 메모, 지난 기록, 인쇄 |
| `/practice/술기명` | 연습 | 타이머(시작, 멈춤), 큰 글씨 대본, 실수한 단계를 누르면 시각 기록, 대본 밑에 구두 지식 질문, 연습 끝 |
| `/review/기록번호` | 확인 | 연습 중에 누른 단계 확인, 더 체크하기, 회차 기록 |
| `/result/기록번호` | 결과 | 성공, 실수, 시간초과, 시간초과+실수 판정 |
| `/data` | 데이터 | 고른 술기의 연습 횟수와 성공 횟수, 회차별 소요시간 그래프, 단계별 실수 그래프, 술기별 요약 |
| `/edit` | 대본 편집 | 새 대본 만들기, 고치기, 지우기, 글자 꾸미기(굵게, 형광펜, 밑줄, 별표), 사진이나 파일로 된 대본을 AI로 옮기기 |

성공 기준: 제한시간 안에 끝내고 실수한 단계가 0개

## app.py 구성

| 번호 | 내용 | 함수 |
|---|---|---|
| 1 | 시간 바꾸기와 결과 판정 | `time_text`, `to_float`, `judge`, `parse_missed_nums`, `parse_missed_times` |
| 2 | 대본 txt 읽고 쓰기 | `split_step_line`, `parse_script_lines`, `load_all_scripts`, `find_script`, `steps_to_text`, `save_script`, `load_note`, `save_note` |
| 3 | 연습 기록 CSV와 실수 통계 | `load_logs`, `save_all_logs`, `count_mistakes`, `top_mistakes`, `build_log_views`, `find_log_view` |
| 4 | pandas 요약과 matplotlib 그래프 | `load_df`, `summarize_skill`, `draw_time_chart`, `draw_mistake_chart`, `make_skill_card` |
| 5 | 화면 연결 (Flask) | `@app.route` 가 붙은 함수 14개 |

1~4번이 핵심 로직이고 수업에서 배운 내용으로 썼다. 5번은 주소마다 1~4번 함수를 불러서 값을 준비하고 화면에 넘긴다.

## 버튼을 누르면 일어나는 일

예) 연습을 끝내고 기록하기

1. 연습 화면에서 가운데 버튼을 누르면 `timer.js`가 시간을 재고, 잰 초를 폼의 숨은 칸에 적어 둔다. 타이머가 도는 중에 실수한 단계를 누르면 `3@83`(3번 단계를 83초에 누름)처럼 다른 숨은 칸에 적힌다.
2. "연습 끝"을 누르면 그 초와 누른 단계들이 `practice_finish` 함수로 가고, `practice_log.csv`에 한 줄이 더해진다.
3. 확인 화면에는 누른 단계가 체크된 채로 나온다. 빠진 것을 더 체크하고 저장하면 `review_save`가 `judge`로 결과를 정해서 그 줄을 고친다.
4. 술기 화면을 열 때마다 `count_mistakes`가 기록을 다시 읽어 단계별 실수 횟수를 세고, 데이터 화면에서는 pandas로 요약하고 matplotlib으로 그래프를 그린다.

## 기록 CSV 형식

```
날짜,술기명,소요시간,제한시간,결과,실수단계,메모
2026-12-09 14:22,근육주사,450,480,실수,3@83;12,
```

- 소요시간과 제한시간은 초
- 실수단계는 `;` 로 나눈다. `3@83` 은 연습 중에 3번 단계를 83초에 눌렀다는 뜻이고, 번호만 있으면 확인 화면에서 나중에 체크한 것이다.

## 대본 txt 형식

```
술기명: 근육주사
과목: 기본간호학2
제한시간: 8

[준비물]
- 투약 카드
- 알코올 솜, 마른 솜

[대본]
1. 손위생을 한다.
2. 대상자를 확인한다.
"성함과 생년월일을 말씀해 주시겠어요?"
```

- 단계는 `1.` 또는 `1)` 처럼 번호를 붙인다. 번호 없는 줄(대사)은 바로 앞 단계에 이어 붙는다.
- `#` 으로 시작하는 줄은 무시된다.
- 파일 이름을 `script_술기이름.txt` 로 해서 `data` 폴더에 넣어도 목록에 나온다.
- `data`의 대본 3개와 과목(기본간호학1, 기본간호학2)은 예시이므로 학교에서 받은 대본으로 바꿔서 쓴다.

### 대본 메모와 구두 지식

술기 화면의 대본 아래에서 적고 저장하면 `note_save`가 `save_note`를 불러 `data/memo_술기이름.txt`, `data/oral_술기이름.txt`로 저장한다. 두 가지를 함수 하나로 다루려고 종류를 `kind`("memo" 또는 "oral")로 받는다. 회차마다 적는 회차 기록(기록 CSV의 메모 칸)과는 따로다.

구두 지식은 아래처럼 적는다. 물음표로 끝나는 줄이 질문이고, 그 아래 줄이 답이다. 화면에는 질문만 보이고 누르면 답이 열린다. 연습 화면에서도 대본 맨 밑에 같은 질문이 나온다.

```
근육주사 바늘을 넣는 각도는?
90도
```

### 과목 색

과목 화면의 팔레트 단추를 누르면 색 여섯 개가 나온다. 하나를 고르면 그 과목 카드와 그 과목에 속한 대본 카드의 위쪽 띠가 같은 색이 된다. 고른 색은 `static/color.js`가 브라우저의 저장 공간(localStorage)에 넣어 두므로, 다른 기기나 다른 브라우저에서는 따로 고른다. 파이썬 코드는 쓰지 않는다.

### 가리고 외우기

술기 화면에서 "가리고 외우기"를 누르면 대본 글자가 회색 띠로 가려진다. 다음 단계를 떠올린 뒤 그 단계를 누르면 열린다. `static/study.js`가 하고 파이썬 코드는 쓰지 않는다.

### 글자 꾸미기

대본 편집 화면에서 글자를 끌어서 고르고 버튼을 누르면 아래 표시가 붙는다. txt 파일에는 표시가 글자 그대로 저장되고, 화면에 보여 줄 때 `static/mark.js`가 꾸며 준다. 파이썬 코드는 이 표시를 모른다.

| 표시 | 화면에서 |
|---|---|
| `^^글자^^` | 굵게 |
| `==글자==` | 형광펜 |
| `__글자__` | 밑줄 |
| `3. ★내용` | 3번 단계 번호 옆에 별표 |

### 사진이나 파일로 된 대본 옮기기

새 대본 화면 맨 위의 칸을 펴면 AI에게 줄 글이 나온다. 그 글을 복사해서 대본 사진, PDF, 한글 파일과 같이 AI에게 보내면 위의 txt 형식으로 바꿔 준다. 받은 글을 붙여 넣고 "아래 칸에 채우기"를 누르면 이름, 과목, 제한시간, 준비물, 대본 칸이 채워진다. 앱이 AI를 직접 부르지는 않고, 나눠 넣는 일은 `static/editor.js`가 한다.

## 수업에서 배운 내용이 쓰인 곳

| 배운 내용 | 쓰인 곳 |
|---|---|
| 조건문, 반복문 | `judge` 결과 판정, 목록을 도는 `for`, `continue`, 값을 고르는 한 줄 `if else` |
| 문자열 | `parse_script_lines`, `split_step_line`, `to_float` 의 `strip`, `lstrip`, `split`, `find`, `startswith`, `endswith`, `isdigit`, `replace`, `count`, `lower`, `join`, 슬라이싱, f-string |
| 리스트 | 준비물과 단계 리스트, 기록(딕셔너리의 리스트), `append`, `pop`, `reverse`, `sorted` |
| 튜플, 딕셔너리 | `split_step_line` 이 (번호, 내용)을 돌려줌, `count_mistakes` 의 딕셔너리와 `get`, `items`, `keys` |
| 함수 | 기능마다 함수로 나눔, `top_mistakes` 의 `lambda` 정렬 |
| 모듈 | `time`, `os`, `csv`, `if __name__ == "__main__":` |
| 파일, CSV | `with open` 으로 txt 읽고 쓰기, `csv.reader`, `csv.writer` |
| pandas, matplotlib | `pd.read_csv`, 조건으로 행 고르기, `mean`, `min`, `plt.plot`, `plt.bar`, `plt.title`, `plt.legend`, `plt.rc` |

## 강의자료에 없어서 설명이 필요한 것

| 쓴 것 | 한 줄 설명 |
|---|---|
| Flask (`@app.route`, `render_template`, `request`, `redirect`, `url_for`) | 브라우저가 어떤 주소를 열면 그 주소가 붙은 파이썬 함수를 불러 주는 라이브러리. 함수는 값을 HTML 화면에 채워 돌려주거나, 폼에서 온 입력값을 저장한 뒤 다음 주소로 보낸다 |
| HTML, CSS, JavaScript | 화면의 뼈대와 모양, 그리고 화면 안에서 바로 움직여야 하는 타이머와 대본 읽어 주기. 받은 값을 판정하고 저장하는 일은 파이썬이 한다 |
| `os.listdir`, `os.remove` | 폴더 안 파일 이름 목록, 파일 지우기 |
| `os.chdir(os.path.dirname(os.path.abspath(__file__)))` | 어느 폴더에서 실행해도 `app.py`가 있는 폴더를 기준으로 파일을 찾게 한다 |
| `os.name` | 윈도우면 `"nt"`. 그래프 한글 글꼴을 윈도우와 맥에 맞게 고르려고 쓴다 |
| `time.strftime` | 지금 날짜와 시각을 글자로 만든다 |
| `pd.to_numeric(..., errors="coerce")` | CSV에서 글자로 읽힌 시간을 숫자로 바꾼다. 숫자가 아닌 값은 빈 값이 된다 |
| `pd.DataFrame(columns=...)` | 기록 파일이 아직 없을 때 쓰는 빈 표 |
| `matplotlib.use("Agg")`, `plt.figure`, `plt.savefig`, `plt.close` | 그래프를 창에 띄우는 `plt.show()` 대신 그림 파일로 저장해서 화면에 넣는다 |
| `plt.xticks`, `plt.yticks`, `plt.grid`, `plt.tight_layout` | 그래프의 눈금, 점선 격자, 여백 맞춤 |

## 폴더

```
app.py                  파이썬 코드 전부 (제출하는 파일)
templates/              화면 HTML 9개 (base.html 이 공통 틀)
static/style.css        화면 모양
static/timer.js         타이머, 실수한 단계 누르기
static/voice.js         대본 화면에서 기계 음성으로 대본 읽어 주기
static/study.js         대본 화면의 가리고 외우기, 구두 지식 문답 (연습 화면에서도 씀)
static/color.js         과목 색 고르기, 카드를 과목 색으로 칠하기
static/mark.js          대본의 굵게, 형광펜, 밑줄, 별표 표시를 화면에서 꾸미기
static/editor.js        대본 편집 화면의 꾸미기 버튼, AI가 준 글을 칸에 나눠 넣기
static/myfont.ttf       화면 글꼴
static/chart_*.png      그래프 그림 (데이터 화면을 열면 저절로 생김)
data/script_○○.txt      대본 (예시 3개)
data/memo_○○.txt        술기별 대본 메모 (술기 화면에서 저장하면 생김)
data/oral_○○.txt        술기별 구두 지식 (술기 화면에서 저장하면 생김)
data/practice_log.csv   연습 기록 (연습하면 저절로 생김)
실행하기.command        맥에서 더블클릭으로 실행
requirements.txt        필요한 라이브러리 목록 (gunicorn 은 레일웨이에서 앱을 켤 때만 쓴다)
railway.json            레일웨이에 올릴 때 쓰는 실행 명령과 서버 위치 (한국에서 가까운 싱가포르)
.railwayignore          레일웨이에 올릴 때 빼는 폴더
```
