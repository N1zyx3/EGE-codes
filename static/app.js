(function () {
  "use strict";

  var root = document.documentElement;
  var themeKey = "ege-theme";
  var colorScheme = window.matchMedia("(prefers-color-scheme: dark)");

  function storedTheme() {
    try {
      var value = localStorage.getItem(themeKey);
      return value === "light" || value === "dark" ? value : null;
    } catch (error) {
      return null;
    }
  }

  function effectiveTheme() {
    if (root.dataset.theme === "light" || root.dataset.theme === "dark") {
      return root.dataset.theme;
    }
    return colorScheme.matches ? "dark" : "light";
  }

  function updateThemeUi() {
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) {
      meta.setAttribute("content", effectiveTheme() === "dark" ? "#0d1117" : "#ffffff");
    }
    var toggle = document.querySelector("[data-theme-toggle]");
    if (toggle) {
      var next = effectiveTheme() === "dark" ? "светлую" : "тёмную";
      toggle.setAttribute("aria-label", "Включить " + next + " тему");
      toggle.setAttribute("title", "Включить " + next + " тему");
    }
  }

  function applyTheme(theme) {
    if (theme === "light" || theme === "dark") {
      root.dataset.theme = theme;
    } else {
      delete root.dataset.theme;
    }
    updateThemeUi();
  }

  var themeToggle = document.querySelector("[data-theme-toggle]");
  if (themeToggle) {
    themeToggle.addEventListener("click", function () {
      var next = effectiveTheme() === "dark" ? "light" : "dark";
      applyTheme(next);
      try {
        localStorage.setItem(themeKey, next);
      } catch (error) {}
    });
  }
  applyTheme(storedTheme());
  if (colorScheme.addEventListener) {
    colorScheme.addEventListener("change", function () {
      if (!storedTheme()) {
        updateThemeUi();
      }
    });
  }

  var sidebar = document.querySelector("#sidebar");
  var menuToggle = document.querySelector("[data-menu-toggle]");
  var backdrop = document.querySelector("[data-sidebar-backdrop]");
  var mobileQuery = window.matchMedia("(max-width: 960px)");
  var lastFocused = null;

  function isMobile() {
    return mobileQuery.matches;
  }

  function openSidebar() {
    if (!sidebar || !menuToggle) {
      return;
    }
    lastFocused = document.activeElement;
    sidebar.classList.add("is-open");
    menuToggle.setAttribute("aria-expanded", "true");
    document.body.classList.add("nav-open");
    if (backdrop) {
      backdrop.hidden = false;
    }
    var search = sidebar.querySelector("[data-search]");
    window.setTimeout(function () {
      (search || sidebar.querySelector("a"))?.focus();
    }, 60);
  }

  function closeSidebar(restoreFocus) {
    if (!sidebar || !menuToggle) {
      return;
    }
    sidebar.classList.remove("is-open");
    menuToggle.setAttribute("aria-expanded", "false");
    document.body.classList.remove("nav-open");
    if (backdrop) {
      backdrop.hidden = true;
    }
    if (restoreFocus && lastFocused instanceof HTMLElement) {
      lastFocused.focus();
    }
  }

  if (menuToggle && sidebar) {
    menuToggle.addEventListener("click", function () {
      if (sidebar.classList.contains("is-open")) {
        closeSidebar(true);
      } else {
        openSidebar();
      }
    });
  }

  if (backdrop) {
    backdrop.addEventListener("click", function () {
      closeSidebar(true);
    });
  }

  if (sidebar) {
    sidebar.querySelectorAll("a").forEach(function (link) {
      link.addEventListener("click", function () {
        if (isMobile()) {
          closeSidebar(false);
        }
      });
    });
  }

  var searchInput = document.querySelector("[data-search]");
  var filterItems = Array.prototype.slice.call(
    document.querySelectorAll("[data-filter-item]")
  );
  var emptyMessages = Array.prototype.slice.call(
    document.querySelectorAll("[data-search-empty]")
  );

  function applyFilter() {
    if (!searchInput) {
      return;
    }
    var query = searchInput.value.trim().toLowerCase();
    var visible = 0;

    filterItems.forEach(function (item) {
      var haystack = (item.dataset.searchText || "").toLowerCase();
      var show = !query || haystack.indexOf(query) !== -1;
      item.hidden = !show;
      if (show) {
        visible += 1;
      }
    });

    emptyMessages.forEach(function (message) {
      message.hidden = !query || visible !== 0;
    });

    document.querySelectorAll("[data-visible-count]").forEach(function (node) {
      node.textContent = String(visible);
    });
  }

  if (searchInput) {
    searchInput.addEventListener("input", applyFilter);
    searchInput.addEventListener("search", applyFilter);
  }

  document.addEventListener("keydown", function (event) {
    var target = event.target;
    var typing =
      target instanceof HTMLElement &&
      (target.tagName === "INPUT" ||
        target.tagName === "TEXTAREA" ||
        target.isContentEditable);

    var searchShortcut =
      event.code === "Slash" || event.key === "/" || event.key === ".";

    if (searchShortcut && !typing) {
      event.preventDefault();
      if (isMobile() && sidebar && !sidebar.classList.contains("is-open")) {
        openSidebar();
      }
      if (searchInput) {
        searchInput.focus();
        searchInput.select();
      }
    }

    if (event.key === "Escape") {
      if (sidebar && sidebar.classList.contains("is-open")) {
        closeSidebar(true);
      } else if (searchInput && searchInput.value) {
        searchInput.value = "";
        applyFilter();
        searchInput.blur();
      }
    }
  });

  async function copyText(value) {
    if (navigator.clipboard && window.isSecureContext) {
      try {
        await navigator.clipboard.writeText(value);
        return true;
      } catch (error) {}
    }

    var textarea = document.createElement("textarea");
    textarea.value = value;
    textarea.setAttribute("readonly", "");
    textarea.style.position = "fixed";
    textarea.style.top = "-1000px";
    textarea.style.opacity = "0";
    document.body.appendChild(textarea);
    textarea.select();

    var copied = false;
    try {
      copied = document.execCommand("copy");
    } catch (error) {}
    textarea.remove();
    return copied;
  }

  function feedback(button, success) {
    var label = button.querySelector(".copy-label");
    if (!button.dataset.originalLabel) {
      button.dataset.originalLabel = label ? label.textContent : "";
    }
    var original = button.dataset.originalLabel;
    button.dataset.copied = success ? "true" : "error";
    if (label) {
      label.textContent = success ? "Скопировано!" : "Не удалось";
    }
    window.clearTimeout(Number(button.dataset.timer || 0));
    var timer = window.setTimeout(function () {
      delete button.dataset.copied;
      if (label) {
        label.textContent = original;
      }
    }, 2000);
    button.dataset.timer = String(timer);
  }

  document.querySelectorAll("[data-copy-target]").forEach(function (button) {
    button.addEventListener("click", async function () {
      var target = document.getElementById(button.dataset.copyTarget);
      if (!target) {
        return;
      }
      feedback(button, await copyText(target.textContent || ""));
    });
  });

  var copyAll = document.querySelector("[data-copy-all]");
  if (copyAll) {
    copyAll.addEventListener("click", async function () {
      var parts = Array.prototype.map.call(
        document.querySelectorAll(".code-card pre code"),
        function (code) {
          return code.textContent || "";
        }
      );
      feedback(copyAll, await copyText(parts.join("\n\n")));
    });
  }

  function highlightCode() {
    if (!window.hljs) {
      return;
    }
    document.querySelectorAll("pre code.language-python").forEach(function (code) {
      if (code.dataset.highlighted) {
        return;
      }
      try {
        window.hljs.highlightElement(code);
      } catch (error) {}
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", highlightCode);
  } else {
    highlightCode();
  }

  var sectionLinks = Array.prototype.slice.call(
    document.querySelectorAll("[data-section-link]")
  );
  var sectionTargets = sectionLinks
    .map(function (link) {
      return document.querySelector(link.getAttribute("href"));
    })
    .filter(Boolean);

  if (sectionLinks.length && sectionTargets.length) {
    var ticking = false;

    function updateSection() {
      var current = sectionTargets[0];
      sectionTargets.forEach(function (section) {
        if (section.getBoundingClientRect().top <= 110) {
          current = section;
        }
      });

      sectionLinks.forEach(function (link) {
        var active = link.getAttribute("href") === "#" + current.id;
        link.classList.toggle("is-active", active);
        if (active) {
          link.setAttribute("aria-current", "true");
        } else {
          link.removeAttribute("aria-current");
        }
      });
      ticking = false;
    }

    function requestUpdate() {
      if (!ticking) {
        ticking = true;
        window.requestAnimationFrame(updateSection);
      }
    }

    window.addEventListener("scroll", requestUpdate, { passive: true });
    window.addEventListener("resize", requestUpdate);
    updateSection();
  }
})();
