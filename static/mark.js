// mark.js - 대본 글자에 넣어 둔 표시를 화면에서 꾸며 준다
//   ^^굵게^^   ==형광펜==   __밑줄__
//   단계 맨 앞에 ★ 이 있으면 그 단계 번호에 별표를 붙인다

// 글자에 섞인 < > & 가 태그로 읽히지 않게 바꾼다
function safeText(text) {
  return text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

// 표시 사이의 글자를 굵게, 형광펜, 밑줄 태그로 감싼다
function decorate(text) {
  let html = safeText(text);
  html = html.replace(/\^\^(.+?)\^\^/g, "<b>$1</b>");
  html = html.replace(/==(.+?)==/g, "<mark>$1</mark>");
  // 밑줄 표시는 글자를 감쌀 때만 본다. 이름 칸처럼 _____ 만 길게 쓴 빈칸은 그대로 둔다
  html = html.replace(/(^|[^_])__([^_]+)__(?!_)/g, "$1<u>$2</u>");
  return html;
}

// 대본 단계와 준비물 글자를 하나씩 꾸민다
for (const el of document.querySelectorAll(".step-text, .supply-list span")) {
  let text = el.textContent;
  if (el.classList.contains("step-text") && text.startsWith("★")) {
    text = text.slice(1).trim();
    el.closest("li").classList.add("is-star");
  }
  el.innerHTML = decorate(text);
}
