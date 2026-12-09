# =============================================================
# analysis.py
# 연습 기록을 분석하고 그래프를 그리는 모듈
# (11장 데이터분석 pandas, 12장 데이터 가시화 matplotlib 활용)
# =============================================================
import os
import platform
import pandas as pd
import matplotlib
matplotlib.use("Agg")     # 창을 띄우지 않고 그림 파일로만 그리게 한다 (웹 서버에서 필요)
import matplotlib.pyplot as plt

import data_manager as dm


def set_korean_font():
    """그래프에서 한글이 깨지지 않도록 운영체제에 맞는 한글 글꼴을 고른다."""
    system = platform.system()
    if system == "Darwin":          # 맥
        plt.rc("font", family="AppleGothic")
    elif system == "Windows":       # 윈도우
        plt.rc("font", family="Malgun Gothic")
    plt.rc("axes", unicode_minus=False)   # 마이너스(-) 기호 깨짐 방지


set_korean_font()


def set_chart_colors(text_color):
    """그래프의 글자·축 색을 바꾼다. (어두운 테마에서는 밝은 글자가 필요해서)"""
    plt.rc("text", color=text_color)
    plt.rc("axes", labelcolor=text_color, edgecolor=text_color)
    plt.rc("xtick", color=text_color)
    plt.rc("ytick", color=text_color)
    plt.rc("legend", frameon=False)       # 범례의 흰 상자를 없앤다


def save_figure(fig, file_name):
    """그래프를 PNG 그림 파일로 저장하고(배경은 투명), 메모리에서 지운다."""
    fig.savefig(os.path.join(dm.CHART_DIR, file_name), dpi=150, transparent=True)
    plt.close(fig)


def make_dataframe(log_rows):
    """연습 기록(딕셔너리 리스트)을 pandas 데이터프레임으로 바꾸고, 숫자 칸을 숫자로 바꾼다."""
    df = pd.DataFrame(log_rows, columns=dm.LOG_HEADER)
    for column in ["회차", "소요시간", "제한시간"]:
        df[column] = pd.to_numeric(df[column], errors="coerce").fillna(0)
    return df


def format_time(seconds):
    """초 → '03:25' 같은 분:초 글자"""
    minutes, secs = divmod(int(abs(seconds)), 60)   # divmod는 (몫, 나머지) 튜플을 돌려준다
    return f"{minutes:02d}:{secs:02d}"


def skill_summary(log_rows):
    """한 술기의 기록들로 요약 딕셔너리를 만든다. (홈 화면 카드, 술기 화면에서 쓴다)
    결과 예) {"회독": 5, "성공": 2, "최근": "2026-12-04", "평균": "07:40",
              "최고": "06:58", "자주실수": [3, 7]}"""
    summary = {"회독": len(log_rows), "성공": 0, "최근": "",
               "평균": "", "최고": "", "자주실수": []}
    if len(log_rows) == 0:
        return summary

    df = make_dataframe(log_rows)
    success = df[df["결과"] == "성공"]                  # 성공한 회차만 골라 내기
    summary["성공"] = len(success)
    summary["최근"] = df["날짜"].max()[:10]
    summary["평균"] = format_time(df["소요시간"].mean())
    if len(success) > 0:
        summary["최고"] = format_time(success["소요시간"].min())
    for number, count in top_missed(count_missed_steps(log_rows), 3):
        summary["자주실수"].append(number)
    return summary


def count_missed_steps(log_rows):
    """기록들에서 '몇 번 단계를 몇 번 실수했는지' 세어서 딕셔너리로 돌려준다.
    결과 예) {3: 4, 7: 1}  → 3번 단계를 4번, 7번 단계를 1번 실수"""
    counts = {}
    for row in log_rows:
        for number in dm.split_numbers(row["실수단계"]):
            counts[number] = counts.get(number, 0) + 1
    return counts


def top_missed(counts, n=5):
    """가장 많이 실수한 단계 n개를 [(단계, 횟수), ...] 로 돌려준다."""
    items = list(counts.items())
    items.sort(key=lambda pair: pair[1], reverse=True)    # 횟수가 큰 순서로 정렬
    return items[:n]


def time_trend_figure(df_skill):
    """회차별 소요시간 꺾은선 그래프 (제한시간은 빨간 점선)"""
    rounds = list(df_skill["회차"])
    minutes = list(df_skill["소요시간"] / 60)            # 초 → 분
    limits = list(df_skill["제한시간"] / 60)

    fig = plt.figure(figsize=(6, 3.6))
    plt.plot(rounds, minutes, color="#4a90d9", marker="o", label="소요시간")
    plt.plot(rounds, limits, "r--", label="제한시간")

    # 성공한 회차는 초록 별로 한 번 더 표시
    success = df_skill[df_skill["결과"] == "성공"]
    plt.plot(list(success["회차"]), list(success["소요시간"] / 60), "g*",
             markersize=14, label="성공")

    plt.xlabel("회차")
    plt.ylabel("시간(분)")
    plt.xticks(rounds)
    plt.ylim(bottom=0)
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    return fig


def missed_steps_figure(counts):
    """단계별 실수 횟수 막대그래프"""
    numbers = sorted(counts.keys())
    values = []
    for number in numbers:
        values.append(counts[number])
    labels = []
    for number in numbers:
        labels.append(str(number) + "번")

    fig = plt.figure(figsize=(6, 3.6))
    bars = plt.bar(labels, values, color="#ff8fa3")
    # 가장 많이 실수한 단계는 진한 색으로 강조
    biggest = max(values)
    for i in range(len(values)):
        if values[i] == biggest:
            bars[i].set_color("#e5484d")
    plt.xlabel("대본 단계")
    plt.ylabel("실수 횟수")
    if biggest <= 10:                            # 눈금이 너무 많아지지 않게
        plt.yticks(range(0, biggest + 1))
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    return fig
