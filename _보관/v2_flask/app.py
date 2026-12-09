# =============================================================
# app.py  —  홀 매니저 (Flask)
#
# 브라우저의 요청을 받아서 → 주방장(파이썬 로직 모듈)에게 일을 시키고 → 화면을 돌려준다.
#
#   보기 주소 (GET)   : 파이썬이 데이터를 읽어서 HTML 화면에 채워 보낸다 (templates 폴더)
#   하기 주소 (POST)  : 화면의 <form>에서 '저장' 같은 버튼을 누르면 온다.
#                       파이썬이 처리·저장한 뒤, 다음 화면 주소로 보낸다 (redirect)
#   파일 주소          : 녹화 파일, 소리 파일, 그래프 그림을 보내 준다
#
# 실행 방법:  python app.py   →   브라우저에서 http://127.0.0.1:5050
# =============================================================
import os
import mimetypes
import threading
from flask import (Flask, render_template, request, redirect,
                   send_from_directory, url_for, abort)

import data_manager as dm      # 주방장 ②: txt·CSV·녹화 파일 저장과 불러오기
import script_parser as sp     # 주방장 ①: 대본 텍스트 해석
import stickers as st          # 주방장 ③: 성공 판정, 스티커, 배지
import analysis as an          # 주방장 ④: pandas 분석, matplotlib 그래프

PORT = 5050    # 맥은 5000번을 에어플레이가 쓰고 있어서 5050번을 쓴다

# 설정에서 고를 수 있는 값들: (저장되는 값, 화면에 보이는 이름) 튜플의 리스트
# ※ 테마·폰트는 임시 값이다. 피그마에서 정해지면 여기와 static/style.css를 함께 고친다.
THEMES = [("light", "밝게"), ("dark", "어둡게")]
FONTS = [("gothic", "고딕"), ("myeongjo", "명조"), ("nanum", "나눔고딕")]
SIZES = [("18", "작게"), ("22", "보통"), ("26", "크게"), ("32", "아주 크게")]
SPEEDS = [("0.8", "느리게"), ("1.0", "보통"), ("1.2", "조금 빠르게"), ("1.5", "빠르게")]
RECORD_MODES = [("video", "영상"), ("audio", "음성만"), ("none", "안 함")]

# 설정 항목 이름 → 고를 수 있는 값 목록 (딕셔너리)
SETTING_CHOICES = {"테마": THEMES, "폰트": FONTS, "대본글자크기": SIZES,
                   "음성속도": SPEEDS, "녹화방식": RECORD_MODES}

TABS = ["script", "logs", "memos", "stats"]       # 술기 화면의 탭 이름들
CHART_TEXT_COLORS = {"light": "#222222", "dark": "#eeeeee"}    # 그래프 글자 색 (테마별)

# 올릴 수 있는 녹화·녹음 파일의 확장자
VIDEO_EXT = ["mp4", "webm", "mov", "m4v"]
AUDIO_EXT = ["m4a", "mp3", "wav", "ogg"]

app = Flask(__name__)
dm.prepare_folders()
mimetypes.add_type("audio/mp4", ".m4a")     # m4a 파일을 브라우저가 소리로 알아보게 한다

# 그래프는 한 번에 하나씩만 그리도록 잠그는 자물쇠
# (matplotlib은 두 그래프를 동시에 그리면 서로 섞일 수 있다)
chart_lock = threading.Lock()


# -------------------------------------------------------------
# 도우미 함수
# -------------------------------------------------------------
def choice_values(choices):
    """[("light", "밝게"), ...] 에서 앞의 값만 모아 리스트로 돌려준다."""
    values = []
    for value, label in choices:
        values.append(value)
    return values


def empty_script(name):
    """내용이 없는 빈 대본 딕셔너리"""
    return {"술기명": name, "제한시간": sp.DEFAULT_LIMIT,
            "준비물": [], "단계": [], "안내": []}


def load_script(skill):
    """대본 파일을 읽고 해석해서 딕셔너리로 돌려준다. 그런 대본이 없으면 None."""
    if skill not in dm.list_skills():
        return None
    script = sp.parse_script(dm.read_script(skill))
    script["술기명"] = skill          # 화면에서는 파일 이름을 술기 이름으로 쓴다
    return script


def media_urls(text):
    """'data/recordings/a.mp4;data/recordings/b.mp4' → ['/media/a.mp4', '/media/b.mp4']"""
    urls = []
    for path in dm.split_paths(text):
        urls.append(url_for("media", file_name=os.path.basename(path)))
    return urls


def my_voice_url(skill):
    """내 목소리로 녹음한 보이스오버 파일의 주소. 없으면 빈 문자열."""
    mine = dm.find_voiceover(skill)
    if mine == "":
        return ""
    return url_for("voice_file", file_name=mine)


def log_view(row):
    """CSV에서 읽은 기록 한 줄을 화면에 보여 주기 좋은 모양으로 바꾼다."""
    return {
        "id": row["회차ID"],
        "날짜": row["날짜"],
        "술기명": row["술기명"],
        "회차": row["회차"],
        "소요": an.format_time(st.to_float(row["소요시간"])),
        "제한": an.format_time(st.to_float(row["제한시간"])),
        "시간초과": st.to_float(row["소요시간"]) > st.to_float(row["제한시간"]),
        "결과": row["결과"],                       # 빈 문자열이면 아직 기록을 다 안 쓴 회차
        "실수단계": dm.split_numbers(row["실수단계"]),
        "메모": row["메모"],
        "스티커": row["스티커"],
        "영상": media_urls(row["영상"]),
        "녹음": media_urls(row["녹음"]),
    }


def split_memos(skill):
    """메모를 '술기 전체 메모' 리스트와 '단계별 메모' 딕셔너리로 나눈다.
    결과는 (전체 메모 리스트, {단계 번호: [메모, ...]}) 튜플."""
    whole = []
    by_step = {}
    for memo in dm.memos_of_skill(skill):
        step = 0
        if memo["단계"].isdigit():
            step = int(memo["단계"])
        if step == 0:
            whole.append(memo)
        else:
            if step not in by_step:
                by_step[step] = []
            by_step[step].append(memo)
    return whole, by_step


def file_ext(file_name):
    """파일 이름에서 확장자를 꺼낸다. 허용 목록에 없으면 빈 문자열."""
    name = file_name.lower()
    if "." in name:
        ext = name.split(".")[-1]
        if ext in VIDEO_EXT or ext in AUDIO_EXT:
            return ext
    return ""


def save_upload(field, skill, kind):
    """폼의 파일 칸(field)으로 올라온 파일을 저장하고 경로를 돌려준다. 없으면 빈 문자열.
    kind: '영상' 또는 '녹음'"""
    if field not in request.files:
        return ""
    upload = request.files[field]
    ext = file_ext(upload.filename)
    if ext == "":
        return ""
    return dm.save_recording(upload.read(), skill, kind, ext)


def next_round(skill):
    """이 술기의 다음 회차 번호 (지금까지 가장 큰 회차 + 1)"""
    biggest = 0
    for row in dm.logs_of_skill(skill):
        number = int(st.to_float(row["회차"]))
        if number > biggest:
            biggest = number
    return biggest + 1


def new_badges_of(log_id):
    """이 회차에서 새로 얻은 배지들: (이 회차까지 얻은 배지) - (이 회차 전까지 얻은 배지)"""
    before_rows = []
    after_rows = []
    for row in dm.load_log():
        after_rows.append(row)
        if row["회차ID"] == log_id:
            break                                  # 이 회차까지만 본다
        before_rows.append(row)
    new_names = st.earned_badges(after_rows) - st.earned_badges(before_rows)   # 셋의 차집합

    badges = []
    for name in sorted(new_names):
        badge = st.badge_info(name)                # (이름, 이모지, 설명) 튜플
        badges.append({"이름": badge[0], "이모지": badge[1], "설명": badge[2]})
    return badges


def edit_values(script, old_name):
    """대본 편집 화면의 입력 칸에 채울 값들을 딕셔너리로 만든다."""
    steps = []                                     # 단계 내용만 모은 리스트
    for step in script["단계"]:
        steps.append(step["내용"])
    if len(steps) == 0:
        steps.append("")                           # 새 대본이면 빈 줄 하나로 시작
    return {
        "old_name": old_name,
        "name": script["술기명"],
        "limit": sp.number_text(script["제한시간"]),
        "supplies": "\n".join(script["준비물"]),
        "steps": steps,
    }


@app.context_processor
def common_values():
    """모든 화면(HTML)에 공통으로 넘겨 주는 값: 설정, 지금까지 모은 스티커 수"""
    count = 0
    for row in dm.load_log():
        if row["스티커"] != "":
            count += 1
    return {"settings": dm.load_settings(), "sticker_count": count}


@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), 404


# -------------------------------------------------------------
# 홈 · 술기 화면
# -------------------------------------------------------------
@app.route("/")
def home():
    """홈: 내 술기 목록"""
    all_logs = dm.load_log()
    cards = []
    for skill in dm.list_skills():
        script = load_script(skill)
        rows = []
        for row in all_logs:
            if row["술기명"] == skill:
                rows.append(row)
        card = an.skill_summary(rows)             # 회독, 성공, 최근 연습일, 자주 실수 단계
        card["이름"] = skill
        card["제한시간"] = sp.number_text(script["제한시간"])
        card["단계수"] = len(script["단계"])
        cards.append(card)
    return render_template("home.html", cards=cards)


@app.route("/skill/<skill>")
def skill_page(skill):
    """술기 하나: 대본 / 지난 회차 / 메모 / 통계 탭.  주소 끝의 ?tab=logs 로 탭을 고른다."""
    script = load_script(skill)
    if script is None:
        abort(404)
    tab = request.args.get("tab", "script")
    if tab not in TABS:
        tab = "script"

    rows = dm.logs_of_skill(skill)
    logs = []
    for row in rows:
        logs.append(log_view(row))
    logs.reverse()                                 # 최근 회차가 위로 오게
    whole_memos, step_memos = split_memos(skill)
    return render_template(
        "skill.html", script=script, tab=tab, logs=logs,
        limit_text=sp.number_text(script["제한시간"]),
        summary=an.skill_summary(rows),
        missed=an.count_missed_steps(rows),        # {단계 번호: 실수 횟수}
        whole_memos=whole_memos, step_memos=step_memos,
        memo_step=request.args.get("step", "0"),   # 메모 칸에 미리 골라 둘 단계
        my_voice=my_voice_url(skill))


# -------------------------------------------------------------
# 연습: 준비 → 연습 중 → (연습 끝) → 회차 기록 → 결과
# -------------------------------------------------------------
@app.route("/practice/<skill>")
def practice_ready(skill):
    """연습 준비: 준비물 체크, 녹화 방식 고르기"""
    script = load_script(skill)
    if script is None:
        abort(404)
    return render_template("practice.html", script=script, modes=RECORD_MODES,
                           limit_text=sp.number_text(script["제한시간"]))


@app.route("/practice/<skill>/run")
def practice_run(skill):
    """연습 중: 큰 대본 + 타이머 + 녹화.  화면의 '시작'을 누르면 타이머와 녹화가 함께 시작된다."""
    script = load_script(skill)
    if script is None:
        abort(404)

    settings = dm.load_settings()
    mode = request.args.get("mode", settings["녹화방식"])
    if mode not in choice_values(RECORD_MODES):
        mode = "none"
    settings["녹화방식"] = mode                    # 다음에도 같은 방식이 골라져 있게 저장
    dm.save_settings(settings)

    whole_memos, step_memos = split_memos(skill)
    return render_template(
        "run.html", script=script, mode=mode,
        limit_sec=int(script["제한시간"] * 60),
        limit_text=an.format_time(script["제한시간"] * 60),
        missed=an.count_missed_steps(dm.logs_of_skill(skill)),
        step_memos=step_memos, my_voice=my_voice_url(skill))


@app.route("/practice/<skill>/finish", methods=["POST"])
def practice_finish(skill):
    """'연습 끝'을 누르면 온다. 회차를 저장한 뒤 회차 기록 화면으로 보낸다."""
    script = load_script(skill)
    if script is None:
        abort(404)

    # 화면의 타이머가 잰 소요시간(초). 잠깐 멈춘 시간은 빠져 있다 (static/timer.js)
    elapsed = st.to_float(request.form.get("elapsed", "0"))
    if elapsed <= 0:                               # '시작'을 누르지 않았으면 기록하지 않는다
        return redirect(url_for("practice_run", skill=skill))

    row = {
        "회차ID": dm.make_id(),
        "날짜": dm.now_text(),
        "술기명": skill,
        "회차": str(next_round(skill)),
        "소요시간": str(int(elapsed)),
        "제한시간": str(int(script["제한시간"] * 60)),
        "결과": "",                                # 실수 단계를 적은 뒤에 판정한다
        "실수단계": "",
        "메모": "",
        "영상": save_upload("video", skill, "영상"),
        "녹음": save_upload("audio", skill, "녹음"),
        "스티커": "",
    }
    dm.add_log(row)
    return redirect(url_for("review_page", log_id=row["회차ID"]))


@app.route("/review/<log_id>")
def review_page(log_id):
    """회차 기록 / 다시 보기: 영상·녹음을 보면서 실수한 단계와 메모를 적는다."""
    row = dm.get_log(log_id)
    if row is None:
        abort(404)
    script = load_script(row["술기명"])
    if script is None:                     # 대본이 지워진 기록이면 단계 없이 보여 준다
        script = empty_script(row["술기명"])
    return render_template("review.html", log=log_view(row), script=script,
                           is_new=row["결과"] == "")


@app.route("/review/<log_id>", methods=["POST"])
def review_save(log_id):
    """실수 단계와 메모를 저장한다: 결과 판정 → 스티커 → CSV 고치기"""
    row = dm.get_log(log_id)
    if row is None:
        abort(404)

    numbers = set()                                 # 셋에 넣어서 중복을 없앤다
    for value in request.form.getlist("missed"):    # 체크한 단계 번호들
        if value.isdigit():
            numbers.add(int(value))
    missed = sorted(numbers)

    was_new = row["결과"] == ""                     # 처음 적는 회차인지
    result = st.judge_result(st.to_float(row["소요시간"]), st.to_float(row["제한시간"]), len(missed))
    sticker = row["스티커"]
    if result != "성공":
        sticker = ""                                # 성공이 아니면 스티커가 없다
    elif sticker == "":
        sticker = st.give_sticker(result)           # 성공이면 스티커를 한 장 뽑는다

    dm.update_log(log_id, "실수단계", dm.join_numbers(missed))
    dm.update_log(log_id, "메모", request.form.get("memo", "").strip())
    dm.update_log(log_id, "결과", result)
    dm.update_log(log_id, "스티커", sticker)

    if was_new:
        return redirect(url_for("result_page", log_id=log_id))
    return redirect(url_for("review_page", log_id=log_id))


@app.route("/review/<log_id>/attach", methods=["POST"])
def review_attach(log_id):
    """다른 기기로 찍은 영상·녹음 파일을 이 회차에 붙인다."""
    row = dm.get_log(log_id)
    if row is None:
        abort(404)
    if "file" in request.files:
        ext = file_ext(request.files["file"].filename)
        column = ""
        if ext in VIDEO_EXT:
            column = "영상"
        elif ext in AUDIO_EXT:
            column = "녹음"
        if column != "":
            path = dm.save_recording(request.files["file"].read(), row["술기명"], column, ext)
            paths = dm.split_paths(row[column])     # 이미 있던 파일 목록에 하나 더한다
            paths.append(path)
            dm.update_log(log_id, column, ";".join(paths))
    return redirect(url_for("review_page", log_id=log_id))


@app.route("/result/<log_id>")
def result_page(log_id):
    """결과: 성공이면 스티커, 아니면 응원 문구. 새로 얻은 배지도 보여 준다."""
    row = dm.get_log(log_id)
    if row is None:
        abort(404)
    message = ""
    if row["결과"] != "성공":
        message = st.cheer_message()
    return render_template("result.html", log=log_view(row), message=message,
                           new_badges=new_badges_of(log_id))


@app.route("/log/<log_id>/delete", methods=["POST"])
def log_delete(log_id):
    """기록 한 회차를 지운다. (붙어 있던 녹화·녹음 파일도 함께)"""
    row = dm.get_log(log_id)
    if row is None:
        abort(404)
    dm.delete_log(log_id)
    return redirect(url_for("skill_page", skill=row["술기명"], tab="logs"))


# -------------------------------------------------------------
# 메모
# -------------------------------------------------------------
@app.route("/memo/add", methods=["POST"])
def memo_add():
    """메모를 추가한다. 단계가 0이면 술기 전체 메모, 숫자면 그 단계의 메모."""
    skill = request.form.get("skill", "")
    content = request.form.get("content", "").strip()
    step = request.form.get("step", "0")
    if skill not in dm.list_skills():
        abort(404)
    if not step.isdigit():
        step = "0"
    if content != "":
        dm.add_memo(skill, int(step), content)
    return redirect(url_for("skill_page", skill=skill, tab="memos"))


@app.route("/memo/<memo_id>/delete", methods=["POST"])
def memo_delete(memo_id):
    dm.delete_memo(memo_id)
    return redirect(url_for("skill_page", skill=request.form.get("skill", ""), tab="memos"))


# -------------------------------------------------------------
# 대본 편집 · 인쇄
# -------------------------------------------------------------
@app.route("/edit")
def edit_new():
    """새 대본 만들기"""
    return render_template("edit.html", values=edit_values(empty_script(""), ""),
                           log_count=0, message="")


@app.route("/edit/<skill>")
def edit_page(skill):
    """대본 편집"""
    script = load_script(skill)
    if script is None:
        abort(404)
    return render_template("edit.html", values=edit_values(script, skill),
                           log_count=len(dm.logs_of_skill(skill)), message="")


@app.route("/edit/import", methods=["POST"])
def edit_import():
    """txt 파일을 올리면 해석해서 편집 칸에 채워 보여 준다. (아직 저장은 안 한다)"""
    old_name = request.form.get("old_name", "")
    if "file" not in request.files or request.files["file"].filename == "":
        return redirect(url_for("edit_new"))
    text = dm.decode_text(request.files["file"].read())
    script = sp.parse_script(text)
    if script["술기명"] == "":
        script["술기명"] = old_name
    message = "파일을 불러왔어요. 내용을 확인하고 '저장'을 눌러 주세요."
    if len(script["단계"]) == 0:
        message = "번호가 붙은 단계를 찾지 못했어요. '1. 손위생을 한다.'처럼 번호를 붙여 주세요."
    return render_template("edit.html", values=edit_values(script, old_name),
                           log_count=len(dm.logs_of_skill(old_name)), message=message)


@app.route("/edit/save", methods=["POST"])
def edit_save():
    """편집 화면에서 적은 내용을 대본 txt 파일로 저장한다."""
    old_name = request.form.get("old_name", "")
    name = dm.safe_name(request.form.get("name", ""))
    limit = sp.get_number(request.form.get("limit", ""), 0)
    supplies = sp.supplies_from_text(request.form.get("supplies", ""))
    steps = sp.clean_steps(request.form.getlist("step"))    # 단계 칸들이 리스트로 온다
    skills = dm.list_skills()

    # 잘못된 곳이 있으면 안내 문구와 함께 편집 화면을 다시 보여 준다 (적은 내용은 그대로 둔다)
    message = ""
    if name == "":
        message = "술기 이름을 적어 주세요."
    elif limit <= 0:
        message = "제한시간은 0보다 큰 숫자로 적어 주세요."
    elif len(steps) == 0:
        message = "대본 단계를 하나 이상 적어 주세요."
    elif name != old_name and name in skills:
        message = "같은 이름의 대본이 이미 있어요."
    if message != "":
        values = {"old_name": old_name, "name": request.form.get("name", ""),
                  "limit": request.form.get("limit", ""),
                  "supplies": request.form.get("supplies", ""),
                  "steps": request.form.getlist("step")}
        if len(values["steps"]) == 0:
            values["steps"] = [""]
        return render_template("edit.html", values=values, message=message,
                               log_count=len(dm.logs_of_skill(old_name)))

    if old_name in skills and old_name != name:
        dm.rename_skill(old_name, name)            # 이름이 바뀌면 기록·메모의 술기명도 함께 바꾼다
    dm.save_script(name, sp.build_script_text(name, limit, supplies, steps))
    return redirect(url_for("skill_page", skill=name))


@app.route("/script/<skill>/delete", methods=["POST"])
def script_delete(skill):
    """대본을 지운다. (연습 기록과 스티커는 남겨 둔다)"""
    if skill not in dm.list_skills():
        abort(404)
    dm.delete_script(skill)
    dm.delete_voiceover(skill)
    return redirect(url_for("home"))


@app.route("/print/<skill>")
def print_page(skill):
    """인쇄용 화면. 무엇을 넣을지는 주소의 ?supplies=1&memos=1&check=1&size=13 으로 받는다."""
    script = load_script(skill)
    if script is None:
        abort(404)
    options = {"supplies": True, "memos": False, "check": False, "size": "13"}
    if "chosen" in request.args:                   # 옵션 폼에서 고른 경우
        options["supplies"] = "supplies" in request.args
        options["memos"] = "memos" in request.args
        options["check"] = "check" in request.args
        if request.args.get("size") in ["11", "13", "16"]:
            options["size"] = request.args.get("size")
    whole_memos, step_memos = split_memos(skill)
    return render_template("print.html", script=script, options=options,
                           limit_text=sp.number_text(script["제한시간"]),
                           whole_memos=whole_memos, step_memos=step_memos)


# -------------------------------------------------------------
# 보이스오버
# -------------------------------------------------------------
# 기계 음성은 브라우저가 읽어 준다 (static/voice.js). 여기서는 내 목소리 녹음만 다룬다.
@app.route("/voice/<skill>/record")
def voice_record(skill):
    """내 목소리 녹음 화면: 대본을 보며 읽는다."""
    script = load_script(skill)
    if script is None:
        abort(404)
    return render_template("voice_record.html", script=script)


@app.route("/voice/<skill>/save", methods=["POST"])
def voice_save(skill):
    """내 목소리 녹음(직접 녹음했거나 파일로 올린 것)을 저장한다. 술기마다 1개."""
    if skill not in dm.list_skills():
        abort(404)
    if "audio" in request.files:
        ext = file_ext(request.files["audio"].filename)
        if ext != "":
            dm.save_voiceover(skill, request.files["audio"].read(), ext)
    return redirect(url_for("skill_page", skill=skill))


@app.route("/voice/<skill>/delete", methods=["POST"])
def voice_delete(skill):
    dm.delete_voiceover(skill)
    return redirect(url_for("skill_page", skill=skill))


# -------------------------------------------------------------
# 스티커판 · 설정
# -------------------------------------------------------------
@app.route("/stickers")
def stickers_page():
    """스티커판: 모은 스티커와 배지"""
    rows = dm.load_log()
    sticker_rows = []
    for row in rows:
        if row["스티커"] != "":
            sticker_rows.append({"스티커": row["스티커"], "날짜": row["날짜"][:10],
                                 "술기명": row["술기명"], "회차": row["회차"]})
    sticker_rows.reverse()                         # 최근에 받은 스티커가 앞에 오게
    earned = st.earned_badges(rows)                # 얻은 배지 이름들 (셋)
    badges = []
    for name, emoji, text in st.BADGES:
        badges.append({"이름": name, "이모지": emoji, "설명": text, "얻음": name in earned})
    return render_template("stickers.html", sticker_rows=sticker_rows, badges=badges,
                           earned_count=len(earned))


@app.route("/settings")
def settings_page():
    """설정: 테마, 폰트, 대본 글자 크기, 읽어 주는 속도"""
    return render_template("settings.html", themes=THEMES, fonts=FONTS,
                           sizes=SIZES, speeds=SPEEDS)


@app.route("/settings", methods=["POST"])
def settings_save():
    """설정을 저장한다. 고를 수 있는 값인지 확인하고 settings.csv에 쓴다."""
    settings = dm.load_settings()
    for key in SETTING_CHOICES:
        value = request.form.get(key, "")
        if value in choice_values(SETTING_CHOICES[key]):
            settings[key] = value
    dm.save_settings(settings)
    return redirect(url_for("settings_page"))


# -------------------------------------------------------------
# 파일을 보내 주는 주소
# -------------------------------------------------------------
@app.route("/media/<file_name>")
def media(file_name):
    """녹화·녹음 파일"""
    return send_from_directory(dm.RECORD_DIR, file_name)


@app.route("/voicefile/<file_name>")
def voice_file(file_name):
    """보이스오버 소리 파일"""
    return send_from_directory(dm.VOICE_DIR, file_name)


@app.route("/chart/<kind>/<skill>")
def chart(kind, skill):
    """그래프 그림(PNG). kind: 'time'(회차별 소요시간) 또는 'missed'(단계별 실수 횟수)"""
    rows = dm.logs_of_skill(skill)
    counts = an.count_missed_steps(rows)
    if len(rows) == 0 or kind not in ["time", "missed"]:
        abort(404)
    if kind == "missed" and len(counts) == 0:
        abort(404)

    theme = dm.load_settings()["테마"]
    file_name = dm.safe_name(skill) + "_" + kind + ".png"
    with chart_lock:                                # 자물쇠를 잠그고 그린다
        an.set_chart_colors(CHART_TEXT_COLORS.get(theme, "#222222"))
        if kind == "time":
            fig = an.time_trend_figure(an.make_dataframe(rows))
        else:
            fig = an.missed_steps_figure(counts)
        an.save_figure(fig, file_name)              # data/charts 폴더에 그림 파일로 저장
    return send_from_directory(dm.CHART_DIR, file_name)


# -------------------------------------------------------------
# 프로그램 시작
# -------------------------------------------------------------
if __name__ == "__main__":
    # debug=True: 파일을 고쳐서 저장하면 서버가 저절로 다시 켜진다 (개발할 때 편하다)
    app.run(host="127.0.0.1", port=PORT, debug=True)
