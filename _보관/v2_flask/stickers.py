# =============================================================
# stickers.py
# 연습 결과 판정, 스티커 주기, 배지(업적) 계산을 맡는 모듈
# (4장 조건문, 7장 튜플·셋·딕셔너리, 9장 random 모듈 활용)
# =============================================================
import random

# 성공할 때 랜덤으로 받는 일반 스티커들 (리스트)
STICKER_POOL = ["🌟", "💉", "🩺", "🌡️", "💊", "🩹", "🧤", "🍀", "🌈", "🎀",
                "🐣", "🐰", "🧸", "🌷", "🍓", "🐳", "🦋", "🍒", "☀️", "🫧"]

# 10% 확률로 나오는 희귀 스티커들
RARE_POOL = ["👑", "💎", "🏆", "🦄"]

# 배지 목록: (이름, 이모지, 얻는 조건 설명) 튜플들의 리스트
BADGES = [
    ("첫 발걸음", "🐥", "첫 연습 기록 남기기"),
    ("첫 성공", "🎉", "처음으로 성공하기"),
    ("5회독", "🔁", "한 술기를 5번 연습하기"),
    ("10회독", "📚", "한 술기를 10번 연습하기"),
    ("3연속 성공", "🔥", "3번 연속으로 성공하기"),
    ("스피드왕", "⚡", "제한시간의 80% 안에 성공하기"),
    ("올라운더", "🌈", "3가지 술기를 연습하기"),
    ("꾸준함", "🗓️", "서로 다른 5일 동안 연습하기"),
    ("성실왕", "💪", "전체 연습 30회 달성하기"),
    ("밤샘 연습", "🌙", "밤 10시 이후에 연습하기"),
]

# 실패했을 때 보여 줄 응원 문구
CHEER_MESSAGES = [
    "괜찮아요, 실수한 단계를 알게 된 것만으로도 한 걸음 나아간 거예요! 💪",
    "오늘 빠트린 단계는 다음엔 절대 안 빠트릴 거예요 🙌",
    "연습에서 실수하는 게 시험에서 실수하는 것보다 백 배 나아요 😊",
    "한 번 더 하면 분명 더 매끄러워질 거예요 🌱",
]


def judge_result(elapsed_sec, limit_sec, missed_count):
    """소요시간과 실수한 단계 수로 결과를 판정한다.
    제한시간 안에 끝내고 실수가 0개여야 '성공'."""
    over_time = elapsed_sec > limit_sec
    has_mistake = missed_count > 0
    if not over_time and not has_mistake:
        return "성공"
    elif over_time and has_mistake:
        return "시간초과+실수"
    elif over_time:
        return "시간초과"
    else:
        return "실수"


def give_sticker(result):
    """성공했으면 스티커 한 장을 랜덤으로 준다. (실패면 빈 문자열)"""
    if result != "성공":
        return ""
    if random.random() < 0.1:            # 0~1 사이 난수가 0.1보다 작으면 = 10% 확률
        return random.choice(RARE_POOL)
    return random.choice(STICKER_POOL)


def cheer_message():
    return random.choice(CHEER_MESSAGES)


def to_float(text):
    """CSV에서 읽은 글자를 숫자로 바꾼다. 비어 있으면 0."""
    try:
        return float(text)
    except ValueError:
        return 0.0


def earned_badges(log_rows):
    """연습 기록 전체를 살펴보고, 얻은 배지 이름들을 셋(set)으로 돌려준다."""
    earned = set()
    if len(log_rows) == 0:
        return earned

    earned.add("첫 발걸음")
    if len(log_rows) >= 30:
        earned.add("성실왕")

    skill_counts = {}     # {술기명: 연습 횟수}
    days = set()          # 연습한 날짜들 (셋이라 중복이 저절로 없어진다)
    streak = 0            # 지금 몇 번 연속 성공 중인지
    for row in log_rows:
        skill = row["술기명"]
        skill_counts[skill] = skill_counts.get(skill, 0) + 1
        days.add(row["날짜"][:10])                 # '2026-12-04 15:30' → '2026-12-04'

        if row["결과"] == "성공":
            earned.add("첫 성공")
            streak += 1
            if streak >= 3:
                earned.add("3연속 성공")
            if to_float(row["소요시간"]) <= to_float(row["제한시간"]) * 0.8:
                earned.add("스피드왕")
        else:
            streak = 0

        hour = 0
        if len(row["날짜"]) >= 13:                  # '2026-12-04 22:10' → 22
            hour = int(row["날짜"][11:13])
        if hour >= 22:
            earned.add("밤샘 연습")

    if max(skill_counts.values()) >= 5:
        earned.add("5회독")
    if max(skill_counts.values()) >= 10:
        earned.add("10회독")
    if len(skill_counts) >= 3:
        earned.add("올라운더")
    if len(days) >= 5:
        earned.add("꾸준함")
    return earned


def badge_info(name):
    """배지 이름으로 (이름, 이모지, 설명) 튜플을 찾는다."""
    for badge in BADGES:
        if badge[0] == name:
            return badge
    return (name, "🏅", "")
