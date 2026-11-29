(() => {
  const element = id => document.getElementById("workflow-" + id);
  const read = async path => {
    const response = await fetch("/lab4/workflow" + path, {cache: "no-store"});
    if (!response.ok) throw new Error("Töövoo vaade pole kättesaadav.");
    return response.json();
  };
  const action = (name, value) => new Promise((resolve, reject) => {
    document.dispatchEvent(new CustomEvent("lab4-command", {
      detail: {action: name, value, resolve, reject}
    }));
  });
  const editor = element("doc");
  const parse = () => JSON.parse(editor.value);
  const show = value => { editor.value = JSON.stringify(value, null, 2); };
  let example;
  async function refresh() {
    const report = await read("");
    example = report.example;
    const {position, holders, source, held} = report.simulation;
    element("state").textContent = JSON.stringify({position, holders, source, held, result: report.result, pending: report.pending}, null, 2);
    const saved = element("saved");
    if (saved && [...saved.options].map(option => option.value).join() !== report.saved.join()) {
      saved.replaceChildren(...report.saved.map(name => new Option(name, name)));
    }
  }
  function handle(callback) {
    return async () => {
      try {
        await callback();
        element("message").textContent = "Valmis.";
      } catch (error) {
        element("message").textContent = error.message;
      }
    };
  }
  if (editor) {
    element("demo").onclick = handle(() => show(example));
    element("load").onclick = handle(async () => show(await read("/saved/" + encodeURIComponent(element("saved").value))));
    element("append").onclick = handle(() => {
      const workflow = parse();
      const kind = element("action").value;
      const step = {action: kind};
      if (kind === "move") step.pose = element("pose").value;
      if (["wait", "cure", "dispense"].includes(kind)) {
        step[kind === "cure" ? "s" : "ms"] = Number(element("duration").value);
      }
      workflow.steps.push(step);
      show(workflow);
    });
    for (const button of document.querySelectorAll("[data-workflow]")) {
      button.onclick = handle(async () => {
        const name = button.dataset.workflow;
        const workflow = ["play", "save", "validate", "teach"].includes(name) ? parse() : null;
        const payload = name === "jog" ? JSON.parse(element("jog").value) : workflow;
        const result = await action(name, payload);
        if (name === "teach") {
          workflow.poses[element("pose").value] = result.position;
          show(workflow);
        }
        if (name === "mcp-open" || name === "mcp-close") {
          element("link").textContent = result.path ? new URL(result.path, location.origin).href : "";
        }
        await refresh();
      });
    }
  }
  const refreshSafely = () => refresh().catch(error => { element("message").textContent = error.message; });
  refreshSafely();
  setInterval(refreshSafely, 1000);
})();
