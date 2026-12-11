(function () {
  "use strict";

  var doc = document;
  var root = doc.documentElement;
  var THEME_KEY = "tecnologia-eje-brand-theme";
  var toastTimer = null;

  function getStored(key) {
    try {
      return window.localStorage.getItem(key);
    } catch (error) {
      return null;
    }
  }

  function setStored(key, value) {
    try {
      window.localStorage.setItem(key, value);
    } catch (error) {
      /* Almacenamiento no disponible. */
    }
  }

  function $(selector, scope) {
    return (scope || doc).querySelector(selector);
  }

  function $$(selector, scope) {
    return Array.prototype.slice.call((scope || doc).querySelectorAll(selector));
  }

  function showToast(message) {
    var toast = $("#bmToast");
    if (!toast) {
      return;
    }
    toast.textContent = message;
    toast.classList.add("is-visible");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(function () {
      toast.classList.remove("is-visible");
    }, 2200);
  }

  function initTheme() {
    var stored = getStored(THEME_KEY);
    var prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
    var theme = stored || (prefersDark ? "dark" : "light");
    root.setAttribute("data-theme", theme);

    var button = $("#bmTheme");
    if (!button) {
      return;
    }

    function updateLabel() {
      var isDark = root.getAttribute("data-theme") === "dark";
      button.textContent = isDark ? "☀" : "☾";
      button.setAttribute("aria-label", isDark ? "Cambiar a tema claro" : "Cambiar a tema oscuro");
      button.setAttribute("title", isDark ? "Tema claro" : "Tema oscuro");
    }

    updateLabel();

    button.addEventListener("click", function () {
      var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      setStored(THEME_KEY, next);
      updateLabel();
    });
  }

  function initNav() {
    var button = $("#bmMenu");
    var nav = $("#bmNav");
    if (!button || !nav) {
      return;
    }

    function close() {
      nav.classList.remove("is-open");
      button.setAttribute("aria-expanded", "false");
    }

    button.addEventListener("click", function () {
      var open = nav.classList.toggle("is-open");
      button.setAttribute("aria-expanded", open ? "true" : "false");
    });

    $$("a", nav).forEach(function (link) {
      link.addEventListener("click", close);
    });

    doc.addEventListener("keydown", function (event) {
      if (event.key === "Escape") {
        close();
      }
    });
  }

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text);
    }

    return new Promise(function (resolve, reject) {
      var area = doc.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.opacity = "0";
      doc.body.appendChild(area);
      area.select();
      try {
        var ok = doc.execCommand("copy");
        doc.body.removeChild(area);
        if (ok) {
          resolve();
        } else {
          reject(new Error("No se pudo copiar"));
        }
      } catch (error) {
        doc.body.removeChild(area);
        reject(error);
      }
    });
  }

  function initCopy() {
    $$("[data-copy]").forEach(function (button) {
      button.addEventListener("click", function () {
        var text = button.getAttribute("data-copy");
        copyText(text).then(function () {
          showToast("Copiado: " + text);
        }).catch(function () {
          showToast("No se pudo copiar. Seleccione el valor manualmente.");
        });
      });
    });

    $$("[data-copy-target]").forEach(function (button) {
      button.addEventListener("click", function () {
        var target = doc.getElementById(button.getAttribute("data-copy-target"));
        if (!target) {
          return;
        }
        copyText(target.textContent.trim()).then(function () {
          showToast("Variables copiadas al portapapeles.");
        }).catch(function () {
          showToast("No se pudo copiar. Seleccione el texto manualmente.");
        });
      });
    });
  }

  function initScrollSpy() {
    var links = $$(".bm-nav a[href^='#']");
    if (!links.length || !("IntersectionObserver" in window)) {
      return;
    }

    var map = {};
    links.forEach(function (link) {
      var id = link.getAttribute("href").slice(1);
      var section = doc.getElementById(id);
      if (section) {
        map[id] = link;
      }
    });

    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) {
          return;
        }
        links.forEach(function (link) {
          link.classList.remove("is-active");
        });
        var active = map[entry.target.id];
        if (active) {
          active.classList.add("is-active");
        }
      });
    }, { rootMargin: "-30% 0px -60% 0px", threshold: 0 });

    Object.keys(map).forEach(function (id) {
      observer.observe(doc.getElementById(id));
    });
  }

  function initYear() {
    $$("[data-year]").forEach(function (node) {
      node.textContent = String(new Date().getFullYear());
    });
  }

  function init() {
    initTheme();
    initNav();
    initCopy();
    initScrollSpy();
    initYear();
  }

  if (doc.readyState === "loading") {
    doc.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
