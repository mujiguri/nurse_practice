// =============================================================
// voice.js — 기계 음성으로 대본 읽어 주기 (보이스오버)
// 브라우저에 들어 있는 '글 읽어 주기' 기능(speechSynthesis)을 쓴다.
//   1) '기계 음성으로 듣기'를 누르면 1번 단계부터 한 단계씩 읽는다
//   2) 읽고 있는 단계에 표시(reading)를 붙여서 화면에서 강조한다
//   3) 한 단계를 다 읽으면 다음 단계로 넘어간다.  '멈춤'을 누르면 멈추고, 다시 누르면 이어서 읽는다
// =============================================================
const voiceBtn = document.querySelector("#voice-btn");
const voiceRate = Number(voiceBtn.dataset.rate);              // 읽는 빠르기 (설정에서 고른 값)
const stepTexts = document.querySelectorAll(".step-text");    // 화면에 있는 대본 단계들

let reading = false;       // 지금 읽는 중인지
let stepIndex = 0;         // 읽을 단계의 순서 (0이 1번 단계)
let nowSpeech = null;      // 지금 읽고 있는 한 마디

// 모든 단계에서 강조 표시를 지운다
function clearMark() {
  for (const text of stepTexts) {
    text.closest(".step").classList.remove("reading");
  }
}

// stepIndex번째 단계를 읽는다. 다 읽으면 다음 단계를 읽는다
function readStep() {
  if (stepIndex >= stepTexts.length) {       // 마지막 단계까지 다 읽었으면 끝
    stopReading();
    stepIndex = 0;
    voiceBtn.textContent = "기계 음성으로 듣기";
    return;
  }
  const stepBox = stepTexts[stepIndex].closest(".step");
  clearMark();
  stepBox.classList.add("reading");                                  // 강조 표시
  stepBox.scrollIntoView({ block: "center", behavior: "smooth" });   // 그 단계가 보이게 화면을 옮긴다

  const speech = new SpeechSynthesisUtterance((stepIndex + 1) + "번. " + stepTexts[stepIndex].textContent);
  speech.lang = "ko-KR";           // 한국어 목소리로
  speech.rate = voiceRate;
  speech.onend = function () {     // 이 단계를 다 읽었을 때
    if (speech !== nowSpeech) return;      // '멈춤'으로 끊긴 것이면 넘어가지 않는다
    stepIndex += 1;
    readStep();
  };
  nowSpeech = speech;
  speechSynthesis.speak(speech);
}

function stopReading() {
  reading = false;
  nowSpeech = null;
  speechSynthesis.cancel();        // 읽던 것을 끊는다
  clearMark();
  voiceBtn.textContent = "이어서 듣기";
}

if (!window.speechSynthesis) {
  voiceBtn.hidden = true;          // 읽어 주기 기능이 없는 브라우저에서는 버튼을 숨긴다
}

// '기계 음성으로 듣기' ↔ '멈춤' 버튼
voiceBtn.addEventListener("click", function () {
  if (reading) {
    stopReading();
  } else {
    reading = true;
    voiceBtn.textContent = "멈춤";
    readStep();
  }
});

// 다른 화면으로 넘어갈 때는 읽기를 끊는다
window.addEventListener("pagehide", function () {
  speechSynthesis.cancel();
});
