/** Показ конспекта для чтения*/
(function () {
  var quill = new Quill("#viewer", { readOnly: true, modules: { toolbar: false } });
  quill.setContents(JSON.parse(document.getElementById("note-body").textContent), "silent");
})();