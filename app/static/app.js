const getElement = (id) => document.getElementById(id);

const elements = {
  cameraButton: getElement("take"),
  cameraInput: getElement("cam"),
  cameraPanel: getElement("camera"),
  cameraVideo: getElement("cameraVideo"),
  captureButton: getElement("capture"),
  cancelCameraButton: getElement("cancelCamera"),
  uploadInput: getElement("up"),
  preview: getElement("preview"),
  status: getElement("status"),
  result: getElement("result"),
  numberInput: getElement("vin"),
  numberDetails: getElement("check"),
  copyButton: getElement("copy"),
  rescanButton: getElement("rescan"),
};

const initialStatus =
  "Photograph the VIN or chassis/frame number, filling most of the frame.";
let scanId = 0;
let numberDetails = "";
let cameraStream = null;
let previewUrl = null;

function setStatus(message) {
  elements.status.textContent = message;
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
  elements.preview.hidden = true;
  elements.cameraInput.value = "";
  elements.uploadInput.value = "";
  setStatus(initialStatus);
}

function validateNumber() {
  const value = elements.numberInput.value.toUpperCase();
  elements.numberInput.value = value;

  const isVin = /^[A-HJ-NPR-Z0-9]{17}$/.test(value);
  const isChassisNumber =
    value.length >= 5 &&
    value.length < 17 &&
    /^[A-Z0-9]+$/.test(value) &&
    /[A-Z]/.test(value) &&
    /\d/.test(value);

  elements.numberDetails.textContent =
    isVin || isChassisNumber
      ? numberDetails
      : `${value.length} characters. Enter a 17-character VIN or 5–16 character chassis/frame number.`;
  elements.copyButton.disabled = !(isVin || isChassisNumber);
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

  if (matchMedia("(pointer: coarse)").matches || !navigator.mediaDevices?.getUserMedia) {
    elements.cameraInput.click();
    return;
  }

  elements.cameraButton.disabled = true;
  setStatus("Starting camera…");

  try {
    cameraStream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: { ideal: "environment" } },
      audio: false,
    });

    elements.cameraVideo.onloadedmetadata = () => {
      elements.captureButton.disabled = false;
      setStatus("Position the number in view, then capture the photo.");
    };
    elements.cameraVideo.srcObject = cameraStream;
    elements.cameraPanel.hidden = false;
    elements.cameraButton.hidden = true;
    await elements.cameraVideo.play();
  } catch (error) {
    stopCamera();
    setStatus(cameraErrorMessage(error));
  }
}

function capturePhoto() {
  const video = elements.cameraVideo;
  if (!video.videoWidth) return;

  const canvas = document.createElement("canvas");
  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  const context = canvas.getContext("2d");
  if (!context) {
    setStatus("Couldn’t capture the photo. Please use Upload image instead.");
    return;
  }
  context.drawImage(video, 0, 0);

  canvas.toBlob((blob) => {
    if (!blob) {
      setStatus("Couldn’t capture the photo. Please try again or use Upload image.");
      return;
    }

    stopCamera();
    scanImage(new File([blob], "camera-capture.jpg", { type: "image/jpeg" }));
  }, "image/jpeg", 0.92);
}

function showResult(data) {
  elements.numberInput.value = data.vin;
  numberDetails =
    data.number_type === "vin"
      ? `Confidence ${Math.round(data.confidence * 100)}%. ${
          data.check_digit
            ? "Check digit matches."
            : "Check digit doesn’t match, so compare carefully (normal for some markets)."
        }`
      : `Chassis/frame number. Confidence ${Math.round(data.confidence * 100)}%.`;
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
  elements.preview.hidden = false;
  setStatus("Reading the image…");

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
    setStatus(
      error instanceof Error
        ? error.message
        : "Couldn’t reach the scanner. Check that the server is running and retry.",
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
    setStatus(initialStatus);
  });
  elements.numberInput.addEventListener("input", validateNumber);
  elements.rescanButton.addEventListener("click", resetScanner);
  elements.copyButton.addEventListener("click", copyNumber);
}

bindEvents();
