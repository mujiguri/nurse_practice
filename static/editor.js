// editor.js - 대본 편집 화면
//   [1] 글자를 끌어서 고르고 버튼을 누르면 굵게, 형광펜, 밑줄 표시를 앞뒤에 붙인다
//   [2] 별표 버튼은 커서가 있는 단계 줄 맨 앞에 ★ 을 붙였다 뗐다 한다
//   [3] AI 에게 줄 글을 복사하고, AI 가 준 글을 칸에 나눠 채운다

const nameInput = document.querySelector("input[name=name]");
const subjectInput = document.querySelector("input[name=subject]");
const limitInput = document.querySelector("input[name=limit]");
const suppliesBox = document.querySelector("textarea[name=supplies]");
const stepsBox = document.querySelector("textarea[name=steps]");
const toolHint = document.getElementById("tool-hint");

let lastBox = stepsBox;   // 마지막으로 글자를 고른 칸

suppliesBox.addEventListener("focus", function () {
  lastBox = suppliesBox;
});
stepsBox.addEventListener("focus", function () {
  lastBox = stepsBox;
});

// [1] 고른 글자 앞뒤에 표시를 붙인다. 이미 붙어 있으면 뗀다
const markButtons = document.querySelectorAll("[data-mark]");

for (let i = 0; i < markButtons.length; i++) {
  const btn = markButtons[i];

  btn.addEventListener("click", function () {
    const mark = btn.dataset.mark;
    const start = lastBox.selectionStart;
    const end = lastBox.selectionEnd;
    const text = lastBox.value;
    const picked = text.slice(start, end);

    if (picked === "" || picked.includes("\n")) {
      toolHint.textContent = "꾸밀 글자를 한 줄 안에서 끌어서 고른 뒤 눌러 주세요.";
      return;
    }

    const before = text.slice(0, start);
    const after = text.slice(end);

    if (before.endsWith(mark) && after.startsWith(mark)) {
      lastBox.value = before.slice(0, before.length - mark.length) + picked + after.slice(mark.length);
      lastBox.focus();
      lastBox.setSelectionRange(start - mark.length, end - mark.length);
    } else {
      lastBox.value = before + mark + picked + mark + after;
      lastBox.focus();
      lastBox.setSelectionRange(start + mark.length, end + mark.length);
    }
    toolHint.textContent = "저장하면 대본 화면에서 꾸며진 모습으로 보여요.";
  });
}

// [2] 커서가 있는 줄이 "3. 내용" 같은 단계 줄이면 번호 바로 뒤에 ★ 을 붙였다 뗐다 한다
document.getElementById("star-btn").addEventListener("click", function () {
  const text = stepsBox.value;
  const pos = stepsBox.selectionStart;
  const lineStart = text.lastIndexOf("\n", pos - 1) + 1;
  let lineEnd = text.indexOf("\n", pos);
  if (lineEnd === -1) {
    lineEnd = text.length;
  }

  const line = text.slice(lineStart, lineEnd);
  const found = line.match(/^(\s*\d+[.)]\s*)(★\s*)?(.*)$/);

  if (!found) {
    toolHint.textContent = "대본 칸에서 번호가 붙은 단계 줄을 누른 뒤 별표를 눌러 주세요.";
    return;
  }

  let newLine = found[1] + "★" + found[3];
  if (found[2]) {
    newLine = found[1] + found[3];
  }

  stepsBox.value = text.slice(0, lineStart) + newLine + text.slice(lineEnd);
  stepsBox.focus();
  stepsBox.setSelectionRange(lineStart + newLine.length, lineStart + newLine.length);
  toolHint.textContent = "별표가 붙은 단계는 번호 옆에 ★ 이 보여요.";
});

// [3] 새 대본 화면에만 있는 AI 로 옮기기 칸
const promptBox = document.getElementById("ai-prompt");

if (promptBox) {
  const copyBtn = document.getElementById("copy-btn");
  const resultBox = document.getElementById("ai-result");
  const fillHint = document.getElementById("fill-hint");

  // AI 에게 줄 글을 복사한다
  copyBtn.addEventListener("click", function () {
    promptBox.select();
    document.execCommand("copy");
    copyBtn.textContent = "복사했어요";
  });

  // AI 가 준 글을 한 줄씩 읽어서 이름, 과목, 제한시간, 준비물, 대본 칸에 나눠 넣는다
  document.getElementById("fill-btn").addEventListener("click", function () {
    const lines = resultBox.value.split("\n");
    const supplies = [];
    const steps = [];
    let section = "";

    for (let i = 0; i < lines.length; i++) {
      const line = lines[i].trim();
      if (line === "" || line.startsWith("```")) {
        continue;
      }
      const value = line.slice(line.indexOf(":") + 1).trim();

      if (line.startsWith("술기명:")) {
        nameInput.value = value;
      } else if (line.startsWith("과목:")) {
        if (value !== "") {
          subjectInput.value = value;
        }
      } else if (line.startsWith("제한시간:")) {
        const minutes = value.replace(/[^0-9.]/g, "");
        if (minutes !== "") {
          limitInput.value = minutes;
        }
      } else if (line === "[준비물]") {
        section = "supplies";
      } else if (line === "[대본]") {
        section = "steps";
      } else if (section === "supplies") {
        supplies.push(line.replace(/^[-*]\s*/, ""));
      } else if (section === "steps") {
        steps.push(line);
      }
    }

    if (steps.length === 0) {
      fillHint.textContent = "[대본] 아래에 단계가 없어요. AI 가 준 글을 처음부터 끝까지 붙여 넣었는지 확인해 주세요.";
      return;
    }

    suppliesBox.value = supplies.join("\n");
    stepsBox.value = steps.join("\n");
    fillHint.textContent = "칸에 채웠어요. 아래에서 내용을 확인하고 저장을 눌러 주세요.";
    nameInput.scrollIntoView({ behavior: "smooth", block: "start" });
  });
}
