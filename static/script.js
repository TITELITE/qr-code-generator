const elData = document.getElementById("data");
const elFg = document.getElementById("fg");
const elBg = document.getElementById("bg");
const elSize = document.getElementById("size");
const elBorder = document.getElementById("border");
const elFilename = document.getElementById("filename");

const elSizeVal = document.getElementById("sizeVal");
const elBorderVal = document.getElementById("borderVal");

const btnGenerate = document.getElementById("btnGenerate");
const btnPng = document.getElementById("btnPng");
const btnJpg = document.getElementById("btnJpg");
const btnSvg = document.getElementById("btnSvg");

const img = document.getElementById("previewImg");
const placeholder = document.getElementById("placeholder");
const msg = document.getElementById("msg");

function setMsg(text, ok = false) {
  msg.style.color = ok ? "#b4ffd3" : "#ffb4b4";
  msg.textContent = text || "";
}

function syncLabels() {
  elSizeVal.textContent = elSize.value;
  elBorderVal.textContent = elBorder.value;
}
syncLabels();

elSize.addEventListener("input", syncLabels);
elBorder.addEventListener("input", syncLabels);

function getPayload() {
  return {
    data: (elData.value || "").trim(),
    fg: elFg.value,
    bg: elBg.value,
    size: parseInt(elSize.value, 10),
    border: parseInt(elBorder.value, 10),
  };
}

function buildDownloadUrl(fmt) {
  const p = getPayload();
  const filename = (elFilename.value || "qr code").trim() || "qr code";

  const params = new URLSearchParams();
  params.set("data", p.data);
  params.set("fg", p.fg);
  params.set("bg", p.bg);
  params.set("size", String(p.size));
  params.set("border", String(p.border));
  params.set("fmt", fmt);
  params.set("filename", filename);

  return `/download?${params.toString()}`;
}

async function generatePreview() {
  setMsg("");

  const payload = getPayload();
  if (!payload.data) {
    setMsg("Введите текст или ссылку.");
    return;
  }

  btnGenerate.disabled = true;
  btnPng.disabled = true;
  btnJpg.disabled = true;
  btnSvg.disabled = true;

  try {
    const res = await fetch("/api/preview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    const json = await res.json();
    if (!json.ok) {
      setMsg(json.error || "Ошибка генерации.");
      return;
    }

    img.src = json.dataUrl;
    img.style.display = "block";
    placeholder.style.display = "none";

    btnPng.disabled = false;
    btnJpg.disabled = false;
    btnSvg.disabled = false;

    setMsg("Готово. Можно скачать PNG / JPG / SVG.", true);
  } catch (e) {
    setMsg("Ошибка сети/сервера.");
  } finally {
    btnGenerate.disabled = false;
  }
}

btnGenerate.addEventListener("click", generatePreview);

btnPng.addEventListener("click", () => {
  const payload = getPayload();
  if (!payload.data) return setMsg("Сначала сгенерируйте QR.");
  window.location.href = buildDownloadUrl("png");
});

btnJpg.addEventListener("click", () => {
  const payload = getPayload();
  if (!payload.data) return setMsg("Сначала сгенерируйте QR.");
  window.location.href = buildDownloadUrl("jpg");
});

btnSvg.addEventListener("click", () => {
  const payload = getPayload();
  if (!payload.data) return setMsg("Сначала сгенерируйте QR.");
  window.location.href = buildDownloadUrl("svg");
});