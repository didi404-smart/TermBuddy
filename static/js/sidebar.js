/**
 * Боковое меню. Название темы открывает её страницу (и раскрывает подтемы),
 * повторное нажатие на название текущей темы сворачивает её, стрелка только раскрывает и сворачивает.
 * Раскрытые темы запоминаются в браузере.
 */
(function () {
  var KEY = "tb-open-topics";

  function load() {
    try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch (e) { return []; }
  }

  function save(list) {
    try { localStorage.setItem(KEY, JSON.stringify(list)); } catch (e) { /* память браузера недоступна */ }
  }

  document.querySelectorAll("details.grp").forEach(function (group) {
    var id = group.dataset.id;
    var summary = group.querySelector("summary");
    var arrow = summary.querySelector(".chev");

    if (load().indexOf(id) !== -1) {
      group.open = true;
    }

    // Стрелка: только раскрыть или свернуть
    function toggleOnly(event) {
      event.preventDefault();
      event.stopPropagation();
      group.open = !group.open;
    }
    arrow.addEventListener("click", toggleOnly);
    arrow.addEventListener("keydown", function (event) {
      if (event.key === "Enter" || event.key === " ") { toggleOnly(event); }
    });

    // Название: открыть страницу, а на текущей теме свернуть
    summary.addEventListener("click", function (event) {
      if (group.open && summary.dataset.current === "1") {
        return; // уже на этой теме: браузер сам свернёт
      }
      event.preventDefault();
      var list = load();
      if (list.indexOf(id) === -1) { list.push(id); }
      save(list);
      window.location.href = summary.dataset.href;
    });

    group.addEventListener("toggle", function () {
      var list = load().filter(function (x) { return x !== id; });
      if (group.open) { list.push(id); }
      save(list);
    });
  });
})();