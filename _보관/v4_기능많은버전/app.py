# =============================================================
# 나만의 술기 연습 앱  (app.py)
#
# 핵심기본간호술 실습시험을 혼자 준비할 때 쓰는 연습 기록 웹 앱.
# 파이썬 코드는 이 파일 하나에 다 들어 잇음
#
#   1~6번  핵심 로직: 대본 해석, CSV 저장, 결과 판정, 실수 분석, 그래프  (수업에서 배운 내용)
#   7번    화면 연결(Flask): 브라우저가 주소를 열면 그 주소 담당 함수가
#          1~6번 함수를 불러 계산하고, 그 값을 HTML 화면에 채워서 돌려준다
#
# 실행:  python app.py   →   브라우저에서 http://127.0.0.1:5050 (서버 안 돌림)
# 폴더:  templates/ 화면(HTML)
# static/ 화면 모양(CSS), 타이머(JS)   data/ 대본 txt,기록 CSV
# =============================================================
import os        # os.listdir: 폴더 안 파일 이름 목록,  os.remove: 파일 지우기
import csv
import time      # time.strftime: 지금 날짜와 시각을 글자로 만든다
import random
import pandas as pd
import matplotlib
matplotlib.use("Agg")                 
# 그래프를 창에 띄우지 않고 그림 파일로만 만들게 한다
import matplotlib.pyplot as plt
from flask import Flask, render_template, request, redirect, url_for

# 어느 폴더에서 실행해도 이 파일이 있는 폴더를 기준으로 파일을 찾게 한다
os.chdir(os.path.dirname(os.path.abspath(__file__)))
if "data" not in os.listdir("."):
    os.mkdir("data")

# ---------- 파일 이름과 CSV 첫 줄(헤더) ----------
DATA = "data/"                        # 데이터 파일을 두는 폴더
SCRIPT_HEAD = "script_"               # 대본 파일 이름은 'script_술기이름.txt'
LOG_FILE = "practice_log.csv"         # 회차별 연습 기록
MEMO_FILE = "memos.csv"               # 메모
SETTING_FILE = "settings.csv"         # 테마·폰트 같은 설정
LOG_HEADER = ["날짜", "술기명", "소요시간", "제한시간", "결과", "실수단계", "메모", "스티커"]
MEMO_HEADER = ["날짜", "술기명", "단계", "내용"]
SETTING_HEADER = ["항목", "값"]
ENCODING = "utf-8-sig"                # 엑셀로 열어도 한글이 깨지지 않는 인코딩
CHART_TIME = "static/chart_time.png"       # 회차별 소요시간 그래프 그림
CHART_MISSED = "static/chart_missed.png"   # 단계별 실수 횟수 그래프 그림

# ---------- 대본 해석에 쓰는 값 ----------
SUPPLY_TITLES = ["준비물", "물품", "준비물품", "준비 물품"]          # 준비물 부분의 제목으로 보는 말
STEP_TITLES = ["대본", "수행", "절차", "수행절차", "수행 절차", "과정"]   # 대본 부분의 제목으로 보는 말
NAME_TITLES = ["술기명", "술기 이름", "제목"]
LIMIT_TITLES = ["제한시간", "제한 시간"]
DECORATIONS = "[]■□●◆#*:<>【】 "      # 제목 줄을 꾸미는 글자들 (예: [준비물], ■ 준비물)
BULLETS = "-•·*□ "                    # 준비물 줄 앞에 붙는 글머리 기호들
DEFAULT_LIMIT = 10.0                  # 제한시간이 적혀 있지 않으면 10분으로 본다

# ---------- 스티커와 배지 ----------
STICKERS = ["🌟", "💉", "🩺", "💊", "🩹", "🍀", "🌈", "🎀", "🐣", "🐰", "🌷", "🍓", "🐳", "🦋"]
RARE_STICKERS = ["👑", "💎", "🏆", "🦄"]          # 10% 확률로 나오는 희귀 스티커

# 배지 목록: (이름, 그림, 얻는 조건) 튜플의 리스트
BADGES = [
    ("첫 발걸음", "🐥", "첫 연습 기록 남기기"),
    ("첫 성공", "🎉", "처음으로 성공하기"),
    ("5회독", "🔁", "한 술기를 5번 연습하기"),
    ("3연속 성공", "🔥", "3번 연속으로 성공하기"),
    ("스피드왕", "⚡", "제한시간의 80% 안에 성공하기"),
    ("올라운더", "🌈", "3가지 술기를 연습하기"),
    ("꾸준함", "📅", "서로 다른 5일 동안 연습하기"),
]

CHEERS = [
    "괜찮아요, 실수한 단계를 알게 된 것만으로도 한 걸음 나아간 거예요.",
    "오늘 빠트린 단계는 다음엔 안 빠트릴 거예요.",
    "연습에서 실수하는 게 시험에서 실수하는 것보다 백 배 나아요.",
]

# ---------- 설정에서 고를 수 있는 값: (저장되는 값, 화면에 보이는 이름) ----------
THEMES = [("light", "밝게"), ("dark", "어둡게")]
FONTS = [("gothic", "고딕"), ("myeongjo", "명조"), ("nanum", "나눔고딕")]
SIZES = [("18", "작게"), ("22", "보통"), ("26", "크게"), ("32", "아주 크게")]
SPEEDS = [("0.8", "느리게"), ("1.0", "보통"), ("1.2", "조금 빠르게"), ("1.5", "빠르게")]
SETTING_CHOICES = {"테마": THEMES, "폰트": FONTS, "대본글자크기": SIZES, "음성속도": SPEEDS}
DEFAULT_SETTINGS = {"테마": "light", "폰트": "gothic", "대본글자크기": "22", "음성속도": "1.0"}


# =============================================================
# 1. 작은 도구 함수들 (글자 ↔ 숫자 바꾸기)
# =============================================================
def to_number(text, default):
    """'8분', ' 8.5 ' 같은 글자에서 숫자만 골라 실수로 바꾼다. 숫자가 없으면 default."""
    digits = ""
    for ch in text:
        if ch.isdigit() or ch == ".":
            digits += ch
    if digits.replace(".", "") == "" or digits.count(".") > 1:
        return default
    return float(digits)


def minute_text(minutes):
    """8.0 → '8',  8.5 → '8.5'   (제한시간을 깔끔하게 보여 주려고)"""
    if minutes == int(minutes):
        return str(int(minutes))
    return str(minutes)


def time_text(seconds):
    """초 → '07:26' 같은 분:초 글자"""
    seconds = int(seconds)
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def now_text():
    """지금 날짜와 시각을 '2026-12-09 15:30' 같은 글자로 돌려준다."""
    return time.strftime("%Y-%m-%d %H:%M")


def join_numbers(numbers):
    """[3, 7, 12] → '3;7;12'   (CSV 한 칸에 번호 여러 개를 넣으려고)"""
    texts = []
    for n in numbers:
        texts.append(str(n))
    return ";".join(texts)


def split_numbers(text):
    """'3;7;12' → [3, 7, 12]"""
    numbers = []
    for part in text.split(";"):
        if part.isdigit():
            numbers.append(int(part))
    return numbers


def safe_name(name):
    """파일 이름에 쓸 수 없는 글자( \\ / : * ? " < > | )를 지운다."""
    for ch in '\\/:*?"<>|':
        name = name.replace(ch, "")
    return name.strip()


# =============================================================
# 2. 대본 해석과 대본 txt 파일  (5장 문자열, 6장 리스트, 10장 파일)
#
# 대본 txt 형식
#   술기명: 근육주사
#   제한시간: 8
#   [준비물]
#   - 주사기, 알코올 솜
#   [대본]
#   1. 손위생을 한다.
#   2. 대상자를 확인한다.
#   "성함과 생년월일을 말씀해 주시겠어요?"    ← 번호 없는 줄은 앞 단계에 이어 붙는다
# =============================================================
def split_number(line):
    """'12. 손위생을 한다.' → (12, '손위생을 한다.')   결과는 튜플.
    번호로 시작하지 않는 줄이면 (0, 줄 그대로)를 돌려준다."""
    for mark in [".", ")"]:
        pos = line.find(mark)
        front = line[:pos].strip()          # 표시 앞부분 (번호 후보)
        after = line[pos + 1:pos + 2]       # 표시 바로 뒤 한 글자
        # '0.5mL'처럼 표시 뒤가 숫자면 소수이므로 번호로 보지 않는다
        if pos > 0 and front.isdigit() and not after.isdigit():
            return int(front), line[pos + 1:].strip()
    return 0, line


def add_supplies(supplies, line):
    """준비물 한 줄을 정리해서 리스트에 넣는다. 쉼표로 여러 개를 적었으면 나눠서 넣는다."""
    number, rest = split_number(line.strip())      # '1. 주사기'처럼 번호가 붙어 있으면 떼어 낸다
    for item in rest.strip(BULLETS).split(","):
        if item.strip() != "":
            supplies.append(item.strip())


def parse_script(lines):
    """대본의 줄들(문자열 리스트)을 해석해서 딕셔너리로 돌려준다.
    예) {"파일": "", "술기명": "근육주사", "제한시간": 8.0,
         "준비물": ["투약 카드", ...],
         "단계": [{"번호": 1, "내용": "손위생을 한다."}, ...]}"""
    script = {"파일": "", "술기명": "", "제한시간": DEFAULT_LIMIT, "준비물": [], "단계": []}
    section = "대본"                    # 지금 읽는 줄이 속한 부분. 제목이 없으면 대본으로 본다

    for line in lines:
        line = line.strip()
        if line == "" or line.startswith("#"):       # 빈 줄과 '#' 메모 줄은 건너뛴다
            continue

        # 1) 번호가 붙은 줄 → 대본 단계 (준비물 부분이면 준비물)
        number, content = split_number(line)
        if number > 0:
            if section == "준비물":
                add_supplies(script["준비물"], line)
            else:
                script["단계"].append({"번호": len(script["단계"]) + 1, "내용": content})
            continue

        # 2) '[준비물]', '[대본]' 같은 제목 줄 → 지금 부분을 바꾼다
        title = line.strip(DECORATIONS)
        if title in SUPPLY_TITLES:
            section = "준비물"
            continue
        if title in STEP_TITLES:
            section = "대본"
            continue

        # 3) '술기명: 근육주사'처럼 '이름: 값'으로 적은 줄
        if ":" in line:
            key = line.split(":")[0].strip(DECORATIONS)
            value = line[line.find(":") + 1:].strip()
            if key in NAME_TITLES:
                script["술기명"] = value
                continue
            if key in LIMIT_TITLES:
                script["제한시간"] = to_number(value, DEFAULT_LIMIT)
                continue
            if key in SUPPLY_TITLES:                 # '준비물: 주사기, 솜'처럼 한 줄로 적은 경우
                section = "준비물"
                add_supplies(script["준비물"], value)
                continue

        # 4) 나머지 줄
        if section == "준비물":
            add_supplies(script["준비물"], line)
        elif len(script["단계"]) > 0:
            script["단계"][-1]["내용"] += "\n" + line    # 번호 없는 줄(대사)은 앞 단계에 붙인다

    if script["제한시간"] <= 0:
        script["제한시간"] = DEFAULT_LIMIT
    return script


def script_files():
    """data 폴더에서 'script_○○.txt' 파일 이름만 골라 리스트로 돌려준다."""
    names = []
    for file_name in os.listdir(DATA):
        if file_name.startswith(SCRIPT_HEAD) and file_name.endswith(".txt"):
            names.append(file_name)
    names.sort()
    return names


def read_script(file_name):
    """대본 txt 파일을 읽고 해석해서 딕셔너리로 돌려준다."""
    with open(DATA + file_name, "r", encoding=ENCODING) as f:
        lines = f.readlines()
    script = parse_script(lines)
    script["파일"] = file_name
    if script["술기명"] == "":                        # 파일 안에 이름이 없으면 파일 이름을 쓴다
        script["술기명"] = file_name[len(SCRIPT_HEAD):-4]
    return script


def load_scripts():
    """data 폴더의 대본을 모두 읽어 리스트로 돌려준다."""
    scripts = []
    for file_name in script_files():
        scripts.append(read_script(file_name))
    return scripts


def find_script(name):
    """술기 이름으로 대본을 찾는다. 없으면 None."""
    for script in load_scripts():
        if script["술기명"] == name:
            return script
    return None


def save_script(script):
    """대본 딕셔너리를 txt 파일로 저장한다. 단계 번호는 1번부터 다시 매긴다."""
    lines = ["술기명: " + script["술기명"],
             "제한시간: " + minute_text(script["제한시간"]), "", "[준비물]"]
    for item in script["준비물"]:
        lines.append("- " + item)
    lines.append("")
    lines.append("[대본]")
    for i in range(len(script["단계"])):
        lines.append(str(i + 1) + ". " + script["단계"][i]["내용"])
    with open(DATA + script["파일"], "w", encoding=ENCODING) as f:
        f.write("\n".join(lines) + "\n")


def clean_steps(contents):
    """편집 화면의 단계 칸들에 적은 글(문자열 리스트)을 정리해 단계 리스트로 만든다.
    줄마다 앞뒤 공백을 떼고, 빈 줄과 아무것도 안 적은 칸은 뺀다."""
    steps = []
    for content in contents:
        lines = []
        for line in content.split("\n"):
            if line.strip() != "":
                lines.append(line.strip())
        if len(lines) > 0:
            steps.append({"번호": len(steps) + 1, "내용": "\n".join(lines)})
    return steps


# =============================================================
# 3. CSV 파일 읽기·쓰기  (10장 csv 모듈)
# =============================================================
def read_table(file_name, header):
    """CSV 파일을 읽어 '딕셔너리의 리스트'로 돌려준다. 파일이 없으면 빈 리스트.
    예) [{"날짜": "2026-12-09 15:30", "술기명": "근육주사", ...}, ...]"""
    rows = []
    if file_name not in os.listdir(DATA):
        return rows
    with open(DATA + file_name, "r", encoding=ENCODING, newline="") as f:
        data = csv.reader(f)
        for line in data:                    # line은 한 줄의 값들이 든 리스트
            if line == header or len(line) < len(header):
                continue                     # 헤더 줄과 빈 줄은 건너뛴다
            row = {}
            for i in range(len(header)):
                row[header[i]] = line[i]
            rows.append(row)
    return rows


def write_table(file_name, header, rows):
    """딕셔너리의 리스트를 CSV 파일로 저장한다. (헤더부터 통째로 다시 쓴다)"""
    with open(DATA + file_name, "w", encoding=ENCODING, newline="") as f:
        out = csv.writer(f)
        out.writerow(header)
        for row in rows:
            values = []
            for key in header:
                values.append(row[key])
            out.writerow(values)


def add_row(file_name, header, row):
    """CSV 파일 끝에 한 줄을 더하고, 그 줄이 몇 번째 줄인지(1부터) 돌려준다."""
    rows = read_table(file_name, header)
    rows.append(row)
    write_table(file_name, header, rows)
    return len(rows)


def logs_of(rows, name):
    """기록(또는 메모) 중에서 술기명이 name인 것만 골라 낸다."""
    result = []
    for row in rows:
        if row["술기명"] == name:
            result.append(row)
    return result


def load_settings():
    """설정을 {항목: 값} 딕셔너리로 읽어 온다. 저장된 적 없는 항목은 기본값을 쓴다."""
    settings = {}
    for key in DEFAULT_SETTINGS:
        settings[key] = DEFAULT_SETTINGS[key]
    for row in read_table(SETTING_FILE, SETTING_HEADER):
        if row["항목"] in settings:
            settings[row["항목"]] = row["값"]
    return settings


def save_settings(settings):
    """설정 딕셔너리를 CSV로 저장한다. 한 줄에 '항목, 값' 한 쌍."""
    rows = []
    for key in settings:
        rows.append({"항목": key, "값": settings[key]})
    write_table(SETTING_FILE, SETTING_HEADER, rows)


# =============================================================
# 4. 결과 판정, 스티커, 배지  (4장 조건문, 7장 튜플,셋,딕셔너리, 9장 random)
# =============================================================
def judge(elapsed, limit, missed_count):
    """걸린 시간(초), 제한시간(초), 실수한 단계 수로 결과를 정한다.
    제한시간 안에 끝내고 실수가 0개여야 '성공'."""
    over_time = elapsed > limit
    if not over_time and missed_count == 0:
        return "성공"
    elif over_time and missed_count > 0:
        return "시간초과+실수"
    elif over_time:
        return "시간초과"
    else:
        return "실수"


def give_sticker():
    """스티커 한 장을 뽑아 준다. 10% 확률로 희귀 스티커."""
    if random.randint(1, 10) == 1:
        return random.choice(RARE_STICKERS)
    return random.choice(STICKERS)


def earned_badges(logs):
    """연습 기록들을 보고, 얻은 배지 이름들을 셋(set)으로 돌려준다."""
    earned = set()
    if len(logs) == 0:
        return earned
    earned.add("첫 발걸음")

    skill_counts = {}       # {술기명: 연습 횟수}
    days = set()            # 연습한 날짜들 (셋이라 같은 날짜는 한 번만 들어간다)
    streak = 0              # 지금 몇 번 연속 성공 중인지
    for row in logs:
        skill_counts[row["술기명"]] = skill_counts.get(row["술기명"], 0) + 1
        days.add(row["날짜"][:10])                   # '2026-12-09 15:30' → '2026-12-09'
        if row["결과"] == "성공":
            earned.add("첫 성공")
            streak += 1
            if streak >= 3:
                earned.add("3연속 성공")
            if to_number(row["소요시간"], 0) <= to_number(row["제한시간"], 0) * 0.8:
                earned.add("스피드왕")
        else:
            streak = 0

    if max(skill_counts.values()) >= 5:
        earned.add("5회독")
    if len(skill_counts) >= 3:
        earned.add("올라운더")
    if len(days) >= 5:
        earned.add("꾸준함")
    return earned


# =============================================================
# 5. 실수 단계 분석과 기록 정리  (6장 리스트, 7장 딕셔너리, 8장 lambda)
# =============================================================
def count_missed(logs):
    """기록들에서 '몇 번 단계를 몇 번 실수했는지' 세어 딕셔너리로 돌려준다.
    예) {3: 4, 7: 1}  → 3번 단계를 4번, 7번 단계를 1번 실수"""
    counts = {}
    for row in logs:
        for number in split_numbers(row["실수단계"]):
            counts[number] = counts.get(number, 0) + 1
    return counts


def top_missed(counts, n):
    """많이 실수한 순서로 단계 번호 n개를 리스트로 돌려준다.  예) [3, 7]"""
    pairs = sorted(counts.items(), key=lambda pair: pair[1], reverse=True)
    numbers = []
    for number, count in pairs[:n]:
        numbers.append(number)
    return numbers


def log_views(logs, name):
    """술기 name의 기록들을 화면에 보여 주기 좋은 딕셔너리로 바꾼다.
    '번호'는 전체 기록에서 몇 번째 줄인지(주소에 쓴다), '회차'는 그 술기에서 몇 번째 연습인지."""
    views = []
    for i in range(len(logs)):
        row = logs[i]
        if row["술기명"] != name:
            continue
        elapsed = to_number(row["소요시간"], 0)
        limit = to_number(row["제한시간"], 0)
        views.append({
            "번호": i + 1,
            "회차": len(views) + 1,
            "날짜": row["날짜"],
            "술기명": name,
            "소요": time_text(elapsed),
            "제한": time_text(limit),
            "시간초과": elapsed > limit,
            "결과": row["결과"],                     # 빈 문자열이면 아직 기록을 다 안 쓴 회차
            "실수단계": split_numbers(row["실수단계"]),
            "메모": row["메모"],
            "스티커": row["스티커"],
        })
    return views


def log_view(logs, number):
    """전체 기록에서 number번째(1부터) 기록 하나를 화면용 딕셔너리로 돌려준다."""
    for view in log_views(logs, logs[number - 1]["술기명"]):
        if view["번호"] == number:
            return view


def split_memos(name):
    """한 술기의 메모를 '술기 전체 메모' 리스트와 '단계별 메모' 딕셔너리로 나눈다.
    결과는 (전체 메모 리스트, {단계 번호: [메모, ...]}) 튜플.
    메모마다 '번호'(전체 메모에서 몇 번째 줄인지)를 붙여서 지울 때 쓴다."""
    whole = []
    by_step = {}
    memos = read_table(MEMO_FILE, MEMO_HEADER)
    for i in range(len(memos)):
        memo = memos[i]
        if memo["술기명"] != name:
            continue
        memo["번호"] = i + 1
        if memo["단계"].isdigit() and int(memo["단계"]) > 0:
            step = int(memo["단계"])
            if step not in by_step:
                by_step[step] = []
            by_step[step].append(memo)
        else:
            whole.append(memo)
    return whole, by_step


# =============================================================
# 6. 통계와 그래프  (11~12장 pandas, matplotlib)
# =============================================================
if os.name == "nt":                                  # 윈도우면 'nt'
    plt.rc("font", family="Malgun Gothic")
else:                                                # 맥
    plt.rc("font", family="AppleGothic")


def load_frame():
    """연습 기록 CSV를 pandas 데이터프레임으로 읽는다. 파일이 없으면 빈 데이터프레임."""
    if LOG_FILE not in os.listdir(DATA):
        return pd.DataFrame(columns=LOG_HEADER)
    return pd.read_csv(DATA + LOG_FILE, encoding=ENCODING)


def skill_summary(df, name):
    """한 술기의 요약을 딕셔너리로 만든다.
    예) {"회독": 5, "성공": 2, "최근": "2026-12-09", "평균": "07:40", "최고": "06:58"}"""
    summary = {"회독": 0, "성공": 0, "최근": "", "평균": "", "최고": ""}
    one = df[df["술기명"] == name]                   # 이 술기의 기록만 고른다
    if len(one) == 0:
        return summary
    success = one[one["결과"] == "성공"]             # 그중 성공한 회차만 고른다
    summary["회독"] = len(one)
    summary["성공"] = len(success)
    summary["최근"] = one["날짜"].max()[:10]
    summary["평균"] = time_text(one["소요시간"].mean())
    if len(success) > 0:
        summary["최고"] = time_text(success["소요시간"].min())
    return summary


def draw_time_chart(df, name):
    """회차별 소요시간 꺾은선 그래프를 그림 파일로 저장한다. (제한시간은 빨간 점선)"""
    one = df[df["술기명"] == name]
    rounds = list(range(1, len(one) + 1))            # 회차: 1, 2, 3, ...
    plt.figure(figsize=(6, 3.6))
    plt.plot(rounds, one["소요시간"] / 60, marker="o", label="소요시간")
    plt.plot(rounds, one["제한시간"] / 60, "r--", label="제한시간")
    plt.title("회차별 소요시간 (분)")
    plt.xticks(rounds)
    plt.legend()
    plt.savefig(CHART_TIME)                          # 창에 띄우는 plt.show() 대신 그림 파일로 저장
    plt.close()


def draw_missed_chart(counts):
    """단계별 실수 횟수 막대그래프를 그림 파일로 저장한다."""
    labels = []
    values = []
    for step in sorted(counts):                      # 단계 번호 순서로
        labels.append(str(step) + "번")
        values.append(counts[step])
    plt.figure(figsize=(6, 3.6))
    plt.bar(labels, values, color="salmon")
    plt.title("단계별 실수 횟수")
    plt.yticks(range(0, max(values) + 1))            # 세로 눈금을 0, 1, 2, ... 정수로
    plt.savefig(CHART_MISSED)
    plt.close()


# =============================================================
# 7. 화면 연결 (Flask)
#
# @app.route("/주소") 바로 아래 함수가 그 주소 담당
#   - 화면을 보여 주는 함수: 위의 함수들로 값을 준비해서 render_template("화면.html", 값들)로 돌려준다
#   - 저장하는 함수(methods=["POST"]): 화면의 폼에서 버튼을 누르면 온다.
#     request.form에서 입력값을 꺼내 저장한 뒤 redirect로 다음 화면 주소로 보낸다
# =============================================================
app = Flask(__name__)
TABS = ["script", "logs", "memos", "stats"]          # 술기 화면의 탭 이름들


@app.context_processor
def common_values():
    """모든 화면에 공통으로 넘겨 주는 값: 설정, 지금까지 모은 스티커 수"""
    count = 0
    for row in read_table(LOG_FILE, LOG_HEADER):
        if row["스티커"] != "":
            count += 1
    return {"settings": load_settings(), "sticker_count": count}


# ---------- 홈 · 술기 화면 ----------
@app.route("/")
def home():
    """홈: 내 술기 목록 (회독 수, 성공 횟수, 최근 연습일, 자주 실수하는 단계)"""
    logs = read_table(LOG_FILE, LOG_HEADER)
    df = load_frame()
    cards = []
    for script in load_scripts():
        name = script["술기명"]
        card = skill_summary(df, name)
        card["이름"] = name
        card["제한시간"] = minute_text(script["제한시간"])
        card["단계수"] = len(script["단계"])
        card["자주실수"] = top_missed(count_missed(logs_of(logs, name)), 3)
        cards.append(card)
    return render_template("home.html", cards=cards)


@app.route("/skill/<skill>")
def skill_page(skill):
    """술기 하나: 대본 / 지난 회차 / 메모 / 통계 탭.  주소 끝의 ?tab=logs 로 탭을 고른다."""
    script = find_script(skill)
    if script is None:
        return redirect(url_for("home"))
    tab = request.args.get("tab", "script")
    if tab not in TABS:
        tab = "script"

    logs = read_table(LOG_FILE, LOG_HEADER)
    views = log_views(logs, skill)
    views.reverse()                                  # 최근 회차가 위로 오게
    counts = count_missed(logs_of(logs, skill))      # {단계 번호: 실수 횟수}
    df = load_frame()
    if tab == "stats" and len(views) > 0:            # 통계 탭을 열 때마다 그래프를 다시 그린다
        draw_time_chart(df, skill)
        if len(counts) > 0:
            draw_missed_chart(counts)
    whole_memos, step_memos = split_memos(skill)
    return render_template(
        "skill.html", script=script, tab=tab, logs=views,
        limit_text=minute_text(script["제한시간"]),
        summary=skill_summary(df, skill), missed=counts,
        whole_memos=whole_memos, step_memos=step_memos,
        memo_step=request.args.get("step", "0"),     # 메모 칸에 미리 골라 둘 단계
        stamp=int(time.time()))                      # 그림 주소 뒤에 붙여서 새 그래프를 받아 오게 한다


# ---------- 연습: 준비 → 연습 중 → (연습 끝) → 회차 기록 → 결과 ----------
@app.route("/practice/<skill>")
def practice_ready(skill):
    """연습 준비: 준비물 체크"""
    script = find_script(skill)
    if script is None:
        return redirect(url_for("home"))
    return render_template("practice.html", script=script,
                           limit_text=minute_text(script["제한시간"]))


@app.route("/practice/<skill>/run")
def practice_run(skill):
    """연습 중: 큰 글씨 대본 + 타이머.  시간은 화면의 타이머(static/timer.js)가 잰다."""
    script = find_script(skill)
    if script is None:
        return redirect(url_for("home"))
    logs = read_table(LOG_FILE, LOG_HEADER)
    whole_memos, step_memos = split_memos(skill)
    return render_template(
        "run.html", script=script,
        limit_sec=int(script["제한시간"] * 60),
        limit_text=time_text(script["제한시간"] * 60),
        missed=count_missed(logs_of(logs, skill)), step_memos=step_memos)


@app.route("/practice/<skill>/finish", methods=["POST"])
def practice_finish(skill):
    """'연습 끝'을 누르면 온다. 회차를 CSV에 한 줄 더한 뒤 회차 기록 화면으로 보낸다."""
    script = find_script(skill)
    if script is None:
        return redirect(url_for("home"))
    elapsed = to_number(request.form.get("elapsed", "0"), 0)    # 타이머가 잰 소요시간(초)
    if elapsed <= 0:                                 # '시작'을 누르지 않았으면 기록하지 않는다
        return redirect(url_for("practice_run", skill=skill))
    row = {"날짜": now_text(), "술기명": skill, "소요시간": str(int(elapsed)),
           "제한시간": str(int(script["제한시간"] * 60)),
           "결과": "", "실수단계": "", "메모": "", "스티커": ""}   # 결과는 실수 단계를 적은 뒤에 정한다
    number = add_row(LOG_FILE, LOG_HEADER, row)
    return redirect(url_for("review_page", number=number))


@app.route("/review/<int:number>")
def review_page(number):
    """회차 기록 / 다시 보기: 실수한 단계를 체크하고 메모를 적는다. number = 기록 번호"""
    logs = read_table(LOG_FILE, LOG_HEADER)
    if number < 1 or number > len(logs):
        return redirect(url_for("home"))
    row = logs[number - 1]
    steps = []                                       # 대본이 지워진 기록이면 단계 없이 보여 준다
    script = find_script(row["술기명"])
    if script is not None:
        steps = script["단계"]
    return render_template("review.html", log=log_view(logs, number), steps=steps,
                           is_new=row["결과"] == "")


@app.route("/review/<int:number>", methods=["POST"])
def review_save(number):
    """실수 단계와 메모를 저장한다: 결과 판정 → 스티커 → CSV 고치기"""
    logs = read_table(LOG_FILE, LOG_HEADER)
    if number < 1 or number > len(logs):
        return redirect(url_for("home"))
    row = logs[number - 1]

    numbers = set()                                  # 셋에 넣어서 중복을 없앤다
    for value in request.form.getlist("missed"):     # 체크한 단계 번호들
        if value.isdigit():
            numbers.add(int(value))
    missed = sorted(numbers)

    was_new = row["결과"] == ""                      # 처음 적는 회차인지
    result = judge(to_number(row["소요시간"], 0), to_number(row["제한시간"], 0), len(missed))
    if result != "성공":
        row["스티커"] = ""                           # 성공이 아니면 스티커가 없다
    elif row["스티커"] == "":
        row["스티커"] = give_sticker()               # 성공이면 스티커를 한 장 뽑는다
    row["결과"] = result
    row["실수단계"] = join_numbers(missed)
    row["메모"] = request.form.get("memo", "").strip()
    write_table(LOG_FILE, LOG_HEADER, logs)

    if was_new:
        return redirect(url_for("result_page", number=number))
    return redirect(url_for("review_page", number=number))


@app.route("/result/<int:number>")
def result_page(number):
    """결과: 성공이면 스티커, 아니면 응원 문구. 이번 회차로 새로 얻은 배지도 보여 준다."""
    logs = read_table(LOG_FILE, LOG_HEADER)
    if number < 1 or number > len(logs):
        return redirect(url_for("home"))
    # (이 회차까지의 기록으로 얻은 배지) - (이 회차 전까지 얻은 배지) = 셋의 차집합
    new_names = earned_badges(logs[:number]) - earned_badges(logs[:number - 1])
    new_badges = []
    for name, emoji, how in BADGES:
        if name in new_names:
            new_badges.append({"이름": name, "이모지": emoji, "설명": how})
    return render_template("result.html", log=log_view(logs, number),
                           message=random.choice(CHEERS), new_badges=new_badges)


@app.route("/log/<int:number>/delete", methods=["POST"])
def log_delete(number):
    """기록 한 회차를 지운다."""
    logs = read_table(LOG_FILE, LOG_HEADER)
    if number < 1 or number > len(logs):
        return redirect(url_for("home"))
    row = logs.pop(number - 1)
    write_table(LOG_FILE, LOG_HEADER, logs)
    return redirect(url_for("skill_page", skill=row["술기명"], tab="logs"))


# ---------- 메모 ----------
@app.route("/memo/add", methods=["POST"])
def memo_add():
    """메모를 추가한다. 단계가 0이면 술기 전체 메모, 숫자면 그 단계의 메모."""
    skill = request.form.get("skill", "")
    step = request.form.get("step", "0")
    content = request.form.get("content", "").strip()
    if not step.isdigit():
        step = "0"
    if content != "":
        add_row(MEMO_FILE, MEMO_HEADER,
                {"날짜": now_text(), "술기명": skill, "단계": step, "내용": content})
    return redirect(url_for("skill_page", skill=skill, tab="memos"))


@app.route("/memo/<int:number>/delete", methods=["POST"])
def memo_delete(number):
    """메모 하나를 지운다. number = 메모 번호"""
    memos = read_table(MEMO_FILE, MEMO_HEADER)
    if 1 <= number <= len(memos):
        memos.pop(number - 1)
        write_table(MEMO_FILE, MEMO_HEADER, memos)
    return redirect(url_for("skill_page", skill=request.form.get("skill", ""), tab="memos"))


# ---------- 대본 편집 · 인쇄 ----------
def edit_values(script, old_name):
    """대본 편집 화면의 입력 칸에 채울 값들을 딕셔너리로 만든다."""
    steps = []
    for step in script["단계"]:
        steps.append(step["내용"])
    if len(steps) == 0:
        steps.append("")                             # 새 대본이면 빈 칸 하나로 시작
    return {"old_name": old_name, "name": script["술기명"],
            "limit": minute_text(script["제한시간"]),
            "supplies": "\n".join(script["준비물"]), "steps": steps}


@app.route("/edit")
def edit_new():
    """새 대본 만들기"""
    return render_template("edit.html", values=edit_values(parse_script([]), ""),
                           log_count=0, message="")


@app.route("/edit/<skill>")
def edit_page(skill):
    """대본 편집"""
    script = find_script(skill)
    if script is None:
        return redirect(url_for("home"))
    logs = read_table(LOG_FILE, LOG_HEADER)
    return render_template("edit.html", values=edit_values(script, skill),
                           log_count=len(logs_of(logs, skill)), message="")


@app.route("/edit/paste", methods=["POST"])
def edit_paste():
    """붙여 넣은 대본 글을 해석해서 편집 칸에 채워 보여 준다. (아직 저장은 안 한다)"""
    old_name = request.form.get("old_name", "")
    script = parse_script(request.form.get("text", "").split("\n"))
    if script["술기명"] == "":
        script["술기명"] = old_name
    message = "붙여 넣은 글을 칸에 나눠 담았어요. 내용을 확인하고 '저장'을 눌러 주세요."
    if len(script["단계"]) == 0:
        message = "번호가 붙은 단계를 찾지 못했어요. '1. 손위생을 한다.'처럼 번호를 붙여 주세요."
    logs = read_table(LOG_FILE, LOG_HEADER)
    return render_template("edit.html", values=edit_values(script, old_name),
                           log_count=len(logs_of(logs, old_name)), message=message)


@app.route("/edit/save", methods=["POST"])
def edit_save():
    """편집 화면에서 적은 내용을 대본 txt 파일로 저장한다."""
    old_name = request.form.get("old_name", "")
    name = safe_name(request.form.get("name", ""))
    limit = to_number(request.form.get("limit", ""), 0)
    supplies = []
    for line in request.form.get("supplies", "").split("\n"):
        add_supplies(supplies, line)
    steps = clean_steps(request.form.getlist("step"))     # 단계 칸들이 리스트로 온다
    logs = read_table(LOG_FILE, LOG_HEADER)

    # 잘못된 곳이 있으면 안내 문구와 함께 편집 화면을 다시 보여 준다 (적은 내용은 그대로 둔다)
    message = ""
    if name == "":
        message = "술기 이름을 적어 주세요."
    elif limit <= 0:
        message = "제한시간은 0보다 큰 숫자로 적어 주세요."
    elif len(steps) == 0:
        message = "대본 단계를 하나 이상 적어 주세요."
    elif name != old_name and find_script(name) is not None:
        message = "같은 이름의 대본이 이미 있어요."
    if message != "":
        values = {"old_name": old_name, "name": request.form.get("name", ""),
                  "limit": request.form.get("limit", ""),
                  "supplies": request.form.get("supplies", ""),
                  "steps": request.form.getlist("step")}
        if len(values["steps"]) == 0:
            values["steps"] = [""]
        return render_template("edit.html", values=values, message=message,
                               log_count=len(logs_of(logs, old_name)))

    file_name = SCRIPT_HEAD + name + ".txt"
    old = find_script(old_name)
    if old is not None and name == old_name:
        file_name = old["파일"]                      # 이름이 그대로면 같은 파일에 덮어쓴다
    elif old is not None:
        # 이름을 바꿨으면 예전 파일을 지우고, 기록·메모에 적힌 술기명도 새 이름으로 바꾼다
        os.remove(DATA + old["파일"])
        for row in logs:
            if row["술기명"] == old_name:
                row["술기명"] = name
        if len(logs) > 0:
            write_table(LOG_FILE, LOG_HEADER, logs)
        memos = read_table(MEMO_FILE, MEMO_HEADER)
        for memo in memos:
            if memo["술기명"] == old_name:
                memo["술기명"] = name
        if len(memos) > 0:
            write_table(MEMO_FILE, MEMO_HEADER, memos)
    save_script({"파일": file_name, "술기명": name, "제한시간": limit,
                 "준비물": supplies, "단계": steps})
    return redirect(url_for("skill_page", skill=name))


@app.route("/script/<skill>/delete", methods=["POST"])
def script_delete(skill):
    """대본 파일을 지운다. (연습 기록과 스티커는 남겨 둔다)"""
    script = find_script(skill)
    if script is not None:
        os.remove(DATA + script["파일"])
    return redirect(url_for("home"))


@app.route("/print/<skill>")
def print_page(skill):
    """인쇄용 화면. 무엇을 넣을지는 주소의 ?supplies=1&memos=1&check=1&size=13 으로 받는다."""
    script = find_script(skill)
    if script is None:
        return redirect(url_for("home"))
    options = {"supplies": True, "memos": False, "check": False, "size": "13"}
    if "chosen" in request.args:                     # 옵션을 고른 경우
        options["supplies"] = "supplies" in request.args
        options["memos"] = "memos" in request.args
        options["check"] = "check" in request.args
        if request.args.get("size") in ["11", "13", "16"]:
            options["size"] = request.args.get("size")
    whole_memos, step_memos = split_memos(skill)
    return render_template("print.html", script=script, options=options,
                           limit_text=minute_text(script["제한시간"]),
                           whole_memos=whole_memos, step_memos=step_memos)


# ---------- 스티커판 · 설정 ----------
@app.route("/stickers")
def stickers_page():
    """스티커판: 모은 스티커와 배지"""
    logs = read_table(LOG_FILE, LOG_HEADER)
    sticker_rows = []
    for row in logs:
        if row["스티커"] != "":
            sticker_rows.append({"스티커": row["스티커"], "날짜": row["날짜"][:10],
                                 "술기명": row["술기명"]})
    sticker_rows.reverse()                           # 최근에 받은 스티커가 앞에 오게
    earned = earned_badges(logs)                     # 얻은 배지 이름들 (셋)
    badges = []
    for name, emoji, how in BADGES:
        badges.append({"이름": name, "이모지": emoji, "설명": how, "얻음": name in earned})
    return render_template("stickers.html", sticker_rows=sticker_rows, badges=badges,
                           earned_count=len(earned))


@app.route("/settings")
def settings_page():
    """설정: 테마, 폰트, 대본 글자 크기, 기계 음성 빠르기"""
    return render_template("settings.html", themes=THEMES, fonts=FONTS,
                           sizes=SIZES, speeds=SPEEDS)


@app.route("/settings", methods=["POST"])
def settings_save():
    """설정을 저장한다. 고를 수 있는 값인지 확인하고 settings.csv에 쓴다."""
    settings = load_settings()
    for key in SETTING_CHOICES:
        value = request.form.get(key, "")
        for choice, label in SETTING_CHOICES[key]:
            if value == choice:
                settings[key] = value
    save_settings(settings)
    return redirect(url_for("settings_page"))


# ---------- 프로그램 시작 ----------
if __name__ == "__main__":      # 이 파일을 직접 실행했을 때만 서버를 켠다
    # 맥은 5000번을 에어플레이가 쓰고 있어서 5050번을 쓴다
    # debug=True: 파일을 고쳐서 저장하면 서버가 저절로 다시 켜진다
    app.run(host="127.0.0.1", port=5050, debug=True)
