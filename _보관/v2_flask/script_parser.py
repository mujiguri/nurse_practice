# =============================================================
# script_parser.py
# 대본 텍스트를 읽어서 '술기명 / 제한시간 / 준비물 / 단계'로 나누는 모듈
# (5장 문자열 처리, 6장 리스트, 7장 딕셔너리 활용)
#
# 대본 txt 파일 형식 예시
#   술기명: 근육주사
#   제한시간: 8
#   [준비물]
#   - 주사기, 알코올 솜
#   [대본]
#   1. 손위생을 한다.
#   2. 대상자를 확인한다.
#   "성함과 생년월일을 말씀해 주시겠어요?"   ← 번호 없는 줄은 앞 단계에 이어 붙는다
# =============================================================

# 섹션 제목으로 인정할 단어들
SUPPLY_TITLES = ["준비물", "물품", "준비물품", "준비 물품"]
STEP_TITLES = ["대본", "수행", "절차", "수행절차", "수행 절차", "수행 과정", "과정", "술기"]

# 준비물 줄 앞에 붙는 글머리 기호들 (지우고 쓴다)
BULLETS = "-•·*▪□☐○◦✔✓ "

# 제목 줄을 꾸미는 장식 문자들 (예: [준비물], ■ 준비물, <대본>)
DECORATIONS = "[]■□●◆#*:：<>《》【】 "

DEFAULT_LIMIT = 10   # 제한시간이 적혀 있지 않으면 10분으로 본다

# 대본 작성 양식 (대본 관리 화면에서 보여 주고 내려받을 수 있게 한다)
TEMPLATE = """# '#'으로 시작하는 줄은 메모(주석)라서 앱에서 무시해요.
술기명: 근육주사
제한시간: 8

[준비물]
- 투약 카드
- 주사기(3mL), 주사 바늘
- 알코올 솜, 마른 솜
- 일회용 장갑

[대본]
1. 손위생을 한다.
2. 투약 카드와 처방을 확인한다.
3. 대상자에게 자신을 소개하고 대상자를 확인한다.
"안녕하세요, 성함과 생년월일을 말씀해 주시겠어요?"
4. 투약 목적과 방법을 설명한다.
"""


def split_step_number(line):
    """'12. 손위생을 한다.' → (12, '손위생을 한다.')
    번호가 없는 줄이면 (None, 원래 줄)을 돌려준다. 결과는 튜플."""
    for mark in [".", ")"]:
        pos = line.find(mark)
        if pos > 0:
            front = line[:pos].strip()        # 표시 앞부분 (번호 후보)
            after = line[pos + 1:pos + 2]     # 표시 바로 뒤 한 글자
            # '0.5mL' 같은 소수는 번호가 아니므로, 표시 뒤가 숫자면 제외한다
            if front.isdigit() and not after.isdigit():
                return int(front), line[pos + 1:].strip()
    return None, line


def clean_title(line):
    """'[준비물]', '■ 준비물 :' 같은 줄에서 장식 문자를 떼어 낸다."""
    return line.strip(DECORATIONS)


def get_number(text, default):
    """'8분', '8.5' 같은 글자에서 숫자만 뽑아 실수(float)로 바꾼다."""
    digits = ""
    for ch in text:
        if ch.isdigit() or ch == ".":
            digits += ch
    if digits == "" or digits == ".":
        return default
    return float(digits)


def add_supplies(supplies, line):
    """준비물 한 줄을 정리해서 리스트에 넣는다. 쉼표로 여러 개를 적었으면 나눠서 넣는다."""
    number, rest = split_step_number(line)   # '1. 주사기'처럼 번호가 붙어 있으면 떼어 낸다
    rest = rest.strip(BULLETS)
    for item in rest.split(","):
        item = item.strip()
        if item != "":
            supplies.append(item)


def parse_script(text):
    """대본 텍스트 전체를 해석해서 딕셔너리로 돌려준다.
    결과 예) {"술기명": "근육주사", "제한시간": 8.0,
              "준비물": ["주사기", ...],
              "단계": [{"번호": 1, "내용": "손위생을 한다."}, ...],
              "안내": [번호가 붙기 전에 나온 설명 줄들]}"""
    script = {"술기명": "", "제한시간": DEFAULT_LIMIT,
              "준비물": [], "단계": [], "안내": []}
    section = "대본"    # 섹션 제목이 없으면 대본으로 본다

    for line in text.splitlines():
        line = line.strip()

        # 1) 빈 줄과 '#' 주석 줄은 건너뛴다
        if line == "" or line.startswith("#"):
            continue

        # 2) 번호가 붙은 줄 → 대본 단계 (준비물 섹션이면 준비물)
        number, content = split_step_number(line)
        if number is not None:
            if section == "준비물":
                add_supplies(script["준비물"], line)
            else:
                script["단계"].append({"번호": number, "내용": content})
            continue

        # 3) 섹션 제목 줄 → 지금 섹션을 바꾼다
        title = clean_title(line)
        if title in SUPPLY_TITLES:
            section = "준비물"
            continue
        if title in STEP_TITLES:
            section = "대본"
            continue

        # 4) '이름: 값' 형태의 정보 줄
        if ":" in line:
            key = clean_title(line.split(":")[0])
            value = line.split(":", 1)[1].strip()
            if key in ["술기명", "술기 이름", "제목"]:
                script["술기명"] = value
                continue
            if key in ["제한시간", "제한 시간"]:
                script["제한시간"] = get_number(value, DEFAULT_LIMIT)
                continue
            if key in SUPPLY_TITLES:          # '준비물: 주사기, 솜' 처럼 한 줄로 쓴 경우
                section = "준비물"
                add_supplies(script["준비물"], value)
                continue

        # 5) 나머지 줄
        if section == "준비물":
            add_supplies(script["준비물"], line)
        elif len(script["단계"]) > 0:
            # 번호 없는 줄(대사 등)은 바로 앞 단계에 이어 붙인다
            script["단계"][-1]["내용"] += "\n" + line
        else:
            script["안내"].append(line)

    return script


def number_text(value):
    """8.0 → '8', 8.5 → '8.5'  (제한시간을 깔끔하게 적으려고)"""
    if value == int(value):
        return str(int(value))
    return str(value)


def build_script_text(name, limit, supplies, steps):
    """편집 화면에서 받은 값들로 대본 txt 내용을 만든다. (parse_script의 반대 방향)
    supplies, steps는 문자열 리스트이고, 단계 번호는 1번부터 다시 매긴다."""
    lines = []
    lines.append("술기명: " + name)
    lines.append("제한시간: " + number_text(limit))
    lines.append("")
    lines.append("[준비물]")
    for item in supplies:
        lines.append("- " + item)
    lines.append("")
    lines.append("[대본]")
    number = 1
    for content in steps:
        lines.append(str(number) + ". " + content)
        number += 1
    return "\n".join(lines) + "\n"


def clean_steps(contents):
    """편집 화면의 단계 칸들에 적은 글(문자열 리스트)을 깔끔하게 정리한다.
    줄마다 앞뒤 공백을 떼고, 빈 줄과 아무것도 안 적은 칸은 뺀다."""
    steps = []
    for content in contents:
        lines = []
        for line in content.splitlines():
            if line.strip() != "":
                lines.append(line.strip())
        if len(lines) > 0:
            steps.append("\n".join(lines))
    return steps


def supplies_from_text(text):
    """편집 화면의 준비물 칸에 적은 글(한 줄에 하나, 또는 쉼표로 구분)을 리스트로 바꾼다."""
    supplies = []
    for line in text.splitlines():
        if line.strip() != "":
            add_supplies(supplies, line.strip())
    return supplies


def step_dict(script):
    """{단계번호: 내용} 딕셔너리를 만든다. 번호로 단계 내용을 빨리 찾을 때 쓴다."""
    result = {}
    for step in script["단계"]:
        result[step["번호"]] = step["내용"]
    return result


def short_step(script, number, length=28):
    """선택 상자에 보여 줄 '3. 대상자를 확인한다…' 같은 짧은 설명을 만든다."""
    steps = step_dict(script)
    if number not in steps:
        return str(number) + ". (대본에 없는 단계)"
    first_line = steps[number].split("\n")[0]     # 대사 줄은 빼고 첫 줄만
    if len(first_line) > length:
        first_line = first_line[:length] + "…"
    return str(number) + ". " + first_line
