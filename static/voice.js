// voice.js - 8번 기능: 브라우저 음성(Web Speech API)으로 대본 한 단계씩 읽기
// 버튼을 누르면 1번 단계부터 차례대로 읽어 주고, 읽는 중인 단계를 강조해 줘요.

const voiceBtn = document.getElementById("voice-btn");

if (voiceBtn) {
  const stepItems = document.querySelectorAll(".script-step-item");
  const voiceHint = document.getElementById("voice-hint");
  let reading = false;
  let currentMsg = null;   // 읽는 중인 문장. 변수에 잡아 두지 않으면 브라우저가 중간에 지워서 다음 단계로 못 넘어갈 때가 있다
  let startTimer = null;   // 읽기가 시작됐는지 기다리는 타이머

  // 강조 표시 모두 지우기
  function clearHighlight() {
    for (let i = 0; i < stepItems.length; i++) {
      stepItems[i].classList.remove("is-reading");
    }
  }

  // 음성 읽기 멈추기
  function stopReading() {
    reading = false;
    currentMsg = null;
    clearTimeout(startTimer);
    window.speechSynthesis.cancel();
    clearHighlight();
    voiceBtn.textContent = "🔊";
    voiceBtn.title = "대본 듣기";
    voiceBtn.classList.remove("is-active");
  }

  // 소리를 못 내는 브라우저일 때: 1번에 멈춰 있지 않고 읽기를 끝낸 뒤 알려 준다
  function showNoVoice() {
    if ("speechSynthesis" in window) {
      stopReading();
    }
    voiceBtn.textContent = "🔇";
    voiceBtn.title = "이 브라우저는 음성을 읽어 주지 못해요";
    voiceHint.hidden = false;
  }

  // index번째 단계 읽고, 끝나면 다음 단계로 넘어가기
  function readStep(index) {
    if (!reading || index >= stepItems.length) {
      stopReading();
      return;
    }

    clearHighlight();
    const item = stepItems[index];
    item.classList.add("is-reading");
    item.scrollIntoView({ behavior: "smooth", block: "center" });

    const stepNum = item.dataset.step;
    const textEl = item.querySelector(".step-text");
    const msg = new SpeechSynthesisUtterance(stepNum + "번. " + textEl.textContent);
    msg.lang = "ko-KR";
    msg.rate = 1.0;
    currentMsg = msg;

    let started = false;
    msg.onstart = function () {
      started = true;
    };

    msg.onend = function () {
      if (reading && currentMsg === msg) {
        readStep(index + 1);
      }
    };

    // 멈춤 버튼을 눌러서 끊긴 것이 아니라 읽다가 오류가 난 경우
    msg.onerror = function () {
      if (reading && currentMsg === msg) {
        showNoVoice();
      }
    };

    // 4초가 지나도 읽기 시작을 안 하면 소리를 못 내는 브라우저로 본다
    clearTimeout(startTimer);
    startTimer = setTimeout(function () {
      if (reading && currentMsg === msg && !started) {
        showNoVoice();
      }
    }, 4000);

    window.speechSynthesis.speak(msg);
  }

  voiceBtn.addEventListener("click", function () {
    voiceHint.hidden = true;

    if (!("speechSynthesis" in window)) {
      showNoVoice();
      return;
    }

    if (reading) {
      stopReading();
    } else {
      // 앞에서 읽다 만 것이 남아 있을 때만 지운다
      if (window.speechSynthesis.speaking || window.speechSynthesis.pending) {
        window.speechSynthesis.cancel();
      }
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
