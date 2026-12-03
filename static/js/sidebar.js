/**
 * Боковое меню. Нажатие на закрытую тему открывает её страницу и раскрывает подтемы,
 * нажатие на открытую только сворачивает их. Раскрытые темы запоминаются в браузере.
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

    if (load().indexOf(id) !== -1) {
      group.open = true;
    }

    summary.addEventListener("click", function (event) {
      if (group.open) {
        return;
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