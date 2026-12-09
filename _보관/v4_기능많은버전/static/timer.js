// =============================================================
// timer.js — 연습 화면의 타이머: 시작 / 잠깐 멈춤 / 계속
//   1) '시작'을 누르면 시간이 가기 시작한다
//   2) '잠깐 멈춤'을 누르면 멈추고, 다시 누르면 이어서 간다
//   3) 지금까지 흐른 시간(초)을 폼의 숨은 칸(elapsed)에 계속 적어 둔다
//      → '연습 끝'을 누르면 그 숫자가 app.py(파이썬)로 가서 기록·판정에 쓰인다
// =============================================================
const timer = document.querySelector("#timer");
const limit = Number(timer.dataset.limit);          // 제한시간(초). HTML의 data-limit 값
const startBtn = document.querySelector("#start-btn");
const pauseBtn = document.querySelector("#pause-btn");
const finishBtn = document.querySelector("#finish-btn");
const elapsedInput = document.querySelector("#elapsed");

let running = false;     // 지금 시간이 가고 있는지 (true / false)
let passed = 0;          // 지금까지 흐른 시간(밀리초). 멈춰 있는 동안은 늘지 않는다
let lastTime = 0;        // 마지막으로 시간을 더한 시각

// 7 → "07"
function twoDigits(number) {
  return String(number).padStart(2, "0");
}

// 흐른 시간을 더하고, 화면의 숫자를 고쳐 쓴다
function showTime() {
  if (running) {
    const now = Date.now();          // 지금 시각(밀리초)
    passed += now - lastTime;        // 지난번에 본 뒤로 흐른 만큼 더한다
    lastTime = now;
  }
  const seconds = Math.floor(passed / 1000);
  elapsedInput.value = seconds;      // 파이썬에 보낼 소요시간(초)

  let remain = limit - seconds;      // 남은 시간(초)
  let sign = "";
  if (remain < 0) {                  // 제한시간을 넘기면 "+00:12"처럼 넘긴 시간을 보여 준다
    remain = -remain;
    sign = "+";
    timer.classList.add("over");
  }
  timer.textContent = sign + twoDigits(Math.floor(remain / 60)) + ":" + twoDigits(remain % 60);
}

// '시작' 버튼
startBtn.addEventListener("click", function () {
  running = true;
  lastTime = Date.now();
  startBtn.hidden = true;            // 시작 버튼은 숨기고
  pauseBtn.hidden = false;           // 잠깐 멈춤 버튼을 보여 주고
  finishBtn.disabled = false;        // 연습 끝 버튼을 누를 수 있게 한다
});

// '잠깐 멈춤' ↔ '계속' 버튼
pauseBtn.addEventListener("click", function () {
  if (running) {
    showTime();                      // 멈추기 직전까지 흐른 시간을 더해 두고
    running = false;
    pauseBtn.textContent = "계속";
  } else {
    running = true;
    lastTime = Date.now();
    pauseBtn.textContent = "잠깐 멈춤";
  }
});

setInterval(showTime, 200);          // 0.2초마다 showTime을 다시 부른다
