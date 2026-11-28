(() => {
  "use strict";

  const intro = document.getElementById("afmStartupIntro");
  if (!intro) return;

  const status = document.getElementById("afmStartupStatus");
  const skip = document.getElementById("afmStartupSkip");
  const reducedMotion = window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  let dismissed = false;
  let finishTimer;

  function dismissIntro() {
    if (dismissed) return;
    dismissed = true;
    window.clearTimeout(finishTimer);
    intro.classList.add("afm-startup-leaving");

    window.setTimeout(() => {
      intro.hidden = true;
      intro.setAttribute("aria-hidden", "true");
    }, reducedMotion ? 80 : 700);
  }

  if (skip) skip.addEventListener("click", dismissIntro);

  const messages = [
    "Initializing your workspace",
    "Preparing your tools and services",
    "Almost ready"
  ];

  if (status && !reducedMotion) {
    window.setTimeout(() => {
      if (!dismissed) status.textContent = messages[1];
    }, 850);
    window.setTimeout(() => {
      if (!dismissed) status.textContent = messages[2];
    }, 1750);
  }

  finishTimer = window.setTimeout(
    dismissIntro,
    reducedMotion ? 650 : 2900
  );
})();