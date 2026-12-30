"use strict";
const search = document.getElementById("search");
const entries = [...document.querySelectorAll("[data-filter]")];
const simplify = value => value.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLocaleLowerCase("fr").trim();
const names = entries.map(item => simplify(item.dataset.filter));
function filterResults() {
  const term = simplify(search.value);
  let total = 0;
  entries.forEach((entry,i) => {
    entry.hidden = !names[i].includes(term);
    if (!entry.hidden) total++;
  });
  for (const group of document.querySelectorAll("[data-group]")) {
    group.hidden = Boolean(term) && !group.querySelector("[data-filter]:not([hidden])");
    if (group.id) document.querySelector('.bank a[href="#'+group.id+'"]').hidden = group.hidden;
  }
  document.getElementById("none").hidden = total > 0 || !term;
  document.getElementById("matches").textContent = total+" résultat"+(total>1?"s":"");
}
function restoreSearch() {
  search.value = new URL(location.href).searchParams.get("q") || "";
  filterResults();
}
if (entries.length) {
  search.parentElement.hidden = false;
  restoreSearch();
  window.addEventListener("popstate", restoreSearch);
  search.addEventListener("input", () => {
    const url = new URL(location.href);
    if (search.value) url.searchParams.set("q",search.value);
    else url.searchParams.delete("q");
    history.replaceState(null,"",url);
    filterResults();
  });
}
