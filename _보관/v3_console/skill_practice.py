# =============================================================
# 나만의 술기 연습 프로그램  (skill_practice.py)
#
# 핵심기본간호술 실습시험을 혼자 준비할 때 쓰는 연습 기록 프로그램.
#   대본 txt 읽기 → 준비물 확인 → 시간을 재며 연습 → 실수한 단계 기록
#   → 성공/실패 판정 → CSV 파일에 저장 → 자주 실수하는 단계 분석·그래프
#
# 실행:  이 파일이 있는 폴더에서   python skill_practice.py
# 이 파일 하나만 있으면 된다. 실행하면 같은 폴더에 아래 파일이 저절로 만들어진다.
#   script_술기이름.txt   대본 (처음 실행할 때 예시 3개가 만들어진다)
#   practice_log.csv      회차별 연습 기록
#   memos.csv             메모
#
# 쓰인 수업 내용
#   3장 입출력 / 4장 조건문·반복문 / 5장 문자열 / 6장 리스트 / 7장 튜플·셋·딕셔너리
#   8장 함수 / 9장 모듈(random, time, os) / 10장 파일·CSV / 11~12장 pandas·matplotlib
# =============================================================
import os        # os.listdir(".") : 지금 폴더에 있는 파일 이름들을 리스트로 준다
import csv
import time      # time.time() : 지금 시각(초).  두 번 재서 빼면 걸린 시간이 된다
import random
import pandas as pd
import matplotlib.pyplot as plt

# ---------- 파일 이름과 CSV 첫 줄(헤더) ----------
SCRIPT_HEAD = "script_"              # 대본 파일 이름은 'script_술기이름.txt'
LOG_FILE = "practice_log.csv"        # 연습 기록
MEMO_FILE = "memos.csv"              # 메모
LOG_HEADER = ["날짜", "술기명", "소요시간", "제한시간", "결과", "실수단계", "메모", "스티커"]
MEMO_HEADER = ["날짜", "술기명", "단계", "내용"]
ENCODING = "utf-8-sig"               # 엑셀로 열어도 한글이 깨지지 않는 인코딩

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

# ---------- 예시 대본 (대본 파일이 하나도 없을 때 txt 파일로 만들어 준다) ----------
# 프로그램 사용법을 보여 주기 위한 예시이므로, 학교에서 받은 대본으로 바꿔서 쓴다.
EXAMPLES = {
    "근육주사": """술기명: 근육주사
제한시간: 8

[준비물]
- 투약 카드(처방 확인용)
- 처방 약물(앰플)
- 주사기(3mL), 주사 바늘
- 알코올 솜, 마른 솜
- 일회용 장갑
- 손상성 폐기물 용기

[대본]
1. 손위생을 한다.
2. 투약 카드와 처방을 대조하여 확인한다.
3. 앰플 목을 알코올 솜으로 닦고 마른 솜으로 감싸 꺾는다.
4. 처방된 용량의 약물을 주사기에 정확히 준비한다.
5. 주사 바늘을 교체하고 주사기 안의 공기를 뺀다.
6. 대상자에게 자신을 소개하고 대상자를 확인한다.
"안녕하세요, 성함과 생년월일을 말씀해 주시겠어요?"
7. 약물 알레르기 여부를 확인하고 투약 목적과 방법을 설명한다.
8. 커튼을 치고 주사 부위가 잘 드러나도록 자세를 취하게 한다.
9. 손위생 후 일회용 장갑을 착용한다.
10. 해부학적 지표를 확인하여 주사 부위를 정한다.
11. 알코올 솜으로 주사 부위를 안쪽에서 바깥쪽으로 원을 그리며 닦고 말린다.
12. 피부를 팽팽하게 펴고 90도 각도로 빠르게 바늘을 삽입한다.
13. 학교 지침에 따라 혈액 역류 여부를 확인한다.
14. 약물을 천천히 주입한다.
15. 바늘을 빠르게 빼고 마른 솜으로 가볍게 누른다. (문지르지 않는다)
16. 바늘 뚜껑을 다시 씌우지 않고 손상성 폐기물 용기에 버린다.
17. 장갑을 벗고 손위생을 한다.
18. 대상자를 편안하게 해 주고 이상 반응을 관찰한다.
"주사 맞은 곳이 불편하시면 바로 말씀해 주세요."
19. 투약 내용을 기록한다.
""",
    "피하주사(인슐린)": """술기명: 피하주사(인슐린)
제한시간: 8

[준비물]
- 투약 카드(처방 확인용)
- 인슐린 바이알
- 인슐린 주사기
- 알코올 솜, 마른 솜
- 일회용 장갑
- 손상성 폐기물 용기

[대본]
1. 손위생을 한다.
2. 투약 카드와 처방을 대조하여 확인한다.
3. 바이알 고무마개를 알코올 솜으로 닦는다.
4. 처방 용량만큼 공기를 바이알에 넣고 약물을 뽑는다.
5. 기포를 없애고 용량을 다시 확인한다.
6. 대상자에게 자신을 소개하고 대상자를 확인한다.
"안녕하세요, 성함과 생년월일을 말씀해 주시겠어요?"
7. 투약 목적과 방법을 설명하고 혈당 수치를 확인한다.
8. 커튼을 치고 주사 부위(복부, 상완 뒤쪽 등)를 노출한다.
9. 일회용 장갑을 착용한다.
10. 알코올 솜으로 주사 부위를 닦고 말린다.
11. 피부를 살짝 집어 올리고 45~90도 각도로 바늘을 삽입한다.
12. 약물을 천천히 주입한다.
13. 바늘을 빼고 마른 솜으로 가볍게 누른다. (문지르지 않는다)
14. 사용한 주사기를 손상성 폐기물 용기에 버린다.
15. 장갑을 벗고 손위생을 한다.
16. 저혈당 증상을 설명하고 관찰한다.
"식은땀이 나거나 어지러우시면 바로 말씀해 주세요."
17. 투약 내용과 주사 부위를 기록한다.
""",
    "활력징후 측정": """술기명: 활력징후 측정
제한시간: 10

[준비물]
- 고막 체온계와 프로브 커버
- 혈압계(아네로이드)와 커프
- 청진기
- 초침이 있는 시계
- 알코올 솜
- 기록지, 펜

[대본]
1. 손위생을 한다.
2. 필요한 물품을 준비한다.
3. 대상자에게 다가가 자신을 소개한다.
"안녕하세요, 오늘 담당 간호학생 ○○○입니다."
4. 대상자를 확인한다.
"성함과 생년월일을 말씀해 주시겠어요?"
5. 측정 목적과 방법을 설명한다.
"지금부터 체온, 맥박, 호흡, 혈압을 측정하겠습니다."
6. 커튼을 쳐서 사생활을 보호한다.
7. 프로브 커버를 씌우고 귓바퀴를 후상방으로 당긴 뒤 고막 체온을 측정한다.
8. 요골맥박을 1분간 측정하며 리듬과 강도를 확인한다.
9. 맥박을 재는 자세를 유지한 채 호흡을 1분간 측정한다.
10. 팔을 심장 높이에 두고 커프를 상완동맥 위 2~3cm에 감는다.
11. 요골맥박이 사라지는 지점으로 예상 수축기압을 확인한다.
12. 청진기를 상완동맥 위에 대고, 예상 수축기압보다 30mmHg 높게 가압한다.
13. 초당 2~3mmHg 속도로 천천히 감압하며 수축기압과 이완기압을 확인한다.
14. 커프를 풀고 대상자가 편안한 자세를 취하도록 돕는다.
15. 측정 결과를 대상자에게 알려 준다.
16. 사용한 물품을 알코올 솜으로 닦고 정리한다.
17. 손위생을 한다.
18. 측정 결과를 기록한다.
""",
}


# =============================================================
# 1. 작은 도구 함수들 (입력 받기, 글자·숫자 바꾸기)
# =============================================================
def headline(text):
    """화면 제목을 줄 사이에 넣어 출력한다."""
    print()
    print("=" * 56)
    print(" " + text)
    print("=" * 56)


def ask_number(message, low, high):
    """low~high 사이의 정수를 입력받아 돌려준다. 잘못 입력하면 다시 묻는다."""
    while True:
        text = input(message).strip()
        if text.isdigit() and low <= int(text) <= high:
            return int(text)
        print(f"  {low}~{high} 사이의 숫자로 입력해 주세요.")


def ask_numbers(message, highest):
    """'3, 7 12'처럼 적은 번호들을 [3, 7, 12] 리스트로 돌려준다.
    숫자가 아닌 것, 1~highest를 벗어난 것, 두 번 적은 것은 뺀다."""
    numbers = []
    for part in input(message).replace(",", " ").split():
        if part.isdigit() and 1 <= int(part) <= highest and int(part) not in numbers:
            numbers.append(int(part))
    numbers.sort()
    return numbers


def join_numbers(numbers, mark):
    """[3, 7] → '3;7' (mark가 ';'일 때).  숫자 리스트를 글자 하나로 이어 붙인다."""
    texts = []
    for n in numbers:
        texts.append(str(n))
    return mark.join(texts)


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


# =============================================================
# 2. 대본 txt 파일 읽기·쓰기  (5장 문자열, 10장 파일)
# =============================================================
def script_files():
    """지금 폴더에서 'script_○○.txt' 파일 이름만 골라 리스트로 돌려준다."""
    names = []
    for file_name in os.listdir("."):
        if file_name.startswith(SCRIPT_HEAD) and file_name.endswith(".txt"):
            names.append(file_name)
    names.sort()
    return names


def make_examples():
    """대본 파일이 하나도 없으면 예시 대본을 txt 파일로 만든다."""
    if len(script_files()) > 0:
        return
    for name in EXAMPLES:
        with open(SCRIPT_HEAD + name + ".txt", "w", encoding=ENCODING) as f:
            f.write(EXAMPLES[name])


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


def read_script(file_name):
    """대본 txt 파일을 읽어 딕셔너리로 돌려준다.
    예) {"파일": "script_근육주사.txt", "술기명": "근육주사", "제한시간": 8.0,
         "준비물": ["투약 카드", ...], "단계": ["손위생을 한다.", ...]}"""
    script = {"파일": file_name, "술기명": file_name[len(SCRIPT_HEAD):-4],
              "제한시간": 10.0, "준비물": [], "단계": []}
    with open(file_name, "r", encoding=ENCODING) as f:
        lines = f.readlines()

    section = "대본"                     # 지금 읽는 줄이 속한 부분
    for line in lines:
        line = line.strip()
        if line == "" or line.startswith("#"):       # 빈 줄과 '#' 메모 줄은 건너뛴다
            continue
        if line.startswith("술기명:"):
            script["술기명"] = line[4:].strip()
        elif line.startswith("제한시간:"):
            script["제한시간"] = to_number(line[5:], 10.0)
        elif line == "[준비물]":
            section = "준비물"
        elif line == "[대본]":
            section = "대본"
        elif section == "준비물":
            script["준비물"].append(line.strip("-• "))   # 앞의 글머리 기호를 떼어 낸다
        else:
            number, content = split_number(line)
            if number > 0 or len(script["단계"]) == 0:
                script["단계"].append(content)
            else:
                script["단계"][-1] += "\n" + line        # 번호 없는 줄(대사)은 앞 단계에 붙인다
    if script["제한시간"] <= 0:
        script["제한시간"] = 10.0
    return script


def save_script(script):
    """대본 딕셔너리를 txt 파일로 저장한다. 단계 번호는 1번부터 다시 매긴다."""
    lines = ["술기명: " + script["술기명"],
             "제한시간: " + minute_text(script["제한시간"]), "", "[준비물]"]
    for item in script["준비물"]:
        lines.append("- " + item)
    lines.append("")
    lines.append("[대본]")
    for i in range(len(script["단계"])):
        lines.append(str(i + 1) + ". " + script["단계"][i])
    with open(script["파일"], "w", encoding=ENCODING) as f:
        f.write("\n".join(lines) + "\n")


def load_scripts():
    """폴더에 있는 대본을 모두 읽어 리스트로 돌려준다."""
    scripts = []
    for file_name in script_files():
        scripts.append(read_script(file_name))
    return scripts


def print_steps(script, counts):
    """대본 단계를 번호와 함께 출력한다.
    counts는 {단계번호: 실수 횟수}.  실수한 적 있는 단계에는 횟수를, 2번 이상이면 ★도 붙인다."""
    print("[대본]")
    for i in range(len(script["단계"])):
        number = i + 1
        lines = script["단계"][i].split("\n")
        mark = "  "
        if counts.get(number, 0) >= 2:
            mark = "★ "
        text = f"{mark}{number:>2}. {lines[0]}"
        if counts.get(number, 0) > 0:
            text += f"   ← {counts[number]}번 실수"
        print(text)
        for extra in lines[1:]:              # 대사 줄은 들여 써서 보여 준다
            print("        " + extra)


# =============================================================
# 3. CSV 파일 읽기·쓰기  (10장 csv 모듈)
# =============================================================
def read_table(file_name, header):
    """CSV 파일을 읽어 '딕셔너리의 리스트'로 돌려준다. 파일이 없으면 빈 리스트.
    예) [{"날짜": "2026-12-09 15:30", "술기명": "근육주사", ...}, ...]"""
    rows = []
    if file_name not in os.listdir("."):
        return rows
    with open(file_name, "r", encoding=ENCODING, newline="") as f:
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
    with open(file_name, "w", encoding=ENCODING, newline="") as f:
        out = csv.writer(f)
        out.writerow(header)
        for row in rows:
            values = []
            for key in header:
                values.append(row[key])
            out.writerow(values)


def add_row(file_name, header, row):
    """CSV 파일 끝에 한 줄을 더한다."""
    rows = read_table(file_name, header)
    rows.append(row)
    write_table(file_name, header, rows)


def logs_of(logs, name):
    """연습 기록 중에서 술기명이 name인 것만 골라 낸다."""
    result = []
    for row in logs:
        if row["술기명"] == name:
            result.append(row)
    return result


# =============================================================
# 4. 판정, 스티커, 배지, 실수 단계 세기  (4장 조건문, 7장 셋·딕셔너리)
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


def give_sticker(result):
    """성공했으면 스티커 한 장을 뽑아 준다. 10% 확률로 희귀 스티커. (실패면 빈 문자열)"""
    if result != "성공":
        return ""
    if random.randint(1, 10) == 1:
        return random.choice(RARE_STICKERS)
    return random.choice(STICKERS)


def count_missed(logs):
    """기록들에서 '몇 번 단계를 몇 번 실수했는지' 세어 딕셔너리로 돌려준다.
    예) {3: 4, 7: 1}  → 3번 단계를 4번, 7번 단계를 1번 실수"""
    counts = {}
    for row in logs:
        for part in row["실수단계"].split(";"):      # '3;7' → ['3', '7']
            if part.isdigit():
                counts[int(part)] = counts.get(int(part), 0) + 1
    return counts


def top_missed(counts, n):
    """많이 실수한 순서로 n개를 [(단계, 횟수), ...] 리스트로 돌려준다."""
    pairs = sorted(counts.items(), key=lambda pair: pair[1], reverse=True)
    return pairs[:n]


def earned_badges(logs):
    """연습 기록 전체를 보고, 얻은 배지 이름들을 셋(set)으로 돌려준다."""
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
# 5. 메뉴별 기능
# =============================================================
def choose_script():
    """대본 목록을 보여 주고, 고른 대본(딕셔너리)을 돌려준다. 0을 고르면 None."""
    scripts = load_scripts()
    logs = read_table(LOG_FILE, LOG_HEADER)
    print()
    for i in range(len(scripts)):
        count = len(logs_of(logs, scripts[i]["술기명"]))
        print(f"  {i + 1}. {scripts[i]['술기명']}  "
              f"(제한시간 {minute_text(scripts[i]['제한시간'])}분, {count}회독)")
    print("  0. 뒤로")
    number = ask_number("술기 번호: ", 0, len(scripts))
    if number == 0:
        return None
    return scripts[number - 1]


def practice(script):
    """연습하기: 준비물 확인 → 시간 재기 → 실수한 단계 입력 → 판정 → 저장"""
    name = script["술기명"]
    limit = script["제한시간"] * 60                      # 분 → 초
    logs = read_table(LOG_FILE, LOG_HEADER)
    counts = count_missed(logs_of(logs, name))
    old_badges = earned_badges(logs)
    headline(f"{name} 연습  (제한시간 {minute_text(script['제한시간'])}분, "
             f"{len(logs_of(logs, name)) + 1}회차)")

    # 1) 준비물 확인
    supplies = script["준비물"]
    if len(supplies) > 0:
        print("[준비물] 다 챙겼는지 확인하세요.")
        for i in range(len(supplies)):
            print(f"  {i + 1}. {supplies[i]}")
        missing = ask_numbers("빠진 준비물 번호 (다 있으면 Enter): ", len(supplies))
        for number in missing:
            print("  ⚠ 아직 없는 준비물:", supplies[number - 1])
        if len(missing) > 0:
            input("준비물을 챙긴 뒤 Enter를 누르세요. ")

    # 2) 대본을 보면서 할지, 외워서 할지
    look = input("대본을 보면서 할까요? (Enter: 보면서 / n: 외워서): ").strip().lower()
    if look != "n":
        print_steps(script, counts)

    # 3) 시간 재기: 시작할 때와 끝날 때의 시각을 재서 뺀다
    input("\n준비되면 Enter를 누르세요. 타이머가 시작돼요. ")
    start = time.time()
    input("⏱ 시작! 술기를 끝내면 Enter를 누르세요. ")
    elapsed = int(time.time() - start)
    print(f"\n소요시간 {time_text(elapsed)} / 제한시간 {time_text(limit)}", end="  ")
    if elapsed <= limit:
        print(f"→ {time_text(limit - elapsed)} 남기고 끝냈어요.")
    else:
        print(f"→ {time_text(elapsed - limit)} 넘겼어요.")

    # 4) 실수한 단계와 메모 입력
    if look == "n":
        print_steps(script, counts)                      # 외워서 했으면 이제 대본을 보며 확인
    missed = ask_numbers("실수하거나 빠트린 단계 번호 (예: 3, 7 / 없으면 Enter): ",
                         len(script["단계"]))
    memo = input("이번 회차 메모 (없으면 Enter): ").strip()

    # 5) 판정하고 CSV에 저장
    result = judge(elapsed, limit, len(missed))
    sticker = give_sticker(result)
    row = {"날짜": now_text(), "술기명": name, "소요시간": str(elapsed),
           "제한시간": str(int(limit)), "결과": result,
           "실수단계": join_numbers(missed, ";"), "메모": memo, "스티커": sticker}
    add_row(LOG_FILE, LOG_HEADER, row)

    # 6) 결과 보여 주기
    print("-" * 56)
    if result == "성공":
        print(f" 결과: 성공!  스티커 {sticker} 를 받았어요.")
    else:
        print(f" 결과: {result}")
        for number in missed:
            print(f"   {number}번: {script['단계'][number - 1]}")
        print(" " + random.choice(CHEERS))
    new_badges = earned_badges(logs + [row]) - old_badges      # 셋의 차집합 = 이번에 새로 얻은 배지
    for badge_name, icon, how in BADGES:
        if badge_name in new_badges:
            print(f" 새 배지 {icon} {badge_name} ({how})")
    print("-" * 56)


def view_script(script):
    """대본 보기: 준비물, 단계(실수 횟수 표시), 메모를 보여 주고 메모를 쓰거나 지운다."""
    name = script["술기명"]
    while True:
        counts = count_missed(logs_of(read_table(LOG_FILE, LOG_HEADER), name))
        memos = read_table(MEMO_FILE, MEMO_HEADER)
        headline(f"{name}  (제한시간 {minute_text(script['제한시간'])}분)")
        print("[준비물]")
        for item in script["준비물"]:
            print("  - " + item)
        print_steps(script, counts)

        print("[메모]")
        mine = []           # 이 술기의 메모가 전체 메모 리스트에서 몇 번째인지 모아 둔다
        for i in range(len(memos)):
            if memos[i]["술기명"] == name:
                mine.append(i)
                where = "전체"
                if memos[i]["단계"] != "0":
                    where = memos[i]["단계"] + "번 단계"
                print(f"  {len(mine)}. [{where}] {memos[i]['내용']}  ({memos[i]['날짜'][:10]})")
        if len(mine) == 0:
            print("  (아직 메모가 없어요)")

        choice = ask_number("\n1. 메모 쓰기   2. 메모 지우기   0. 뒤로 : ", 0, 2)
        if choice == 0:
            break
        elif choice == 1:
            step = ask_number("몇 번 단계의 메모인가요? (술기 전체 메모는 0): ",
                              0, len(script["단계"]))
            content = input("메모 내용: ").strip()
            if content != "":
                add_row(MEMO_FILE, MEMO_HEADER, {"날짜": now_text(), "술기명": name,
                                                "단계": str(step), "내용": content})
        elif len(mine) > 0:
            number = ask_number("지울 메모 번호 (0: 취소): ", 0, len(mine))
            if number > 0:
                memos.pop(mine[number - 1])
                write_table(MEMO_FILE, MEMO_HEADER, memos)


def show_logs(script):
    """한 술기의 연습 기록을 회차 순서로 보여 주고, 잘못 넣은 기록을 지운다."""
    name = script["술기명"]
    logs = read_table(LOG_FILE, LOG_HEADER)
    mine = []               # 이 술기의 기록이 전체 기록 리스트에서 몇 번째인지
    for i in range(len(logs)):
        if logs[i]["술기명"] == name:
            mine.append(i)
    headline(f"{name} 연습 기록  ({len(mine)}회독)")
    if len(mine) == 0:
        print("아직 기록이 없어요.")
        return

    for k in range(len(mine)):
        row = logs[mine[k]]
        text = (f" {k + 1:>2}회차  {row['날짜']}  "
                f"{time_text(to_number(row['소요시간'], 0))} / "
                f"{time_text(to_number(row['제한시간'], 0))}  {row['결과']} {row['스티커']}")
        if row["실수단계"] != "":
            text += "  (실수: " + row["실수단계"].replace(";", ", ") + "번)"
        print(text)
        if row["메모"] != "":
            print("         메모: " + row["메모"])

    number = ask_number("\n지울 기록의 회차 번호 (0: 지우지 않고 뒤로): ", 0, len(mine))
    if number > 0 and input(f"{number}회차 기록을 정말 지울까요? (y/n): ").strip().lower() == "y":
        logs.pop(mine[number - 1])
        write_table(LOG_FILE, LOG_HEADER, logs)
        print(f"{number}회차 기록을 지웠어요.")


def show_stats():
    """통계: pandas로 술기별 요약을 계산하고, matplotlib으로 그래프를 그린다."""
    if LOG_FILE not in os.listdir("."):
        print("아직 연습 기록이 없어요. 먼저 연습을 해 보세요.")
        return
    df = pd.read_csv(LOG_FILE, encoding=ENCODING)
    if len(df) == 0:
        print("아직 연습 기록이 없어요. 먼저 연습을 해 보세요.")
        return

    # 1) 술기별 요약
    names = sorted(set(df["술기명"]))                    # 셋으로 바꿔 중복을 없앤다
    headline(f"통계  (전체 연습 {len(df)}회, 성공 {len(df[df['결과'] == '성공'])}회)")
    for i in range(len(names)):
        one = df[df["술기명"] == names[i]]               # 이 술기의 기록만 고른다
        success = one[one["결과"] == "성공"]             # 그중 성공한 회차만 고른다
        best = "-"
        if len(success) > 0:
            best = time_text(success["소요시간"].min())
        print(f"  {i + 1}. {names[i]}: {len(one)}회독, "
              f"성공 {len(success)}회({len(success) / len(one) * 100:.0f}%), "
              f"평균 {time_text(one['소요시간'].mean())}, 최고 기록 {best}")
    number = ask_number("자세히 볼 술기 번호 (0: 뒤로): ", 0, len(names))
    if number == 0:
        return
    name = names[number - 1]
    one = df[df["술기명"] == name]

    # 2) 자주 실수하는 단계
    counts = count_missed(logs_of(read_table(LOG_FILE, LOG_HEADER), name))
    steps = []
    for script in load_scripts():                        # 단계 내용을 같이 보여 주려고 대본을 찾는다
        if script["술기명"] == name:
            steps = script["단계"]
    print(f"\n[{name}] 자주 실수하는 단계")
    if len(counts) == 0:
        print("  실수한 단계가 없어요.")
    rank = 1
    for step, count in top_missed(counts, 5):
        content = ""
        if step <= len(steps):
            content = steps[step - 1].split("\n")[0]
        print(f"  {rank}위  {step}번 단계 ({count}번)  {content}")
        rank += 1

    # 3) 그래프
    if os.name == "nt":                                  # 윈도우면 'nt'
        plt.rc("font", family="Malgun Gothic")
    else:                                                # 맥
        plt.rc("font", family="AppleGothic")
    while True:
        choice = ask_number("\n그래프  1. 회차별 소요시간   2. 단계별 실수 횟수   0. 뒤로 : ", 0, 2)
        if choice == 0:
            break
        elif choice == 1:
            rounds = list(range(1, len(one) + 1))        # 회차: 1, 2, 3, ...
            plt.plot(rounds, one["소요시간"] / 60, marker="o", label="소요시간")
            plt.plot(rounds, one["제한시간"] / 60, "r--", label="제한시간")
            plt.title(name + " 회차별 소요시간")
            plt.xlabel("회차")
            plt.ylabel("시간(분)")
            plt.xticks(rounds)
            plt.legend()
        elif len(counts) == 0:
            print("실수한 단계가 없어서 그릴 것이 없어요.")
            continue
        else:
            labels = []
            values = []
            for step in sorted(counts):                  # 단계 번호 순서로
                labels.append(str(step) + "번")
                values.append(counts[step])
            plt.bar(labels, values, color="salmon")
            plt.yticks(range(0, max(values) + 1))        # 세로 눈금을 0, 1, 2, ... 정수로
            plt.title(name + " 단계별 실수 횟수")
            plt.xlabel("대본 단계")
            plt.ylabel("실수 횟수")
        print("그래프 창을 닫으면 계속돼요.")
        plt.show()


def sticker_board():
    """스티커판: 술기별로 모은 스티커와 배지를 보여 준다."""
    logs = read_table(LOG_FILE, LOG_HEADER)
    stickers = {}           # {술기명: "🌟 🦋 "}
    total = 0
    for row in logs:
        if row["스티커"] != "":
            stickers[row["술기명"]] = stickers.get(row["술기명"], "") + row["스티커"] + " "
            total += 1
    headline(f"스티커판  (모은 스티커 {total}장)")
    for name in stickers:
        print(f"  {name}: {stickers[name]}")
    if total == 0:
        print("  아직 스티커가 없어요. 제한시간 안에 실수 없이 끝내면 한 장을 받아요.")

    earned = earned_badges(logs)
    print(f"\n[배지] {len(earned)} / {len(BADGES)}")
    for badge_name, icon, how in BADGES:
        if badge_name in earned:
            print(f"  {icon} {badge_name} - {how}")
        else:
            print(f"  🔒 {badge_name} - {how}")


def new_script():
    """새 대본 만들기: 술기 이름, 제한시간, 준비물, 단계를 입력받아 txt 파일로 저장한다."""
    headline("새 대본 만들기")
    name = input("술기 이름 (취소하려면 그냥 Enter): ").strip()
    for ch in '\\/:*?"<>|':                              # 파일 이름에 쓸 수 없는 글자는 지운다
        name = name.replace(ch, "")
    if name == "":
        return
    limit = to_number(input("제한시간(분): "), 10.0)

    supplies = []
    print("준비물을 한 줄에 하나씩 적어 주세요. (다 적었으면 그냥 Enter)")
    while True:
        item = input(f"  준비물 {len(supplies) + 1}: ").strip()
        if item == "":
            break
        supplies.append(item)

    steps = []
    print("단계를 순서대로 한 줄씩 적어 주세요. (다 적었으면 그냥 Enter)")
    while True:
        step = input(f"  {len(steps) + 1}번: ").strip()
        if step == "":
            break
        steps.append(step)

    if len(steps) == 0:
        print("단계가 없어서 저장하지 않았어요.")
        return
    script = {"파일": SCRIPT_HEAD + name + ".txt", "술기명": name,
              "제한시간": limit, "준비물": supplies, "단계": steps}
    if script["제한시간"] <= 0:
        script["제한시간"] = 10.0
    save_script(script)
    print(f"'{script['파일']}' 파일로 저장했어요.")


def edit_script(script):
    """대본 고치기: 단계 내용 바꾸기 / 단계 추가 / 단계 삭제 / 제한시간 바꾸기"""
    steps = script["단계"]
    while True:
        headline(f"{script['술기명']} 고치기  (제한시간 {minute_text(script['제한시간'])}분)")
        print_steps(script, {})
        print("\n단계를 추가·삭제하면 번호가 밀려서, 예전 기록의 실수 단계 번호와 어긋날 수 있어요.")
        choice = ask_number("1. 단계 내용 바꾸기   2. 단계 추가   3. 단계 삭제   "
                            "4. 제한시간 바꾸기   0. 저장하고 뒤로 : ", 0, 4)
        if choice == 0:
            break
        elif choice == 1 and len(steps) > 0:
            number = ask_number("바꿀 단계 번호: ", 1, len(steps))
            text = input("새 내용: ").strip()
            if text != "":
                lines = steps[number - 1].split("\n")    # 첫 줄만 바꾸고 대사 줄은 그대로 둔다
                lines[0] = text
                steps[number - 1] = "\n".join(lines)
        elif choice == 2:
            number = ask_number(f"몇 번 자리에 넣을까요? (맨 끝은 {len(steps) + 1}): ",
                                1, len(steps) + 1)
            text = input("단계 내용: ").strip()
            if text != "":
                steps.insert(number - 1, text)
        elif choice == 3 and len(steps) > 1:
            number = ask_number("지울 단계 번호: ", 1, len(steps))
            steps.pop(number - 1)
        elif choice == 4:
            limit = to_number(input("제한시간(분): "), script["제한시간"])
            if limit > 0:
                script["제한시간"] = limit
    save_script(script)
    print(f"'{script['파일']}' 파일에 저장했어요.")


def make_checklist(script):
    """인쇄용 체크리스트 txt 파일을 만든다. (자주 실수한 단계와 메모도 함께 적는다)"""
    name = script["술기명"]
    counts = count_missed(logs_of(read_table(LOG_FILE, LOG_HEADER), name))
    memos = logs_of(read_table(MEMO_FILE, MEMO_HEADER), name)

    lines = [name + " 체크리스트   (제한시간 " + minute_text(script["제한시간"]) + "분)",
             "날짜: ____________   소요시간: ____________", "", "[준비물]"]
    for item in script["준비물"]:
        lines.append("□ " + item)
    lines.append("")
    lines.append("[수행 단계]   ★ = 지금까지 2번 이상 실수한 단계")
    for i in range(len(script["단계"])):
        mark = "  "
        if counts.get(i + 1, 0) >= 2:
            mark = "★ "
        lines.append(f"□ {mark}{i + 1:>2}. " + script["단계"][i].replace("\n", "\n          "))
        for memo in memos:
            if memo["단계"] == str(i + 1):
                lines.append("          (메모) " + memo["내용"])
    lines.append("")
    lines.append("[메모]")
    for memo in memos:
        if memo["단계"] == "0":
            lines.append("- " + memo["내용"])

    file_name = "checklist_" + name + ".txt"
    with open(file_name, "w", encoding=ENCODING) as f:
        f.write("\n".join(lines) + "\n")
    print(f"'{file_name}' 파일을 만들었어요. 열어서 인쇄하면 돼요.")


def manage_scripts():
    """대본 관리 메뉴"""
    while True:
        headline("대본 관리")
        print("  1. 새 대본 만들기")
        print("  2. 대본 고치기")
        print("  3. 인쇄용 체크리스트 파일 만들기")
        print("  0. 뒤로")
        print("  (가지고 있는 대본 txt 파일은 이름을 'script_술기이름.txt'로 바꿔 이 폴더에 넣으면 돼요.)")
        choice = ask_number("번호: ", 0, 3)
        if choice == 0:
            break
        elif choice == 1:
            new_script()
        else:
            script = choose_script()
            if script is None:
                continue
            if choice == 2:
                edit_script(script)
            else:
                make_checklist(script)


# =============================================================
# 6. 시작: 메인 메뉴
# =============================================================
def main():
    make_examples()
    while True:
        headline("나만의 술기 연습")
        print("  1. 연습하기")
        print("  2. 대본 보기 · 메모")
        print("  3. 연습 기록")
        print("  4. 통계 · 그래프")
        print("  5. 스티커판")
        print("  6. 대본 관리")
        print("  0. 끝내기")
        choice = ask_number("번호: ", 0, 6)
        if choice == 0:
            print("오늘도 수고했어요!")
            break
        elif choice == 4:
            show_stats()
        elif choice == 5:
            sticker_board()
        elif choice == 6:
            manage_scripts()
        else:                               # 1, 2, 3번은 먼저 술기를 고른다
            script = choose_script()
            if script is None:
                continue
            if choice == 1:
                practice(script)
            elif choice == 2:
                view_script(script)
            else:
                show_logs(script)


if __name__ == "__main__":      # 이 파일을 직접 실행했을 때만 main()을 부른다
    main()
