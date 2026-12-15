(() => {
  const menu = document.querySelector(".menu");
  const nav = document.getElementById("navigation");
  const narrow = window.matchMedia("(max-width: 880px)");
  function toggle(open) {
    menu.setAttribute("aria-expanded", open);
    menu.textContent = open ? "Close" : "Menu";
    nav.hidden = narrow.matches && !open;
  }
  if (document.body.classList.contains("home")) {
    document.querySelector(".home-link").setAttribute("aria-current", "page");
  }
  menu.hidden = false;
  toggle(false);
  narrow.addEventListener("change", () => toggle(false));
  menu.addEventListener("click", () => toggle(nav.hidden));
  nav.addEventListener("click", event => {
    if (narrow.matches && event.target.closest("a")) toggle(false);
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && narrow.matches && !nav.hidden) {
      toggle(false);
      menu.focus();
    }
  });

  for (const button of document.querySelectorAll(".copy-bib")) {
    button.classList.add("ready");
    const text = button.parentElement.querySelector("pre");
    const status = button.nextElementSibling;
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(text.textContent);
        status.textContent = "Copied";
      } catch {
        const range = document.createRange();
        range.selectNodeContents(text);
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        status.textContent = "Selected. Use your device’s Copy command.";
      }
    });
    button.closest("details").addEventListener("toggle", () => { status.textContent = ""; });
  }
})();
