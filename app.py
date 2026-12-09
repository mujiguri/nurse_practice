# 나만의 핵심기본간호술 연습 앱 (app.py)
# 핵심기본간호술 실습시험 혼자 연습할라고 만든 웹 앱!
# 실행: 터미널에서 python3 app.py 치고 브라우저로 열기
import os
import sys
import csv
import time
import pandas as pd # 판다스 불러오기 (줄여서 pd라고 씀)
import matplotlib
matplotlib.use("Agg") # 그래프 창(plt.show) 안 띄우고 그림파일로만 저장하게 함.. 이거 안넣으면 맥에서 경고뜸 ㅜ
import matplotlib.pyplot as plt # 그래프 그리는거
from matplotlib import font_manager # 글꼴 파일을 그래프 글꼴로 등록할 때 씀
from flask import Flask, render_template, request, redirect, url_for # 플라스크 웹화면 연결용

# 어느 폴더에서 실행해도 app.py 잇는 폴더 기준으로 data 찾게 해주는거라는데 좀 어렵군.. 암튼 안쓰면 경로 에러남
os.chdir(os.path.dirname(os.path.abspath(__file__)))

DATA_DIR = "data"
LOG_FILE = "data/practice_log.csv"
LOG_HEADER = ["날짜", "술기명", "소요시간", "제한시간", "결과", "실수단계", "메모"]
FILE_ENC = "utf-8-sig" # 그냥 utf-8로 하니까 엑셀에서 한글 다 깨져서 sig 붙임
DEFAULT_SUBJECT = "과목 없음"

# 그래프 한글 깨지는거 방지 (윈도우는 맑은고딕, 맥은 애플고딕으로 분기함)
plt.rc("font", family="Malgun Gothic" if os.name == "nt" else "AppleGothic")
# 레일웨이 서버(리눅스)에는 위 글꼴이 둘 다 없어서 그래프 한글이 네모로 나온다
# 그래서 리눅스에서는 static 폴더에 있는 글꼴 파일을 등록해서 그래프 글꼴로 쓴다
if sys.platform.startswith("linux"):
    font_manager.fontManager.addfont("static/myfont.ttf")
    plt.rc("font", family=font_manager.FontProperties(fname="static/myfont.ttf").get_name())
plt.rc("axes", unicode_minus=False) # 마이너스 기호 네모로 깨지는거 방지용

app = Flask(__name__) # 플라스크 앱 시작!


# ---------- 1. 시간 변환 & 결과 판정 (4장, 5장, 8장) ----------
# 초로 들어온 시간을 "07:26" 이런 분:초 글자로 바꿔줌
# :02d가 두자리 맞추고 빈칸 0 채우는거랫음 (수업때 배운 포맷팅 응용)
def time_text(seconds):
    seconds = int(seconds)
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


# "8분", " 8.5 " 처럼 글자 섞여있어도 숫자랑 점(.)만 골라서 실수로 바꿈
def to_float(text):
    clean = ""
    for ch in str(text):
        if ch.isdigit() or ch == ".":
            clean = clean + ch
    # 숫자가 아예 없거나 점이 2개 이상이면 float 변환할때 에러나니까 0.0으로 넘김
    if clean.replace(".", "") == "" or clean.count(".") > 1:
        return 0.0
    return float(clean)


# 제한시간 안넘기고 실수도 0개여야 성공 판정 (if-elif-else)
def judge(elapsed, limit, missed_count):
    over_time = elapsed > limit
    if not over_time and missed_count == 0:
        return "성공"
    elif not over_time:
        return "실수"
    elif missed_count == 0:
        return "시간초과"
    else:
        return "시간초과+실수"


# CSV 한 칸에 "3@83;7" 이렇게 묶어서 저장한거에서 단계 번호 [3, 7]만 뽑아내기
# 3@83 = 연습중에 3번 단계를 83초에 눌럿다는 뜻. 흠... 처음엔 좀 헷갈렷음
def parse_missed_nums(text):
    nums = []
    for item in text.split(";"):
        step_str = item.split("@")[0].strip() # @ 앞쪽이 단계번호
        if step_str.isdigit():
            nums.append(int(step_str))
    return nums


# 위랑 반대로 @ 뒤쪽 초만 꺼내서 {3: "01:23"} 딕셔너리로 만듬
def parse_missed_times(text):
    times = {}
    for item in text.split(";"):
        parts = item.split("@")
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            times[int(parts[0])] = time_text(int(parts[1]))
    return times


# ---------- 2. 대본 .txt 읽고 쓰기 (5장, 6장, 7장, 10장) ----------
# "1. 손위생을 한다." -> (1, "손위생을 한다.") 로 쪼개는 함수. 번호없으면 (0, 원래줄)
def split_step_line(line):
    for mark in [".", ")"]:
        pos = line.find(mark)
        front = line[:pos].strip()
        after = line[pos + 1:pos + 2]
        # 흠.. not after.isdigit() 이거 안넣으면 "0.5mL" 같은 소수점도 번호로 착각해서 잘림 ㅜ
        if pos > 0 and front.isdigit() and not after.isdigit():
            return int(front), line[pos + 1:].strip()
    return 0, line


# 대본 txt 줄들을 하나씩 읽어서 딕셔너리로 정리 (여기가 제일 길고 어렵군..)
def parse_script_lines(lines, filename=""):
    info = {
        "file": filename, "name": "", "subject": DEFAULT_SUBJECT,
        "limit_min": 10.0, "limit_sec": 600, "supplies": [], "steps": [],
    }
    section = "steps" # 지금 읽는 부분이 준비물인지 대본인지 구분하는 변수
    for raw in lines:
        line = raw.strip()
        if line == "" or line.startswith("#"): # 빈줄이나 주석은 패스
            continue
        title = line.strip("[]<>■ :")
        if title in ["준비물", "물품", "준비물품"]:
            section = "supplies"
        elif title in ["대본", "절차", "수행절차", "수행 절차"]:
            section = "steps"
        # split(":", 1)은 콜론이 여러개잇어도 맨 앞 하나만 기준으로 자르는거
        elif line.startswith("술기명:") and line.split(":", 1)[1].strip() != "":
            info["name"] = line.split(":", 1)[1].strip()
        elif line.startswith("과목:") and line.split(":", 1)[1].strip() != "":
            info["subject"] = line.split(":", 1)[1].strip()
        elif line.startswith("제한시간:"):
            val = to_float(line.split(":", 1)[1])
            if val > 0:
                info["limit_min"] = val
                info["limit_sec"] = int(val * 60) # 분을 초로 바꺼서 같이 저장
        elif section == "supplies":
            text = split_step_line(line)[1].lstrip("-*• ").strip()
            for item in text.split(","): # 쉼표로 여러개 적은 준비물 나누기
                if item.strip() != "":
                    info["supplies"].append(item.strip())
        else:
            num, content = split_step_line(line)
            if num > 0:
                info["steps"].append({"num": len(info["steps"]) + 1, "text": content})
            elif len(info["steps"]) > 0:
                # 번호 없는 줄(환자 대사 등)은 바로 앞 단계 뒤에 줄바꿈해서 이어붙임
                info["steps"][-1]["text"] = info["steps"][-1]["text"] + "\n" + line

    # 파일 안에 술기명 안적혀있으면 파일명(script_OOO.txt)에서 앞뒤 떼고 이름 씀
    if info["name"] == "" and filename.startswith("script_") and filename.endswith(".txt"):
        info["name"] = filename[7:-4]
    return info


# data 폴더에 있는 script_로 시작하는 txt 파일 다 불러와서 리스트로 돌려줌
def load_all_scripts():
    scripts = []
    for filename in sorted(os.listdir(DATA_DIR)):
        if filename.startswith("script_") and filename.endswith(".txt"):
            with open(DATA_DIR + "/" + filename, "r", encoding=FILE_ENC) as f: # with 쓰면 close 안해도 자동으로 닫힘
                scripts.append(parse_script_lines(f.readlines(), filename))
    return scripts


# 술기 이름으로 대본 하나 찾아오기 (없으면 None)
def find_script(skill_name):
    for s in load_all_scripts():
        if s["name"] == skill_name:
            return s
    return None


# 편집 화면 칸에 다시 보여줄려고 단계 리스트를 여러줄 글자로 합침
def steps_to_text(script):
    lines = []
    for step in script["steps"]:
        lines.append(str(step["num"]) + ". " + step["text"])
    return "\n".join(lines)


# 대본 딕셔너리를 다시 txt 파일 형식으로 저장
def save_script(script):
    lines = [
        "술기명: " + script["name"],
        "과목: " + script["subject"],
        "제한시간: " + f"{script['limit_min']:g}", # 8.0 말고 8로 깔끔하게 저장되게
        "", "[준비물]",
    ]
    for item in script["supplies"]:
        lines.append("- " + item)
    lines = lines + ["", "[대본]"]
    for step in script["steps"]:
        lines.append(str(step["num"]) + ". " + step["text"])
    with open(DATA_DIR + "/" + script["file"], "w", encoding=FILE_ENC) as f:
        f.write("\n".join(lines) + "\n")


# 술기별 메모(memo)랑 구두지식(oral) 텍스트 파일 읽기. kind에 memo나 oral 들어감
def load_note(skill_name, kind):
    filename = kind + "_" + skill_name + ".txt"
    if filename not in os.listdir(DATA_DIR): # 아직 저장한 적 없으면 빈 글자
        return ""
    with open(DATA_DIR + "/" + filename, "r", encoding=FILE_ENC) as f:
        return f.read()


# 메모랑 구두지식 저장 (기존 내용 있으면 덮어쓰기)
def save_note(skill_name, kind, text):
    filename = kind + "_" + skill_name + ".txt"
    with open(DATA_DIR + "/" + filename, "w", encoding=FILE_ENC) as f:
        f.write(text.strip())


# ---------- 3. 연습 기록 CSV & 실수 통계 (7장, 10장) ----------
# practice_log.csv 읽어서 딕셔너리 리스트로 만들기
def load_logs():
    logs = []
    if "practice_log.csv" not in os.listdir(DATA_DIR):
        return logs
    # newline="" 안넣으면 csv에 빈줄 생긴다고 해서 넣음
    with open(LOG_FILE, "r", encoding=FILE_ENC, newline="") as f:
        for row in csv.reader(f):
            if len(row) < len(LOG_HEADER) or row == LOG_HEADER: # 맨 윗줄 헤더랑 빈줄은 건너뜀
                continue
            item = {}
            for i in range(len(LOG_HEADER)):
                item[LOG_HEADER[i]] = row[i]
            logs.append(item)
    return logs


# 기록 전체를 csv 파일에 다시 쓰기
def save_all_logs(logs):
    with open(LOG_FILE, "w", encoding=FILE_ENC, newline="") as f:
        writer = csv.writer(f)
        writer.writerow(LOG_HEADER)
        for item in logs:
            row = []
            for key in LOG_HEADER:
                row.append(item[key])
            writer.writerow(row)


# 한 술기에서 몇번 단계를 몇번 틀렷는지 딕셔너리로 세기 ({3: 4, 7: 1} 이런식)
def count_mistakes(logs, skill_name):
    counts = {}
    for row in logs:
        if row["술기명"] != skill_name:
            continue
        for num in parse_missed_nums(row["실수단계"]):
            counts[num] = counts.get(num, 0) + 1 # get 쓰면 처음 나오는 키도 0부터 더해져서 편함
    return counts


# 제일 많이 틀린 단계 3개 뽑기
# lambda x: x[1] 이게 딕셔너리 값(횟수) 기준으로 정렬하라는 뜻이래.. 좀 어렵군
def top_mistakes(counts):
    pairs = sorted(counts.items(), key=lambda x: x[1], reverse=True)
    result = []
    for num, cnt in pairs[:3]:
        result.append(num)
    return result


# CSV 기록을 HTML 화면에 띄우기 좋게 정리함
# id는 전체 기록중 몇번째 줄인지(주소용), round는 그 술기에서 몇회차 연습인지
def build_log_views(logs, skill_name):
    views = []
    for i in range(len(logs)):
        row = logs[i]
        if row["술기명"] != skill_name:
            continue
        elapsed_sec = int(to_float(row["소요시간"]))
        limit_sec = int(to_float(row["제한시간"]))
        views.append({
            "id": i + 1, "round": len(views) + 1, "date": row["날짜"], "skill": skill_name,
            "elapsed_sec": elapsed_sec, "limit_sec": limit_sec,
            "elapsed_text": time_text(elapsed_sec), "limit_text": time_text(limit_sec),
            "result": row["결과"], "missed_nums": parse_missed_nums(row["실수단계"]),
            "missed_times": parse_missed_times(row["실수단계"]), "memo": row["메모"],
        })
    return views


# 기록 번호(log_id)에 해당하는 기록 하나만 찾아오기
def find_log_view(logs, log_id):
    for v in build_log_views(logs, logs[log_id - 1]["술기명"]):
        if v["id"] == log_id:
            return v
    return None


# ---------- 4. Pandas 요약 & Matplotlib 그래프 (11장, 12장) ----------
# CSV를 판다스 데이터프레임으로 불러오기
def load_df():
    if "practice_log.csv" not in os.listdir(DATA_DIR):
        return pd.DataFrame(columns=LOG_HEADER) # 파일 아직 없을때 에러 안나게 빈 표 돌려줌
    df = pd.read_csv(LOG_FILE, encoding=FILE_ENC)
    # 숫자로 계산해야되니까 강제로 숫자 변환 (이상한 글자 있으면 NaN으로)
    df["소요시간"] = pd.to_numeric(df["소요시간"], errors="coerce")
    df["제한시간"] = pd.to_numeric(df["제한시간"], errors="coerce")
    return df


# 특정 술기 기록만 골라서 회독수, 성공수, 평균시간, 최고기록 계산 (판다스 불리언 인덱싱)
def summarize_skill(df, skill_name):
    sub = df[df["술기명"] == skill_name]
    if len(sub) == 0:
        return {"count": 0, "pass_count": 0, "avg": "", "best": ""}
    passed = sub[sub["결과"] == "성공"]
    best_src = passed if len(passed) > 0 else sub # 성공 기록이 하나도 없으면 전체에서 제일 빠른거
    return {"count": len(sub), "pass_count": len(passed),
            "avg": time_text(int(sub["소요시간"].mean())), "best": time_text(int(best_src["소요시간"].min()))}


# 회차별 소요시간 꺾은선 그래프 그려서 png로 저장
def draw_time_chart(df, skill_name):
    sub = df[df["술기명"] == skill_name]
    if len(sub) == 0:
        return
    rounds = list(range(1, len(sub) + 1))
    plt.figure(figsize=(6, 3.6))
    # 초 단위라 60으로 나눠서 분 단위로 그림
    plt.plot(rounds, list(sub["소요시간"] / 60), marker="o", linewidth=2.5, markersize=7, color="#0f9d8a", label="소요시간")
    plt.plot(rounds, list(sub["제한시간"] / 60), linestyle="--", linewidth=2, color="#ff6b6b", label="제한시간")
    plt.title("회차별 소요시간 (분)", fontsize=13, pad=10)
    plt.xticks(rounds)
    plt.grid(True, linestyle=":", alpha=0.5)
    plt.legend()
    plt.tight_layout()
    plt.savefig("static/chart_time.png", dpi=130)
    plt.close() # 흠.. 이거 안닫아주면 그래프가 계속 겹쳐서 이상하게 나옴 ㅜ 꼭 닫기


# 단계별 실수 횟수 막대그래프 그려서 저장
def draw_mistake_chart(counts):
    if len(counts) == 0:
        return
    labels = []
    values = []
    for n in sorted(counts.keys()):
        labels.append(str(n) + "번")
        values.append(counts[n])
    plt.figure(figsize=(6, 3.6))
    plt.bar(labels, values, color="#ff7a6b", width=0.55)
    plt.title("단계별 실수 횟수", fontsize=13, pad=10)
    plt.yticks(range(0, max(values) + 1)) # y축에 1.5회 이런 소수점 안나오게 정수로 고정함
    plt.grid(axis="y", linestyle=":", alpha=0.5)
    plt.tight_layout()
    plt.savefig("static/chart_missed.png", dpi=130)
    plt.close()


# 홈 화면이나 과목 화면에 띄울 카드 한장 데이터 만들기
def make_skill_card(script, df, logs):
    s = summarize_skill(df, script["name"])
    return {"name": script["name"], "subject": script["subject"], "count": s["count"],
            "pass_count": s["pass_count"], "top_missed": top_mistakes(count_mistakes(logs, script["name"]))}


# ---------- 5. 화면 연결 (Flask 라우트) ----------
# 여기서부터는 브라우저 주소마다 어떤 HTML 보여줄지 연결하는 부분 (POST랑 GET 구분하는게 좀 어렵군..)

# 1) 홈 화면: 기본은 과목별 카드, 검색(?q=)하거나 전체보기(?all=1) 누르면 대본 카드 다 보여줌
@app.route("/")
def home():
    logs = load_logs()
    df = load_df()
    query = request.args.get("q", "").strip()
    subjects = {}
    cards = []
    for s in load_all_scripts():
        subjects[s["subject"]] = subjects.get(s["subject"], 0) + 1
        # 검색어 없으면 다 넣고, 있으면 이름이나 과목에 포함되는것만 걸러냄
        if query == "" or query.lower() in (s["name"] + " " + s["subject"]).lower():
            cards.append(make_skill_card(s, df, logs))
    show_all = query != "" or "all" in request.args
    return render_template("home.html", subjects=subjects, cards=cards, query=query, show_all=show_all)


# 2) 과목별 대본 목록 화면
@app.route("/subject/<subject_name>")
def subject_page(subject_name):
    logs = load_logs()
    df = load_df()
    cards = []
    for s in load_all_scripts():
        if s["subject"] == subject_name:
            cards.append(make_skill_card(s, df, logs))
    return render_template("subject.html", subject_name=subject_name, cards=cards)


# 3) 술기 상세 화면 (대본 탭이랑 기록 탭 왔다갔다 함)
@app.route("/skill/<skill_name>")
def skill_page(skill_name):
    script = find_script(skill_name)
    if script is None: # 없는 술기 주소로 들어가면 홈으로 보냄
        return redirect(url_for("home"))
    logs = load_logs()
    views = build_log_views(logs, skill_name)
    views.reverse() # 최근 연습한게 맨 위로 올라오게 뒤집기
    return render_template("skill.html", script=script, tab=request.args.get("tab", "script"), logs=views,
                           missed=count_mistakes(logs, skill_name), summary=summarize_skill(load_df(), skill_name),
                           memo=load_note(skill_name, "memo"), oral=load_note(skill_name, "oral"))


# 대본 메모랑 구두지식 저장하는 곳 (폼 제출이라 POST)
@app.route("/skill/<skill_name>/note/<kind>", methods=["POST"])
def note_save(skill_name, kind):
    if find_script(skill_name) is not None and kind in ["memo", "oral"]:
        save_note(skill_name, kind, request.form.get("text", "").replace("\r", "")) # 윈도우 줄바꿈 \r 제거
    return redirect(url_for("skill_page", skill_name=skill_name))


# 4) 데이터 분석 화면 (술기별 요약 표 + 아까 저장한 그래프 그림 2개)
@app.route("/data")
def data_page():
    logs = load_logs()
    df = load_df()
    rows = []
    for s in load_all_scripts():
        info = summarize_skill(df, s["name"])
        info["name"] = s["name"]
        rows.append(info)
    skill = request.args.get("skill", "")
    if skill == "" and len(logs) > 0:
        skill = logs[-1]["술기명"] # 따로 안골랐으면 제일 마지막에 연습한 술기 보여줌
    counts = count_mistakes(logs, skill)
    has_chart = len(df[df["술기명"] == skill]) > 0
    if has_chart:
        draw_time_chart(df, skill)
        if len(counts) > 0:
            draw_mistake_chart(counts)
    # 흠... 그래프가 자꾸 옛날 그림으로 떠서 뒤에 현재시각(stamp) 붙여서 새로고침 되게 함
    return render_template(
        "data.html", rows=rows, skill=skill, has_chart=has_chart,
        has_missed_chart=len(counts) > 0, total_count=len(df),
        total_pass=len(df[df["결과"] == "성공"]), stamp=time.strftime("%H%M%S"),
    )


# 5) 연습 화면 (타이머 움직이는건 static/timer.js가 함)
@app.route("/practice/<skill_name>")
def practice_page(skill_name):
    script = find_script(skill_name)
    if script is None:
        return redirect(url_for("home"))
    return render_template("practice.html", script=script, missed=count_mistakes(load_logs(), skill_name),
                           oral=load_note(skill_name, "oral")) # 대본 밑에 구두 지식 질문도 보여 주려고 같이 넘김


# '연습 끝' 버튼 누르면 여기로 옴 -> 걸린 시간이랑 누른 실수 단계를 CSV에 저장하고 리뷰 화면으로 이동
@app.route("/practice/<skill_name>", methods=["POST"])
def practice_finish(skill_name):
    script = find_script(skill_name)
    if script is None:
        return redirect(url_for("home"))
    elapsed_str = request.form.get("elapsed", "0").strip()
    elapsed = int(elapsed_str) if elapsed_str.isdigit() else 0
    if elapsed <= 0: # 시간 안재고 눌렀으면 다시 연습화면으로
        return redirect(url_for("practice_page", skill_name=skill_name))
    clean_parts = []
    for part in request.form.get("missed", "").strip().split(";"):
        pair = part.split("@")
        if len(pair) == 2 and pair[0].isdigit() and pair[1].isdigit():
            clean_parts.append(part)
    logs = load_logs()
    logs.append({
        "날짜": time.strftime("%Y-%m-%d %H:%M"), "술기명": skill_name,
        "소요시간": str(elapsed), "제한시간": str(script["limit_sec"]),
        "결과": "", "실수단계": ";".join(clean_parts), "메모": "",
    })
    save_all_logs(logs)
    return redirect(url_for("review_page", log_id=len(logs)))


# 6) 기록(리뷰) 화면: 실수한 단계 더 체크하고 메모 적는곳
@app.route("/review/<int:log_id>")
def review_page(log_id):
    logs = load_logs()
    if log_id < 1 or log_id > len(logs): # 이상한 번호 들어오면 홈으로
        return redirect(url_for("home"))
    log = find_log_view(logs, log_id)
    script = find_script(log["skill"])
    steps = script["steps"] if script is not None else []
    return render_template("review.html", log=log, steps=steps)


# 체크한 실수 단계랑 메모 최종 저장하고 성공/실수 판정하기
@app.route("/review/<int:log_id>", methods=["POST"])
def review_save(log_id):
    logs = load_logs()
    if log_id < 1 or log_id > len(logs):
        return redirect(url_for("home"))
    row = logs[log_id - 1]
    # 연습중에 찍어둔 시각(3@83)이 여기서 고쳐 저장할때 안날아가게 따로 챙겨둠 ㅜ 이부분 좀 헷갈렷음
    saved_stamps = {}
    for part in row["실수단계"].split(";"):
        if part != "":
            saved_stamps[part.split("@")[0]] = part
    final_missed = []
    # 체크박스는 여러개 선택할수 잇어서 get 말고 getlist 써야함
    for num_str in request.form.getlist("missed"):
        if num_str.isdigit():
            final_missed.append(saved_stamps.get(num_str, num_str))
    row["결과"] = judge(int(to_float(row["소요시간"])), int(to_float(row["제한시간"])), len(final_missed))
    row["실수단계"] = ";".join(final_missed)
    row["메모"] = request.form.get("memo", "").strip()
    save_all_logs(logs)
    return redirect(url_for("result_page", log_id=log_id))


# 7) 결과 화면
@app.route("/result/<int:log_id>")
def result_page(log_id):
    logs = load_logs()
    if log_id < 1 or log_id > len(logs):
        return redirect(url_for("home"))
    return render_template("result.html", log=find_log_view(logs, log_id))


# 연습 기록 삭제 (pop으로 리스트에서 빼고 다시 저장)
@app.route("/log/<int:log_id>/delete", methods=["POST"])
def log_delete(log_id):
    logs = load_logs()
    if log_id < 1 or log_id > len(logs):
        return redirect(url_for("home"))
    removed = logs.pop(log_id - 1)
    save_all_logs(logs)
    return redirect(url_for("skill_page", skill_name=removed["술기명"], tab="logs"))


# 8) 대본 새로 만들기 / 수정하기 화면
@app.route("/edit")
def edit_page():
    script = find_script(request.args.get("skill", ""))
    is_new = script is None
    if is_new:
        script = parse_script_lines([])
        script["subject"] = request.args.get("subject", DEFAULT_SUBJECT)
    return render_template("edit.html", script=script, is_new=is_new,
                           supplies_text="\n".join(script["supplies"]), steps_text=steps_to_text(script), message="")


# 대본 저장 (칸에 적은 글들 모아서 txt 형식으로 바꾼다음 저장)
@app.route("/edit", methods=["POST"])
def edit_save():
    supplies_in = request.form.get("supplies", "")
    steps_in = request.form.get("steps", "")
    old_name = request.form.get("old_name", "").strip()
    lines = ["술기명: " + request.form.get("name", "").strip(), "과목: " + request.form.get("subject", "").strip(),
             "제한시간: " + request.form.get("limit", "10").strip(), "[준비물]"]
    lines = lines + supplies_in.split("\n") + ["[대본]"] + steps_in.split("\n")
    script = parse_script_lines(lines)
    # 파일 이름에 못쓰는 특수문자 있으면 지우기 (안지우면 저장 에러남)
    for bad in '\\/:*?"<>|':
        script["name"] = script["name"].replace(bad, "")
    script["name"] = script["name"].strip()
    old = find_script(old_name) if old_name != "" else None
    message = ""
    if script["name"] == "":
        message = "술기 이름을 입력해 주세요."
    elif len(script["steps"]) == 0:
        message = "대본을 1단계 이상 입력해 주세요. (앞에 1. 처럼 번호 붙이기)"
    elif old is None and find_script(script["name"]) is not None:
        message = "같은 이름의 대본이 이미 있어요."
    if message != "":
        return render_template("edit.html", script=script, is_new=(old is None),
                               supplies_text=supplies_in, steps_text=steps_in, message=message)
    script["file"] = "script_" + script["name"] + ".txt" if old is None else old["file"]
    if old is not None:
        script["name"] = old["name"] # 수정할땐 기존 기록이랑 안끊어지게 이름 고정함
    save_script(script)
    return redirect(url_for("skill_page", skill_name=script["name"]))


# 9) 대본 파일 삭제 (대본만 지우고 연습기록 CSV는 남겨둠)
@app.route("/delete/<skill_name>", methods=["POST"])
def script_delete(skill_name):
    script = find_script(skill_name)
    if script is not None:
        os.remove(DATA_DIR + "/" + script["file"])
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.config["TEMPLATES_AUTO_RELOAD"] = True # HTML 고쳤을때 서버 껐다 안켜도 바로 반영되게!
    # 맥은 5000번 포트를 에어플레이가 쓰고 잇어서 5050번 씀
    # 0.0.0.0으로 열어야 같은 와이파이 쓰는 폰에서도 접속됨 (처음에 debug=True인줄 알고 헷갈렷음 ㅠ)
    app.run(host="0.0.0.0", port=5050, debug=False)
