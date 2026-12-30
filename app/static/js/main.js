"use strict";
const toggle = document.querySelector(".toggle-nav");
const navigation = document.getElementById("navigation");
const narrow = window.matchMedia("(max-width: 900px)");
function openMenu(open) {
  toggle.hidden = !narrow.matches;
  navigation.hidden = narrow.matches && !open;
  toggle.setAttribute("aria-expanded", String(open));
}
openMenu(false);
narrow.addEventListener("change", () => openMenu(false));
toggle.addEventListener("click", () => {
  openMenu(navigation.hidden);
  if (!navigation.hidden) navigation.querySelector("a").focus({preventScroll:true});
});
document.addEventListener("click", e => {
  if (!toggle.contains(e.target) && !navigation.hidden && narrow.matches) openMenu(false);
});
document.addEventListener("keydown", e => {
  if (e.key === "Escape" && narrow.matches && !navigation.hidden) {
    openMenu(false);
    toggle.focus();
  }
});
function activeSection() {
  if (location.pathname !== "/") return;
  const anchor = ["#programme", "#certification"].includes(location.hash) ? location.hash : "";
  for (const a of navigation.querySelectorAll("a")) {
    if (a.hash === anchor) a.setAttribute("aria-current", anchor ? "location" : "page");
    else a.removeAttribute("aria-current");
  }
}
activeSection();
window.addEventListener("hashchange", activeSection);

for (const button of document.querySelectorAll("[data-reveal]")) {
  button.hidden = false;
  button.addEventListener("click", () => {
    const field = document.getElementById(button.dataset.reveal);
    field.type = field.type === "password" ? "text" : "password";
    button.setAttribute("aria-pressed", String(field.type === "text"));
  });
}
(document.querySelector('[aria-invalid="true"]') || document.querySelector(".alert.error"))?.focus();

for (const button of document.querySelectorAll("[data-copy]")) {
  if (!navigator.clipboard) continue;
  button.hidden = false;
  let timer;
  button.addEventListener("click", async () => {
    const label = button.querySelector("span");
    try {
      await navigator.clipboard.writeText(document.getElementById(button.dataset.copy).textContent);
      label.textContent = "Copié !";
    } catch {
      label.textContent = "Copie indisponible";
    }
    clearTimeout(timer);
    timer = setTimeout(() => { label.textContent = "Copier"; }, 2000);
  });
}

function askConfirmation(title, body, action) {
  const dialog = document.getElementById("confirmation");
  if (!dialog.showModal) return Promise.resolve(window.confirm(title + "\n" + body));
  dialog.querySelector("#confirm-title").textContent = title;
  dialog.querySelector("#confirm-body").textContent = body;
  dialog.querySelector("#confirm-action").textContent = action;
  dialog.returnValue = "";
  return new Promise(resolve => {
    dialog.addEventListener("close", () => resolve(dialog.returnValue === "ok"), {once:true});
    dialog.showModal();
    dialog.querySelector("[value=cancel]").focus();
  });
}
for (const form of document.querySelectorAll("[data-confirm]")) {
  form.addEventListener("submit", async e => {
    e.preventDefault();
    const button = e.submitter || form.querySelector("button");
    if (await askConfirmation(form.dataset.confirm, form.dataset.body, button.textContent)) {
      const field = document.createElement("input");
      field.type = "hidden";
      field.name = button.name;
      field.value = button.value;
      form.append(field);
      form.submit();
    }
  });
}

const editable = [...document.querySelectorAll("[data-dirty]")];
const serialize = form => new URLSearchParams(new FormData(form)).toString();
const original = new Map(editable.map(form => [form,serialize(form)]));
if (editable.length) window.addEventListener("beforeunload", e => {
  if (editable.some(f => serialize(f) !== original.get(f) && !f.hasAttribute("aria-busy"))) {
    e.preventDefault();
    e.returnValue = true;
  }
});
for (const form of document.querySelectorAll("[data-busy]")) {
  form.addEventListener("submit", e => {
    if (form.hasAttribute("aria-busy")) return e.preventDefault();
    if (editable.some(f => f!==form && serialize(f)!==original.get(f)) &&
        !window.confirm("Les modifications des autres modules seront perdues. Enregistrer seulement ce module ?")) {
      e.preventDefault();
      return;
    }
    editable.forEach(f => original.set(f,serialize(f)));
    form.setAttribute("aria-busy","true");
    const b = e.submitter || form.querySelector("button:not([type=button])");
    if (b) b.disabled = true;
  });
}
window.addEventListener("pageshow", () => {
  for (const form of document.querySelectorAll('form[aria-busy]')) {
    form.removeAttribute("aria-busy");
    form.querySelectorAll("button:disabled").forEach(b => b.disabled = false);
  }
});

// La version rendue par Flask reste lisible sans JavaScript.
const locale = document.documentElement.lang || navigator.language;
const dates = new Intl.DateTimeFormat(locale, {day:"2-digit",month:"2-digit",year:"numeric",timeZone:"UTC"});
const percentages = new Intl.NumberFormat(locale, {style:"percent", maximumFractionDigits:2});
for (const item of document.querySelectorAll("time[datetime]")) {
  // Conserver le jour d’émission du certificat même dans un autre fuseau.
  const day = new Date(item.dateTime.slice(0,10)+"T00:00:00Z");
  if (Number.isFinite(day.getTime())) item.textContent = dates.format(day);
}
for (const item of document.querySelectorAll("[data-percent]")) {
  item.textContent = percentages.format(Number(item.dataset.percent)/100);
}

// Les détails ouverts survivent au retour depuis un corrigé ou une fiche.
const disclosures = [...document.querySelectorAll("details[id]")];
if (disclosures.length) {
  function restoreDetails() {
    const expanded = new Set(new URL(location.href).searchParams.getAll("ouvert"));
    for (const item of disclosures) item.open = expanded.has(item.id);
  }
  restoreDetails();
  window.addEventListener("popstate", restoreDetails);
  for (const item of disclosures) item.addEventListener("toggle", () => {
    const url = new URL(location.href);
    url.searchParams.delete("ouvert");
    for (const d of disclosures) if (d.open) url.searchParams.append("ouvert",d.id);
    if (url.href !== location.href) history.replaceState(null,"",url);
  });
}

// Les trois choix doivent être différents après suppression des espaces.
const options = [...document.querySelectorAll(".proposition input[type=text]")];
function checkChoices() {
  const seen = new Set();
  for (const option of options) {
    const text = option.value.trim().toLocaleLowerCase(locale);
    option.setCustomValidity(!text && option.value ? "Saisissez une réponse." :
      text && seen.has(text) ? "Cette proposition existe déjà. Saisissez une réponse différente." : "");
    seen.add(text);
  }
}
for (const option of options) option.addEventListener("input", checkChoices);
checkChoices();
