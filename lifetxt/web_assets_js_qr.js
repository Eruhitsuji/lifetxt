// UTF-8 ECI makes the single native-text QR readable by other QR software.
const ITEMS_QR_BYTE_LIMIT = 600;
const ITEMS_QR_VERSION_LIMIT = 20;
const QR_SCAN_MAX_SIDE = 1600;

function selectedItemsNativeText(items, keys) {
  const selected = items.filter(item => keys.has(itemBulkKey(item)));
  if (!selected.length || selected.length !== keys.size || selected.some(item => item.generated)) return null;
  const records = selected.map(item => item.selection_text === undefined ? item.text : item.selection_text);
  if (records.some(text => !text)) return null;
  return {text: records.join("\n") + "\n", count: records.length};
}

function drawItemsQr(canvas, text) {
  const bytes = new TextEncoder().encode(text);
  if (bytes.length > ITEMS_QR_BYTE_LIMIT) throw new RangeError("QR byte limit");
  const {QrCode, QrSegment} = qrcodegen;
  const qr = QrCode.encodeSegments(
    [QrSegment.makeEci(26), QrSegment.makeBytes(Array.from(bytes))],
    QrCode.Ecc.MEDIUM, 1, ITEMS_QR_VERSION_LIMIT
  );
  const quiet = 4;
  const scale = 6;
  canvas.width = canvas.height = (qr.size + quiet * 2) * scale;
  const context = canvas.getContext("2d");
  context.fillStyle = "#fff";
  context.fillRect(0, 0, canvas.width, canvas.height);
  context.fillStyle = "#000";
  for (let y = 0; y < qr.size; y++) {
    for (let x = 0; x < qr.size; x++) {
      if (qr.getModule(x, y)) context.fillRect((x + quiet) * scale, (y + quiet) * scale, scale, scale);
    }
  }
}

function openItemsQr() {
  const selection = !itemsLoading && itemsEmptyKind !== "error" &&
    selectedItemsNativeText(currentItems, bulkSelectedLines);
  if (!selection) {
    showToast(t("Select current, stored records to share via QR."), "warning");
    return;
  }
  const dialog = document.getElementById("items-qr-dialog");
  document.getElementById("items-qr-text").value = selection.text;
  const bytes = new TextEncoder().encode(selection.text).length;
  const tooLarge = bytes > ITEMS_QR_BYTE_LIMIT;
  document.getElementById("items-qr-generate").disabled = tooLarge;
  document.getElementById("items-qr-size").textContent =
    t("Records / UTF-8 bytes") + " · " + selection.count + " / " + bytes +
    (tooLarge ? " — " + t("The selection exceeds the 600-byte QR limit. Download the selected .txt file.") : "");
  dialog.showModal();
}

function showItemsQr() {
  const canvas = document.getElementById("items-qr-canvas");
  try {
    drawItemsQr(canvas, document.getElementById("items-qr-text").value);
    canvas.hidden = false;
    document.getElementById("items-qr-png").hidden = false;
  } catch (_) {
    showToast(t("QR generation failed. Download the selected .txt file."), "error");
  }
}

function downloadItemsQr() {
  document.getElementById("items-qr-canvas").toBlob(blob => {
    if (blob) WebItemsExport.download(blob, "lifetxt-selected-qr.png");
  }, "image/png");
}

function downloadItemsQrText() {
  const text = document.getElementById("items-qr-text").value;
  WebItemsExport.download(new Blob([text], {type: "text/plain;charset=utf-8"}), "lifetxt-selected.txt");
}

document.getElementById("items-qr-dialog").addEventListener("close", () => {
  document.getElementById("items-qr-text").value = "";
  document.getElementById("items-qr-size").textContent = "";
  document.getElementById("items-qr-png").hidden = true;
  const canvas = document.getElementById("items-qr-canvas");
  canvas.hidden = true;
  canvas.width = canvas.height = 0;
});

function decodeLifeQrText(bytes) {
  if (!bytes?.length || bytes.length > 2953) return null;
  try {
    const text = new TextDecoder("utf-8", {fatal: true}).decode(Uint8Array.from(bytes));
    return /^\s*\[(?: |\/|x|-|>|\?|N)\][ \t]+[A-Z][ \t]/.test(text) && !text.includes("\0") ? text : null;
  } catch (_) {
    return null;
  }
}

function decodeQrFrame(canvas, source, width, height) {
  if (!width || !height) return null;
  const scale = Math.min(1, QR_SCAN_MAX_SIDE / Math.max(width, height));
  const frameWidth = Math.max(1, Math.round(width * scale));
  const frameHeight = Math.max(1, Math.round(height * scale));
  if (canvas.width !== frameWidth || canvas.height !== frameHeight) {
    canvas.width = frameWidth;
    canvas.height = frameHeight;
  }
  const context = canvas.getContext("2d", {willReadFrequently: true});
  context.fillStyle = "#fff";
  context.fillRect(0, 0, canvas.width, canvas.height);
  context.drawImage(source, 0, 0, canvas.width, canvas.height);
  const frame = context.getImageData(0, 0, canvas.width, canvas.height);
  return jsQR(frame.data, frame.width, frame.height);
}

let bulkQrGeneration = 0;
let bulkQrTimer = null;

function setBulkQrStatus(message = "") {
  const status = document.getElementById("bulk-qr-status");
  status.textContent = message ? t(message) : "";
  status.hidden = !message;
}

function stopBulkQrCamera() {
  bulkQrGeneration += 1;
  clearTimeout(bulkQrTimer);
  bulkQrTimer = null;
  const video = document.getElementById("bulk-qr-video");
  video.srcObject?.getTracks().forEach(track => track.stop());
  video.srcObject = null;
  video.hidden = true;
  document.getElementById("bulk-qr-camera").disabled = false;
  document.getElementById("bulk-qr-stop").hidden = true;
  setBulkQrStatus();
}

async function applyBulkQr(result, originalDraft) {
  stopBulkQrCamera();
  if (bulkSavePending) return;
  const text = decodeLifeQrText(result.binaryData);
  if (text === null) {
    setBulkQrStatus("This QR does not contain supported life.txt text.");
    return;
  }
  const input = document.getElementById("bulk-input-text");
  if (input.value !== originalDraft) {
    setBulkQrStatus("The input changed while reading the QR. Read it again to replace the draft.");
    return;
  }
  if (input.value.trim() && input.value !== text &&
      !window.confirm(t("Replace the current draft with records from this QR?"))) return;
  input.value = text;
  await previewBulkInput();
}

async function startBulkQrCamera() {
  if (bulkSavePending) return;
  stopBulkQrCamera();
  if (!navigator.mediaDevices?.getUserMedia) {
    setBulkQrStatus("Camera is unavailable. Open a QR image instead.");
    return;
  }
  const generation = bulkQrGeneration;
  const draft = document.getElementById("bulk-input-text").value;
  const video = document.getElementById("bulk-qr-video");
  document.getElementById("bulk-qr-camera").disabled = true;
  document.getElementById("bulk-qr-stop").hidden = false;
  const fail = () => {
    if (generation !== bulkQrGeneration) return;
    stopBulkQrCamera();
    setBulkQrStatus("Camera is unavailable. Open a QR image instead.");
  };
  try {
    const stream = await navigator.mediaDevices.getUserMedia({video: {facingMode: {ideal: "environment"}}, audio: false});
    if (generation !== bulkQrGeneration) {
      stream.getTracks().forEach(track => track.stop());
      return;
    }
    video.srcObject = stream;
    video.hidden = false;
    stream.getVideoTracks().forEach(track => track.addEventListener("ended", fail, {once: true}));
    await video.play();
    if (generation !== bulkQrGeneration) return;
    setBulkQrStatus("Point the camera at a life.txt QR code.");
    const canvas = document.createElement("canvas");
    const scan = () => {
      if (generation !== bulkQrGeneration) return;
      try {
        const result = video.readyState >= 2 && decodeQrFrame(canvas, video, video.videoWidth, video.videoHeight);
        if (result) {
          void applyBulkQr(result, draft);
          return;
        }
        bulkQrTimer = setTimeout(scan, 250);
      } catch (_) {
        fail();
      }
    };
    scan();
  } catch (_) {
    fail();
  }
}

async function readBulkQrImage(input) {
  const file = input.files?.[0];
  input.value = "";
  if (!file || bulkSavePending) return;
  stopBulkQrCamera();
  if (!["image/png", "image/jpeg", "image/webp"].includes(file.type) || file.size > 20000000) {
    setBulkQrStatus("Choose a PNG, JPEG or WebP image up to 20 MB.");
    return;
  }
  const generation = bulkQrGeneration;
  const draft = document.getElementById("bulk-input-text").value;
  setBulkQrStatus("Reading QR image…");
  let result;
  const url = URL.createObjectURL(file);
  try {
    const image = new Image();
    image.src = url;
    await image.decode();
    if (generation !== bulkQrGeneration) return;
    result = decodeQrFrame(document.createElement("canvas"), image, image.naturalWidth, image.naturalHeight);
  } catch (_) {
    result = null;
  } finally {
    URL.revokeObjectURL(url);
  }
  if (generation !== bulkQrGeneration) return;
  if (result) await applyBulkQr(result, draft);
  else setBulkQrStatus("No readable QR code was found in this image.");
}

window.addEventListener("pagehide", stopBulkQrCamera);
document.addEventListener("visibilitychange", () => {
  if (document.hidden && document.getElementById("bulk-qr-camera").disabled) stopBulkQrCamera();
});
