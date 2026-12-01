const navigation = document.querySelector(".site-nav");
const navigationToggle = navigation.querySelector(".nav-toggle");
const mobileLayout = window.matchMedia("(max-width: 767.98px)");

function closeGroups(except = null) {
  navigation.querySelectorAll(".nav-group[open]").forEach((group) => {
    if (group !== except) group.open = false;
  });
}

function setMobileMenu(open) {
  navigationToggle.setAttribute("aria-expanded", String(open));
  if (!open) closeGroups();
}

navigationToggle.hidden = false;
navigationToggle.addEventListener("click", () => {
  setMobileMenu(navigationToggle.getAttribute("aria-expanded") !== "true");
});
mobileLayout.addEventListener("change", () => setMobileMenu(false));

document.addEventListener("click", (event) => {
  if (!navigation.contains(event.target)) setMobileMenu(false);
  else closeGroups(event.target.closest(".nav-group"));
});

document.addEventListener("keydown", (event) => {
  if (event.key !== "Escape" || !navigation.contains(document.activeElement)) return;

  const openGroup = navigation.querySelector(".nav-group[open]");
  if (openGroup) {
    openGroup.open = false;
    openGroup.querySelector("summary").focus();
  } else if (mobileLayout.matches && navigationToggle.getAttribute("aria-expanded") === "true") {
    setMobileMenu(false);
    navigationToggle.focus();
  }
});
