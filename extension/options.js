import { request } from "./ui.js";

const form = document.querySelector("form");
const list = document.querySelector("#domains");
const rowTemplate = document.querySelector("#domain-row");
const add = document.querySelector("#add");
const current = document.querySelector("#current");
const newPin = document.querySelector("#new");
const confirmPin = document.querySelector("#confirm");
const save = document.querySelector("#save");
const exportButton = document.querySelector("#export");
const relock = document.querySelector("#relock");
const status = document.querySelector("#status");
let settings;

function updateListState() {
  add.disabled = list.children.length >= 64;
  document.querySelector("#empty").hidden = list.children.length !== 0;
}

function appendSite(entry) {
  const row = rowTemplate.content.firstElementChild.cloneNode(true);
  const site = row.querySelector("input");
  const scope = row.querySelector("select");
  site.value = entry.replace(/^=/, "");
  scope.value = entry && !entry.startsWith("=") ? "tree" : "exact";
  row.querySelector("button").addEventListener("click", () => {
    const next = row.nextElementSibling?.querySelector("input") ?? add;
    row.remove();
    updateListState();
    next.focus();
  });
  list.append(row);
  return site;
}

function domainsFromForm() {
  return [...list.children].map(row => {
    const site = row.querySelector("input").value.trim();
    const exact = row.querySelector("select").value === "exact";
    if (!site || site.startsWith("=")) throw new Error("Escribe un nombre de dominio en cada fila.");
    return exact ? "=" + site : site;
  });
}

async function refresh() {
  settings = await request("settings");
  list.replaceChildren();
  settings.domains.forEach(appendSite);
  updateListState();
  document.querySelector("#managed").hidden = !settings.managed;
  document.querySelector("#current-field").hidden = !settings.hasPin;
  document.querySelector("#new-fields").hidden = settings.managed;
  current.required = settings.hasPin;
  newPin.required = !settings.hasPin && !settings.managed;
  confirmPin.required = newPin.required;
  save.textContent = settings.managed ? "Descargar cambios" : "Guardar cambios";
  save.disabled = settings.managed && !settings.hasPin;
  exportButton.hidden = settings.managed || !settings.domains.length;
  relock.hidden = !settings.domains.length;
  form.hidden = false;
}

function download(payload, filename) {
  const link = document.createElement("a");
  link.href = "data:application/json;charset=utf-8," + encodeURIComponent(JSON.stringify(payload, null, 2));
  link.download = filename;
  link.click();
}

async function submit(action) {
  const enabled = [relock, ...form.querySelectorAll("button")].filter(button => !button.disabled);
  for (const button of enabled) button.disabled = true;
  status.textContent = "";
  try {
    await action();
  } catch (error) {
    status.textContent = error.message;
  } finally {
    current.value = "";
    for (const button of enabled) button.disabled = false;
    updateListState();
  }
}

add.addEventListener("click", () => {
  appendSite("").focus();
  updateListState();
});

form.addEventListener("submit", event => {
  event.preventDefault();
  void submit(async () => {
    const domains = domainsFromForm();
    if (settings.managed) {
      const policy = await request("prepareDomains", { domains, pin: current.value });
      download(policy, "sitepin-dominios.json");
      status.textContent = "Archivo descargado. Usa Aplicar cambios en el administrador de SitePIN.";
      return;
    }
    if (newPin.value !== confirmPin.value) throw new Error("Los PIN nuevos deben coincidir.");
    await request("save", { domains, pin: current.value, newPin: newPin.value });
    newPin.value = "";
    confirmPin.value = "";
    await refresh();
    status.textContent = "Cambios guardados.";
  });
});

exportButton.addEventListener("click", () => void submit(async () => {
  const policy = await request("export", { pin: current.value });
  download(policy, "sitepin-policy.json");
  status.textContent = "Política descargada.";
}));

relock.addEventListener("click", () => void submit(async () => {
  await request("relock");
  status.textContent = "Las pestañas protegidas volvieron a bloquearse.";
}));

refresh().catch(error => { status.textContent = error.message; });
