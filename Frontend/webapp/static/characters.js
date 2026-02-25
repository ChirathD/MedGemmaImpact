(function () {
  const rows = document.querySelectorAll(".characters-row");
  const startBtn = document.getElementById("start-btn");
  const selection = { tribunal_chair: null, psychiatrist: null };

  function initVideo(card) {
    const video = card.querySelector(".character-video");
    const src = card.getAttribute("data-video");
    if (video && src) {
      video.src = src;
    }
  }

  function pauseVideosInRow(row) {
    row.querySelectorAll(".character-video").forEach(function (v) {
      v.pause();
      v.currentTime = 0;
    });
  }

  rows.forEach(function (row) {
    const role = row.getAttribute("data-role");
    const cards = row.querySelectorAll(".character-card");
    cards.forEach(function (card) {
      initVideo(card);
      card.addEventListener("click", function () {
        cards.forEach(function (c) { c.classList.remove("selected"); });
        card.classList.add("selected");
        selection[role] = { id: card.getAttribute("data-id"), name: card.getAttribute("data-name") };
        updateStartButton();
        pauseVideosInRow(row);
        const video = card.querySelector(".character-video");
        if (video) {
          video.play().catch(function () {});
        }
      });
      card.addEventListener("keydown", function (e) {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          card.click();
        }
      });
    });
  });

  function updateStartButton() {
    const ready = selection.tribunal_chair && selection.psychiatrist;
    startBtn.disabled = !ready;
  }

  startBtn.addEventListener("click", function () {
    if (!selection.tribunal_chair || !selection.psychiatrist) return;
    var chairName = selection.tribunal_chair.name;
    var psychName = selection.psychiatrist.name;
    var btnText = startBtn.querySelector(".btn-text") || startBtn;
    var originalText = btnText.textContent;
    startBtn.disabled = true;
    btnText.textContent = "Updating…";

    fetch("/api/update_participants", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        tribunal_chair_name: chairName,
        psychiatrist_name: psychName,
      }),
    })
      .then(function (r) {
        return r.json().then(function (d) {
          if (!r.ok) throw new Error(d.error || "Update failed");
          return d;
        });
      })
      .then(function () {
        var q = "?chair=" + encodeURIComponent(chairName) + "&psych=" + encodeURIComponent(psychName) + "&auto_start=1";
        window.location.href = "/chat" + q;
      })
      .catch(function (err) {
        startBtn.disabled = false;
        btnText.textContent = originalText;
        alert("Could not update participants: " + err.message);
      });
  });

  updateStartButton();
})();
