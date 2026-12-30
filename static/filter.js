/* Search box on the All Articles page. Matches every word typed against each
   article's title, summary and tags, all already in the page. No network. */
(function () {
  var box = document.querySelector(".finder");
  var input = document.getElementById("find");
  if (!box || !input) return;
  var status = box.querySelector(".find-status");
  var groups = [].slice.call(document.querySelectorAll(".arch-group"));
  function fold(s) { return s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, ""); }
  var rows = [].slice.call(document.querySelectorAll(".arch li")).map(function (li) {
    return { li: li, text: fold(li.getAttribute("data-find") || "") };
  });
  function run() {
    var words = fold(input.value).split(/\s+/).filter(Boolean);
    var shown = 0;
    rows.forEach(function (r) {
      var hit = words.every(function (w) { return r.text.indexOf(w) !== -1; });
      r.li.hidden = !hit;
      if (hit) shown++;
    });
    groups.forEach(function (g) { g.hidden = !g.querySelector(".arch li:not([hidden])"); });
    status.textContent = !words.length ? "" : shown === 0
      ? "Nothing matches that. Try one shorter word."
      : shown + (shown === 1 ? " article" : " articles");
  }
  input.addEventListener("input", run);
  box.hidden = false;
  run();
})();
