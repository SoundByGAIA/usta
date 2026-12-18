"use strict";
// Sesli giriş: tarayıcının kendi konuşma tanıması. Metin yalnız yazı kutusuna eklenir, kendiliğinden gönderilmez.
(function () {
  const U = (window.UstaApp = window.UstaApp || {});
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  let rec = null;
  let enabled = false;

  const supported = () => !!SR && window.isSecureContext;
  const btn = () => document.getElementById("mic");

  function stop() {
    if (rec) { try { rec.stop(); } catch (_) { /* yoksay */ } }
  }

  function start() {
    const box = document.getElementById("prompt");
    rec = new SR();
    rec.lang = "tr-TR";
    rec.interimResults = false;
    rec.continuous = true;
    rec.onresult = (ev) => {
      for (let i = ev.resultIndex; i < ev.results.length; i++) {
        if (!ev.results[i].isFinal) continue;
        const t = ev.results[i][0].transcript.trim();
        if (t) box.value = (box.value && !/\s$/.test(box.value) ? box.value + " " : box.value) + t;
      }
      box.dispatchEvent(new Event("input"));
    };
    rec.onerror = (ev) => {
      if (ev.error === "not-allowed" || ev.error === "service-not-allowed") {
        alert("Mikrofon izni verilmedi. Adres çubuğundaki kilit simgesinden mikrofona izin ver.");
      } else if (ev.error === "network") {
        alert("Konuşma tanıma servisine ulaşılamadı. İnternet bağlantını kontrol et.");
      }
    };
    rec.onend = () => { rec = null; btn().textContent = "Konuş"; btn().classList.remove("active"); };
    rec.start();
    btn().textContent = "Durdur";
    btn().classList.add("active");
  }

  function apply(on) {
    enabled = on && supported();
    btn().hidden = !enabled;
    if (!enabled) stop();
  }

  document.getElementById("mic").addEventListener("click", () => { if (rec) stop(); else if (enabled) start(); });
  U.voice = { supported, apply };
})();
