// voice.js - 8번 기능: 브라우저 음성(Web Speech API)으로 대본 한 단계씩 읽기
// 버튼을 누르면 1번 단계부터 차례대로 읽어 주고, 읽는 중인 단계를 강조해 줘요.

const voiceBtn = document.getElementById("voice-btn");

if (voiceBtn) {
  const stepItems = document.querySelectorAll(".script-step-item");
  let reading = false;
  let currentIndex = 0;

  // 강조 표시 모두 지우기
  function clearHighlight() {
    for (let i = 0; i < stepItems.length; i++) {
      stepItems[i].classList.remove("is-reading");
    }
  }

  // 음성 읽기 멈추기
  function stopReading() {
    reading = false;
    window.speechSynthesis.cancel();
    clearHighlight();
    voiceBtn.textContent = "🔊";
    voiceBtn.title = "대본 듣기";
    voiceBtn.classList.remove("is-active");
  }

  // index번째 단계 읽고, 끝나면 다음 단계로 넘어가기
  function readStep(index) {
    if (!reading || index >= stepItems.length) {
      stopReading();
      return;
    }

    currentIndex = index;
    clearHighlight();
    const item = stepItems[index];
    item.classList.add("is-reading");
    item.scrollIntoView({ behavior: "smooth", block: "center" });

    const stepNum = item.dataset.step;
    const textEl = item.querySelector(".step-text");
    const msg = new SpeechSynthesisUtterance(stepNum + "번. " + textEl.textContent);
    msg.lang = "ko-KR";
    msg.rate = 1.0;

    msg.onend = function () {
      if (reading) {
        readStep(currentIndex + 1);
      }
    };

    window.speechSynthesis.speak(msg);
  }

  voiceBtn.addEventListener("click", function () {
    if (!("speechSynthesis" in window)) {
      voiceBtn.textContent = "🔇";
      voiceBtn.title = "이 브라우저는 음성을 읽어 주지 못해요";
      return;
    }

    if (reading) {
      stopReading();
    } else {
      window.speechSynthesis.cancel();
      reading = true;
      voiceBtn.textContent = "⏹️";
      voiceBtn.title = "듣기 멈춤";
      voiceBtn.classList.add("is-active");
      readStep(0);
    }
  });

  // 다른 페이지로 나갈 때 음성 끄기
  window.addEventListener("beforeunload", function () {
    window.speechSynthesis.cancel();
  });
}
