// timer.js - 1번 기능: 연습 화면 타이머 & 실수 시각 찍기
// (공부하기 쉽게 3부분으로 나누어 작성했어요!)

// [1] HTML 요소 가져오기
const timerDisplay = document.getElementById("timer-display");
const remainText = document.getElementById("remain-text");
const toggleBtn = document.getElementById("toggle-btn");
const playIcon = document.getElementById("play-icon");
const pauseIcon = document.getElementById("pause-icon");
const finishBtn = document.getElementById("finish-btn");
const finishForm = document.getElementById("finish-form");
const elapsedInput = document.getElementById("elapsed-input");
const missedInput = document.getElementById("missed-input");

const limitSec = Number(timerDisplay.dataset.limit); // 제한시간(초)

let isRunning = false;  // 타이머가 돌고 있는지
let elapsedMs = 0;      // 흐른 시간(밀리초)
let lastTick = 0;       // 마지막으로 잰 시각

function pad2(num) {
  return String(num).padStart(2, "0");
}

function formatMinSec(totalSec) {
  const m = Math.floor(totalSec / 60);
  const s = totalSec % 60;
  return pad2(m) + ":" + pad2(s);
}

// [2] 타이머 계산 & 화면 표시
function updateTimer() {
  if (isRunning) {
    const now = Date.now();
    elapsedMs = elapsedMs + (now - lastTick);
    lastTick = now;
  }

  const totalSec = Math.floor(elapsedMs / 1000);
  const centiSec = Math.floor(elapsedMs / 10) % 100;

  timerDisplay.textContent = formatMinSec(totalSec) + "." + pad2(centiSec);
  elapsedInput.value = elapsedMs > 0 ? Math.max(1, totalSec) : 0;

  const remain = limitSec - totalSec;
  if (remain < 0) {
    timerDisplay.classList.add("is-over");
    remainText.classList.add("is-over");
    remainText.textContent = "제한시간 " + formatMinSec(-remain) + " 초과";
  } else if (elapsedMs > 0) {
    timerDisplay.classList.remove("is-over");
    remainText.classList.remove("is-over");
    remainText.textContent = "남은 시간 " + formatMinSec(remain);
  }
}

// 시작 / 멈춤 버튼 클릭
toggleBtn.addEventListener("click", function () {
  if (isRunning) {
    updateTimer();
    isRunning = false;
  } else {
    isRunning = true;
    lastTick = Date.now();
    finishBtn.disabled = false;
  }
  // 아이콘이 svg 라서 .hidden 으로는 안 바뀐다. hidden 속성을 직접 붙였다 뗐다 한다
  playIcon.toggleAttribute("hidden", isRunning);
  pauseIcon.toggleAttribute("hidden", !isRunning);
  toggleBtn.classList.toggle("is-running", isRunning);
});

finishForm.addEventListener("submit", function () {
  updateTimer();
});

setInterval(updateTimer, 50);


// [3] 타이머가 도는 중에 단계를 누르면 실수 시각 찍기 / 다시 누르면 지우기
const mistakeMap = {};
const stepRows = document.querySelectorAll(".step-row");

for (let i = 0; i < stepRows.length; i++) {
  const row = stepRows[i];

  row.addEventListener("click", function () {
    // 시작 전이거나 멈춰 있을 때는 찍히지 않음
    if (!isRunning) {
      return;
    }

    updateTimer();
    const stepNo = row.dataset.step;
    const label = row.querySelector(".stamp-label");

    if (stepNo in mistakeMap) {
      delete mistakeMap[stepNo];
      row.classList.remove("is-picked");
      label.hidden = true;
    } else {
      const nowSec = Math.floor(elapsedMs / 1000);
      mistakeMap[stepNo] = nowSec;
      row.classList.add("is-picked");
      label.textContent = "실수 " + formatMinSec(nowSec);
      label.hidden = false;
    }

    // "3@83;7@210" 문자열로 만들어 숨겨진 input에 저장
    const parts = [];
    for (const key in mistakeMap) {
      parts.push(key + "@" + mistakeMap[key]);
    }
    missedInput.value = parts.join(";");
  });
}
