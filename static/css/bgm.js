/**
 * Stellar Temperature Classifier (A07) - 16-Bit Observatory BGM Synthesizer
 */
(function () {
  const STORAGE_KEY = "stellar_a07_bgm_enabled";
  let audioCtx = null;
  let isPlaying = false;
  let stepTimer = null;
  let stepIndex = 0;

  const N = {
    _: 0,
    A2: 110.00, C3: 130.81, D3: 146.83, E3: 164.81, F3: 174.61, G3: 196.00, A3: 220.00,
    C4: 261.63, D4: 293.66, E4: 329.63, F4: 349.23, G4: 392.00, A4: 440.00, B4: 493.88,
    C5: 523.25, D5: 587.33, E5: 659.25, G5: 783.99
  };

  const MELODY = [
    N.E4, N._,  N.G4, N.A4,  N.C5, N._,  N.B4, N.G4,
    N.A4, N._,  N.E4, N._,   N.D4, N._,  N.E4, N._,
    N.F4, N._,  N.A4, N.C5,  N.D5, N._,  N.C5, N.A4,
    N.G4, N._,  N.E4, N.D4,  N.C4, N._,  N._,  N._
  ];

  const BASS = [
    N.A2, N._,  N.E3, N._,   N.A2, N._,  N.E3, N._,
    N.F3, N._,  N.C3, N._,   N.G3, N._,  N.D3, N._,
    N.F3, N._,  N.C3, N._,   N.D3, N._,  N.A2, N._,
    N.G3, N._,  N.G3, N._,   N.C3, N._,  N.G3, N._
  ];

  async function ensureAudioReady() {
    if (!audioCtx) {
      const AudioContext = window.AudioContext || window.webkitAudioContext;
      audioCtx = new AudioContext();
    }
    if (audioCtx.state === "suspended") {
      await audioCtx.resume();
    }
  }

  function playNote(freq, duration, type, volume) {
    if (!freq || !audioCtx || audioCtx.state !== "running") return;
    const now = audioCtx.currentTime;
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();

    osc.type = type;
    osc.frequency.setValueAtTime(freq, now);

    gain.gain.setValueAtTime(0.001, now);
    gain.gain.linearRampToValueAtTime(volume, now + 0.015);
    gain.gain.exponentialRampToValueAtTime(0.001, now + duration);

    osc.connect(gain);
    gain.connect(audioCtx.destination);

    osc.start(now);
    osc.stop(now + duration + 0.02);
  }

  function tickStep() {
    if (!isPlaying) return;
    const melFreq = MELODY[stepIndex % MELODY.length];
    const bassFreq = BASS[stepIndex % BASS.length];

    playNote(melFreq, 0.32, "triangle", 0.14);
    playNote(bassFreq, 0.36, "sine", 0.16);

    stepIndex = (stepIndex + 1) % MELODY.length;
  }

  async function startBGM() {
    await ensureAudioReady();
    if (isPlaying) return;
    isPlaying = true;
    localStorage.setItem(STORAGE_KEY, "1");
    updateButtonUI();
    tickStep();
    stepTimer = setInterval(tickStep, 310);
  }

  function stopBGM() {
    isPlaying = false;
    localStorage.setItem(STORAGE_KEY, "0");
    if (stepTimer) {
      clearInterval(stepTimer);
      stepTimer = null;
    }
    updateButtonUI();
  }

  async function toggleBGM() {
    if (isPlaying) {
      stopBGM();
    } else {
      await startBGM();
    }
  }

  let btnEl = null;

  function createControlButton() {
    if (document.getElementById("stellar-bgm-toggle")) return;

    const style = document.createElement("style");
    style.textContent = `
      #stellar-bgm-toggle {
        position: fixed;
        right: 16px;
        bottom: 16px;
        z-index: 99999;
        font-family: "Press Start 2P", monospace;
        font-size: 0.6rem;
        padding: 9px 12px;
        border: 3px solid #ffcd75;
        background: #1a1c2c;
        color: #f4f4f4;
        box-shadow: 4px 4px 0 #141013;
        cursor: pointer;
        display: inline-flex;
        align-items: center;
        gap: 7px;
      }
      #stellar-bgm-toggle:hover {
        background: #29366f;
      }
      #stellar-bgm-toggle.bgm-on {
        border-color: #38b764;
        color: #73eff7;
      }
      #stellar-bgm-toggle.bgm-on .bgm-icon {
        color: #ffcd75;
        animation: bgmBounce 0.65s steps(2) infinite;
      }
      @keyframes bgmBounce {
        0%, 100% { transform: translateY(0); }
        50% { transform: translateY(-2px); }
      }
    `;
    document.head.appendChild(style);

    btnEl = document.createElement("button");
    btnEl.id = "stellar-bgm-toggle";
    btnEl.type = "button";
    btnEl.addEventListener("click", (e) => {
      e.stopPropagation();
      toggleBGM();
    });

    document.body.appendChild(btnEl);
    updateButtonUI();
  }

  function updateButtonUI() {
    if (!btnEl) return;
    if (isPlaying) {
      btnEl.classList.add("bgm-on");
      btnEl.innerHTML = `<span class="bgm-icon">&#9835;</span> BGM: ON`;
    } else {
      btnEl.classList.remove("bgm-on");
      btnEl.innerHTML = `<span class="bgm-icon">&#9834;</span> BGM: OFF`;
    }
  }

  function init() {
    createControlButton();
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved === null || saved === "1") {
      const unlockAudio = async () => {
        if (!isPlaying && localStorage.getItem(STORAGE_KEY) !== "0") {
          await startBGM();
        }
        document.removeEventListener("pointerdown", unlockAudio);
        document.removeEventListener("keydown", unlockAudio);
      };
      document.addEventListener("pointerdown", unlockAudio);
      document.addEventListener("keydown", unlockAudio);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();