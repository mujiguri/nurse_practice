# =============================================================
# 나만의 술기 연습 앱 - 핵심기본간호술 자가 연습 기록·관리 앱
#
# 실행 방법 (터미널)
#   cd 이 폴더
#   streamlit run app.py
#
# 파일 구성 (9장 사용자 정의 모듈)
#   app.py            화면(메뉴, 버튼, 입력창)을 만드는 메인 파일
#   data_manager.py   파일·CSV 저장과 불러오기
#   script_parser.py  대본 텍스트 해석 (문자열 처리)
#   stickers.py       결과 판정, 스티커, 배지
#   analysis.py       pandas 분석, matplotlib 그래프
#   recorder/         웹캠 녹화 부품 (HTML/JavaScript)
# =============================================================
import os
import time
import base64
import html

import streamlit as st
import streamlit.components.v1 as components
import matplotlib.pyplot as plt

import data_manager as dm
import script_parser as sp
import stickers as sk
import analysis as an

st.set_page_config(page_title="나만의 술기 연습 앱", page_icon="🩺", layout="wide")
dm.prepare_folders()

# 웹캠 녹화 부품 불러오기 (recorder 폴더의 index.html)
video_recorder = components.declare_component(
    "video_recorder", path=os.path.join(dm.BASE_DIR, "recorder"))

# 화면 꾸미기 (CSS)
st.markdown("""
<style>
.timer-card {background:#ffffff; border:1px solid #e6e9ef; border-radius:16px;
             padding:14px 10px 8px; text-align:center;}
.timer-label {font-size:15px; color:#5c6370;}
.timer-digits {font-size:68px; font-weight:800; line-height:1.1;
               font-variant-numeric: tabular-nums;}
.timer-sub {font-size:13px; color:#8a919e;}
.step {font-size:17px; line-height:1.6; padding:6px 4px; border-bottom:1px dashed #eceef2;}
.step-num {display:inline-block; min-width:30px; font-weight:800; color:#e0567a;}
.step-memo {font-size:14px; color:#6b7280; margin-left:30px;}
.hot {background:#ffe4e8; color:#c9184a; border-radius:8px; padding:1px 7px;
      font-size:13px; font-weight:700; margin-left:6px;}
.sticker-board {display:grid; grid-template-columns:repeat(10, 1fr); gap:8px;
                background:#fff7f9; border:2px dashed #ffb3c6; border-radius:18px; padding:16px;}
.sticker-cell {aspect-ratio:1; display:flex; align-items:center; justify-content:center;
               font-size:34px; background:#ffffff; border-radius:50%;
               box-shadow:0 1px 3px rgba(0,0,0,.08);}
.sticker-empty {color:#ffd1dc; font-size:20px;}
.badge {border-radius:16px; padding:14px 8px; text-align:center; margin-bottom:12px;
        border:1px solid #e6e9ef; background:#ffffff;}
.badge-emoji {font-size:40px;}
.badge-name {font-weight:700; margin-top:4px;}
.badge-desc {font-size:12px; color:#8a919e;}
.locked {opacity:.35; filter:grayscale(1);}
.big-sticker {font-size:90px; text-align:center; line-height:1.2;}
</style>
""", unsafe_allow_html=True)


# =============================================================
# 1. 세션 상태(화면이 다시 그려져도 기억해야 하는 값) 준비
# =============================================================
def init_state():
    defaults = {
        "timer_running": False,   # 타이머가 돌아가는 중인지
        "timer_start": 0.0,       # 마지막으로 [시작]을 누른 시각
        "timer_saved": 0.0,       # [멈춤] 전까지 쌓인 시간(초)
        "attachments": [],        # 이번 회차에 첨부한 파일 [[종류, 경로], ...]
        "saved_video_ts": [],     # 이미 저장한 웹캠 녹화 표시 (중복 저장 방지)
        "saved_file_ids": [],     # 이미 저장한 녹음·업로드 파일 표시
        "round_key": 0,           # 회차를 저장할 때마다 1씩 올려서 입력칸을 새로 만든다
        "last_result": None,      # 방금 저장한 회차 결과 (축하 메시지용)
        "chosen_skill": None,     # 마지막으로 고른 술기 (메뉴를 옮겨도 기억)
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def choose_skill(label, skills, key):
    """술기 선택 상자. 메뉴를 옮겨 다녀도 마지막으로 고른 술기를 기억한다."""
    index = 0
    if st.session_state.chosen_skill in skills:
        index = skills.index(st.session_state.chosen_skill)
    skill = st.selectbox(label, skills, index=index, key=key)
    st.session_state.chosen_skill = skill
    return skill


# =============================================================
# 2. 타이머 (time 모듈)
# =============================================================
def get_elapsed():
    """지금까지 흐른 시간(초)을 계산한다."""
    elapsed = st.session_state.timer_saved
    if st.session_state.timer_running:
        elapsed += time.time() - st.session_state.timer_start
    return elapsed


def start_timer():
    if not st.session_state.timer_running:
        st.session_state.timer_start = time.time()
        st.session_state.timer_running = True


def pause_timer():
    if st.session_state.timer_running:
        st.session_state.timer_saved = get_elapsed()
        st.session_state.timer_running = False


def reset_timer():
    st.session_state.timer_running = False
    st.session_state.timer_saved = 0.0


# run_every=1 → 이 부분만 1초마다 다시 그려서 시계가 움직이게 한다
@st.fragment(run_every=1)
def timer_box(limit_minutes):
    limit_sec = limit_minutes * 60
    elapsed = int(get_elapsed())       # 초 단위로 버림 (남은 시간과 경과 시간이 딱 맞게)
    remain = limit_sec - elapsed

    # 남은 시간에 따라 색과 안내 문구를 바꾼다
    if remain < 0:
        color, label, digits = "#e5484d", "⏰ 시간 초과!", "+" + an.format_time(-remain)
    elif remain <= 60:
        color, label, digits = "#f08c00", "⚠️ 1분도 안 남았어요", an.format_time(remain)
    else:
        color, label, digits = "#1f2d3d", "남은 시간", an.format_time(remain)
    if not st.session_state.timer_running and elapsed > 0:
        label = "⏸️ 멈춤 · " + label

    st.markdown(f"""
    <div class="timer-card">
      <div class="timer-label">{label}</div>
      <div class="timer-digits" style="color:{color}">{digits}</div>
      <div class="timer-sub">경과 {an.format_time(elapsed)} / 제한 {an.format_time(limit_sec)}</div>
    </div>""", unsafe_allow_html=True)
    if limit_sec > 0:
        st.progress(min(elapsed / limit_sec, 1.0))

    col1, col2, col3 = st.columns(3)
    col1.button("▶️ 시작", on_click=start_timer, use_container_width=True,
                disabled=st.session_state.timer_running, type="primary")
    col2.button("⏸️ 멈춤", on_click=pause_timer, use_container_width=True,
                disabled=not st.session_state.timer_running)
    col3.button("🔄 리셋", on_click=reset_timer, use_container_width=True)


# =============================================================
# 3. 메뉴별 화면
# =============================================================

# ---------------- 🏠 홈 ----------------
def page_home():
    st.title("🩺 나만의 술기 연습 앱")
    st.caption("핵심기본간호술 실습시험, 혼자서도 꼼꼼하게! "
               "대본 보고 → 타이머 켜고 → 녹화하고 → 실수한 단계를 기록해요.")

    logs = dm.load_log()
    skills = dm.list_skills()
    success = 0
    sticker_count = 0
    for row in logs:
        if row["결과"] == "성공":
            success += 1
        if row["스티커"] != "":
            sticker_count += 1
    rate = f"{success / len(logs) * 100:.0f}%" if logs else "-"

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("📄 등록한 술기", f"{len(skills)}개")
    c2.metric("🔁 총 연습", f"{len(logs)}회")
    c3.metric("🎯 성공률", rate)
    c4.metric("🌟 모은 스티커", f"{sticker_count}개")

    st.subheader("📚 술기별 회독 현황")
    goal = st.slider("술기마다 목표 회독 수", 3, 30, 10)
    if not skills:
        st.info("아직 대본이 없어요. 왼쪽 메뉴의 **📄 대본 관리**에서 대본을 올려 주세요.")
    for skill in skills:
        skill_logs = []
        for row in logs:
            if row["술기명"] == skill:
                skill_logs.append(row)
        count = len(skill_logs)
        last_day = skill_logs[-1]["날짜"] if skill_logs else "아직 연습 전"
        missed = an.top_missed(an.count_missed_steps(skill_logs), 3)
        hot_text = ""
        if missed:
            numbers = []
            for number, times in missed:
                numbers.append(f"{number}번")
            hot_text = " · 🔥 자주 실수: " + ", ".join(numbers)
        st.progress(min(count / goal, 1.0),
                    text=f"**{skill}** — {count}/{goal}회독 · 최근: {last_day}{hot_text}")

    st.subheader("🕑 최근 연습")
    if not logs:
        st.caption("연습 기록이 아직 없어요.")
    for row in list(reversed(logs))[:5]:
        sticker = row["스티커"] if row["스티커"] else "▫️"
        st.markdown(f"{sticker} **{row['술기명']} {row['회차']}회차** · {row['날짜']} · "
                    f"{an.format_time(sk.to_float(row['소요시간']))} · {row['결과']}")

    with st.expander("❓ 이렇게 사용해요", expanded=not logs):
        st.markdown("""
1. **📄 대본 관리** – 학교에서 받은 대본을 txt로 올려요. (양식은 '대본 작성 양식' 탭 참고)
2. **⏱️ 연습하기** – 준비물을 체크하고, 타이머를 켜고, 웹캠 녹화나 녹음을 하면서 술기를 해요.
3. 끝나면 **빠트리거나 실수한 단계 번호**를 고르고 메모를 남겨요.
   제한시간 안에 실수 없이 끝내면 **성공 스티커**를 받아요! 🌟
4. **🎬 연습 기록**에서 영상을 다시 보고, **📊 연습 분석**에서 자주 실수하는 단계를 확인해요.
""")


# ---------------- 📄 대본 관리 ----------------
def show_script_preview(script):
    """대본 해석 결과를 짧게 보여 준다."""
    st.markdown(f"**술기명:** {script['술기명'] or '(없음)'} · "
                f"**제한시간:** {script['제한시간']:g}분 · "
                f"**준비물:** {len(script['준비물'])}개 · **단계:** {len(script['단계'])}개")
    if len(script["단계"]) == 0:
        st.warning("번호(1. 2. 3. …)가 붙은 단계를 찾지 못했어요. '대본 작성 양식' 탭을 참고해 주세요.")
    with st.expander("해석 결과 자세히 보기"):
        st.markdown("**준비물** · " + ", ".join(script["준비물"]))
        for step in script["단계"]:
            st.markdown(f"**{step['번호']}.** " + step["내용"].replace("\n", "  \n"))


def page_scripts():
    st.header("📄 대본 관리")
    tab_new, tab_edit, tab_form = st.tabs(["📤 새 대본 올리기", "✏️ 대본 보기·고치기", "📋 대본 작성 양식"])

    with tab_new:
        uploaded = st.file_uploader("대본 txt 파일을 올려 주세요", type=["txt"])
        pasted = st.text_area("또는 여기에 대본을 붙여 넣어도 돼요", height=220,
                              placeholder=sp.TEMPLATE)
        text = ""
        default_name = ""
        if uploaded is not None:
            text = dm.decode_text(uploaded.getvalue())
            default_name = uploaded.name[:-4]        # 'xxx.txt' → 'xxx'
        elif pasted.strip() != "":
            text = pasted

        if text != "":
            script = sp.parse_script(text)
            show_script_preview(script)
            name = st.text_input("저장할 술기 이름", value=script["술기명"] or default_name)
            if name in dm.list_skills():
                st.caption(f"⚠️ '{name}' 대본이 이미 있어요. 저장하면 새 내용으로 바뀌어요.")
            if st.button("💾 대본 저장", type="primary"):
                if dm.safe_name(name) == "":
                    st.error("술기 이름을 입력해 주세요.")
                else:
                    dm.save_script(name, text)
                    st.success(f"'{name}' 대본을 저장했어요! 이제 ⏱️ 연습하기에서 고를 수 있어요.")

    with tab_edit:
        skills = dm.list_skills()
        if not skills:
            st.info("저장된 대본이 없어요.")
        else:
            skill = choose_skill("대본 고르기", skills, "edit_skill")
            left, right = st.columns([3, 2])
            with left:
                new_text = st.text_area("대본 내용 (고친 뒤 저장을 눌러요)",
                                        value=dm.read_script(skill), height=460,
                                        key="edit_text_" + skill)
                if st.button("💾 수정 내용 저장", type="primary"):
                    dm.save_script(skill, new_text)
                    st.success("저장했어요!")
            with right:
                st.markdown("##### 미리 보기")
                show_script_preview(sp.parse_script(new_text))
                st.divider()
                sure = st.checkbox(f"'{skill}' 대본을 정말 지울래요")
                if st.button("🗑️ 대본 삭제", disabled=not sure):
                    dm.delete_script(skill)
                    st.rerun()

    with tab_form:
        st.markdown("""
**대본 txt 파일 쓰는 법**
- `술기명:` 과 `제한시간:`(분)을 맨 위에 적어요.
- `[준비물]` 아래에는 준비물을 한 줄에 하나씩(또는 쉼표로 이어서) 적어요.
- `[대본]` 아래에는 **번호를 붙여서** 단계를 적어요. (`1.` 또는 `1)` 모두 돼요)
- 번호 없는 줄(환자에게 하는 말 등)은 바로 앞 단계에 이어 붙어요.
- `#`으로 시작하는 줄은 무시돼요.
""")
        st.code(sp.TEMPLATE, language="text")
        st.download_button("📥 양식 파일 내려받기", data=sp.TEMPLATE.encode("utf-8"),
                           file_name="대본양식.txt", mime="text/plain")


# ---------------- ⏱️ 연습하기 ----------------
def show_last_result():
    """방금 저장한 회차의 결과를 보여 준다. (성공이면 풍선과 스티커!)"""
    result = st.session_state.last_result
    if result is None:
        return
    if result["결과"] == "성공":
        st.balloons()
        st.toast(f"🎉 성공! 스티커 {result['스티커']} 획득!")    # 화면 구석에 잠깐 뜨는 알림
        st.markdown(f"<div class='big-sticker'>{result['스티커']}</div>", unsafe_allow_html=True)
        st.success(f"🎉 {result['술기명']} {result['회차']}회차 **성공!** "
                   f"({an.format_time(result['소요시간'])}) 스티커를 받았어요!")
    else:
        st.toast(f"💾 {result['회차']}회차 기록 완료 · {result['결과']}")
        st.warning(f"{result['술기명']} {result['회차']}회차 기록 완료 · 결과: **{result['결과']}** "
                   f"({an.format_time(result['소요시간'])})  \n{sk.cheer_message()}")
    for name in result["새배지"]:
        badge = sk.badge_info(name)
        st.info(f"🏅 새 배지를 얻었어요! **{badge[1]} {badge[0]}** — {badge[2]}")
    st.session_state.last_result = None


def show_supplies(skill, script):
    supplies = script["준비물"]
    if not supplies:
        st.caption("🧺 대본에 [준비물]이 없어요.")
        return
    # 체크박스마다 이름표(key)를 붙이고, 몇 개가 체크됐는지 먼저 센다
    keys = []
    checked = 0
    for i in range(len(supplies)):
        key = f"supply_{skill}_{i}_{st.session_state.round_key}"
        keys.append(key)
        if st.session_state.get(key, False):
            checked += 1
    done = " — 준비 끝! 💪" if checked == len(supplies) else ""
    st.progress(checked / len(supplies), text=f"🧺 준비물 {checked}/{len(supplies)} 확인{done}")
    # 대본이 잘 보이도록 평소에는 접어 두고, 눌러서 펼친다
    # (제목이 바뀌면 상자가 저절로 접히므로 제목은 고정해 둔다)
    with st.expander("준비물 체크하기"):
        cols = st.columns(2)
        for i in range(len(supplies)):
            cols[i % 2].checkbox(supplies[i], key=keys[i])


def show_script(skill, script, missed_counts):
    """대본을 단계별로 보여 준다. 자주 실수한 단계에는 🔥, 메모가 있으면 📝를 붙인다."""
    whole_memos = []     # 술기 전체 메모
    step_memos = {}      # {단계번호: [메모, ...]}
    for memo in dm.memos_of_skill(skill):
        step = int(memo["단계"])
        if step == 0:
            whole_memos.append(memo["내용"])
        else:
            if step not in step_memos:
                step_memos[step] = []
            step_memos[step].append(memo["내용"])

    st.markdown("#### 📜 대본")
    for line in script["안내"]:
        st.caption(line)
    for memo in whole_memos:
        st.info("📌 " + memo)

    steps_html = ""
    for step in script["단계"]:
        number = step["번호"]
        # html.escape: 대본 속 < > 같은 기호가 화면을 망가뜨리지 않게 바꿔 준다
        content = html.escape(step["내용"]).replace("\n", "<br>")
        hot = ""
        if number in missed_counts:
            hot = f"<span class='hot'>🔥 실수 {missed_counts[number]}회</span>"
        memo_html = ""
        for memo in step_memos.get(number, []):
            memo_html += f"<div class='step-memo'>📝 {html.escape(memo)}</div>"
        steps_html += (f"<div class='step'><span class='step-num'>{number}.</span>"
                 f"{content}{hot}{memo_html}</div>")
    with st.container(height=560):       # 대본이 길면 이 상자 안에서만 스크롤
        st.markdown(steps_html, unsafe_allow_html=True)


def remember_file(kind, skill, data_bytes, ext, file_id):
    """녹음·업로드 파일을 저장하고 이번 회차 첨부 목록에 넣는다. (같은 파일은 한 번만)"""
    if file_id in st.session_state.saved_file_ids:
        return
    path = dm.save_recording(data_bytes, skill, kind, ext)
    st.session_state.attachments.append([kind, path])
    st.session_state.saved_file_ids.append(file_id)


def show_recorders(skill):
    st.markdown("#### 🎥 녹화 · 녹음")
    tab_video, tab_audio, tab_file = st.tabs(["🎥 웹캠 녹화", "🎙️ 음성 녹음", "📁 파일 올리기"])

    with tab_video:
        saved = st.session_state.saved_video_ts
        last_ts = saved[-1] if saved else 0
        value = video_recorder(saved_ts=last_ts, key="video_recorder", default=None)
        # 녹화 부품이 새 영상을 보내오면 파일로 저장한다
        if value is not None and value["ts"] not in saved:
            video_bytes = base64.b64decode(value["data"])     # 글자(base64) → 원래 영상 바이트
            path = dm.save_recording(video_bytes, skill, "영상", value["ext"])
            st.session_state.attachments.append(["영상", path])
            saved.append(value["ts"])
            st.rerun()     # 다시 그리면서 녹화 부품에 '저장 완료'를 알린다

    with tab_audio:
        audio = st.audio_input("🎙️ 마이크 버튼을 눌러 녹음하고, 한 번 더 눌러 멈춰요",
                               key=f"audio_{st.session_state.round_key}")
        if audio is not None:
            remember_file("녹음", skill, audio.getvalue(), "wav", audio.file_id)

    with tab_file:
        files = st.file_uploader("휴대폰으로 찍은 영상이나 녹음 파일을 올려요",
                                 type=["mp4", "mov", "webm", "m4a", "mp3", "wav"],
                                 accept_multiple_files=True,
                                 key=f"upload_{st.session_state.round_key}")
        for file in files:
            ext = file.name.split(".")[-1].lower()
            kind = "녹음" if ext in ["m4a", "mp3", "wav"] else "영상"
            remember_file(kind, skill, file.getvalue(), ext, file.file_id)

    # 이번 회차에 붙은 파일 목록
    attachments = st.session_state.attachments
    if attachments:
        st.markdown(f"**📎 이번 회차 첨부 파일 ({len(attachments)}개)** — 기록을 저장하면 함께 저장돼요")
        for i in range(len(attachments)):
            kind, path = attachments[i]
            col1, col2 = st.columns([5, 1])
            with col1:
                if kind == "영상":
                    st.video(dm.full_path(path))
                else:
                    st.audio(dm.full_path(path))
            if col2.button("🗑️", key=f"del_attach_{i}", help="이 파일 빼기"):
                dm.delete_file(path)
                attachments.pop(i)
                st.rerun()


def save_form(skill, script, round_no):
    st.markdown(f"### 💾 {round_no}회차 기록하기")
    numbers = []
    for step in script["단계"]:
        numbers.append(step["번호"])
    key = st.session_state.round_key

    with st.form("save_form"):
        missed = st.pills("❌ 빠트리거나 실수한 단계 번호를 모두 눌러 주세요 (없으면 그냥 두기)",
                          numbers, selection_mode="multi", key=f"missed_{key}")
        col1, col2 = st.columns(2)
        use_timer = col1.toggle("⏱️ 타이머 시간으로 기록", value=True, key=f"use_timer_{key}")
        manual_min = col2.number_input("직접 입력할 때 (분)", min_value=0.0, step=0.5,
                                       key=f"manual_{key}")
        memo = st.text_area("📝 이번 회차 메모",
                            placeholder="예) 3번 손위생 또 빠트림. 환자 확인할 때 말이 꼬였다.",
                            key=f"memo_{key}")
        submitted = st.form_submit_button("💾 기록 저장", type="primary", use_container_width=True)

    if not submitted:
        return

    elapsed = get_elapsed() if use_timer else manual_min * 60
    if elapsed <= 0:
        st.error("소요시간이 0초예요. 타이머를 사용하거나, 직접 입력할 시간을 적어 주세요.")
        return

    missed = sorted(missed or [])     # 아무것도 안 골랐으면 빈 리스트
    limit_sec = script["제한시간"] * 60
    result = sk.judge_result(elapsed, limit_sec, len(missed))
    sticker = sk.give_sticker(result)

    # 첨부 파일들을 종류별로 나눠서 '경로1;경로2' 형태로 만든다
    videos = []
    audios = []
    for kind, path in st.session_state.attachments:
        if kind == "영상":
            videos.append(path)
        else:
            audios.append(path)

    badges_before = sk.earned_badges(dm.load_log())
    dm.add_log({
        "회차ID": dm.make_id(), "날짜": dm.now_text(), "술기명": skill,
        "회차": round_no, "소요시간": round(elapsed), "제한시간": round(limit_sec),
        "결과": result, "실수단계": dm.join_numbers(missed), "메모": memo.strip(),
        "영상": ";".join(videos), "녹음": ";".join(audios), "스티커": sticker,
    })
    badges_after = sk.earned_badges(dm.load_log())

    # 결과를 기억해 두고, 다음 회차를 위해 타이머·첨부·입력칸을 비운다
    st.session_state.last_result = {
        "술기명": skill, "회차": round_no, "결과": result, "스티커": sticker,
        "소요시간": elapsed, "새배지": badges_after - badges_before,   # 셋의 차집합 = 새로 얻은 배지
    }
    reset_timer()
    st.session_state.attachments = []
    st.session_state.round_key += 1
    st.rerun()


def page_practice():
    st.header("⏱️ 연습하기")
    show_last_result()

    skills = dm.list_skills()
    if not skills:
        st.info("먼저 **📄 대본 관리**에서 대본을 올려 주세요.")
        return
    skill = choose_skill("연습할 술기", skills, "practice_skill")
    script = sp.parse_script(dm.read_script(skill))
    skill_logs = dm.logs_of_skill(skill)
    round_no = len(skill_logs) + 1
    success = 0
    for row in skill_logs:
        if row["결과"] == "성공":
            success += 1
    st.caption(f"제한시간 **{script['제한시간']:g}분** · 이번이 **{round_no}회차** 연습이에요 "
               f"· 지금까지 성공 {success}번")

    left, right = st.columns([3, 2], gap="large")
    with left:
        show_supplies(skill, script)
        show_script(skill, script, an.count_missed_steps(skill_logs))
    with right:
        timer_box(script["제한시간"])
        show_recorders(skill)

    st.divider()
    save_form(skill, script, round_no)


# ---------------- 🎬 연습 기록 ----------------
def page_records():
    st.header("🎬 연습 기록")
    logs = dm.load_log()
    if not logs:
        st.info("아직 연습 기록이 없어요. **⏱️ 연습하기**에서 첫 회차를 기록해 보세요!")
        return

    skill_names = []
    for row in logs:
        if row["술기명"] not in skill_names:
            skill_names.append(row["술기명"])
    pick = st.selectbox("술기 고르기", ["전체"] + skill_names)

    rows = []
    for row in reversed(logs):             # 최근 기록이 위로 오게
        if pick == "전체" or row["술기명"] == pick:
            rows.append(row)

    # 표로 한눈에 보기
    table = []
    for row in rows:
        table.append({
            "날짜": row["날짜"], "술기": row["술기명"], "회차": int(row["회차"]),
            "소요시간": an.format_time(sk.to_float(row["소요시간"])), "결과": row["결과"],
            "실수 단계": row["실수단계"].replace(";", ", "), "스티커": row["스티커"],
            "영상": len(dm.split_paths(row["영상"])), "녹음": len(dm.split_paths(row["녹음"])),
            "메모": row["메모"],
        })
    st.dataframe(table, hide_index=True, use_container_width=True)

    # 회차 하나를 골라 자세히 보기
    st.subheader("🔎 회차 자세히 보기")
    labels = []
    for row in rows:
        labels.append(f"{row['날짜']} · {row['술기명']} {row['회차']}회차 · {row['결과']} {row['스티커']}")
    choice = st.selectbox("회차 고르기", range(len(rows)), format_func=lambda i: labels[i])
    show_record_detail(rows[choice])


def show_record_detail(row):
    log_id = row["회차ID"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("소요시간", an.format_time(sk.to_float(row["소요시간"])))
    c2.metric("제한시간", an.format_time(sk.to_float(row["제한시간"])))
    c3.metric("결과", row["결과"])
    c4.metric("스티커", row["스티커"] or "-")

    left, right = st.columns([3, 2], gap="large")

    # 왼쪽: 녹화·녹음 다시 보기
    videos = dm.split_paths(row["영상"])
    audios = dm.split_paths(row["녹음"])
    with left:
        st.markdown("**🎥 녹화·녹음 다시 보기**")
        if not videos and not audios:
            st.caption("이 회차에는 녹화·녹음 파일이 없어요. 아래에서 추가할 수 있어요.")
        for path in videos:
            if os.path.exists(dm.full_path(path)):
                st.video(dm.full_path(path))
            else:
                st.caption(f"파일을 찾을 수 없어요: {path}")
        for path in audios:
            if os.path.exists(dm.full_path(path)):
                st.audio(dm.full_path(path))

    # 오른쪽: 실수한 단계 + 메모
    with right:
        missed = dm.split_numbers(row["실수단계"])
        if missed:
            script = None
            if row["술기명"] in dm.list_skills():
                script = sp.parse_script(dm.read_script(row["술기명"]))
            st.markdown("**❌ 실수·누락한 단계**")
            for number in missed:
                text = sp.short_step(script, number, 60) if script else f"{number}번 단계"
                st.markdown(f"🔸 {text}")
        else:
            st.markdown("**✅ 실수한 단계 없음**")

        new_memo = st.text_area("📝 회차 메모", value=row["메모"], key="memo_edit_" + log_id)
        if st.button("메모 저장", key="memo_save_" + log_id):
            dm.update_log(log_id, "메모", new_memo.strip())
            st.success("메모를 저장했어요.")

    # 나중에 파일 추가 (휴대폰으로 찍은 영상 등)
    with st.expander("📁 이 회차에 영상·녹음 파일 추가하기"):
        files = st.file_uploader("파일 고르기", type=["mp4", "mov", "webm", "m4a", "mp3", "wav"],
                                 accept_multiple_files=True, key="add_file_" + log_id)
        if files and st.button("추가하기", key="add_btn_" + log_id):
            for file in files:
                ext = file.name.split(".")[-1].lower()
                if ext in ["m4a", "mp3", "wav"]:
                    path = dm.save_recording(file.getvalue(), row["술기명"], "녹음", ext)
                    audios.append(path)
                else:
                    path = dm.save_recording(file.getvalue(), row["술기명"], "영상", ext)
                    videos.append(path)
            dm.update_log(log_id, "영상", ";".join(videos))
            dm.update_log(log_id, "녹음", ";".join(audios))
            st.rerun()

    # 기록 삭제
    sure = st.checkbox("이 회차 기록(과 녹화 파일)을 지울래요", key="sure_" + log_id)
    if st.button("🗑️ 기록 삭제", disabled=not sure, key="del_" + log_id):
        dm.delete_log(log_id)
        st.rerun()


# ---------------- 📝 메모장 ----------------
def page_memos():
    st.header("📝 메모장")
    skills = dm.list_skills()
    if not skills:
        st.info("먼저 대본을 올려 주세요.")
        return
    skill = choose_skill("술기 고르기", skills, "memo_skill")
    script = sp.parse_script(dm.read_script(skill))

    tab_script, tab_round = st.tabs(["📌 대본 메모 (전체·단계별)", "🗒️ 회차별 메모 모아 보기"])

    with tab_script:
        options = [0]
        for step in script["단계"]:
            options.append(step["번호"])

        with st.form("memo_form", clear_on_submit=True):
            target = st.selectbox(
                "어디에 붙일 메모인가요?", options,
                format_func=lambda n: "📌 술기 전체 (대본별 메모)" if n == 0 else sp.short_step(script, n))
            content = st.text_area("메모 내용", placeholder="예) 바늘 각도 말로 꼭 설명하기!")
            if st.form_submit_button("➕ 메모 추가", type="primary"):
                if content.strip() == "":
                    st.warning("메모 내용을 적어 주세요.")
                else:
                    dm.add_memo(skill, target, content.strip())
                    st.success("메모를 추가했어요. 연습하기 화면의 대본에도 보여요!")

        memos = dm.memos_of_skill(skill)
        memos.sort(key=lambda m: int(m["단계"]))       # 단계 번호 순서로 정렬
        if not memos:
            st.caption("아직 메모가 없어요.")
        for memo in memos:
            step = int(memo["단계"])
            title = "📌 술기 전체" if step == 0 else sp.short_step(script, step, 20)
            col1, col2 = st.columns([6, 1])
            col1.markdown(f"**{title}**  \n{memo['내용']}  \n:gray[{memo['날짜']}]")
            if col2.button("🗑️", key="del_memo_" + memo["메모ID"]):
                dm.delete_memo(memo["메모ID"])
                st.rerun()

    with tab_round:
        found = False
        for row in reversed(dm.logs_of_skill(skill)):
            if row["메모"] != "":
                found = True
                st.markdown(f"**{row['회차']}회차** · {row['날짜']} · {row['결과']} {row['스티커']}  \n"
                            f"{row['메모']}")
                st.divider()
        if not found:
            st.caption("회차 메모가 아직 없어요. 연습을 기록할 때 메모를 남겨 보세요.")


# ---------------- 📊 연습 분석 ----------------
def page_analysis():
    st.header("📊 연습 분석")
    logs = dm.load_log()
    if not logs:
        st.info("연습 기록이 쌓이면 그래프로 분석해 드려요.")
        return
    df = an.make_dataframe(logs)

    st.subheader("📋 술기별 요약")
    st.dataframe(an.summary_table(df), hide_index=True, use_container_width=True)

    skill_names = list(df["술기명"].unique())
    skill = choose_skill("자세히 볼 술기", skill_names, "analysis_skill")
    df_skill = df[df["술기명"] == skill]
    skill_rows = dm.logs_of_skill(skill)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("##### ⏱️ 회차별 소요시간")
        fig = an.time_trend_figure(df_skill)
        st.pyplot(fig)
        plt.close(fig)
    with col2:
        st.markdown("##### 🔥 자주 실수하는 단계")
        counts = an.count_missed_steps(skill_rows)
        if counts:
            fig = an.missed_steps_figure(counts)
            st.pyplot(fig)
            plt.close(fig)
        else:
            st.success("실수 기록이 없어요. 완벽해요! 👏")

    if counts:
        script = None
        if skill in dm.list_skills():
            script = sp.parse_script(dm.read_script(skill))
        st.markdown("##### 🚨 집중 연습이 필요한 단계 TOP 3")
        rank = 1
        for number, times in an.top_missed(counts, 3):
            text = sp.short_step(script, number, 50) if script else f"{number}번 단계"
            st.markdown(f"{rank}위 · **{text}** — {times}번 실수 "
                        f"({len(skill_rows)}회 중 {times / len(skill_rows) * 100:.0f}%)")
            rank += 1

    results = an.result_counts(df_skill)
    st.markdown("##### 🎯 결과 비율")
    cols = st.columns(len(results))
    i = 0
    for name, count in results.items():
        cols[i].metric(name, f"{count}회 ({count / len(df_skill) * 100:.0f}%)")
        i += 1

    st.subheader("📅 날짜별 연습 횟수")
    fig = an.daily_figure(df)
    st.pyplot(fig)
    plt.close(fig)

    with open(dm.LOG_FILE, "rb") as f:
        st.download_button("📥 연습 기록 CSV 내려받기", data=f.read(),
                           file_name="practice_log.csv", mime="text/csv")


# ---------------- 🏅 스티커판 ----------------
def page_stickers():
    st.header("🏅 스티커판")
    logs = dm.load_log()
    stickers = []
    for row in logs:
        if row["스티커"] != "":
            stickers.append(row["스티커"])

    board_size = (len(stickers) // 10 + 1) * 10          # 10칸 단위로 판을 늘린다
    st.markdown(f"지금까지 모은 스티커 **{len(stickers)}개** · "
                f"다음 줄을 채우려면 **{board_size - len(stickers)}개** 더! 🌷")
    cells = ""
    for i in range(board_size):
        if i < len(stickers):
            cells += f"<div class='sticker-cell'>{stickers[i]}</div>"
        else:
            cells += "<div class='sticker-cell sticker-empty'>♡</div>"
    st.markdown(f"<div class='sticker-board'>{cells}</div>", unsafe_allow_html=True)
    st.caption("제한시간 안에 실수 없이 끝내면 스티커 1장! 10% 확률로 희귀 스티커(👑💎🏆🦄)가 나와요.")

    st.subheader("🎖️ 배지")
    earned = sk.earned_badges(logs)
    st.markdown(f"{len(sk.BADGES)}개 중 **{len(earned)}개** 획득")
    cols = st.columns(5)
    for i in range(len(sk.BADGES)):
        name, emoji, desc = sk.BADGES[i]                 # 튜플 풀기
        locked = "" if name in earned else "locked"
        cols[i % 5].markdown(f"""
        <div class="badge {locked}">
          <div class="badge-emoji">{emoji}</div>
          <div class="badge-name">{name}</div>
          <div class="badge-desc">{desc}</div>
        </div>""", unsafe_allow_html=True)


# =============================================================
# 4. 메뉴 구성 - {메뉴 이름: 화면 함수} 딕셔너리
# =============================================================
PAGES = {
    "🏠 홈": page_home,
    "📄 대본 관리": page_scripts,
    "⏱️ 연습하기": page_practice,
    "🎬 연습 기록": page_records,
    "📝 메모장": page_memos,
    "📊 연습 분석": page_analysis,
    "🏅 스티커판": page_stickers,
}

init_state()
with st.sidebar:
    st.markdown("## 🩺 술기 연습 앱")
    menu = st.radio("메뉴", list(PAGES.keys()), label_visibility="collapsed")
    st.divider()
    if st.session_state.timer_running:
        st.caption(f"⏱️ 타이머 작동 중 ({an.format_time(get_elapsed())})")
    sticker_total = 0
    for log_row in dm.load_log():
        if log_row["스티커"] != "":
            sticker_total += 1
    st.caption(f"🌟 모은 스티커 {sticker_total}개")

PAGES[menu]()      # 고른 메뉴의 화면 함수를 실행한다
