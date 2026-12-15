// The same bibliography is used for cards, compact citations, print, and the script-free fallback.
(() => {
  const controls = document.querySelector(".paper-filters");
  const list = document.querySelector(".paper-list");
  if (!controls || !list) return;
  const search = controls.querySelector("input");
  const links = [...controls.querySelectorAll("[data-topic]")];
  const views = [...controls.querySelectorAll("[data-view]")];
  const status = controls.querySelector('[role="status"]');
  const clear = controls.querySelector(".no-results button");
  const normalize = value => value.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const papers = [...list.querySelectorAll("[data-topics]")].map(node => ({
    node,
    topics: node.dataset.topics.split(" "),
    text: normalize([node.dataset.search, node.querySelector(".ref").textContent,
      node.querySelector(".cite pre").textContent].join(" "))
  }));

  function render() {
    const params = new URLSearchParams(location.search);
    const topic = links.find(link => link.dataset.topic === params.get("topic")) || links[0];
    const view = params.get("view") === "list" ? "list" : "cards";
    const query = params.get("q") || "";
    if (search.value !== query) search.value = query;
    const terms = normalize(query).trim().split(/\s+/);
    for (const link of links) {
      if (link === topic) link.setAttribute("aria-current", "true");
      else link.removeAttribute("aria-current");
      const url = new URL(link.href);
      for (const key of ["q", "view"]) {
        if (params.has(key)) url.searchParams.set(key, params.get(key));
        else url.searchParams.delete(key);
      }
      link.href = url.href;
    }
    list.dataset.view = view;
    for (const button of views) button.setAttribute("aria-pressed", button.dataset.view === view);
    let count = 0;
    for (const paper of papers) {
      const match = (topic.dataset.topic === "all" || paper.topics.includes(topic.dataset.topic))
        && terms.every(term => paper.text.includes(term));
      paper.node.hidden = !match;
      if (match) count++;
    }
    status.textContent = count + (count === 1 ? " paper" : " papers");
    controls.classList.toggle("empty", count === 0);
  }

  function update(values, replace = false) {
    const url = new URL(location.href);
    for (const [name, value] of Object.entries(values)) {
      if (value) url.searchParams.set(name, value);
      else url.searchParams.delete(name);
    }
    if (url.href === location.href) return;
    if (replace) history.replaceState(null, "", url);
    else history.pushState(null, "", url);
    render();
  }

  for (const link of links) link.addEventListener("click", event => {
    if (event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    update({topic: link.dataset.topic === "all" ? "" : link.dataset.topic});
  });
  for (const button of views) button.addEventListener("click", () => {
    update({view: button.dataset.view === "cards" ? "" : button.dataset.view});
  });
  search.addEventListener("input", () => update({q: search.value}, true));
  clear.addEventListener("click", () => {
    update({topic: "", q: ""});
    search.focus();
  });
  window.addEventListener("popstate", render);
  window.addEventListener("pageshow", render);
  render();
  controls.hidden = false;
})();
