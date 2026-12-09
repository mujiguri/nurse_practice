# 나만의 핵심기본간호술 연습 앱 (app.py)
# 수업에서 배운 기초 문법, 파일/CSV, pandas, matplotlib, Flask로 만든 웹 앱
import os
import csv
import time
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from flask import Flask, render_template, request, redirect, url_for

os.chdir(os.path.dirname(os.path.abspath(__file__)))

DATA_DIR = "data"
LOG_FILE = "data/practice_log.csv"
LOG_HEADER = ["날짜", "술기명", "소요시간", "제한시간", "결과", "실수단계", "메모"]
FILE_ENC = "utf-8-sig"
DEFAULT_SUBJECT = "과목 없음"

# 한글 폰트 설정 (12장: 윈도우 Malgun Gothic / 맥 AppleGothic)
plt.rc("font", family="Malgun Gothic" if os.name == "nt" else "AppleGothic")
plt.rc("axes", unicode_minus=False)

app = Flask(__name__)


# ---------- 1. 시간 변환 & 결과 판정 (4장, 5장, 8장) ----------
def time_text(seconds):
    seconds = int(seconds)
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def to_float(text):
    clean = ""
    for ch in str(text):
        if ch.isdigit() or ch == ".":
            clean = clean + ch
    if clean.replace(".", "") == "" or clean.count(".") > 1:
        return 0.0
    return float(clean)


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


def parse_missed_nums(text):
    nums = []
    for item in text.split(";"):
        step_str = item.split("@")[0].strip()
        if step_str.isdigit():
            nums.append(int(step_str))
    return nums


def parse_missed_times(text):
    times = {}
    for item in text.split(";"):
        parts = item.split("@")
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            times[int(parts[0])] = time_text(int(parts[1]))
    return times


# ---------- 2. 대본 .txt 읽고 쓰기 (5장, 6장, 7장, 10장) ----------
def split_step_line(line):
    for mark in [".", ")"]:
        pos = line.find(mark)
        front = line[:pos].strip()
        after = line[pos + 1:pos + 2]
        if pos > 0 and front.isdigit() and not after.isdigit():
            return int(front), line[pos + 1:].strip()
    return 0, line


def parse_script_lines(lines, filename=""):
    info = {
        "file": filename, "name": "", "subject": DEFAULT_SUBJECT,
        "limit_min": 10.0, "limit_sec": 600, "supplies": [], "steps": [],
    }
    section = "steps"
    for raw in lines:
        line = raw.strip()
        if line == "" or line.startswith("#"):
            continue
        title = line.strip("[]<>■ :")
        if title in ["준비물", "물품", "준비물품"]:
            section = "supplies"
        elif title in ["대본", "절차", "수행절차", "수행 절차"]:
            section = "steps"
        elif line.startswith("술기명:") and line.split(":", 1)[1].strip() != "":
            info["name"] = line.split(":", 1)[1].strip()
        elif line.startswith("과목:") and line.split(":", 1)[1].strip() != "":
            info["subject"] = line.split(":", 1)[1].strip()
        elif line.startswith("제한시간:"):
            val = to_float(line.split(":", 1)[1])
            if val > 0:
                info["limit_min"] = val
                info["limit_sec"] = int(val * 60)
        elif section == "supplies":
            text = split_step_line(line)[1].lstrip("-*• ").strip()
            for item in text.split(","):
                if item.strip() != "":
                    info["supplies"].append(item.strip())
        else:
            num, content = split_step_line(line)
            if num > 0:
                info["steps"].append({"num": len(info["steps"]) + 1, "text": content})
            elif len(info["steps"]) > 0:
                info["steps"][-1]["text"] = info["steps"][-1]["text"] + "\n" + line

    if info["name"] == "" and filename.startswith("script_") and filename.endswith(".txt"):
        info["name"] = filename[7:-4]
    return info


def load_all_scripts():
    scripts = []
    for filename in sorted(os.listdir(DATA_DIR)):
        if filename.startswith("script_") and filename.endswith(".txt"):
            with open(DATA_DIR + "/" + filename, "r", encoding=FILE_ENC) as f:
                scripts.append(parse_script_lines(f.readlines(), filename))
    return scripts


def find_script(skill_name):
    for s in load_all_scripts():
        if s["name"] == skill_name:
            return s
    return None


def steps_to_text(script):
    lines = []
    for step in script["steps"]:
        lines.append(str(step["num"]) + ". " + step["text"])
    return "\n".join(lines)


def save_script(script):
    lines = [
        "술기명: " + script["name"],
        "과목: " + script["subject"],
        "제한시간: " + f"{script['limit_min']:g}",
        "", "[준비물]",
    ]
    for item in script["supplies"]:
        lines.append("- " + item)
    lines = lines + ["", "[대본]"]
    for step in script["steps"]:
        lines.append(str(step["num"]) + ". " + step["text"])
    with open(DATA_DIR + "/" + script["file"], "w", encoding=FILE_ENC) as f:
        f.write("\n".join(lines) + "\n")


# 술기별 글(대본 메모, 구두 지식)을 읽는다. kind 는 "memo" 또는 "oral"
def load_note(skill_name, kind):
    filename = kind + "_" + skill_name + ".txt"      # 예) memo_근육주사.txt
    if filename not in os.listdir(DATA_DIR):         # 아직 쓴 적이 없으면 빈 글
        return ""
    with open(DATA_DIR + "/" + filename, "r", encoding=FILE_ENC) as f:
        return f.read()


# 술기별 글을 저장한다. 같은 이름의 파일이 있으면 덮어쓴다
def save_note(skill_name, kind, text):
    filename = kind + "_" + skill_name + ".txt"
    with open(DATA_DIR + "/" + filename, "w", encoding=FILE_ENC) as f:
        f.write(text.strip())


# ---------- 3. 연습 기록 CSV & 실수 통계 (7장, 10장) ----------
def load_logs():
    logs = []
    if "practice_log.csv" not in os.listdir(DATA_DIR):
        return logs
    with open(LOG_FILE, "r", encoding=FILE_ENC, newline="") as f:
        for row in csv.reader(f):
            if len(row) < len(LOG_HEADER) or row == LOG_HEADER:
                continue
            item = {}
            for i in range(len(LOG_HEADER)):
                item[LOG_HEADER[i]] = row[i]
            logs.append(item)
    return logs


def save_all_logs(logs):
    with open(LOG_FILE, "w", encoding=FILE_ENC, newline="") as f:
        writer = csv.writer(f)
        writer.writerow(LOG_HEADER)
        for item in logs:
            row = []
            for key in LOG_HEADER:
                row.append(item[key])
            writer.writerow(row)


def count_mistakes(logs, skill_name):
    counts = {}
    for row in logs:
        if row["술기명"] != skill_name:
            continue
        for num in parse_missed_nums(row["실수단계"]):
            counts[num] = counts.get(num, 0) + 1
    return counts


def top_mistakes(counts):
    pairs = sorted(counts.items(), key=lambda x: x[1], reverse=True)
    result = []
    for num, cnt in pairs[:3]:
        result.append(num)
    return result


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


def find_log_view(logs, log_id):
    for v in build_log_views(logs, logs[log_id - 1]["술기명"]):
        if v["id"] == log_id:
            return v
    return None


# ---------- 4. Pandas 요약 & Matplotlib 그래프 (11장, 12장) ----------
def load_df():
    if "practice_log.csv" not in os.listdir(DATA_DIR):
        return pd.DataFrame(columns=LOG_HEADER)
    df = pd.read_csv(LOG_FILE, encoding=FILE_ENC)
    df["소요시간"] = pd.to_numeric(df["소요시간"], errors="coerce")
    df["제한시간"] = pd.to_numeric(df["제한시간"], errors="coerce")
    return df


def summarize_skill(df, skill_name):
    sub = df[df["술기명"] == skill_name]
    if len(sub) == 0:
        return {"count": 0, "pass_count": 0, "avg": "", "best": ""}
    passed = sub[sub["결과"] == "성공"]
    best_src = passed if len(passed) > 0 else sub
    return {"count": len(sub), "pass_count": len(passed),
            "avg": time_text(int(sub["소요시간"].mean())), "best": time_text(int(best_src["소요시간"].min()))}


def draw_time_chart(df, skill_name):
    sub = df[df["술기명"] == skill_name]
    if len(sub) == 0:
        return
    rounds = list(range(1, len(sub) + 1))
    plt.figure(figsize=(6, 3.6))
    plt.plot(rounds, list(sub["소요시간"] / 60), marker="o", linewidth=2.5, markersize=7, color="#0f9d8a", label="소요시간")
    plt.plot(rounds, list(sub["제한시간"] / 60), linestyle="--", linewidth=2, color="#ff6b6b", label="제한시간")
    plt.title("회차별 소요시간 (분)", fontsize=13, pad=10)
    plt.xticks(rounds)
    plt.grid(True, linestyle=":", alpha=0.5)
    plt.legend()
    plt.tight_layout()
    plt.savefig("static/chart_time.png", dpi=130)
    plt.close()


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
    plt.yticks(range(0, max(values) + 1))
    plt.grid(axis="y", linestyle=":", alpha=0.5)
    plt.tight_layout()
    plt.savefig("static/chart_missed.png", dpi=130)
    plt.close()


def make_skill_card(script, df, logs):
    s = summarize_skill(df, script["name"])
    return {"name": script["name"], "subject": script["subject"], "count": s["count"],
            "pass_count": s["pass_count"], "top_missed": top_mistakes(count_mistakes(logs, script["name"]))}


# ---------- 5. 화면 연결 (Flask 라우트 1~9번) ----------
@app.route("/")
def home():
    logs = load_logs()
    df = load_df()
    query = request.args.get("q", "").strip()
    subjects = {}
    cards = []
    for s in load_all_scripts():
        subjects[s["subject"]] = subjects.get(s["subject"], 0) + 1
        if query == "" or query.lower() in (s["name"] + " " + s["subject"]).lower():
            cards.append(make_skill_card(s, df, logs))
    show_all = query != "" or "all" in request.args
    return render_template("home.html", subjects=subjects, cards=cards, query=query, show_all=show_all)


@app.route("/subject/<subject_name>")
def subject_page(subject_name):
    logs = load_logs()
    df = load_df()
    cards = []
    for s in load_all_scripts():
        if s["subject"] == subject_name:
            cards.append(make_skill_card(s, df, logs))
    return render_template("subject.html", subject_name=subject_name, cards=cards)


@app.route("/skill/<skill_name>")
def skill_page(skill_name):
    script = find_script(skill_name)
    if script is None:
        return redirect(url_for("home"))
    logs = load_logs()
    views = build_log_views(logs, skill_name)
    views.reverse()
    return render_template("skill.html", script=script, tab=request.args.get("tab", "script"), logs=views,
                           missed=count_mistakes(logs, skill_name), summary=summarize_skill(load_df(), skill_name),
                           memo=load_note(skill_name, "memo"), oral=load_note(skill_name, "oral"))


# 술기 화면에서 쓴 대본 메모(memo)나 구두 지식(oral)을 저장하고 술기 화면으로 돌아간다
@app.route("/skill/<skill_name>/note/<kind>", methods=["POST"])
def note_save(skill_name, kind):
    if find_script(skill_name) is not None and kind in ["memo", "oral"]:
        save_note(skill_name, kind, request.form.get("text", "").replace("\r", ""))
    return redirect(url_for("skill_page", skill_name=skill_name))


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
        skill = logs[-1]["술기명"]
    counts = count_mistakes(logs, skill)
    has_chart = len(df[df["술기명"] == skill]) > 0
    if has_chart:
        draw_time_chart(df, skill)
        if len(counts) > 0:
            draw_mistake_chart(counts)
    return render_template(
        "data.html", rows=rows, skill=skill, has_chart=has_chart,
        has_missed_chart=len(counts) > 0, total_count=len(df),
        total_pass=len(df[df["결과"] == "성공"]), stamp=time.strftime("%H%M%S"),
    )


@app.route("/practice/<skill_name>")
def practice_page(skill_name):
    script = find_script(skill_name)
    if script is None:
        return redirect(url_for("home"))
    return render_template("practice.html", script=script, missed=count_mistakes(load_logs(), skill_name))


@app.route("/practice/<skill_name>", methods=["POST"])
def practice_finish(skill_name):
    script = find_script(skill_name)
    if script is None:
        return redirect(url_for("home"))
    elapsed_str = request.form.get("elapsed", "0").strip()
    elapsed = int(elapsed_str) if elapsed_str.isdigit() else 0
    if elapsed <= 0:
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


@app.route("/review/<int:log_id>")
def review_page(log_id):
    logs = load_logs()
    if log_id < 1 or log_id > len(logs):
        return redirect(url_for("home"))
    log = find_log_view(logs, log_id)
    script = find_script(log["skill"])
    steps = script["steps"] if script is not None else []
    return render_template("review.html", log=log, steps=steps)


@app.route("/review/<int:log_id>", methods=["POST"])
def review_save(log_id):
    logs = load_logs()
    if log_id < 1 or log_id > len(logs):
        return redirect(url_for("home"))
    row = logs[log_id - 1]
    saved_stamps = {}
    for part in row["실수단계"].split(";"):
        if part != "":
            saved_stamps[part.split("@")[0]] = part
    final_missed = []
    for num_str in request.form.getlist("missed"):
        if num_str.isdigit():
            final_missed.append(saved_stamps.get(num_str, num_str))
    row["결과"] = judge(int(to_float(row["소요시간"])), int(to_float(row["제한시간"])), len(final_missed))
    row["실수단계"] = ";".join(final_missed)
    row["메모"] = request.form.get("memo", "").strip()
    save_all_logs(logs)
    return redirect(url_for("result_page", log_id=log_id))


@app.route("/result/<int:log_id>")
def result_page(log_id):
    logs = load_logs()
    if log_id < 1 or log_id > len(logs):
        return redirect(url_for("home"))
    return render_template("result.html", log=find_log_view(logs, log_id))


@app.route("/log/<int:log_id>/delete", methods=["POST"])
def log_delete(log_id):
    logs = load_logs()
    if log_id < 1 or log_id > len(logs):
        return redirect(url_for("home"))
    removed = logs.pop(log_id - 1)
    save_all_logs(logs)
    return redirect(url_for("skill_page", skill_name=removed["술기명"], tab="logs"))


@app.route("/edit")
def edit_page():
    script = find_script(request.args.get("skill", ""))
    is_new = script is None
    if is_new:
        script = parse_script_lines([])
        script["subject"] = request.args.get("subject", DEFAULT_SUBJECT)
    return render_template("edit.html", script=script, is_new=is_new,
                           supplies_text="\n".join(script["supplies"]), steps_text=steps_to_text(script), message="")

@app.route("/edit", methods=["POST"])
def edit_save():
    supplies_in = request.form.get("supplies", "")
    steps_in = request.form.get("steps", "")
    old_name = request.form.get("old_name", "").strip()
    lines = ["술기명: " + request.form.get("name", "").strip(), "과목: " + request.form.get("subject", "").strip(),
             "제한시간: " + request.form.get("limit", "10").strip(), "[준비물]"]
    lines = lines + supplies_in.split("\n") + ["[대본]"] + steps_in.split("\n")
    script = parse_script_lines(lines)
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
        script["name"] = old["name"]
    save_script(script)
    return redirect(url_for("skill_page", skill_name=script["name"]))

@app.route("/delete/<skill_name>", methods=["POST"])
def script_delete(skill_name):
    script = find_script(skill_name)
    if script is not None:
        os.remove(DATA_DIR + "/" + script["file"])
    return redirect(url_for("home"))

if __name__ == "__main__":
    app.config["TEMPLATES_AUTO_RELOAD"] = True
    app.run(host="0.0.0.0", port=5050, debug=False)
