(function () {
  const BASE_IMAGE_URL = "https://wezdottyiobbukhfvrfx.supabase.co/storage/v1/object/public/ColorPickerAssests/";
  const CHARACTER_IMAGES = {
    "Amara Okafor": BASE_IMAGE_URL + "Amara_Okafor.png",
    "Arthur Sterling": BASE_IMAGE_URL + "Arthur_Sterling.png",
    "Dr. Emily Clarke": BASE_IMAGE_URL + "Dr_Emily_Clarke.png",
    "Dr. Priya Sharma": BASE_IMAGE_URL + "Dr_Priya_Sharma.png",
    "Dr. Simon Thorne": BASE_IMAGE_URL + "Dr_Simon_Thorne.png",
    "Rajesh Gupta": BASE_IMAGE_URL + "Rajesh_Gupta.png",
  };

  const chatEl = document.getElementById("chat");
  const inputEl = document.getElementById("input");
  const sendBtn = document.getElementById("send");
  const statusEl = document.getElementById("status");
  const speakerChair = document.getElementById("speaker-chair");
  const speakerPsych = document.getElementById("speaker-psych");
  const speakerChairImg = document.getElementById("speaker-chair-img");
  const speakerPsychImg = document.getElementById("speaker-psych-img");

  let sessionId = null;
  let isWaitingForAgent = false;

  function getSpeakerBox(speaker) {
    if (speaker === "tribunal_chair") return speakerChair;
    if (speaker === "psychiatrist") return speakerPsych;
    return null;
  }

  function setSpeakerState(speaker, state) {
    [speakerChair, speakerPsych].forEach(function (box) {
      if (box) {
        box.classList.remove("thinking", "talking");
        var thinkingEl = box.querySelector(".speaker-thinking");
        if (thinkingEl) thinkingEl.textContent = "";
      }
    });
    var box = getSpeakerBox(speaker);
    if (!box) return;
    box.classList.remove("thinking", "talking");
    var thinkingEl = box.querySelector(".speaker-thinking");
    if (state === "thinking") {
      box.classList.add("thinking");
      if (thinkingEl) thinkingEl.textContent = "Thinking…";
    } else if (state === "talking") {
      box.classList.add("talking");
      if (thinkingEl) thinkingEl.textContent = "";
    }
  }

  function setStatus(text, className) {
    if (!statusEl) return;
    statusEl.textContent = text;
    statusEl.className = "status " + (className || "");
  }

  function appendMessage(speaker, text, isUser) {
    const div = document.createElement("div");
    const agentClass = ["tribunal_chair", "psychiatrist", "patient"].includes(speaker) ? " " + speaker : "";
    div.className = "message " + (isUser ? "user" : "agent" + agentClass);
    const label = speaker === "tribunal_chair" ? "Tribunal Chair" : speaker === "psychiatrist" ? "Psychiatrist" : speaker === "patient" ? "Patient" : speaker;
    div.innerHTML =
      "<span class=\"speaker\">" + escapeHtml(label) + "</span>" +
      "<div class=\"bubble\"><span class=\"text\">" + escapeHtml(text) + "</span></div>";
    chatEl.appendChild(div);
    chatEl.scrollTop = chatEl.scrollHeight;
  }

  /** Append a message whose bubble text can be extended. Returns the .text element. */
  function appendMessageWithAppendableBubble(speaker, initialText, isUser) {
    const div = document.createElement("div");
    const agentClass = ["tribunal_chair", "psychiatrist", "patient"].includes(speaker) ? " " + speaker : "";
    div.className = "message " + (isUser ? "user" : "agent" + agentClass);
    const label = speaker === "tribunal_chair" ? "Tribunal Chair" : speaker === "psychiatrist" ? "Psychiatrist" : speaker === "patient" ? "Patient" : speaker;
    div.innerHTML =
      "<span class=\"speaker\">" + escapeHtml(label) + "</span>" +
      "<div class=\"bubble\"><span class=\"text\">" + escapeHtml(initialText) + "</span></div>";
    chatEl.appendChild(div);
    chatEl.scrollTop = chatEl.scrollHeight;
    return div.querySelector(".text");
  }

  function escapeHtml(s) {
    const div = document.createElement("div");
    div.textContent = s;
    return div.innerHTML;
  }

  function setInputEnabled(enabled) {
    inputEl.disabled = !enabled;
    sendBtn.disabled = !enabled;
    if (enabled) inputEl.focus();
  }

  /** Retry a Promise-returning function with exponential backoff. */
  function withRetry(fn, opts) {
    opts = opts || {};
    var maxRetries = opts.maxRetries != null ? opts.maxRetries : 3;
    var initialDelayMs = opts.initialDelayMs != null ? opts.initialDelayMs : 1000;
    var maxDelayMs = opts.maxDelayMs != null ? opts.maxDelayMs : 10000;
    var attempt = 0;
    function run() {
      return fn().catch(function (err) {
        if (attempt >= maxRetries) return Promise.reject(err);
        attempt += 1;
        var delay = Math.min(initialDelayMs * Math.pow(2, attempt - 1), maxDelayMs);
        if (opts.onRetry) opts.onRetry(attempt, maxRetries, err);
        return new Promise(function (r) { setTimeout(r, delay); }).then(run);
      });
    }
    return run();
  }

  function runAgent(message) {
    return withRetry(
      function () {
        return fetch("/api/run_agent", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: message, session_id: sessionId }),
        })
          .then(function (r) { return r.json(); })
          .then(function (data) {
            if (data.error) throw new Error(data.error);
            if (data.session_id) sessionId = data.session_id;
            return data;
          });
      },
      { onRetry: function (attempt, max) { setStatus("Retrying… (" + attempt + "/" + max + ")", "busy"); } }
    );
  }

  function getSelectedCharacterName(speaker) {
    var params = new URLSearchParams(window.location.search);
    if (speaker === "tribunal_chair") return params.get("chair") || "";
    if (speaker === "psychiatrist") return params.get("psych") || "";
    return "";
  }

  /** Split message by empty lines (paragraphs). Never returns empty array. */
  function splitByParagraphs(text) {
    var chunks = (text || "").split(/\n\s*\n/).map(function (s) { return s.trim(); }).filter(Boolean);
    return chunks.length ? chunks : [text || ""];
  }

  /** Fetch TTS audio for text; returns Promise<ArrayBuffer>. Does not play. Uses retry for cold start. */
  function getTtsAudioBuffer(text, speaker) {
    if (!text || speaker === "patient") return Promise.resolve(new ArrayBuffer(0));
    var characterName = getSelectedCharacterName(speaker);
    return withRetry(
      function () {
        return fetch("/api/tts", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text: text, speaker: speaker, character_name: characterName }),
        })
          .then(function (r) {
            if (!r.ok) return r.json().then(function (d) { return Promise.reject(new Error(d.error || "TTS failed")); });
            return r.arrayBuffer();
          });
      },
      { maxRetries: 3, initialDelayMs: 800, onRetry: function (attempt, max) { setStatus("Preparing audio… retrying (" + attempt + "/" + max + ")", "busy"); } }
    );
  }

  /** Play a pre-fetched audio buffer; returns Promise that resolves when playback ends. */
  function playAudioBuffer(arrayBuffer, speaker) {
    if (!arrayBuffer || !arrayBuffer.byteLength) return Promise.resolve();
    setSpeakerState(speaker, "thinking");
    return new Promise(function (resolve, reject) {
      const url = URL.createObjectURL(new Blob([arrayBuffer], { type: "audio/mpeg" }));
      const audio = new Audio(url);
      audio.onended = function () {
        setSpeakerState(speaker, "");
        URL.revokeObjectURL(url);
        resolve();
      };
      audio.onerror = function () {
        setSpeakerState(speaker, "");
        URL.revokeObjectURL(url);
        reject(new Error("Audio playback failed"));
      };
      audio.play()
        .then(function () { setSpeakerState(speaker, "talking"); })
        .catch(function (err) {
          setSpeakerState(speaker, "");
          reject(err);
        });
    });
  }

  function playTts(text, speaker) {
    if (!text || speaker === "patient") return Promise.resolve();
    return getTtsAudioBuffer(text, speaker).then(function (buf) { return playAudioBuffer(buf, speaker); });
  }

  function handleAgentResponse(data) {
    const speaker = data.speaker;
    const message = data.message || "";

    if (speaker === "patient") {
      appendMessage(speaker, message, false);
      isWaitingForAgent = false;
      setStatus("Your turn (patient). Type the patient's response and press Send.", "");
      setInputEnabled(true);
      return;
    }

    var chunks = splitByParagraphs(message);
    setStatus("Preparing audio…", "busy");
    Promise.all(chunks.map(function (chunk) { return getTtsAudioBuffer(chunk, speaker); }))
      .then(function (audioBuffers) {
        if (chunks.length === 0) {
          setStatus("Getting next response…", "busy");
          return runAgent(message).then(handleAgentResponse);
        }
        var textEl = appendMessageWithAppendableBubble(speaker, chunks[0], false);
        var index = 0;
        function playNext() {
          if (index >= audioBuffers.length) {
            setStatus("Getting next response…", "busy");
            return runAgent(message).then(handleAgentResponse);
          }
          setStatus("Playing…", "busy");
          return playAudioBuffer(audioBuffers[index], speaker).then(function () {
            index += 1;
            if (index < chunks.length) {
              var sep = document.createElement("span");
              sep.innerHTML = "<br><br>";
              textEl.appendChild(sep);
              textEl.appendChild(document.createTextNode(chunks[index]));
              chatEl.scrollTop = chatEl.scrollHeight;
            }
            return playNext();
          });
        }
        return playNext();
      })
      .catch(function (err) {
        isWaitingForAgent = false;
        setStatus("Error: " + err.message, "error");
        setInputEnabled(true);
      });
  }

  function sendMessage() {
    const text = (inputEl.value || "").trim();
    if (!text || isWaitingForAgent) return;
    appendMessage("You", text, true);
    inputEl.value = "";
    setInputEnabled(false);
    isWaitingForAgent = true;
    setStatus("Waiting for agent…", "busy");

    runAgent(text)
      .then(handleAgentResponse)
      .catch(function (err) {
        isWaitingForAgent = false;
        setStatus("Error: " + err.message, "error");
        setInputEnabled(true);
      });
  }

  sendBtn.addEventListener("click", sendMessage);
  inputEl.addEventListener("keydown", function (e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });

  function applyCharacterImages() {
    const params = new URLSearchParams(window.location.search);
    const chairName = params.get("chair");
    const psychName = params.get("psych");
    if (chairName && CHARACTER_IMAGES[chairName] && speakerChairImg) {
      speakerChairImg.src = CHARACTER_IMAGES[chairName];
      speakerChairImg.alt = chairName;
    }
    if (psychName && CHARACTER_IMAGES[psychName] && speakerPsychImg) {
      speakerPsychImg.src = CHARACTER_IMAGES[psychName];
      speakerPsychImg.alt = psychName;
    }
  }
  applyCharacterImages();

  var params = new URLSearchParams(window.location.search);
  if (params.get("auto_start") === "1") {
    params.delete("auto_start");
    var query = params.toString();
    history.replaceState({}, document.title, window.location.pathname + (query ? "?" + query : ""));
    isWaitingForAgent = true;
    setInputEnabled(false);
    setStatus("Waiting for agent…", "busy");
    runAgent("Start")
      .then(handleAgentResponse)
      .catch(function (err) {
        isWaitingForAgent = false;
        setStatus("Error: " + err.message, "error");
        setInputEnabled(true);
      });
  } else {
    setStatus("Type a message and press Send to start the hearing.");
    setInputEnabled(true);
  }
})();
