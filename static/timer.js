// timer.js: 연습 화면의 타이머
//   1) 가운데 버튼을 누르면 시간이 가고, 다시 누르면 멈춘다
//   2) 지금까지 흐른 시간(초)을 폼의 숨은 칸(elapsed)에 계속 적어 둔다
//      '연습 끝'을 누르면 그 숫자가 app.py 로 가서 기록과 판정에 쓰인다
const timer = document.querySelector("#timer");
const limit = Number(timer.dataset.limit);          // 제한시간(초). HTML 의 data-limit 값
const remainText = document.querySelector("#remain");
const playBtn = document.querySelector("#play-btn");
const playIcon = document.querySelector("#play-icon");
const pauseIcon = document.querySelector("#pause-icon");
const finishBtn = document.querySelector("#finish-btn");
const elapsedInput = document.querySelector("#elapsed");

let running = false;     // 지금 시간이 가고 있는지
let passed = 0;          // 지금까지 흐른 시간(밀리초). 멈춰 있는 동안은 늘지 않는다
let lastTime = 0;        // 마지막으로 시간을 더한 시각

// 7 을 "07" 로
function twoDigits(number) {
  return String(number).padStart(2, "0");
}

// 흐른 시간을 더하고 화면의 숫자를 고쳐 쓴다
function showTime() {
  if (running) {
    const now = Date.now();
    passed += now - lastTime;
    lastTime = now;
  }
  const seconds = Math.floor(passed / 1000);
  const hundredths = Math.floor(passed / 10) % 100;
  elapsedInput.value = seconds;      // app.py 에 보낼 시간(초)
  timer.textContent = twoDigits(Math.floor(seconds / 60)) + ":" + twoDigits(seconds % 60) + "." + twoDigits(hundredths);

  const remain = limit - seconds;
  if (remain < 0) {
    timer.classList.add("over");
    remainText.textContent = "제한시간을 " + twoDigits(Math.floor(-remain / 60)) + ":" + twoDigits(-remain % 60) + " 넘겼어요";
  } else if (passed > 0) {
    remainText.textContent = "남은 시간 " + twoDigits(Math.floor(remain / 60)) + ":" + twoDigits(remain % 60);
  }
}

// 가운데 버튼: 시작과 멈춤을 번갈아 한다
playBtn.addEventListener("click", function () {
  if (running) {
    showTime();                      // 멈추기 직전까지 흐른 시간을 더해 둔다
    running = false;
  } else {
    running = true;
    lastTime = Date.now();
    finishBtn.disabled = false;      // 한 번 시작하면 연습 끝 버튼을 누를 수 있다
  }
  playIcon.hidden = running;
  pauseIcon.hidden = !running;
});

setInterval(showTime, 50);           // 0.05초마다 showTime 을 다시 부른다

//   3) 연습 중에 실수한 단계를 누르면 그때의 시간이 찍힌다. 다시 누르면 지워진다
//      찍힌 것들은 "3@83;7@210" 모양(단계 번호@초)으로 폼의 숨은 칸(missed)에 적어 둔다
const missedInput = document.querySelector("#missed");
const stamps = {};                   // {단계 번호: 누른 시각(초)}

for (const step of document.querySelectorAll(".run-script .step")) {
  step.addEventListener("click", function () {
    if (passed === 0) return;        // 시작하기 전에는 찍지 않는다
    const no = step.dataset.no;
    const label = step.querySelector(".stamp");
    if (no in stamps) {
      delete stamps[no];
      label.hidden = true;
    } else {
      const seconds = Math.floor(passed / 1000);
      stamps[no] = seconds;
      label.textContent = "실수 " + twoDigits(Math.floor(seconds / 60)) + ":" + twoDigits(seconds % 60);
      label.hidden = false;
    }
    step.classList.toggle("picked", no in stamps);

    const parts = [];
    for (const key in stamps) {
      parts.push(key + "@" + stamps[key]);
    }
    missedInput.value = parts.join(";");
  });
}
