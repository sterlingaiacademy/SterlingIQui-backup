// Shared top menu: open/close the Prepare / Assess / In class dropdowns.
(function () {
  var groups = Array.prototype.slice.call(document.querySelectorAll("[data-site-group]"));
  if (!groups.length) return;

  function close(group, focusButton) {
    var btn = group.querySelector(".site-group-btn");
    var menu = group.querySelector(".site-dropdown");
    btn.setAttribute("aria-expanded", "false");
    menu.hidden = true;
    if (focusButton) btn.focus();
  }

  function closeAll(except) {
    groups.forEach(function (g) { if (g !== except) close(g, false); });
  }

  groups.forEach(function (group) {
    var btn = group.querySelector(".site-group-btn");
    var menu = group.querySelector(".site-dropdown");
    btn.addEventListener("click", function () {
      var open = btn.getAttribute("aria-expanded") === "true";
      closeAll(group);
      btn.setAttribute("aria-expanded", open ? "false" : "true");
      menu.hidden = open;
      if (!open) {
        var first = menu.querySelector("a");
        if (first && btn.matches(":focus-visible")) first.focus();
      }
    });
    group.addEventListener("keydown", function (e) {
      if (e.key === "Escape") close(group, true);
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        var links = Array.prototype.slice.call(menu.querySelectorAll("a"));
        if (menu.hidden || !links.length) return;
        e.preventDefault();
        var i = links.indexOf(document.activeElement);
        var next = e.key === "ArrowDown" ? (i + 1) % links.length : (i - 1 + links.length) % links.length;
        links[next].focus();
      }
    });
  });

  document.addEventListener("click", function (e) {
    groups.forEach(function (g) { if (!g.contains(e.target)) close(g, false); });
  });
})();
