(() => {
  const form = document.getElementById("reading-form");
  const levelInput = document.getElementById("water-level-input");
  const levelSlider = document.getElementById("water-level-slider");
  const validationError = document.getElementById("validation-error");
  const dangerBanner = document.getElementById("danger-banner");

  const statusCard = document.getElementById("status-card");
  const statusPill = document.getElementById("status-pill");
  const statusLevel = document.getElementById("status-level");
  const statusMessage = document.getElementById("status-message");
  const liveDepthReadout = document.getElementById("live-depth-readout");
  const waterRect = document.getElementById("water-rect");

  const codeSafe = document.getElementById("code-safe");
  const codeCaution = document.getElementById("code-caution");
  const codeDanger = document.getElementById("code-danger");

  const readingsTbody = document.getElementById("readings-tbody");
  const clearLogBtn = document.getElementById("clear-log-btn");
  const autoRainBtn = document.getElementById("auto-rain-btn");
  const autoRainStatus = document.getElementById("auto-rain-status");
  const pipelineSteps = Array.from(document.querySelectorAll(".pipeline-step"));

  let rainTimer = null;
  let rainLevel = 2;

  function playAlertBeep() {
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return;
      const ctx = new AudioCtx();
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "square";
      osc.frequency.setValueAtTime(880, ctx.currentTime);
      gain.gain.setValueAtTime(0.06, ctx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.35);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start();
      osc.stop(ctx.currentTime + 0.35);
    } catch (_) {
      // Ignore audio errors if autoplay is blocked
    }
  }

  function animatePipeline(maxStep = 5) {
    pipelineSteps.forEach((el) => el.classList.remove("active"));
    pipelineSteps.forEach((el, idx) => {
      if (idx < maxStep) {
        setTimeout(() => {
          el.classList.add("active");
        }, idx * 90);
      }
    });
  }

  function updateUnderpassVisual(levelCm) {
    const clamped = Math.max(0, Math.min(50, levelCm));
    const pxHeight = clamped * 2.5;
    const yPos = 185 - pxHeight;
    waterRect.setAttribute("y", yPos.toFixed(1));
    waterRect.setAttribute("height", (pxHeight + 20).toFixed(1));
    liveDepthReadout.textContent = `${levelCm.toFixed(1)} cm`;
  }

  function updateCodeHighlight(status) {
    [codeSafe, codeCaution, codeDanger].forEach((el) =>
      el.classList.remove("active-branch")
    );
    if (status === "SAFE") codeSafe.classList.add("active-branch");
    else if (status === "CAUTION") codeCaution.classList.add("active-branch");
    else if (status === "DANGER") codeDanger.classList.add("active-branch");
  }

  function updateStatusUI(data) {
    validationError.classList.add("hidden");
    validationError.textContent = "";

    statusCard.classList.remove("status-safe", "status-caution", "status-danger");
    if (data.status === "SAFE") statusCard.classList.add("status-safe");
    else if (data.status === "CAUTION") statusCard.classList.add("status-caution");
    else if (data.status === "DANGER") statusCard.classList.add("status-danger");

    statusPill.textContent = data.status;
    statusLevel.textContent = `${Number(data.level_cm).toFixed(1)} cm`;
    statusMessage.textContent = data.message;

    if (data.status === "DANGER") {
      dangerBanner.classList.remove("hidden");
      playAlertBeep();
    } else {
      dangerBanner.classList.add("hidden");
    }

    updateUnderpassVisual(Number(data.level_cm));
    updateCodeHighlight(data.status);
  }

  function showValidationError(message) {
    validationError.textContent = message;
    validationError.classList.remove("hidden");
    animatePipeline(2);
  }

  function renderReadings(readings) {
    if (!readings || readings.length === 0) {
      readingsTbody.innerHTML =
        '<tr><td colspan="4" class="empty-row">No readings recorded yet.</td></tr>';
      return;
    }

    readingsTbody.innerHTML = readings
      .map(
        (r) => `
        <tr>
          <td>${r.timestamp}</td>
          <td><strong>${Number(r.level_cm).toFixed(1)} cm</strong></td>
          <td><span class="badge badge-${r.status}">${r.status}</span></td>
          <td>${r.alert_triggered ? "🚨 ALERT TRIGGERED" : "—"}</td>
        </tr>
      `
      )
      .join("");
  }

  async function loadReadings() {
    const res = await fetch("/api/readings");
    const data = await res.json();
    renderReadings(data.readings);
  }

  async function submitReading(rawValue) {
    animatePipeline(5);
    const res = await fetch("/api/readings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ level_cm: rawValue }),
    });
    const data = await res.json();

    if (!res.ok || !data.valid) {
      showValidationError(data.error || "Invalid input.");
      return;
    }

    updateStatusUI(data);
    await loadReadings();
  }

  // Sync slider -> input
  levelSlider.addEventListener("input", () => {
    levelInput.value = levelSlider.value;
  });

  // Sync input -> slider when numeric
  levelInput.addEventListener("input", () => {
    const parsed = parseFloat(levelInput.value);
    if (!Number.isNaN(parsed) && parsed >= 0 && parsed <= 50) {
      levelSlider.value = parsed;
    }
  });

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    submitReading(levelInput.value);
  });

  // Review 1 Test Case Buttons
  document.querySelectorAll(".btn-test").forEach((btn) => {
    btn.addEventListener("click", () => {
      const val = btn.getAttribute("data-test");
      levelInput.value = val;
      const parsed = parseFloat(val);
      if (!Number.isNaN(parsed)) {
        levelSlider.value = Math.min(50, Math.max(0, parsed));
      }
      submitReading(val);
    });
  });

  // Clear Log
  clearLogBtn.addEventListener("click", async () => {
    await fetch("/api/readings", { method: "DELETE" });
    await loadReadings();
  });

  // Simulate Heavy Rain (Auto-Rise)
  function stopAutoRain() {
    if (rainTimer) {
      clearInterval(rainTimer);
      rainTimer = null;
    }
    autoRainBtn.classList.remove("running");
    autoRainBtn.textContent = "🌧️ Simulate Heavy Rain (Auto-Rise)";
    autoRainStatus.textContent = "";
  }

  autoRainBtn.addEventListener("click", () => {
    if (rainTimer) {
      stopAutoRain();
      return;
    }

    rainLevel = 2;
    autoRainBtn.classList.add("running");
    autoRainBtn.textContent = "⏹ Stop Heavy Rain Simulation";
    autoRainStatus.textContent = "Rising from 2 cm to 35 cm...";

    const stepRain = () => {
      levelInput.value = rainLevel;
      levelSlider.value = rainLevel;
      submitReading(rainLevel);
      if (rainLevel >= 35) {
        stopAutoRain();
        autoRainStatus.textContent = "Simulation complete (reached 35 cm).";
        return;
      }
      rainLevel += 3;
      if (rainLevel > 35) rainLevel = 35;
    };

    stepRain();
    rainTimer = setInterval(stepRain, 1500);
  });

  // Initial load
  animatePipeline(4);
  loadReadings();
})();
