"use strict";
const quiz = document.getElementById("quiz");
const groups = [...quiz.querySelectorAll("fieldset")];
const links = [...document.querySelectorAll(".quiz-guide nav a")];
const statusLine = document.getElementById("status");
const retry = document.getElementById("retry");
const missing = quiz.querySelector(".missing");
const warning = document.getElementById("incomplete");
const failed = new Set();
let queue = Promise.resolve();
let pending = 0;
let sending = false;
function refreshQuiz() {
  let total = 0;
  groups.forEach((group,i) => {
    const done = !!group.querySelector(":checked");
    links[i].classList.toggle("done",done);
    links[i].setAttribute("aria-label", "Question "+(i+1)+(done?", répondue":", sans réponse"));
    if (done) total++;
  });
  missing.hidden = total === groups.length;
  document.getElementById("answered").textContent = total+" / "+groups.length;
  retry.hidden = !failed.size || pending > 0 || sending;
  statusLine.textContent = pending ? "Enregistrement…" :
    failed.size ? "Sauvegarde incomplète. Vérifiez votre connexion." :
    total ? "Réponses enregistrées" : "Sauvegarde automatique";
}
function saveAnswer(group) {
  const choice = Number(group.querySelector(":checked").value);
  pending++;
  refreshQuiz();
  queue = queue.then(async () => {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(),12000);
    try {
      const response = await fetch(group.dataset.save,{
        method:"PUT", signal:controller.signal, body:JSON.stringify({choice_id:choice}),
        headers:{"Content-Type":"application/json","X-CSRFToken":quiz.elements.csrf_token.value}
      });
      if (!response.ok || !(await response.json()).ok) throw new Error();
      failed.delete(group);
    } catch {
      failed.add(group);
    } finally {
      clearTimeout(timer);
      pending--;
      refreshQuiz();
    }
  });
}
refreshQuiz();
retry.addEventListener("click", () => failed.forEach(saveAnswer));
quiz.addEventListener("change", e => {
  warning.hidden = true;
  if (e.target.type === "radio") saveAnswer(e.target.closest("fieldset"));
});
quiz.addEventListener("submit", async e => {
  e.preventDefault();
  if (sending) return;
  const remaining = groups.filter(g => !g.querySelector(":checked")).length;
  if (remaining && !quiz.elements.confirm_missing.checked) {
    warning.hidden = false;
    quiz.elements.confirm_missing.focus();
    return;
  }
  const message = remaining ? remaining+" question"+(remaining>1?"s":"")+" sans réponse. " : "";
  if (!await askConfirmation("Valider cet essai ?",message+"Vous ne pourrez plus modifier vos réponses.","Valider le quiz")) return;
  sending = true;
  quiz.setAttribute("aria-busy","true");
  quiz.inert = true;
  retry.hidden = true;
  await queue;
  // Le POST contient toutes les réponses, même en cas d’échec de la sauvegarde partielle.
  quiz.submit();
});
window.addEventListener("beforeunload", e => {
  if (!sending && (pending || failed.size)) {
    e.preventDefault();
    e.returnValue = true;
  }
});
window.addEventListener("pageshow", e => {
  if (e.persisted && sending) return location.reload();
  refreshQuiz();
});
