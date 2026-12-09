// =============================================================
// record.js — 화면 안에서 녹화·녹음하기 (연습 화면, 내 목소리 녹음 화면)
// 브라우저의 카메라·마이크는 자바스크립트로만 켤 수 있다.
//   1) 화면이 열리면 카메라·마이크를 켜고 미리 보기를 보여 준다 (아직 녹화는 안 한다)
//   2) '시작'을 누르면 녹화를 시작한다.  '잠깐 멈춤'을 누르면 녹화도 멈춘다
//   3) 폼의 버튼(연습 끝 / 녹음 끝내고 저장)을 누르면 녹화를 끝내고,
//      녹화 파일을 폼의 파일 칸에 넣은 다음 폼을 보낸다
//   → 파일을 받아서 저장하고 기록하는 일은 app.py(파이썬)가 한다
// =============================================================
const form = document.querySelector("form[data-record]");
const mode = form.dataset.record;                         // "video"(영상) 또는 "audio"(음성만)
const fileInput = form.querySelector('input[type="file"]');
const saveBtn = form.querySelector("button");             // 연습 끝 / 녹음 끝내고 저장
// (연습 화면에서는 timer.js와 함께 돌아서, 변수 이름이 timer.js와 겹치지 않게 지었다)
const recStartBtn = document.querySelector("#start-btn");
const recPauseBtn = document.querySelector("#pause-btn");    // 내 목소리 녹음 화면에는 없다
const statusText = document.querySelector("#record-status");
const preview = document.querySelector("#preview");

let recorder = null;       // 녹화기 (카메라를 켜지 못하면 계속 null)
const chunks = [];         // 녹화 조각들이 1초마다 쌓인다

// 준비가 끝났을 때: 안내 문구를 바꾸고 '시작' 버튼을 누를 수 있게 한다
function ready(message) {
  statusText.textContent = message;
  recStartBtn.disabled = false;
}

// 1) 카메라·마이크 켜기
async function openCamera() {
  if (!navigator.mediaDevices || !window.MediaRecorder) {
    ready("이 브라우저(주소)에서는 녹화를 쓸 수 없어요. 녹화 없이 진행돼요.");
    return;
  }

  // 처음에는 브라우저가 카메라·마이크를 써도 되는지 물어본다
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      audio: true,
      video: mode === "video" ? { width: 640, height: 480 } : false,
    });
  } catch (error) {
    ready("카메라·마이크를 켜지 못했어요. 브라우저의 권한을 확인해 주세요. 녹화 없이 진행돼요.");
    return;
  }
  if (mode === "video" && preview) {
    preview.srcObject = stream;        // 미리 보기 화면에 카메라를 연결
    preview.hidden = false;
  }

  // 크롬은 그냥 두면 webm으로 녹화하는데, 길이 정보가 없어서 다시 볼 때 구간 이동이 잘 안 된다.
  // 그래서 만들 수 있으면 mp4로 녹화한다.
  const options = { videoBitsPerSecond: 1000000, audioBitsPerSecond: 64000 };
  const wanted = mode === "video" ? ["video/mp4;codecs=avc1,mp4a.40.2", "video/mp4"] : ["audio/mp4"];
  for (const type of wanted) {
    if (MediaRecorder.isTypeSupported(type)) {
      options.mimeType = type;
      break;
    }
  }

  recorder = new MediaRecorder(stream, options);
  recorder.ondataavailable = function (event) {
    if (event.data.size > 0) chunks.push(event.data);
  };
  ready("준비됐어요. '시작'을 누르면 " + (mode === "video" ? "녹화" : "녹음") + "가 시작돼요.");
}

// 2) '시작' 버튼: 녹화 시작
recStartBtn.addEventListener("click", function () {
  recStartBtn.hidden = true;
  saveBtn.disabled = false;
  if (recorder) {
    recorder.start(1000);              // 1초마다 조각을 chunks에 쌓는다
    statusText.textContent = mode === "video" ? "● 녹화 중" : "● 녹음 중";
  }
});

// '잠깐 멈춤' ↔ '계속' 버튼: 녹화도 같이 멈췄다가 이어서 한다
if (recPauseBtn) {
  recPauseBtn.addEventListener("click", function () {
    if (!recorder) return;
    if (recorder.state === "recording") {
      recorder.pause();
      statusText.textContent = "잠깐 멈춤";
    } else if (recorder.state === "paused") {
      recorder.resume();
      statusText.textContent = mode === "video" ? "● 녹화 중" : "● 녹음 중";
    }
  });
}

// 3) 폼의 버튼을 눌렀을 때
form.addEventListener("submit", function (event) {
  if (!recorder || recorder.state === "inactive") {
    return;                            // 녹화한 것이 없으면 폼을 그대로 보낸다
  }
  event.preventDefault();              // 폼 보내기를 잠깐 멈추고, 녹화부터 끝낸다
  saveBtn.disabled = true;
  statusText.textContent = "저장 중…";

  recorder.onstop = function () {
    // 녹화 조각들을 파일 하나로 합친다
    const type = recorder.mimeType || (mode === "video" ? "video/webm" : "audio/webm");
    let extension = "webm";
    if (type.includes("mp4")) {
      extension = mode === "video" ? "mp4" : "m4a";
    }
    const file = new File(chunks, "record." + extension, { type: type });

    // 폼의 파일 칸에 파일을 넣는다 (DataTransfer라는 상자에 담아서 넣어야 한다)
    const box = new DataTransfer();
    box.items.add(file);
    fileInput.files = box.files;

    form.submit();                     // 이제 폼을 보낸다 → app.py가 받는다
  };
  recorder.stop();
});

openCamera();
