document.addEventListener("DOMContentLoaded", () => {
  const russian = document.documentElement.lang.startsWith("ru");
  const plural = new Intl.PluralRules(russian ? "ru" : "en");
  const forms = russian
    ? { one: "строка", few: "строки", many: "строк" }
    : { one: "line", other: "lines" };

  const blocks = document.querySelectorAll('[class*="highlight-import-lines-"]');
  for (const [index, block] of blocks.entries()) {
    const count = Number(block.className.match(/\bhighlight-import-lines-(\d+)\b/)?.[1]);
    const pre = block.querySelector(".highlight > pre");
    const lines = pre?.querySelectorAll(":scope > [data-line]");
    if (!count || !lines || lines.length <= count) continue;

    // Keep every line in the original pre so sphinx-copybutton copies the whole example.
    for (const line of Array.from(lines).slice(0, count)) {
      line.classList.add("import-line");
    }

    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.className = "imports-toggle";
    pre.id ||= `python-example-${index}`;
    toggle.setAttribute("aria-controls", pre.id);
    const size = `${count} ${forms[plural.select(count)]}`;
    const show = russian ? "Показать импорты" : "Show imports";
    const hide = russian ? "Скрыть импорты" : "Hide imports";

    function setExpanded(expanded) {
      toggle.setAttribute("aria-expanded", String(expanded));
      toggle.textContent = expanded ? hide : `${show} · ${size}`;
    }

    setExpanded(false);
    toggle.addEventListener("click", () => setExpanded(toggle.getAttribute("aria-expanded") !== "true"));
    pre.before(toggle);
  }
});
