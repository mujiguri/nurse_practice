// study.js - 술기 화면의 대본 탭
//   [1] 가리고 외우기: 대본 글자를 가려 두고, 단계를 누르면 그 단계만 열린다
//   [2] 구두 지식 문답: 질문만 보여 주고, 질문을 누르면 답이 열린다
//   [3] 대본, 기록 탭: 탭을 눌러도 보던 위치가 그대로 남는다

// [1] 가리고 외우기
const hideBtn = document.getElementById("hide-btn");

if (hideBtn) {
  const stepList = document.querySelector(".step-list");
  const hideHint = document.getElementById("hide-hint");
  const steps = document.querySelectorAll(".script-step-item");

  // 단추를 누를 때마다 가리기를 켰다 껐다 한다. 켤 때는 열어 둔 단계도 다시 가린다
  hideBtn.addEventListener("click", function () {
    const hiding = stepList.classList.toggle("is-hiding");
    hideBtn.classList.toggle("is-active", hiding);
    hideHint.hidden = !hiding;

    if (hiding) {
      hideBtn.textContent = "가리기 끝";
    } else {
      hideBtn.textContent = "가리고 외우기";
    }
    for (let i = 0; i < steps.length; i++) {
      steps[i].classList.remove("is-open");
    }
  });

  // 가린 동안에만 단계를 눌러서 열었다 닫았다 할 수 있다
  for (let i = 0; i < steps.length; i++) {
    steps[i].addEventListener("click", function () {
      if (stepList.classList.contains("is-hiding")) {
        steps[i].classList.toggle("is-open");
      }
    });
  }
}

// [2] 구두 지식 문답
const oralText = document.getElementById("oral-text");

if (oralText) {
  const oralList = document.getElementById("oral-list");
  const lines = oralText.value.split("\n");
  let answerBox = null;   // 지금 답을 모으고 있는 칸

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim();
    if (line === "") {
      continue;
    }

    if (line.endsWith("?") || line.endsWith("？")) {
      // 물음표로 끝나는 줄은 새 질문이다. 답 칸은 접어 둔다
      const card = document.createElement("details");
      const question = document.createElement("summary");
      card.className = "oral-card";
      question.textContent = line;
      answerBox = document.createElement("p");
      card.appendChild(question);
      card.appendChild(answerBox);
      oralList.appendChild(card);
    } else if (answerBox) {
      // 그 밖의 줄은 바로 앞 질문의 답이다
      if (answerBox.textContent !== "") {
        answerBox.textContent += "\n";
      }
      answerBox.textContent += line;
    } else {
      // 질문보다 먼저 나온 줄은 그대로 보여 준다
      const plain = document.createElement("p");
      plain.className = "oral-plain";
      plain.textContent = line;
      oralList.appendChild(plain);
    }
  }
}

// [3] 대본, 기록 탭: 화면을 새로 받지 않고 보이는 칸만 바꾼다. 그래서 보던 위치가 그대로 남는다
const tabLinks = document.querySelectorAll(".seg-tabs a");
const mainArea = document.querySelector(".main-area");

for (let i = 0; i < tabLinks.length; i++) {
  tabLinks[i].addEventListener("click", function (event) {
    event.preventDefault();
    const position = mainArea.scrollTop;      // 지금 보고 있는 위치
    const height = mainArea.clientHeight;

    for (let k = 0; k < tabLinks.length; k++) {
      const panel = document.getElementById(tabLinks[k].dataset.panel);
      const picked = k === i;
      tabLinks[k].classList.toggle("is-on", picked);
      // 내용이 짧은 칸으로 바꿔도 화면이 위로 딸려 올라가지 않게 높이를 채워 둔다
      panel.style.minHeight = height + "px";
      panel.hidden = !picked;
    }
    mainArea.scrollTop = position;            // 칸을 바꾼 뒤 보던 위치로 되돌린다
    // 새로고침해도 지금 탭이 열리도록 주소만 바꿔 둔다
    history.replaceState(null, "", tabLinks[i].href);
  });
}
