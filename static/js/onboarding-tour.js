(function () {
  "use strict";

  const dialog = document.getElementById("onboarding-tour");
  if (!dialog || typeof dialog.showModal !== "function") return;

  const role = dialog.dataset.userRole;
  const userId = dialog.dataset.userId;
  const key = `upm-ideahub-tour-complete:${userId}`;
  const steps = Array.from(dialog.querySelectorAll("[data-tour-step][data-tour-role]"))
    .filter((step) => step.dataset.tourRole === role);
  if (!steps.length) return;

  function readCompletion() {
    try {
      if (window.localStorage.getItem(key) === "complete") return true;
    } catch (_error) {
      // Fall back to the current tab if browser policy blocks localStorage.
    }
    try {
      return window.sessionStorage.getItem(key) === "complete";
    } catch (_error) {
      return false;
    }
  }

  function rememberCompletion() {
    try {
      window.localStorage.setItem(key, "complete");
      return;
    } catch (_error) {
      // Fall back to the current tab if browser policy blocks localStorage.
    }
    try {
      window.sessionStorage.setItem(key, "complete");
    } catch (_error) {
      // The tour remains usable, but cannot be remembered if storage is disabled.
    }
  }

  if (readCompletion()) return;

  const progress = dialog.querySelector("#onboarding-tour-progress");
  const previous = dialog.querySelector("[data-tour-previous]");
  const next = dialog.querySelector("[data-tour-next]");
  const finish = dialog.querySelector("[data-tour-finish]");
  const returnFocusTarget = document.getElementById("main-content");
  let current = 0;

  function showStep(index) {
    current = index;
    steps.forEach((step, stepIndex) => {
      step.hidden = stepIndex !== current;
      if (stepIndex === current) {
        const heading = step.querySelector("h3");
        const description = step.querySelector("p");
        if (!heading.id) heading.id = `onboarding-tour-step-title-${stepIndex + 1}`;
        if (!description.id) description.id = `onboarding-tour-step-description-${stepIndex + 1}`;
        dialog.setAttribute("aria-labelledby", `onboarding-tour-title ${heading.id}`);
        dialog.setAttribute("aria-describedby", description.id);
        showNavigationDestinations(step);
        if (dialog.open) heading.focus({ preventScroll: true });
      }
    });
    progress.textContent = dialog.dataset.progressFormat
      .replace("__CURRENT_STEP__", String(current + 1))
      .replace("__TOTAL_STEPS__", String(steps.length));
    previous.disabled = current === 0;
    next.hidden = current === steps.length - 1;
    finish.hidden = current !== steps.length - 1;
  }

  function showNavigationDestinations(step) {
    const destinations = new Set(step.dataset.tourTargets.split(/\s+/).filter(Boolean));
    const links = Array.from(document.querySelectorAll(".site-nav .nav-option[href]"));
    const matches = links.filter((link) => destinations.has(link.getAttribute("href")));
    const list = step.querySelector("[data-tour-destination-list]");
    const hint = list.closest(".onboarding-tour-nav-hint");
    list.replaceChildren();
    matches.forEach((link) => {
      const label = link.cloneNode(true);
      label.querySelectorAll(".nav-count, .visually-hidden").forEach((item) => item.remove());
      const chip = document.createElement("span");
      chip.className = "onboarding-tour-destination";
      chip.textContent = label.textContent.trim().replace(/\s+/g, " ");
      list.append(chip);
    });
    hint.hidden = matches.length === 0;
  }

  function complete() {
    rememberCompletion();
    dialog.close();
    if (returnFocusTarget) returnFocusTarget.focus({ preventScroll: true });
  }

  previous.addEventListener("click", () => {
    if (current > 0) showStep(current - 1);
  });
  next.addEventListener("click", () => {
    if (current < steps.length - 1) showStep(current + 1);
  });
  dialog.querySelector("[data-tour-skip]").addEventListener("click", complete);
  finish.addEventListener("click", complete);
  dialog.addEventListener("cancel", (event) => {
    event.preventDefault();
    complete();
  });

  showStep(0);
  dialog.showModal();
  steps[0].querySelector("h3").focus({ preventScroll: true });
})();
