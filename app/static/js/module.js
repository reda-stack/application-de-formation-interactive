"use strict";
const editorForm = document.querySelector(".course-form");
const inputs = editorForm.elements;
const preview = document.querySelector("#course-preview");
const openPreview = document.querySelector("#open-preview");
const formatSolution = () => inputs.solution.classList.toggle("source-text", inputs.solution_code.checked);
formatSolution();
inputs.solution_code.addEventListener("change",formatSolution);
if (preview.showModal) {
  openPreview.hidden = false;
  openPreview.addEventListener("click", () => {
    for (const item of preview.querySelectorAll("[data-value]")) {
      const key = item.dataset.value;
      const text = inputs[key].value;
      item.textContent = text.trim() ? text : (key === "titre" ? "Module sans titre" : "");
      item.hidden = !item.textContent;
    }
    for (const item of preview.querySelectorAll("[data-visible]")) {
      item.hidden = !inputs[item.dataset.visible].value.trim();
    }
    const solution = preview.querySelector(".solution");
    solution.open = false;
    solution.querySelector("pre").hidden = !inputs.solution_code.checked;
    solution.querySelector("p").hidden = inputs.solution_code.checked;
    preview.showModal();
    preview.scrollTop = 0;
  });
}
const quizTarget = document.querySelector("#quiz-target");
if (quizTarget) {
  function describeQuiz() {
    const skills = inputs.competences.value.split("\n").filter(line => line.trim()).length || 1;
    const size = inputs.questions_par_competence.valueAsNumber;
    const total = skills * size;
    quizTarget.hidden = !inputs.questions_par_competence.validity.valid || !total;
    quizTarget.textContent = total + " question" + (total > 1 ? "s" : "") +
      " par quiz pour " + skills + " compétence" + (skills > 1 ? "s" : "");
  }
  inputs.competences.addEventListener("input",describeQuiz);
  inputs.questions_par_competence.addEventListener("input",describeQuiz);
  describeQuiz();
}
