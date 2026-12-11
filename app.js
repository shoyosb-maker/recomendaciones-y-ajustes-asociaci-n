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

  /* ---------- Menú flotante ---------- */
  function initFloatingMenu() {
    var toggle = $("#floatingMenuToggle");
    var menu = $("#floatingMenu");
    if (!toggle || !menu) {
      return;
    }

    var closeButton = $("#floatingMenuClose");
    var links = $$("a[href^='#']", menu);
    var isOpen = false;

    function setOpen(open) {
      if (!open) {
        toggle.focus();
      }

      isOpen = open;
      menu.classList.toggle("is-open", open);
      menu.setAttribute("aria-hidden", open ? "false" : "true");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      toggle.setAttribute("aria-label", open ? "Cerrar menú de navegación" : "Abrir menú de navegación");

      if (open) {
        window.setTimeout(function () {
          if (!isOpen) {
            return;
          }
          var firstLink = $("a", menu);
          if (firstLink) {
            firstLink.focus();
          }
        }, 80);
      }
    }

    toggle.addEventListener("click", function () {
      setOpen(!isOpen);
    });

    if (closeButton) {
      closeButton.addEventListener("click", function () {
        setOpen(false);
      });
    }

    links.forEach(function (link) {
      link.addEventListener("click", function () {
        setOpen(false);
      });
    });

    doc.addEventListener("click", function (event) {
      if (!isOpen) {
        return;
      }
      if (menu.contains(event.target) || toggle.contains(event.target)) {
        return;
      }
      setOpen(false);
    });

    doc.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && isOpen) {
        event.preventDefault();
        setOpen(false);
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
    var links = $$(".floating-menu a[href^='#']");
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
        var home = links.filter(function (link) {
          return link.getAttribute("href") === "#inicio";
        })[0];
        if (home) {
          home.classList.add("is-active");
          home.setAttribute("aria-current", "true");
        }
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

  /* ---------- Visor de PDF ---------- */
  function initPdfViewer() {
    var modal = $("#pdfModal");
    if (!modal) {
      return;
    }

    var canvas = $("#pdfCanvas");
    var wrap = $("#pdfCanvasWrap");
    var status = $("#pdfStatus");
    var pageInfo = $("#pdfPageInfo");
    var prev = $("#pdfPrev");
    var next = $("#pdfNext");
    var zoomOut = $("#pdfZoomOut");
    var zoomIn = $("#pdfZoomIn");
    var fit = $("#pdfFit");
    var frame = $("#pdfFrame");
    var viewerBar = $(".pdf-viewer-bar", modal);
    var title = $("#pdfModalTitle");
    var download = $("#pdfDownload");
    var open = $("#pdfOpen");
    var closeButtons = $$("[data-close-pdf]", modal);
    var lastFocus = null;
    var currentSrc = "";
    var pdfDoc = null;
    var pageNum = 1;
    var scale = 1.2;
    var renderTask = null;
    var fitMode = true;
    var resizeTimer = null;
    var loadToken = 0;

    if (window.pdfjsLib) {
      window.pdfjsLib.GlobalWorkerOptions.workerSrc = "assets/pdfjs/pdf.worker.min.js";
    }

    function setStatus(message) {
      if (!status) {
        return;
      }
      status.textContent = message;
      status.hidden = !message;
    }

    function updateControls() {
      var total = pdfDoc ? pdfDoc.numPages : 0;
      if (pageInfo) {
        pageInfo.textContent = total ? "Página " + pageNum + " de " + total : "Página 1 de 1";
      }
      if (prev) {
        prev.disabled = !pdfDoc || pageNum <= 1;
      }
      if (next) {
        next.disabled = !pdfDoc || pageNum >= total;
      }
      if (zoomOut) {
        zoomOut.disabled = !pdfDoc;
      }
      if (zoomIn) {
        zoomIn.disabled = !pdfDoc;
      }
      if (fit) {
        fit.disabled = !pdfDoc;
      }
    }

    function useFallback(src, message) {
      if (viewerBar) {
        viewerBar.hidden = true;
      }
      if (wrap) {
        wrap.hidden = true;
      }
      if (frame) {
        frame.hidden = false;
        frame.src = src;
      }
      setStatus("");
      if (message) {
        showToast(message);
      }
    }

    function cancelRender() {
      if (renderTask) {
        try {
          renderTask.cancel();
        } catch (error) {
          /* La tarea ya terminó. */
        }
        renderTask = null;
      }
    }

    function renderPage() {
      if (!pdfDoc || !canvas) {
        return;
      }

      cancelRender();
      setStatus("Cargando página…");

      pdfDoc.getPage(pageNum).then(function (page) {
        var base = page.getViewport({ scale: 1 });

        if (fitMode) {
          var availableWidth = Math.max(240, (wrap ? wrap.clientWidth : 760) - 56);
          scale = availableWidth / base.width;
        }

        scale = Math.min(3, Math.max(0.4, scale));

        var viewport = page.getViewport({ scale: scale });
        var outputScale = window.devicePixelRatio || 1;

        canvas.width = Math.floor(viewport.width * outputScale);
        canvas.height = Math.floor(viewport.height * outputScale);
        canvas.style.width = Math.floor(viewport.width) + "px";
        canvas.style.height = Math.floor(viewport.height) + "px";

        var context = canvas.getContext("2d");
        var transform = outputScale !== 1 ? [outputScale, 0, 0, outputScale, 0, 0] : null;

        renderTask = page.render({
          canvasContext: context,
          transform: transform,
          viewport: viewport
        });

        return renderTask.promise.then(function () {
          setStatus("");
          updateControls();
        });
      }).catch(function (error) {
        if (error && error.name === "RenderingCancelledException") {
          return;
        }
        useFallback(currentSrc, "No se pudo renderizar el PDF. Use Descargar o Abrir en pestaña.");
      });
    }

    function loadPdf(src) {
      var token = ++loadToken;
      currentSrc = src;
      pageNum = 1;
      scale = 1.2;
      fitMode = true;

      if (pdfDoc) {
        pdfDoc.destroy();
        pdfDoc = null;
      }

      if (viewerBar) {
        viewerBar.hidden = false;
      }
      if (wrap) {
        wrap.hidden = false;
      }
      if (frame) {
        frame.hidden = true;
        frame.src = "about:blank";
      }

      setStatus("Cargando documento…");
      updateControls();

      if (!window.pdfjsLib) {
        useFallback(src, "El visor integrado no está disponible. Se abrirá el visor del navegador.");
        return;
      }

      window.pdfjsLib.getDocument(src).promise.then(function (pdf) {
        if (token !== loadToken) {
          pdf.destroy();
          return;
        }
        pdfDoc = pdf;
        pageNum = 1;
        updateControls();
        renderPage();
      }).catch(function () {
        if (token !== loadToken) {
          return;
        }
        useFallback(src, "No se pudo cargar el visor integrado. Use Descargar o Abrir en pestaña.");
      });
    }

    function close() {
      if (modal.hidden) {
        return;
      }

      modal.hidden = true;
      doc.body.classList.remove("pdf-open");
      loadToken += 1;
      cancelRender();

      if (pdfDoc) {
        pdfDoc.destroy();
        pdfDoc = null;
      }

      if (canvas) {
        canvas.width = 0;
        canvas.height = 0;
        canvas.style.width = "";
        canvas.style.height = "";
      }

      if (frame) {
        frame.src = "about:blank";
        frame.hidden = true;
      }

      if (wrap) {
        wrap.hidden = false;
      }
      if (viewerBar) {
        viewerBar.hidden = false;
      }

      setStatus("");
      if (lastFocus && typeof lastFocus.focus === "function") {
        lastFocus.focus();
      }
    }

    function openPdf(button) {
      var src = button.getAttribute("data-pdf");
      if (!src) {
        return;
      }

      var label = button.getAttribute("data-pdf-title") || "Documento";
      var filename = src.split("/").pop();

      lastFocus = button;
      title.textContent = label;
      download.href = src;
      download.setAttribute("download", filename);
      open.href = src;
      modal.hidden = false;
      doc.body.classList.add("pdf-open");

      var closeButton = $("[data-close-pdf]", modal);
      if (closeButton) {
        closeButton.focus();
      }

      window.setTimeout(function () {
        loadPdf(src);
      }, 60);
    }

    $$("[data-pdf]").forEach(function (button) {
      button.addEventListener("click", function () {
        openPdf(button);
      });
    });

    closeButtons.forEach(function (button) {
      button.addEventListener("click", close);
    });

    if (prev) {
      prev.addEventListener("click", function () {
        if (!pdfDoc || pageNum <= 1) {
          return;
        }
        pageNum -= 1;
        renderPage();
        if (wrap) {
          wrap.scrollTop = 0;
        }
      });
    }

    if (next) {
      next.addEventListener("click", function () {
        if (!pdfDoc || pageNum >= pdfDoc.numPages) {
          return;
        }
        pageNum += 1;
        renderPage();
        if (wrap) {
          wrap.scrollTop = 0;
        }
      });
    }

    if (zoomOut) {
      zoomOut.addEventListener("click", function () {
        if (!pdfDoc) {
          return;
        }
        fitMode = false;
        scale = Math.max(0.4, scale - 0.15);
        renderPage();
      });
    }

    if (zoomIn) {
      zoomIn.addEventListener("click", function () {
        if (!pdfDoc) {
          return;
        }
        fitMode = false;
        scale = Math.min(3, scale + 0.15);
        renderPage();
      });
    }

    if (fit) {
      fit.addEventListener("click", function () {
        if (!pdfDoc) {
          return;
        }
        fitMode = true;
        renderPage();
      });
    }

    window.addEventListener("resize", function () {
      if (modal.hidden || !pdfDoc || !fitMode) {
        return;
      }
      window.clearTimeout(resizeTimer);
      resizeTimer = window.setTimeout(renderPage, 150);
    });

    doc.addEventListener("keydown", function (event) {
      if (modal.hidden) {
        return;
      }

      if (event.key === "Escape") {
        close();
      } else if (event.key === "ArrowLeft" && pdfDoc && pageNum > 1) {
        event.preventDefault();
        pageNum -= 1;
        renderPage();
      } else if (event.key === "ArrowRight" && pdfDoc && pageNum < pdfDoc.numPages) {
        event.preventDefault();
        pageNum += 1;
        renderPage();
      }
    });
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
    initFloatingMenu();
    initReadingProgress();
    initScrollSpy();
    initTabs();
    initChecklist();
    initDraftMode();
    initSearch();
    initAccordions();
    initCopyButtons();
    initPdfViewer();
    initYear();
  }

  if (doc.readyState === "loading") {
    doc.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
