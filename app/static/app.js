const getElement = (id) => document.getElementById(id);

const elements = {
  cameraButton: getElement("take"),
  cameraInput: getElement("cam"),
  cameraPanel: getElement("camera"),
  cameraVideo: getElement("cameraVideo"),
  captureButton: getElement("capture"),
  cancelCameraButton: getElement("cancelCamera"),
  uploadInput: getElement("up"),
  previewFrame: getElement("previewFrame"),
  preview: getElement("preview"),
  statusPanel: getElement("statusPanel"),
  status: getElement("status"),
  result: getElement("result"),
  numberInput: getElement("vin"),
  numberDetails: getElement("check"),
  copyButton: getElement("copy"),
  rescanButton: getElement("rescan"),
};

let scanId = 0;
let numberDetails = "";
let cameraStream = null;
let previewUrl = null;

function setStatus(message, state = "info") {
  elements.status.textContent = message;
  elements.statusPanel.dataset.state = state;
  elements.statusPanel.hidden = !message;
}

function stopCamera() {
  cameraStream?.getTracks().forEach((track) => track.stop());
  cameraStream = null;
  elements.cameraVideo.srcObject = null;
  elements.cameraVideo.onloadedmetadata = null;
  elements.cameraPanel.hidden = true;
  elements.cameraButton.hidden = false;
  elements.cameraButton.disabled = false;
  elements.captureButton.disabled = true;
}

function clearPreview() {
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  previewUrl = null;
  elements.preview.removeAttribute("src");
}

function resetScanner() {
  scanId += 1;
  stopCamera();
  clearPreview();
  elements.result.hidden = true;
  elements.previewFrame.classList.remove("is-scanning");
  elements.previewFrame.hidden = true;
  elements.cameraInput.value = "";
  elements.uploadInput.value = "";
  setStatus("");
}

function validateNumber() {
  const value = elements.numberInput.value.toUpperCase();
  elements.numberInput.value = value;

  const isVin = /^[A-HJ-NPR-Z0-9]{17}$/.test(value);

  elements.numberDetails.textContent =
    isVin
      ? numberDetails
      : `${value.length} of 17 characters. Enter the complete VIN to copy.`;
  elements.copyButton.disabled = !isVin;
  elements.copyButton.textContent = "Copy";
}

function cameraErrorMessage(error) {
  if (error.name === "NotAllowedError") {
    return "Camera permission was denied. Allow camera access or use Upload image.";
  }
  if (error.name === "NotFoundError") {
    return "No camera was found. Use Upload image instead.";
  }
  return "Couldn’t start the camera. Check browser permissions or use Upload image.";
}

async function startCamera() {
  resetScanner();

  if (!navigator.mediaDevices?.getUserMedia) {
    elements.cameraInput.click();
    return;
  }

  elements.cameraButton.disabled = true;
  setStatus("Starting camera…", "loading");

  try {
    cameraStream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: { ideal: "environment" } },
      audio: false,
    });

    elements.cameraVideo.onloadedmetadata = () => {
      elements.captureButton.disabled = false;
      setStatus("Align all 17 VIN characters inside the frame, then capture.");
    };
    elements.cameraVideo.srcObject = cameraStream;
    elements.cameraPanel.hidden = false;
    elements.cameraButton.hidden = true;
    await elements.cameraVideo.play();
  } catch (error) {
    stopCamera();
    setStatus(cameraErrorMessage(error), "error");
  }
}

function capturePhoto() {
  const video = elements.cameraVideo;
  const frame = elements.cameraPanel.querySelector(".scanner-frame");
  if (!video.videoWidth || !video.videoHeight) {
    setStatus("Camera is still starting. Wait for the preview, then try again.", "error");
    return;
  }
  if (!frame) {
    setStatus("The scanner frame is unavailable. Restart the scanner and try again.", "error");
    return;
  }

  const videoRect = video.getBoundingClientRect();
  const frameRect = frame.getBoundingClientRect();
  const scale = Math.max(
    videoRect.width / video.videoWidth,
    videoRect.height / video.videoHeight,
  );
  const offsetX = (video.videoWidth * scale - videoRect.width) / 2;
  const offsetY = (video.videoHeight * scale - videoRect.height) / 2;
  const cropX = Math.max(
    0,
    Math.min(
      video.videoWidth,
      (frameRect.left - videoRect.left + offsetX) / scale,
    ),
  );
  const cropY = Math.max(
    0,
    Math.min(
      video.videoHeight,
      (frameRect.top - videoRect.top + offsetY) / scale,
    ),
  );
  const cropWidth = Math.min(
    video.videoWidth - cropX,
    frameRect.width / scale,
  );
  const cropHeight = Math.min(
    video.videoHeight - cropY,
    frameRect.height / scale,
  );
  if (cropWidth < 1 || cropHeight < 1) {
    setStatus("Couldn’t frame the scan area. Please restart the scanner.", "error");
    return;
  }

  const canvas = document.createElement("canvas");
  canvas.width = Math.round(cropWidth);
  canvas.height = Math.round(cropHeight);
  const context = canvas.getContext("2d");
  if (!context) {
    setStatus("Couldn’t capture the photo. Please use Upload image instead.", "error");
    return;
  }
  context.drawImage(
    video,
    cropX,
    cropY,
    cropWidth,
    cropHeight,
    0,
    0,
    canvas.width,
    canvas.height,
  );

  canvas.toBlob((blob) => {
    if (!blob) {
      setStatus("Couldn’t capture the photo. Please try again or use Upload image.", "error");
      return;
    }

    stopCamera();
    scanImage(new File([blob], "camera-capture.jpg", { type: "image/jpeg" }));
  }, "image/jpeg", 0.92);
}

function showResult(data) {
  elements.numberInput.value = data.vin;
  elements.previewFrame.classList.remove("is-scanning");
  numberDetails = `VIN detected with ${Math.round(data.confidence * 100)}% OCR confidence.`;
  setStatus(`Read in ${(data.ms / 1000).toFixed(1)} s. Check it against the vehicle.`);
  elements.result.hidden = false;
  validateNumber();
}

async function scanImage(file) {
  if (!file) return;

  resetScanner();
  const currentScanId = scanId;
  previewUrl = URL.createObjectURL(file);
  elements.preview.src = previewUrl;
  elements.previewFrame.hidden = false;
  elements.previewFrame.classList.add("is-scanning");
  setStatus("Reading the image…", "loading");

  const body = new FormData();
  body.append("file", file);

  try {
    const response = await fetch("/scan", {
      method: "POST",
      body,
      signal: AbortSignal.timeout(30000),
    });
    const data = await response.json();

    if (currentScanId !== scanId) return;
    if (!response.ok || data.error) {
      throw new Error(data.error || data.detail || "Couldn’t read this image.");
    }

    showResult(data);
  } catch (error) {
    if (currentScanId !== scanId) return;
    elements.previewFrame.classList.remove("is-scanning");
    setStatus(
      error instanceof Error
        ? error.message
        : "Couldn’t reach the scanner. Check that the server is running and retry.",
      "error",
    );
    elements.cameraInput.value = "";
    elements.uploadInput.value = "";
  }
}

async function copyNumber() {
  try {
    await navigator.clipboard.writeText(elements.numberInput.value);
  } catch {
    elements.numberInput.select();
    if (!document.execCommand("copy")) return;
  }
  elements.copyButton.textContent = "Copied";
}

function handleFileSelection(event) {
  scanImage(event.currentTarget.files?.[0]);
}

function bindEvents() {
  elements.cameraInput.addEventListener("change", handleFileSelection);
  elements.uploadInput.addEventListener("change", handleFileSelection);
  elements.cameraButton.addEventListener("click", startCamera);
  elements.captureButton.addEventListener("click", capturePhoto);
  elements.cancelCameraButton.addEventListener("click", () => {
    stopCamera();
    setStatus("");
  });
  elements.numberInput.addEventListener("input", validateNumber);
  elements.rescanButton.addEventListener("click", resetScanner);
  elements.copyButton.addEventListener("click", copyNumber);
}

bindEvents();
