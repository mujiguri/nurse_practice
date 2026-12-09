# 나만의 술기 연습 앱 (app.py)
# 핵심기본간호술 실습시험을 혼자 준비할 때 쓰는 연습 기록 웹 앱
# 파이썬 코드는 이 파일 하나에 다 들어 잇음
# 실행: python app.py 하고 브라우저에서 http://127.0.0.1:5050 (서버 안 돌림)
# 폴더: templates/ 화면(HTML), static/ 화면 모양(CSS), 타이머(JS), data/ 대본 txt,기록 CSV
import os
import csv
import time
import pandas as pd # 판다스를 불러와서 읽기쉽게 pd 라고 네이밍~
import matplotlib
matplotlib.use("Agg")
# 그래프를 창에 띄우지 않고 그림 파일로만 만들게!! 
import matplotlib.pyplot as plt # plt 로 네이밍
from flask import Flask, render_template, request, redirect, url_for # 필요한 기능을 임포트 

# 어느 폴더에서 실행해도 이 파일이 있는 폴더의 data 를 쓰게 한다
os.chdir(os.path.dirname(os.path.abspath(__file__)))

DATA = "data/"
LOG_NAME = "practice_log.csv"
LOG_HEADER = ["날짜", "술기명", "소요시간", "제한시간", "결과", "실수단계", "메모"]
ENCODING = "utf-8-sig"    # 엑셀로 열어도 한글이 안 깨지는 인코딩
NO_SUBJECT = "과목 없음"


# ---------- 1. 글자와 숫자 바꾸기 ----------
# "8분", " 8.5 " 같은 글자에서 숫자만 골라 실수로 바꾼다. 숫자가 없으면 0
def to_number(text):
    digits = ""
    for ch in str(text):
        if ch.isdigit() or ch == ".":
            digits += ch
    if digits.replace(".", "") == "" or digits.count(".") > 1:
        return 0.0
    return float(digits)


# 초를 "07:26" 같은 분:초 글자로 바꾼다
def time_text(seconds):
    seconds = int(seconds)
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


# "3@83;7" 을 [3, 7] 로 바꾼다 (CSV 한 칸에 실수한 단계 번호를 여러 개 넣어 둔다)
# 3@83 은 연습 중에 3번 단계를 83초에 눌렀다는 뜻
def split_numbers(text):
    numbers = []
    for part in text.split(";"):
        number = part.split("@")[0]
        if number.isdigit():
            numbers.append(int(number))
    return numbers


# "3@83;7" 에서 누른 시각이 있는 단계만 골라 {3: "01:23"} 으로 만든다
def missed_times(text):
    times = {}
    for part in text.split(";"):
        pair = part.split("@")
        if len(pair) == 2 and pair[0].isdigit() and pair[1].isdigit():
            times[int(pair[0])] = time_text(pair[1])
    return times


# ---------- 2. 대본 txt 읽고 쓰기 ----------
# 대본 txt 는 이렇게 생겼다
#   술기명: 근육주사
#   과목: 기간2
#   제한시간: 8
#   [준비물]
#   - 주사기, 알코올 솜
#   [대본]
#   1. 손위생을 한다.
#   2. 대상자를 확인한다.
#   "성함과 생년월일을 말씀해 주시겠어요?"     번호 없는 줄은 앞 단계에 이어 붙는다

# "12. 손위생을 한다." 를 (12, "손위생을 한다.") 로 나눈다. 번호가 없는 줄이면 (0, 줄 그대로)
def split_number(line):
    for mark in [".", ")"]:
        pos = line.find(mark)
        front = line[:pos].strip()
        after = line[pos + 1:pos + 2]
        # "0.5mL" 처럼 점 바로 뒤가 숫자면 소수라서 번호로 안 본다
        if pos > 0 and front.isdigit() and not after.isdigit():
            return int(front), line[pos + 1:].strip()
    return 0, line


# 대본의 줄들(리스트)을 읽어서 딕셔너리로 만든다
def parse_script(lines):
    script = {"파일": "", "술기명": "", "과목": NO_SUBJECT, "제한시간": 10.0, "준비물": [], "단계": []}
    section = "대본"
    for line in lines:
        line = line.strip()
        if line == "" or line.startswith("#"):
            continue
        title = line.strip("[]<>■ :")
        if title in ["준비물", "물품", "준비물품"]:
            section = "준비물"
        elif title in ["대본", "절차", "수행절차", "수행 절차"]:
            section = "대본"
        elif ":" in line and line.split(":")[0].strip() in ["술기명", "과목", "제한시간"]:
            key = line.split(":")[0].strip()
            value = line[line.find(":") + 1:].strip()
            if key == "제한시간" and to_number(value) > 0:
                script[key] = to_number(value)
            elif key != "제한시간" and value != "":
                script[key] = value
        elif section == "준비물":
            # 쉼표로 여러 개 적은 준비물은 나눠서 넣는다
            for item in split_number(line)[1].strip("-*• ").split(","):
                if item.strip() != "":
                    script["준비물"].append(item.strip())
        else:
            number, content = split_number(line)
            if number > 0:
                script["단계"].append({"번호": len(script["단계"]) + 1, "내용": content})
            elif len(script["단계"]) > 0:
                script["단계"][-1]["내용"] += "\n" + line    # 대사 줄은 앞 단계에 붙인다
    return script


# data 폴더의 대본 파일(script_술기이름.txt)을 모두 읽어 리스트로 돌려준다
def load_scripts():
    scripts = []
    for file_name in sorted(os.listdir(DATA)):
        if file_name.startswith("script_") and file_name.endswith(".txt"):
            with open(DATA + file_name, "r", encoding=ENCODING) as f:
                script = parse_script(f.readlines())
            script["파일"] = file_name
            if script["술기명"] == "":
                script["술기명"] = file_name[7:-4]
            scripts.append(script)
    return scripts


# 술기 이름으로 대본을 찾는다. 없으면 None
def find_script(name):
    for script in load_scripts():
        if script["술기명"] == name:
            return script
    return None


# 단계들을 "1. 손위생을 한다." 같은 줄로 만든다 (저장할 때와 편집 화면에서 쓴다)
def step_lines(script):
    lines = []
    for step in script["단계"]:
        lines.append(str(step["번호"]) + ". " + step["내용"])
    return lines


def save_script(script):
    lines = ["술기명: " + script["술기명"], "과목: " + script["과목"],
             "제한시간: " + str(script["제한시간"]), "", "[준비물]"]
    for item in script["준비물"]:
        lines.append("- " + item)
    lines += ["", "[대본]"] + step_lines(script)
    with open(DATA + script["파일"], "w", encoding=ENCODING) as f:
        f.write("\n".join(lines) + "\n")


# ---------- 3. 연습 기록 CSV ----------
# 기록 파일을 읽어서 딕셔너리의 리스트로 돌려준다. 파일이 없으면 빈 리스트
def read_logs():
    rows = []
    if LOG_NAME not in os.listdir(DATA):
        return rows
    with open(DATA + LOG_NAME, "r", encoding=ENCODING, newline="") as f:
        for line in csv.reader(f):
            if line == LOG_HEADER or len(line) < len(LOG_HEADER):
                continue    # 첫 줄(헤더)과 빈 줄은 건너뛴다
            row = {}
            for i in range(len(LOG_HEADER)):
                row[LOG_HEADER[i]] = line[i]
            rows.append(row)
    return rows


# 기록 전체를 파일에 다시 쓴다
def write_logs(rows):
    with open(DATA + LOG_NAME, "w", encoding=ENCODING, newline="") as f:
        out = csv.writer(f)
        out.writerow(LOG_HEADER)
        for row in rows:
            values = []
            for key in LOG_HEADER:
                values.append(row[key])
            out.writerow(values)


# ---------- 4. 결과 판정과 실수 단계 세기 ----------
# 제한시간 안에 끝내고 실수가 없어야 성공
def judge(elapsed, limit, missed_count):
    over_time = elapsed > limit
    if not over_time and missed_count == 0:
        return "성공"
    elif over_time and missed_count > 0:
        return "시간초과+실수"
    elif over_time:
        return "시간초과"
    else:
        return "실수"


# 한 술기의 기록에서 몇 번 단계를 몇 번 실수했는지 센다. {3: 4, 7: 1} 이면 3번 단계를 4번 실수
def count_missed(logs, name):
    counts = {}
    for row in logs:
        if row["술기명"] == name:
            for number in split_numbers(row["실수단계"]):
                counts[number] = counts.get(number, 0) + 1
    return counts


# 많이 실수한 순서로 단계 번호 3개를 고른다
def top_missed(counts):
    pairs = sorted(counts.items(), key=lambda pair: pair[1], reverse=True)
    numbers = []
    for number, count in pairs[:3]:
        numbers.append(number)
    return numbers


# 한 술기의 기록을 화면에 보여 주기 좋게 바꾼다
# 번호는 전체 기록에서 몇 번째 줄인지(주소에 쓴다), 회차는 그 술기에서 몇 번째 연습인지
def log_views(logs, name):
    views = []
    for i in range(len(logs)):
        row = logs[i]
        if row["술기명"] != name:
            continue
        views.append({"번호": i + 1, "회차": len(views) + 1, "날짜": row["날짜"], "술기명": name,
                      "소요": time_text(to_number(row["소요시간"])),
                      "제한": time_text(to_number(row["제한시간"])),
                      "결과": row["결과"], "실수단계": split_numbers(row["실수단계"]),
                      "실수시각": missed_times(row["실수단계"]), "메모": row["메모"]})
    return views


# 전체 기록에서 number번째 기록 하나만 화면용으로 바꾼다
def one_view(logs, number):
    for view in log_views(logs, logs[number - 1]["술기명"]):
        if view["번호"] == number:
            return view


# ---------- 5. 통계와 그래프 (pandas, matplotlib) ----------
if os.name == "nt":
    plt.rc("font", family="Malgun Gothic")    # 윈도우
else:
    plt.rc("font", family="AppleGothic")      # 맥


def load_frame():
    if LOG_NAME not in os.listdir(DATA):
        return pd.DataFrame(columns=LOG_HEADER)
    return pd.read_csv(DATA + LOG_NAME, encoding=ENCODING)


# 한 술기의 회독 수, 성공 횟수, 평균 시간, 최고 기록
def skill_summary(df, name):
    summary = {"회독": 0, "성공": 0, "평균": "", "최고": ""}
    one = df[df["술기명"] == name]
    if len(one) == 0:
        return summary
    success = one[one["결과"] == "성공"]
    summary["회독"] = len(one)
    summary["성공"] = len(success)
    summary["평균"] = time_text(one["소요시간"].mean())
    if len(success) > 0:
        summary["최고"] = time_text(success["소요시간"].min())
    return summary


# 회차별 소요시간 꺾은선 그래프 (제한시간은 빨간 점선)
def draw_time_chart(df, name):
    one = df[df["술기명"] == name]
    rounds = list(range(1, len(one) + 1))
    plt.figure(figsize=(6, 3.6))
    plt.plot(rounds, one["소요시간"] / 60, marker="o", label="소요시간")
    plt.plot(rounds, one["제한시간"] / 60, "r--", label="제한시간")
    plt.title("회차별 소요시간 (분)")
    plt.xticks(rounds)
    plt.legend()
    plt.savefig("static/chart_time.png")    # plt.show() 대신 그림 파일로 저장해서 화면에 넣는다
    plt.close()


# 단계별 실수 횟수 막대그래프
def draw_missed_chart(counts):
    labels = []
    values = []
    for step in sorted(counts):
        labels.append(str(step) + "번")
        values.append(counts[step])
    plt.figure(figsize=(6, 3.6))
    plt.bar(labels, values, color="salmon")
    plt.title("단계별 실수 횟수")
    plt.yticks(range(0, max(values) + 1))
    plt.savefig("static/chart_missed.png")
    plt.close()


# ---------- 6. 화면 연결 (Flask) ----------
# @app.route("/주소") 바로 아래 함수가 그 주소 담당
# 화면에서 버튼을 누르면 methods=["POST"] 함수로 오고, 저장한 뒤 redirect 로 다음 화면에 보낸다
app = Flask(__name__)


# 대본 하나를 홈 화면의 카드 한 장으로 만든다
def make_card(script, df, logs):
    card = skill_summary(df, script["술기명"])
    card["이름"] = script["술기명"]
    card["자주실수"] = top_missed(count_missed(logs, script["술기명"]))
    return card


# 홈: 과목 카드들. 주소에 ?all=1 이 있으면 대본 전체, ?q=검색어 가 있으면 검색 결과
@app.route("/")
def home():
    logs = read_logs()
    df = load_frame()
    word = request.args.get("q", "").strip()
    subjects = {}    # {과목: 대본 수}
    cards = []
    for script in load_scripts():
        subjects[script["과목"]] = subjects.get(script["과목"], 0) + 1
        # 검색어가 있으면 이름이나 과목에 검색어가 들어 있는 대본만 고른다
        if word == "" or word.lower() in (script["술기명"] + " " + script["과목"]).lower():
            cards.append(make_card(script, df, logs))
    show_all = word != "" or "all" in request.args
    return render_template("home.html", subjects=subjects, cards=cards, word=word, show_all=show_all)


# 과목 하나에 들어 있는 대본들
@app.route("/subject/<name>")
def subject_page(name):
    logs = read_logs()
    df = load_frame()
    cards = []
    for script in load_scripts():
        if script["과목"] == name:
            cards.append(make_card(script, df, logs))
    return render_template("subject.html", name=name, cards=cards)


# 술기 하나: 대본과 지난 기록
@app.route("/skill/<skill>")
def skill_page(skill):
    script = find_script(skill)
    if script is None:
        return redirect(url_for("home"))
    logs = read_logs()
    views = log_views(logs, skill)
    views.reverse()    # 최근 회차가 위로 오게
    return render_template("skill.html", script=script, logs=views,
                           missed=count_missed(logs, skill), summary=skill_summary(load_frame(), skill))


# 데이터: 술기별 요약과 그래프. 그래프는 주소의 ?skill=이름 으로 고른 술기 것을 그린다
@app.route("/data")
def data_page():
    logs = read_logs()
    df = load_frame()
    rows = []
    for script in load_scripts():
        row = skill_summary(df, script["술기명"])
        row["이름"] = script["술기명"]
        rows.append(row)
    skill = request.args.get("skill", "")
    if skill == "" and len(logs) > 0:
        skill = logs[-1]["술기명"]    # 고른 술기가 없으면 마지막에 연습한 술기
    counts = count_missed(logs, skill)
    has_chart = len(df[df["술기명"] == skill]) > 0
    if has_chart:
        draw_time_chart(df, skill)
        if len(counts) > 0:
            draw_missed_chart(counts)
    # stamp 는 그림 주소 뒤에 붙여서 새로 그린 그래프를 받아 오게 하는 값
    return render_template("data.html", rows=rows, skill=skill, has_chart=has_chart, missed=counts,
                           total=len(df), success=len(df[df["결과"] == "성공"]),
                           stamp=time.strftime("%H%M%S"))


# 연습 화면: 타이머와 대본. 시간은 화면의 타이머(static/timer.js)가 잰다
@app.route("/practice/<skill>")
def practice_page(skill):
    script = find_script(skill)
    if script is None:
        return redirect(url_for("home"))
    return render_template("practice.html", script=script, limit_sec=int(script["제한시간"] * 60),
                           missed=count_missed(read_logs(), skill))


# '연습 끝'을 누르면 온다. 걸린 시간과 연습 중에 누른 단계를 기록 파일에 한 줄로 더한다
@app.route("/practice/<skill>", methods=["POST"])
def practice_finish(skill):
    script = find_script(skill)
    if script is None:
        return redirect(url_for("home"))
    elapsed = int(to_number(request.form.get("elapsed", "0")))    # 타이머가 잰 시간(초)
    if elapsed <= 0:
        return redirect(url_for("practice_page", skill=skill))
    stamps = []    # 연습 중에 누른 단계들. 화면에서 "3@83;7@210" 모양으로 온다
    for part in request.form.get("missed", "").split(";"):
        pair = part.split("@")
        if len(pair) == 2 and pair[0].isdigit() and pair[1].isdigit():
            stamps.append(part)
    logs = read_logs()
    logs.append({"날짜": time.strftime("%Y-%m-%d %H:%M"), "술기명": skill, "소요시간": str(elapsed),
                 "제한시간": str(int(script["제한시간"] * 60)), "결과": "",
                 "실수단계": ";".join(stamps), "메모": ""})
    write_logs(logs)
    return redirect(url_for("review_page", number=len(logs)))


# 기록 화면: 실수한 단계를 체크하고 메모를 적는다. number 는 기록 번호
@app.route("/review/<int:number>")
def review_page(number):
    logs = read_logs()
    if number < 1 or number > len(logs):
        return redirect(url_for("home"))
    steps = []
    script = find_script(logs[number - 1]["술기명"])
    if script is not None:
        steps = script["단계"]
    return render_template("review.html", log=one_view(logs, number), steps=steps)


# 체크한 단계와 메모를 저장하고 결과를 정한다
@app.route("/review/<int:number>", methods=["POST"])
def review_save(number):
    logs = read_logs()
    if number < 1 or number > len(logs):
        return redirect(url_for("home"))
    row = logs[number - 1]
    stamps = {}    # {"3": "3@83"} 연습 중에 찍힌 시각은 고쳐서 저장해도 남긴다
    for part in row["실수단계"].split(";"):
        stamps[part.split("@")[0]] = part
    missed = []
    for value in request.form.getlist("missed"):    # 체크한 단계 번호들
        if value.isdigit():
            missed.append(stamps.get(value, value))
    row["결과"] = judge(to_number(row["소요시간"]), to_number(row["제한시간"]), len(missed))
    row["실수단계"] = ";".join(missed)
    row["메모"] = request.form.get("memo", "").strip()
    write_logs(logs)
    return redirect(url_for("result_page", number=number))


@app.route("/result/<int:number>")
def result_page(number):
    logs = read_logs()
    if number < 1 or number > len(logs):
        return redirect(url_for("home"))
    return render_template("result.html", log=one_view(logs, number))


@app.route("/log/<int:number>/delete", methods=["POST"])
def log_delete(number):
    logs = read_logs()
    if number < 1 or number > len(logs):
        return redirect(url_for("home"))
    row = logs.pop(number - 1)
    write_logs(logs)
    return redirect(url_for("skill_page", skill=row["술기명"], tab="logs"))


# 대본 편집. 주소에 ?skill=이름 이 있으면 그 대본을 고치고, 없으면 새 대본
@app.route("/edit")
def edit_page():
    script = find_script(request.args.get("skill", ""))
    is_new = script is None
    if is_new:
        script = parse_script([])
        script["과목"] = request.args.get("subject", NO_SUBJECT)
    return render_template("edit.html", script=script, is_new=is_new,
                           steps_text="\n".join(step_lines(script)), message="")


# 편집 화면의 칸들에 적은 글을 대본 txt 모양의 줄들로 만든 다음 parse_script 로 해석해서 저장한다
@app.route("/edit", methods=["POST"])
def edit_save():
    lines = ["[준비물]"] + request.form.get("supplies", "").split("\n")
    lines += ["[대본]"] + request.form.get("steps", "").split("\n")
    lines += ["술기명: " + request.form.get("name", ""), "과목: " + request.form.get("subject", ""),
              "제한시간: " + request.form.get("limit", "")]
    script = parse_script(lines)
    for ch in '\\/:*?"<>|':    # 파일 이름에 못 쓰는 글자는 지운다
        script["술기명"] = script["술기명"].replace(ch, "")
    script["술기명"] = script["술기명"].strip()
    old = find_script(request.form.get("old_name", ""))
    message = ""
    if script["술기명"] == "":
        message = "술기 이름을 적어 주세요."
    elif len(script["단계"]) == 0:
        message = "대본을 한 단계 이상 적어 주세요. 한 줄에 한 단계씩, 앞에 1. 처럼 번호를 붙여요."
    elif old is None and find_script(script["술기명"]) is not None:
        message = "같은 이름의 대본이 이미 있어요."
    if message != "":
        return render_template("edit.html", script=script, is_new=old is None,
                               steps_text=request.form.get("steps", ""), message=message)
    if old is None:
        script["파일"] = "script_" + script["술기명"] + ".txt"
    else:
        # 기록이 술기 이름으로 이어져 있어서 이름은 처음 만들 때만 정한다
        script["술기명"] = old["술기명"]
        script["파일"] = old["파일"]
    save_script(script)
    return redirect(url_for("skill_page", skill=script["술기명"]))


# 대본 파일을 지운다 (연습 기록은 남겨 둔다)
@app.route("/delete/<skill>", methods=["POST"])
def script_delete(skill):
    script = find_script(skill)
    if script is not None:
        os.remove(DATA + script["파일"])
    return redirect(url_for("home"))


if __name__ == "__main__":
    # 맥은 5000번을 에어플레이가 쓰고 있어서 5050번을 쓴다
    # host 가 0.0.0.0 이면 같은 와이파이에 있는 폰에서도 열 수 있다
    app.config["TEMPLATES_AUTO_RELOAD"] = True    # HTML 을 고치면 서버를 다시 안 켜도 바로 보이게
    app.run(host="0.0.0.0", port=5050, debug=False)
