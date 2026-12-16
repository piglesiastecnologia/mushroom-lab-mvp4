// Campos e categorias vêm de GET /schema; a validação é da API.

const GROUPS = [
  ["Chapéu", ["cap-diameter", "cap-shape", "cap-surface", "cap-color", "does-bruise-or-bleed"]],
  ["Lamelas", ["gill-attachment", "gill-spacing", "gill-color"]],
  ["Estipe (caule)", ["stem-height", "stem-width", "stem-root", "stem-surface", "stem-color"]],
  ["Véu, anel e esporos", ["veil-type", "veil-color", "has-ring", "ring-type", "spore-print-color"]],
  ["Ambiente", ["habitat", "season"]],
];

// Amostra simulada do contrato; os campos ausentes aqui ficam "não informado".
const SAMPLE = {
  "cap-diameter": "12,5", "cap-shape": "s", "cap-color": "u", "does-bruise-or-bleed": "f",
  "gill-attachment": "s", "gill-spacing": "c", "gill-color": "b", "stem-height": "8,5",
  "stem-width": "22,5", "stem-color": "u", "has-ring": "f", "ring-type": "f",
  "habitat": "d", "season": "a",
};

const CLASS_NOTES = {
  e: "É o rótulo de um dado simulado, não a avaliação de um cogumelo real.",
  p: "A classe p reúne venenosos e exemplos de comestibilidade desconhecida ou não recomendada.",
};

const byId = (id) => document.getElementById(id);
const form = byId("form");
const result = byId("result");
const buttons = [byId("submit"), byId("fill"), byId("clear")];

let features = [];
let usingSample = false;

function element(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
  node.append(...children);
  return node;
}

function buildControl(feature, labels) {
  const text = labels.fields[feature.name] ?? { label: feature.name };
  const label = element("label", { for: feature.name }, text.unit ? `${text.label} (${text.unit})` : text.label);
  if (feature.nullable) label.append(element("span", { class: "optional" }, "opcional"));

  let control;
  if (feature.type === "number") {
    control = element("input", { id: feature.name, inputmode: "decimal", autocomplete: "off" });
  } else {
    const names = labels.sets[text.set] ?? text.values ?? {};
    control = element("select", { id: feature.name });
    control.append(element("option", { value: "" }, feature.nullable ? "Não informado" : "Selecione…"));
    for (const code of feature.observed_categories) {
      const description = names[code] ? `${names[code]} (${code})` : `${code} (sem descrição no dicionário)`;
      control.append(element("option", { value: code }, description));
    }
  }
  return element("div", {}, label, control);
}

function buildForm(labels) {
  const pending = new Map(features.map((feature) => [feature.name, feature]));
  const groups = GROUPS.map(([title, names]) => {
    const found = names.filter((name) => pending.has(name)).map((name) => pending.get(name));
    found.forEach((feature) => pending.delete(feature.name));
    return [title, found];
  });
  // Campo novo no schema continua visível, mesmo sem grupo definido.
  if (pending.size) groups.push(["Outros", [...pending.values()]]);

  for (const [title, list] of groups) {
    const legend = element("legend", {}, title);
    const grid = element("div", { class: "grid" }, ...list.map((feature) => buildControl(feature, labels)));
    form.append(element("fieldset", {}, legend, grid));
  }
}

function updateProgress() {
  const required = features.filter((feature) => !feature.nullable);
  const done = required.filter((feature) => byId(feature.name).value.trim()).length;
  byId("progress").max = required.length;
  byId("progress").value = done;
  byId("progress-text").textContent = `${done} de ${required.length} campos obrigatórios preenchidos`;
}

function showPlaceholder(text) {
  result.replaceChildren(element("p", { class: "placeholder" }, text));
}

function showError(title, detail) {
  result.replaceChildren(element("div", { class: "alert", role: "alert" }, element("strong", {}, title), element("br"), detail));
}

function showPrediction(data) {
  const card = element(
    "div", { class: `card ${data.prediction}` },
    element("p", { class: "kicker" }, `Classe ${data.prediction} no dataset`),
    element("strong", {}, data.label),
    element("p", {}, CLASS_NOTES[data.prediction]),
    element("p", { class: "warning" }, data.warning),
    element("p", {}, `Modelo ${data.model_version}`),
  );
  result.replaceChildren(card);
  if (usingSample) result.prepend(element("span", { class: "tag" }, "Amostra simulada"));
}

function markStale() {
  const card = result.querySelector(".card:not(.stale)");
  if (!card) return;
  card.classList.add("stale");
  card.prepend(element("p", { class: "warning" }, "Dados alterados: classifique novamente."));
}

function clearFieldErrors() {
  form.querySelectorAll(".field-error").forEach((node) => node.remove());
  form.querySelectorAll("[aria-invalid]").forEach((node) => {
    node.removeAttribute("aria-invalid");
    node.removeAttribute("aria-describedby");
  });
}

function showFieldErrors(fields) {
  for (const { field, message } of fields) {
    const control = byId(field);
    if (!control) continue;
    control.setAttribute("aria-invalid", "true");
    control.setAttribute("aria-describedby", `${field}-error`);
    control.after(element("div", { class: "field-error", id: `${field}-error` }, message));
  }
}

function buildPayload() {
  return Object.fromEntries(features.map(({ name, type }) => {
    const text = byId(name).value.trim();
    if (!text) return [name, null];
    if (type !== "number") return [name, text];
    const number = Number(text.replace(",", "."));
    // Texto que não é número segue como string: a API responde com o erro do campo.
    return [name, Number.isFinite(number) ? number : text];
  }));
}

function setBusy(busy) {
  form.inert = busy;
  buttons.forEach((button) => { button.disabled = busy; });
}

async function classify(event) {
  event.preventDefault();
  clearFieldErrors();
  showPlaceholder("Classificando…");
  setBusy(true);

  let fields = [];
  try {
    const response = await fetch("/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(buildPayload()),
      signal: AbortSignal.timeout(15000),
    });
    const data = await response.json();
    if (response.ok) {
      showPrediction(data);
    } else {
      fields = data.error.fields;
      const detail = fields.length ? `${fields.length} campo(s) com problema.` : "Os dados continuam no formulário.";
      showError(data.error.message, detail);
    }
  } catch {
    showError("Não foi possível falar com a API.", "Verifique se o servidor está no ar e tente novamente.");
  } finally {
    setBusy(false);
  }

  showFieldErrors(fields);
  result.closest("section").scrollIntoView({ block: "nearest" });
  // Só depois de reabilitar o formulário o foco pode ir para o primeiro erro.
  if (fields.length) byId(fields[0].field)?.focus();
}

function resetForm(values = {}) {
  form.reset();
  clearFieldErrors();
  Object.entries(values).forEach(([name, value]) => { if (byId(name)) byId(name).value = value; });
  updateProgress();
}

async function fetchJson(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  return response.json();
}

async function start() {
  showPlaceholder("Carregando o formulário…");
  try {
    const [schema, labels] = await Promise.all([fetchJson("/schema"), fetchJson("/static/labels-pt-br.json")]);
    features = schema.features;
    buildForm(labels);
  } catch {
    showError("Formulário indisponível.", "Não foi possível carregar os campos. Recarregue a página.");
    return;
  }

  form.addEventListener("submit", classify);
  form.addEventListener("input", () => {
    usingSample = false;
    result.querySelector(".tag")?.remove();
    updateProgress();
    markStale();
  });
  byId("fill").addEventListener("click", () => {
    resetForm(SAMPLE);
    usingSample = true;
    showPlaceholder("Amostra simulada preenchida. Clique em Classificar.");
  });
  byId("clear").addEventListener("click", () => {
    resetForm();
    usingSample = false;
    showPlaceholder("O resultado aparece aqui.");
  });

  setBusy(false);
  updateProgress();
  showPlaceholder("O resultado aparece aqui.");
}

start();
