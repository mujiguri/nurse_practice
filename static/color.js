// color.js - 과목 색
//   과목마다 고른 색을 이 브라우저에 저장해 두고(localStorage),
//   과목 카드와 그 과목에 속한 대본 카드의 위쪽 띠에 같은 색을 칠한다

const COLORS = ["#0f9d8a", "#2c7be5", "#f59e0b", "#e5484d", "#8b5cf6", "#ec4899"];

// 저장해 둔 과목별 색을 읽는다. 예) {"기본간호학1": "#0f9d8a"}
function loadColors() {
  const saved = localStorage.getItem("subjectColors");
  if (saved === null) {
    return {};
  }
  return JSON.parse(saved);
}

function saveColors(colors) {
  localStorage.setItem("subjectColors", JSON.stringify(colors));
}

// 화면에 있는 카드를 과목 색으로 칠한다. 아직 색이 없는 과목은 처음 나온 순서대로 색을 하나씩 받는다
function paintCards() {
  const colors = loadColors();
  const cards = document.querySelectorAll("[data-subject]");

  for (let i = 0; i < cards.length; i++) {
    const subject = cards[i].dataset.subject;
    if (!colors[subject]) {
      colors[subject] = COLORS[Object.keys(colors).length % COLORS.length];
    }
    cards[i].style.setProperty("--card-color", colors[subject]);
  }
  saveColors(colors);
}

paintCards();

// 과목 화면의 색 고르기: 팔레트 단추를 누르면 색 동그라미가 나오고, 하나를 누르면 그 과목의 색이 바뀐다
const colorBtn = document.getElementById("color-btn");

if (colorBtn) {
  const colorRow = document.getElementById("color-row");
  const subject = colorRow.dataset.subject;

  for (let i = 0; i < COLORS.length; i++) {
    const dot = document.createElement("button");
    dot.type = "button";
    dot.className = "color-dot";
    dot.style.background = COLORS[i];

    dot.addEventListener("click", function () {
      const colors = loadColors();
      colors[subject] = COLORS[i];
      saveColors(colors);
      paintCards();
    });
    colorRow.appendChild(dot);
  }

  colorBtn.addEventListener("click", function () {
    colorRow.hidden = !colorRow.hidden;
  });
}
