# =============================================================
# data_manager.py
# 파일 저장과 불러오기를 맡는 모듈 (10장 파일 처리 활용)
#   - 대본(.txt) 파일 관리
#   - 연습 기록(practice_log.csv), 메모(memos.csv), 설정(settings.csv) 읽기/쓰기
#   - 녹화·녹음 파일, 내 목소리 보이스오버 파일 저장
# =============================================================
import os
import csv
import unicodedata
from datetime import datetime

# 이 파일이 있는 폴더를 기준으로 경로를 만든다.
# (터미널에서 어느 폴더에서 실행해도 같은 data 폴더를 쓰게 하려고)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
SCRIPT_DIR = os.path.join(DATA_DIR, "scripts")        # 대본 txt 파일들
RECORD_DIR = os.path.join(DATA_DIR, "recordings")     # 녹화·녹음 파일들
LOG_FILE = os.path.join(DATA_DIR, "practice_log.csv")  # 회차별 연습 기록
MEMO_FILE = os.path.join(DATA_DIR, "memos.csv")        # 대본 메모
VOICE_DIR = os.path.join(DATA_DIR, "voiceovers")       # 내 목소리로 대본을 읽은 녹음
CHART_DIR = os.path.join(DATA_DIR, "charts")           # matplotlib으로 그린 그래프 그림
SETTING_FILE = os.path.join(DATA_DIR, "settings.csv")  # 테마·폰트 같은 설정

# CSV 파일의 첫 줄(헤더) - 리스트 자료형
LOG_HEADER = ["회차ID", "날짜", "술기명", "회차", "소요시간", "제한시간",
              "결과", "실수단계", "메모", "영상", "녹음", "스티커"]
MEMO_HEADER = ["메모ID", "날짜", "술기명", "단계", "내용"]
SETTING_HEADER = ["항목", "값"]

# 설정 기본값 (딕셔너리). settings.csv가 없거나 빠진 항목이 있으면 이 값을 쓴다.
DEFAULT_SETTINGS = {"테마": "light", "폰트": "gothic", "대본글자크기": "22",
                    "음성속도": "1.0", "녹화방식": "video"}

# 엑셀로 열어도 한글이 깨지지 않도록 utf-8-sig 인코딩을 쓴다.
CSV_ENCODING = "utf-8-sig"


# -------------------------------------------------------------
# 공통 도구 함수
# -------------------------------------------------------------
def prepare_folders():
    """프로그램에 필요한 폴더가 없으면 새로 만든다."""
    for folder in [DATA_DIR, SCRIPT_DIR, RECORD_DIR, VOICE_DIR, CHART_DIR]:
        os.makedirs(folder, exist_ok=True)


def nfc(text):
    """맥은 한글 파일 이름을 자음·모음으로 풀어서(ㄱㅡㄴ…) 저장할 때가 있다.
    다른 글자와 비교할 수 있게 다시 완성된 글자로 합쳐 준다."""
    return unicodedata.normalize("NFC", text)


def make_id():
    """지금 시각으로 겹치지 않는 ID를 만든다. 예) 20261204-153012-123456"""
    return datetime.now().strftime("%Y%m%d-%H%M%S-%f")


def now_text():
    """지금 시각을 '2026-12-04 15:30' 같은 글자로 돌려준다."""
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def safe_name(name):
    """파일 이름에 쓸 수 없는 문자( \\ / : * ? \" < > | )를 지운다."""
    result = ""
    for ch in name:
        if ch not in '\\/:*?"<>|':
            result += ch
    return result.strip()


def join_numbers(numbers):
    """[3, 7, 12] → '3;7;12'  (CSV 한 칸에 여러 값을 넣기 위해)"""
    texts = []
    for n in numbers:
        texts.append(str(n))
    return ";".join(texts)


def split_numbers(text):
    """'3;7;12' → [3, 7, 12]"""
    numbers = []
    for part in text.split(";"):
        if part.strip().isdigit():
            numbers.append(int(part))
    return numbers


def split_paths(text):
    """'a.mp4;b.mp4' → ['a.mp4', 'b.mp4']  (빈 값은 버린다)"""
    paths = []
    for part in text.split(";"):
        if part != "":
            paths.append(part)
    return paths


def full_path(relative_path):
    """CSV에는 'data/recordings/...' 처럼 상대 경로로 저장하므로, 실제 경로로 바꿔 준다."""
    return os.path.join(BASE_DIR, relative_path)


# -------------------------------------------------------------
# 대본(.txt) 파일
# -------------------------------------------------------------
def list_skills():
    """저장된 대본 파일 이름(=술기 이름) 목록을 가나다순으로 돌려준다."""
    names = []
    for file_name in os.listdir(SCRIPT_DIR):
        if file_name.endswith(".txt"):
            names.append(nfc(file_name[:-4]))   # 뒤의 '.txt' 4글자를 잘라 낸다
    names.sort()
    return names


def script_path(skill):
    return os.path.join(SCRIPT_DIR, safe_name(skill) + ".txt")


def read_script(skill):
    """대본 파일 내용을 문자열로 읽어 온다."""
    with open(script_path(skill), "r", encoding="utf-8") as f:
        return f.read()


def save_script(skill, text):
    """대본 내용을 txt 파일로 저장한다. (같은 이름이 있으면 덮어쓴다)"""
    with open(script_path(skill), "w", encoding="utf-8") as f:
        f.write(text)


def delete_script(skill):
    path = script_path(skill)
    if os.path.exists(path):
        os.remove(path)


def rename_skill(old_name, new_name):
    """술기 이름을 바꾼다. 대본 파일 이름과, 기록·메모에 적힌 술기명,
    내 목소리 녹음 파일 이름까지 함께 바꾼다."""
    os.rename(script_path(old_name), script_path(new_name))

    rows = load_log()
    for row in rows:
        if row["술기명"] == old_name:
            row["술기명"] = new_name
    if len(rows) > 0:
        write_rows(LOG_FILE, LOG_HEADER, rows)

    memos = load_memos()
    for memo in memos:
        if memo["술기명"] == old_name:
            memo["술기명"] = new_name
    if len(memos) > 0:
        write_rows(MEMO_FILE, MEMO_HEADER, memos)

    voice = find_voiceover(old_name)
    if voice != "":
        ext = voice.split(".")[-1]
        os.rename(os.path.join(VOICE_DIR, voice),
                  os.path.join(VOICE_DIR, safe_name(new_name) + "." + ext))


def decode_text(raw_bytes):
    """업로드한 txt 파일(바이트)을 문자열로 바꾼다.
    윈도우 메모장으로 만든 파일(cp949)도 읽을 수 있게 두 가지 인코딩을 차례로 시도한다."""
    for encoding in ["utf-8-sig", "cp949"]:
        try:
            return raw_bytes.decode(encoding)
        except UnicodeDecodeError:
            pass   # 이 인코딩이 아니면 다음 인코딩으로
    return raw_bytes.decode("utf-8", errors="ignore")


# -------------------------------------------------------------
# CSV 읽기 / 쓰기 (csv 모듈)
# -------------------------------------------------------------
def read_rows(path):
    """CSV 파일을 읽어서 '딕셔너리들의 리스트'로 돌려준다. 파일이 없으면 빈 리스트."""
    if not os.path.exists(path):
        return []
    rows = []
    with open(path, "r", encoding=CSV_ENCODING, newline="") as f:
        reader = csv.DictReader(f)       # 한 줄을 {헤더: 값} 딕셔너리로 읽어 준다
        for row in reader:
            rows.append(row)
    return rows


def write_rows(path, header, rows):
    """딕셔너리들의 리스트를 CSV 파일로 저장한다. (헤더 포함, 통째로 다시 쓰기)"""
    with open(path, "w", encoding=CSV_ENCODING, newline="") as f:
        writer = csv.DictWriter(f, fieldnames=header)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


# -------------------------------------------------------------
# 연습 기록 (practice_log.csv)
# -------------------------------------------------------------
def load_log():
    """모든 연습 기록을 읽어 온다. (오래된 기록이 앞쪽)"""
    return read_rows(LOG_FILE)


def logs_of_skill(skill):
    """특정 술기의 연습 기록만 골라 낸다."""
    result = []
    for row in load_log():
        if row["술기명"] == skill:
            result.append(row)
    return result


def get_log(log_id):
    """회차ID로 기록 한 줄을 찾는다. 없으면 None."""
    for row in load_log():
        if row["회차ID"] == log_id:
            return row
    return None


def add_log(row):
    """연습 기록 한 줄을 추가한다."""
    rows = load_log()
    rows.append(row)
    write_rows(LOG_FILE, LOG_HEADER, rows)


def update_log(log_id, column, value):
    """회차ID가 log_id인 기록의 column 칸을 value로 고친다."""
    rows = load_log()
    for row in rows:
        if row["회차ID"] == log_id:
            row[column] = value
    write_rows(LOG_FILE, LOG_HEADER, rows)


def delete_log(log_id):
    """기록 한 줄을 지우고, 그 회차에 붙어 있던 녹화·녹음 파일도 지운다."""
    rows = load_log()
    remain = []
    for row in rows:
        if row["회차ID"] == log_id:
            for path in split_paths(row["영상"]) + split_paths(row["녹음"]):
                delete_file(path)
        else:
            remain.append(row)
    write_rows(LOG_FILE, LOG_HEADER, remain)


# -------------------------------------------------------------
# 메모 (memos.csv)  - 단계가 0이면 '술기 전체 메모', 숫자면 '단계별 메모'
# -------------------------------------------------------------
def load_memos():
    return read_rows(MEMO_FILE)


def memos_of_skill(skill):
    result = []
    for row in load_memos():
        if row["술기명"] == skill:
            result.append(row)
    return result


def add_memo(skill, step, content):
    rows = load_memos()
    rows.append({"메모ID": make_id(), "날짜": now_text(), "술기명": skill,
                 "단계": str(step), "내용": content})
    write_rows(MEMO_FILE, MEMO_HEADER, rows)


def delete_memo(memo_id):
    remain = []
    for row in load_memos():
        if row["메모ID"] != memo_id:
            remain.append(row)
    write_rows(MEMO_FILE, MEMO_HEADER, remain)


# -------------------------------------------------------------
# 녹화·녹음 파일
# -------------------------------------------------------------
def save_recording(data_bytes, skill, kind, ext):
    """녹화/녹음 데이터(바이트)를 파일로 저장하고, 상대 경로를 돌려준다.
    kind: '영상' 또는 '녹음',  ext: 'mp4', 'webm', 'wav' 같은 확장자"""
    file_name = make_id() + "_" + safe_name(skill) + "_" + kind + "." + ext
    with open(os.path.join(RECORD_DIR, file_name), "wb") as f:   # 'wb' = 바이너리 쓰기
        f.write(data_bytes)
    return "data/recordings/" + file_name


def delete_file(relative_path):
    path = full_path(relative_path)
    if os.path.exists(path):
        os.remove(path)


# -------------------------------------------------------------
# 내 목소리 보이스오버 (술기마다 녹음 1개)
# -------------------------------------------------------------
def find_voiceover(skill):
    """이 술기의 내 목소리 녹음 파일 이름을 찾는다. 없으면 빈 문자열."""
    for file_name in os.listdir(VOICE_DIR):
        dot = file_name.rfind(".")                 # 마지막 점의 위치 (확장자 앞)
        if dot > 0 and nfc(file_name[:dot]) == safe_name(skill):
            return file_name
    return ""


def save_voiceover(skill, data_bytes, ext):
    """내 목소리 녹음을 '술기이름.확장자' 파일로 저장한다. 예전 녹음은 지운다."""
    delete_voiceover(skill)
    file_name = safe_name(skill) + "." + ext
    with open(os.path.join(VOICE_DIR, file_name), "wb") as f:
        f.write(data_bytes)
    return file_name


def delete_voiceover(skill):
    file_name = find_voiceover(skill)
    if file_name != "":
        os.remove(os.path.join(VOICE_DIR, file_name))


# -------------------------------------------------------------
# 설정 (settings.csv)  - 한 줄에 '항목, 값' 한 쌍
# -------------------------------------------------------------
def load_settings():
    """설정을 {항목: 값} 딕셔너리로 읽어 온다. 저장된 적 없는 항목은 기본값을 쓴다."""
    settings = dict(DEFAULT_SETTINGS)          # 기본값을 복사해서 시작
    for row in read_rows(SETTING_FILE):
        if row["항목"] in settings:
            settings[row["항목"]] = row["값"]
    return settings


def save_settings(settings):
    """설정 딕셔너리를 CSV로 저장한다."""
    rows = []
    for key in settings:
        rows.append({"항목": key, "값": settings[key]})
    write_rows(SETTING_FILE, SETTING_HEADER, rows)
