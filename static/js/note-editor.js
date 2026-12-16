/**
 * Редактор конспекта на Quill: свой тулбар, горячие клавиши, сохранение в скрытые поля формы.
 * Текст хранится в формате Delta (JSON), поэтому его не нужно чистить как HTML.
 */
(function () {
  var form = document.getElementById("note-form");
  var toolbar = document.getElementById("toolbar");
  var bodyInput = document.getElementById("id_body");
  var plainInput = document.getElementById("id_plain_text");
  var initial = JSON.parse(document.getElementById("note-initial").textContent);

  // Цвет маркера, которым выделяет горячая клавиша (последний выбранный)
  var pen = "#f4b6c6";
  toolbar.querySelectorAll(".pen").forEach(function (button) {
    button.addEventListener("click", function () {
      pen = button.value;
    });
  });

  // Коды клавиш (а не буквы), чтобы горячие клавиши работали и в русской раскладке
  var bindings = {
    heading: {
      key: 49, shortKey: true, altKey: true, // Ctrl+Alt+1
      handler: function (range, ctx) {
        this.quill.format("header", ctx.format.header === 2 ? false : 2, "user");
      },
    },
    bullet: {
      key: 56, shortKey: true, shiftKey: true, // Ctrl+Shift+8
      handler: function (range, ctx) {
        this.quill.format("list", ctx.format.list === "bullet" ? false : "bullet", "user");
      },
    },
    marker: {
      key: 72, shortKey: true, shiftKey: true, // Ctrl+Shift+H
      handler: function (range, ctx) {
        this.quill.format("background", ctx.format.background ? false : pen, "user");
      },
    },
  };

  var quill = new Quill("#editor", {
    placeholder: "Начните писать…",
    modules: { toolbar: toolbar, keyboard: { bindings: bindings } },
  });
  quill.setContents(initial, "silent");

  // Нажатие на кнопку тулбара не должно убирать выделение из текста
  toolbar.addEventListener("mousedown", function (event) {
    if (event.target.closest("button")) {
      event.preventDefault();
    }
  });

  // Ластик: убрать выделение маркером
  document.getElementById("erase").addEventListener("click", function () {
    quill.focus();
    quill.format("background", false, "user");
  });

  // Перед отправкой формы кладём текст в скрытые поля
  form.addEventListener("submit", function () {
    bodyInput.value = JSON.stringify(quill.getContents());
    plainInput.value = quill.getText().trim();
  });

  // Боковая панель горячих клавиш: запоминаем, свёрнута она или нет
  var rail = document.getElementById("rail");
  if (rail) {
    try {
      if (localStorage.getItem("tb-rail") === "closed") { rail.open = false; }
    } catch (e) { /* память браузера недоступна */ }
    rail.addEventListener("toggle", function () {
      try { localStorage.setItem("tb-rail", rail.open ? "open" : "closed"); } catch (e) { /* ничего */ }
    });
  }
})();