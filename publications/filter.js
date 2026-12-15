// The complete list is the default, including in print and without JavaScript.
(() => {
  const filters = document.querySelector(".paper-filters");
  const links = [...filters.querySelectorAll("a[data-topic]")];
  const papers = [...document.querySelectorAll(".paper-list [data-topics]")];
  const status = filters.querySelector('[role="status"]');

  function applyTopic() {
    const topic = new URLSearchParams(location.search).get("topic");
    const current = links.find(link => link.dataset.topic === topic) || links[0];
    for (const link of links) {
      if (link === current) link.setAttribute("aria-current", "true");
      else link.removeAttribute("aria-current");
    }
    let count = 0;
    for (const paper of papers) {
      const match = current.dataset.topic === "all" || paper.dataset.topics.split(" ").includes(current.dataset.topic);
      paper.hidden = !match;
      if (match) count++;
    }
    status.textContent = count + (count === 1 ? " paper" : " papers");
  }

  for (const link of links) {
    link.addEventListener("click", event => {
      if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      if (link.getAttribute("aria-current")) return;
      history.pushState(null, "", link.href);
      applyTopic();
    });
  }
  window.addEventListener("popstate", applyTopic);
  applyTopic();
  filters.hidden = false;
})();
