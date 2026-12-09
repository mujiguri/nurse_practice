// =============================================================
// editor.js — 대본 편집 화면의 단계 줄: 위로 / 아래로 / 아래에 추가 / 삭제
// 화면에서 줄의 순서만 바꾼다. 번호는 목록(<ol>)이 순서대로 저절로 매긴다.
// '저장'을 누르면 줄들이 위에서부터 차례로 app.py(파이썬)에 가서 txt 파일로 저장된다.
// =============================================================
const stepList = document.querySelector("#step-list");

// 내용이 빈 새 줄을 하나 만든다 (첫 줄을 복사해서 내용만 비운다)
function emptyRow() {
  const row = stepList.firstElementChild.cloneNode(true);
  row.querySelector("textarea").value = "";
  return row;
}

// 목록 안의 버튼을 눌렀을 때: 어느 줄의 어떤 버튼인지 보고 처리한다
stepList.addEventListener("click", function (event) {
  const action = event.target.dataset.do;       // 버튼에 적어 둔 값: up, down, add, delete
  const row = event.target.closest("li");       // 그 버튼이 들어 있는 줄
  if (!action) return;                          // 버튼이 아닌 곳을 누른 경우

  if (action === "up" && row.previousElementSibling) {
    stepList.insertBefore(row, row.previousElementSibling);     // 윗줄 앞으로 옮긴다
  }
  if (action === "down" && row.nextElementSibling) {
    stepList.insertBefore(row.nextElementSibling, row);         // 아랫줄을 내 앞으로 옮긴다
  }
  if (action === "add") {
    const newRow = emptyRow();
    row.after(newRow);                                          // 이 줄 바로 아래에 새 줄
    newRow.querySelector("textarea").focus();
  }
  if (action === "delete") {
    if (stepList.children.length > 1) {
      row.remove();
    } else {
      row.querySelector("textarea").value = "";                 // 마지막 한 줄은 지우지 않고 비우기만
    }
  }
});
