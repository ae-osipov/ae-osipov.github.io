(() => {
  "use strict";

  const ID = 115209767;
  const KEY = "analytics_consent_v1";
  let started = false;

  function getConsent() {
    try {
      return localStorage.getItem(KEY);
    } catch {
      return null;
    }
  }

  function startAnalytics() {
    if (started) return;
    started = true;

    window.ym = window.ym || function () {
      (window.ym.a = window.ym.a || []).push(arguments);
    };
    window.ym.l = Date.now();

    const script = document.createElement("script");
    script.async = true;
    script.src =
      "https://mc.yandex.ru/metrika/tag.js?id=" + ID;
    document.head.appendChild(script);

    window.ym(ID, "init", {
      clickmap: false,
      trackLinks: true,
      accurateTrackBounce: true,
      webvisor: false
    });
  }

  function setup() {
    const panel = document.createElement("section");
    panel.setAttribute("aria-label", "Настройки аналитики");
    panel.style.cssText =
      "position:fixed;bottom:16px;left:16px;right:16px;" +
      "max-width:540px;margin:auto;padding:20px;" +
      "background:#fff;color:#121f2b;border:1px solid #ccc;" +
      "border-radius:12px;box-shadow:0 4px 24px #0003;" +
      "z-index:9999;font:15px/1.5 system-ui;";

    panel.innerHTML = `
      <strong>Конфиденциальность</strong>
      <p>Мы используем Яндекс Метрику для анализа
      посещаемости сайта только с вашего согласия.</p>
      <p><a href="/privacy.html">
      Политика конфиденциальности</a></p>
      <button type="button" data-choice="yes">
      Принять</button>
      <button type="button" data-choice="no">
      Отклонить</button>
    `;

    panel.querySelectorAll("button").forEach(button => {
      button.style.cssText =
        "padding:10px 16px;margin:4px;cursor:pointer;" +
        "background:#121f2b;color:white;border:0;" +
        "border-radius:6px;";

      button.addEventListener("click", () => {
        const choice = button.dataset.choice;
        try {
          localStorage.setItem(KEY, choice);
        } catch {}

        panel.hidden = true;

        if (choice === "yes") {
          startAnalytics();
        } else if (started) {
          location.reload();
        }
      });
    });

    document.body.appendChild(panel);
    panel.hidden = getConsent() !== null;

    const settings = document.createElement("button");
    settings.type = "button";
    settings.textContent = "Настройки cookies";
    settings.style.cssText =
      "display:block;margin:12px auto;padding:8px;" +
      "background:transparent;color:inherit;" +
      "border:0;text-decoration:underline;cursor:pointer;";

    settings.addEventListener("click", () => {
      panel.hidden = false;
    });

    (document.querySelector("footer") ||
      document.body).appendChild(settings);

    if (getConsent() === "yes") {
      startAnalytics();
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", setup);
  } else {
    setup();
  }
})();
document.addEventListener("click", function (event) {
  const link = event.target.closest("a[href]");
  if (!link) return;
  if (!link.pathname.endsWith("/Shlom_Bayt.pdf")) return;
  if (localStorage.getItem("analytics_consent_v1") !== "yes") return;
  if (typeof window.ym === "function") {
    window.ym(115209767, "file", link.href);
  }
});

/* Общая навигация: независимо от согласия на аналитику. */
(() => {
  "use strict";

  function addQuestionMenu() {
    document.querySelectorAll(".site-header nav, .site-footer nav").forEach(nav => {
      const links = Array.from(nav.querySelectorAll("a[href]"));
      const outdated = links.filter(link => link.origin === location.origin && link.pathname === "/reviews.html");
      outdated.forEach(link => link.remove());
      if (links.some(link => link.origin === location.origin && link.pathname === "/vopros-otvet.html")) return;
      const publications = links.find(link => link.origin === location.origin && link.pathname === "/publications.html");
      if (!publications) return;

      const link = document.createElement("a");
      link.href = "/vopros-otvet.html";
      link.textContent = "Вопрос — ответ";
      if (location.pathname === "/vopros-otvet.html") link.setAttribute("aria-current", "page");
      publications.after(link);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", addQuestionMenu);
  } else {
    addQuestionMenu();
  }
})();
