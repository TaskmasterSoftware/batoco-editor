(() => {
  "use strict";

  const filter = document.getElementById("section-filter");
  const list = document.getElementById("contents-list");
  const status = document.getElementById("filter-status");

  if (!filter || !list || !status) return;

  const items = Array.from(list.querySelectorAll("li"));
  const total = items.length;
  const emptyState = document.createElement("p");
  emptyState.className = "reader-filter-empty";
  emptyState.hidden = true;
  emptyState.append(document.createTextNode("No sections match this search. "));

  const clearButton = document.createElement("button");
  clearButton.type = "button";
  clearButton.textContent = "Clear search";
  clearButton.addEventListener("click", () => {
    filter.value = "";
    filter.dispatchEvent(new Event("input", { bubbles: true }));
    filter.focus();
  });
  emptyState.append(clearButton);
  list.insertAdjacentElement("afterend", emptyState);

  const updateFilter = () => {
    const query = filter.value.trim().toLocaleLowerCase();
    let visible = 0;

    for (const item of items) {
      const title = item.textContent.trim().toLocaleLowerCase();
      const matches = !query || title.includes(query);
      item.hidden = !matches;
      if (matches) visible += 1;
    }

    emptyState.hidden = visible !== 0;
    if (!query) {
      status.textContent = `${total} ${total === 1 ? "section" : "sections"} available.`;
    } else {
      status.textContent = `${visible} of ${total} ${total === 1 ? "section" : "sections"} shown.`;
    }
  };

  filter.addEventListener("input", updateFilter);
  updateFilter();
})();
