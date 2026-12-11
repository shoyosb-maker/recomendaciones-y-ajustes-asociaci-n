/* =========================================================
   Asociación Gremial de Tecnología del Eje Cafetero
   Interacciones: navegación, pestañas, progreso, checklist,
   búsqueda, modo borrador, copiado e impresión.
   ========================================================= */

(function () {
  "use strict";

  var STORAGE = {
    theme: "asocTecTheme",
    checklist: "asocTecChecklistV1",
    draft: "asocTecDraftMode"
  };

  var doc = document;
  var root = doc.documentElement;

  function safeGet(key) {
    try {
      return window.localStorage.getItem(key);
    } catch (error) {
      return null;
    }
  }

  function safeSet(key, value) {
    try {
      window.localStorage.setItem(key, value);
    } catch (error) {
      /* El almacenamiento puede estar deshabilitado en file:// o en modo privado. */
    }
  }

  function safeRemove(key) {
    try {
      window.localStorage.removeItem(key);
    } catch (error) {
      /* Sin acción. */
    }
  }

  function $(selector, scope) {
    return (scope || doc).querySelector(selector);
  }

  function $$(selector, scope) {
    return Array.prototype.slice.call((scope || doc).querySelectorAll(selector));
  }

  /* ---------- Tema claro / oscuro ---------- */
  function initTheme() {
    var stored = safeGet(STORAGE.theme);
    var prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
    var theme = stored || (prefersDark ? "dark" : "light");
    root.setAttribute("data-theme", theme);

    var button = $("#themeToggle");
    if (!button) {
      return;
    }

    function updateLabel() {
      var isDark = root.getAttribute("data-theme") === "dark";
      button.setAttribute("aria-label", isDark ? "Cambiar a tema claro" : "Cambiar a tema oscuro");
      button.setAttribute("title", isDark ? "Tema claro" : "Tema oscuro");
      button.innerHTML = isDark ? "&#9728;&#65039;" : "&#127769;";
    }

    updateLabel();

    button.addEventListener("click", function () {
      var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      safeSet(STORAGE.theme, next);
      updateLabel();
    });
  }

  /* ---------- Navegación móvil ---------- */
  function initNav() {
    var toggle = $("#navToggle");
    var nav = $("#siteNav");
    if (!toggle || !nav) {
      return;
    }

    function close() {
      nav.classList.remove("is-open");
      toggle.setAttribute("aria-expanded", "false");
    }

    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });

    $$("a", nav).forEach(function (link) {
      link.addEventListener("click", close);
    });

    doc.addEventListener("keydown", function (event) {
      if (event.key === "Escape") {
        close();
      }
    });

    window.addEventListener("resize", function () {
      if (window.innerWidth > 820) {
        close();
      }
    });
  }

  /* ---------- Progreso de lectura ---------- */
  function initReadingProgress() {
    var bar = $("#readingProgress");
    if (!bar) {
      return;
    }

    function update() {
      var top = window.scrollY || doc.documentElement.scrollTop || 0;
      var height = doc.documentElement.scrollHeight - window.innerHeight;
      var progress = height > 0 ? Math.min(100, Math.max(0, (top / height) * 100)) : 0;
      bar.style.width = progress + "%";
      bar.parentElement.setAttribute("aria-valuenow", String(Math.round(progress)));
    }

    update();
    window.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
  }

  /* ---------- Scrollspy ---------- */
  function initScrollSpy() {
    var links = $$(".site-nav a[href^='#']");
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
          link.removeAttribute("aria-current");
        });
        var active = map[entry.target.id];
        if (active) {
          active.classList.add("is-active");
          active.setAttribute("aria-current", "true");
        }
      });
    }, { rootMargin: "-35% 0px -55% 0px", threshold: 0 });

    Object.keys(map).forEach(function (id) {
      observer.observe(doc.getElementById(id));
    });

    window.addEventListener("scroll", function () {
      if ((window.scrollY || doc.documentElement.scrollTop || 0) < 220) {
        links.forEach(function (link) {
          link.classList.remove("is-active");
          link.removeAttribute("aria-current");
        });
      }
    }, { passive: true });
  }

  /* ---------- Pestañas ---------- */
  function initTabs() {
    var tabs = $$(".tab-btn");
    if (!tabs.length) {
      return;
    }

    function activate(tab) {
      tabs.forEach(function (item) {
        var selected = item === tab;
        item.setAttribute("aria-selected", selected ? "true" : "false");
        item.setAttribute("tabindex", selected ? "0" : "-1");
        var panel = doc.getElementById(item.getAttribute("aria-controls"));
        if (panel) {
          panel.hidden = !selected;
        }
      });
      tab.focus();
    }

    tabs.forEach(function (tab, index) {
      tab.addEventListener("click", function () {
        activate(tab);
      });

      tab.addEventListener("keydown", function (event) {
        var next = null;
        if (event.key === "ArrowRight" || event.key === "ArrowDown") {
          next = tabs[(index + 1) % tabs.length];
        } else if (event.key === "ArrowLeft" || event.key === "ArrowUp") {
          next = tabs[(index - 1 + tabs.length) % tabs.length];
        } else if (event.key === "Home") {
          next = tabs[0];
        } else if (event.key === "End") {
          next = tabs[tabs.length - 1];
        }
        if (next) {
          event.preventDefault();
          activate(next);
        }
      });
    });

    /* Abre la pestaña indicada en el hash, por ejemplo #tab-estatutos. */
    var hash = window.location.hash.replace("#", "");
    var target = tabs.filter(function (tab) {
      return tab.getAttribute("aria-controls") === hash;
    })[0];
    if (target) {
      activate(target);
    }
  }

  /* ---------- Checklist con persistencia ---------- */
  function initChecklist() {
    var items = $$("input[data-check]");
    if (!items.length) {
      return;
    }

    var state = {};
    try {
      state = JSON.parse(safeGet(STORAGE.checklist) || "{}") || {};
    } catch (error) {
      state = {};
    }

    var progressBar = $("#checklistProgress");
    var progressLabel = $("#checklistLabel");
    var resetButton = $("#resetChecklist");

    function updateProgress() {
      var total = items.length;
      var done = items.filter(function (item) {
        return item.checked;
      }).length;
      var pct = total ? Math.round((done / total) * 100) : 0;

      if (progressBar) {
        progressBar.style.width = pct + "%";
        progressBar.parentElement.setAttribute("aria-valuenow", String(pct));
      }
      if (progressLabel) {
        progressLabel.textContent = done + " de " + total + " (" + pct + "%)";
      }
    }

    items.forEach(function (item) {
      var id = item.getAttribute("data-check");
      item.checked = Boolean(state[id]);
      item.addEventListener("change", function () {
        state[id] = item.checked;
        safeSet(STORAGE.checklist, JSON.stringify(state));
        updateProgress();
      });
    });

    if (resetButton) {
      resetButton.addEventListener("click", function () {
        var confirmed = window.confirm("¿Borrar el estado de todos los requisitos?");
        if (!confirmed) {
          return;
        }
        items.forEach(function (item) {
          item.checked = false;
        });
        state = {};
        safeRemove(STORAGE.checklist);
        updateProgress();
        showToast("Checklist reiniciado.");
      });
    }

    updateProgress();
  }

  /* ---------- Modo borrador ---------- */
  function initDraftMode() {
    var button = $("#draftToggle");
    if (!button) {
      return;
    }

    var storedDraft = safeGet(STORAGE.draft);
    var enabled = storedDraft === null ? true : storedDraft === "1";

    function apply() {
      doc.body.classList.toggle("draft-mode", enabled);
      button.setAttribute("aria-pressed", enabled ? "true" : "false");
      button.textContent = enabled ? "Ocultar campos por diligenciar" : "Resaltar campos por diligenciar";
    }

    apply();

    button.addEventListener("click", function () {
      enabled = !enabled;
      safeSet(STORAGE.draft, enabled ? "1" : "0");
      apply();
      showToast(enabled ? "Campos por diligenciar resaltados." : "Resaltado desactivado.");
    });
  }

  /* ---------- Búsqueda en el marco legal y riesgos ---------- */
  function normalize(text) {
    return String(text || "")
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "");
  }

  function initSearch() {
    var input = $("#legalSearch");
    if (!input) {
      return;
    }

    var cards = $$("[data-search]");
    var empty = $("#legalEmpty");

    input.addEventListener("input", function () {
      var query = normalize(input.value.trim());
      var visible = 0;

      cards.forEach(function (card) {
        var haystack = normalize(card.getAttribute("data-search") + " " + card.textContent);
        var match = !query || haystack.indexOf(query) !== -1;
        card.classList.toggle("is-hidden", !match);
        if (match) {
          visible += 1;
        }
      });

      if (empty) {
        empty.hidden = visible !== 0;
      }
    });
  }

  /* ---------- Abrir / cerrar acordeones ---------- */
  function initAccordions() {
    $$("[data-expand-all]").forEach(function (button) {
      button.addEventListener("click", function () {
        var scope = button.closest(".tab-panel") || doc;
        $$("details", scope).forEach(function (detail) {
          detail.open = true;
        });
        showToast("Todos los apartados de esta sección quedaron abiertos.");
      });
    });

    $$("[data-collapse-all]").forEach(function (button) {
      button.addEventListener("click", function () {
        var scope = button.closest(".tab-panel") || doc;
        $$("details", scope).forEach(function (detail) {
          detail.open = false;
        });
        showToast("Todos los apartados de esta sección quedaron cerrados.");
      });
    });
  }

  /* ---------- Copiar plantillas ---------- */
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
          reject(new Error("No fue posible copiar."));
        }
      } catch (error) {
        doc.body.removeChild(area);
        reject(error);
      }
    });
  }

  function initCopyButtons() {
    $$("[data-copy-target]").forEach(function (button) {
      button.addEventListener("click", function () {
        var target = doc.getElementById(button.getAttribute("data-copy-target"));
        if (!target) {
          return;
        }
        var text = target.textContent
          .replace(/[ \t]+/g, " ")
          .replace(/\s*\n\s*/g, "\n")
          .replace(/\n{3,}/g, "\n\n")
          .trim();
        copyText(text)
          .then(function () {
            showToast("Texto copiado al portapapeles.");
          })
          .catch(function () {
            showToast("No se pudo copiar. Seleccione el texto manualmente.");
          });
      });
    });
  }

  /* ---------- Impresión ---------- */
  function initPrint() {
    var buttons = $$("[data-print]");
    if (!buttons.length) {
      return;
    }

    var opened = [];

    function openAll() {
      opened = $$("details").filter(function (detail) {
        return !detail.open;
      });
      opened.forEach(function (detail) {
        detail.open = true;
      });
    }

    function restore() {
      opened.forEach(function (detail) {
        detail.open = false;
      });
      opened = [];
    }

    buttons.forEach(function (button) {
      button.addEventListener("click", function () {
        openAll();
        window.print();
        window.setTimeout(restore, 500);
      });
    });

    window.addEventListener("beforeprint", openAll);
    window.addEventListener("afterprint", restore);
  }

  /* ---------- Toast ---------- */
  var toastTimer = null;

  function showToast(message) {
    var toast = $("#toast");
    if (!toast) {
      return;
    }
    toast.textContent = message;
    toast.classList.add("show");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(function () {
      toast.classList.remove("show");
    }, 2600);
  }

  /* ---------- Año actual ---------- */
  function initYear() {
    $$("[data-year]").forEach(function (node) {
      node.textContent = String(new Date().getFullYear());
    });
  }

  /* ---------- Arranque ---------- */
  function init() {
    initTheme();
    initNav();
    initReadingProgress();
    initScrollSpy();
    initTabs();
    initChecklist();
    initDraftMode();
    initSearch();
    initAccordions();
    initCopyButtons();
    initPrint();
    initYear();
  }

  if (doc.readyState === "loading") {
    doc.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
