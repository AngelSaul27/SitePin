import {
  blockingRules, checkPin, createVerifier, lockout, matchingDomain,
  normalizeDomains, tabPermission, validVerifier
} from "./protection.mjs";

const gate = chrome.runtime.getURL("locked.html");
const options = chrome.runtime.getURL("options.html");
const rules = chrome.declarativeNetRequest;
let pending = Promise.resolve();

function serialize(operation) {
  const result = pending.then(operation);
  pending = result.catch(() => {});
  return result;
}

function run(operation) {
  serialize(operation).catch(error => console.error("Bloqueo web", error.message));
}

async function configuration() {
  const policy = await chrome.storage.managed.get(["Domains", "PinVerifier"]).catch(error => {
    if (error.message === "Managed storage manifest not found.") return {};
    throw error;
  });

  if (policy.Domains !== undefined || policy.PinVerifier !== undefined) {
    return {
      managed: true,
      domains: normalizeDomains(policy.Domains ?? []),
      verifier: validVerifier(policy.PinVerifier) ? policy.PinVerifier : null
    };
  }
  const { settings } = await chrome.storage.local.get("settings");
  if (!settings && (await rules.getDynamicRules()).length) {
    throw new Error("Falta la configuración del bloqueo. Contacta a quien administra Chrome.");
  }
  return { domains: [], ...settings, managed: false };
}

async function verify(pin, verifier) {
  if (!verifier) throw new Error("Falta el PIN administrado.");
  const { attempts } = await chrome.storage.local.get("attempts");
  const now = Date.now();
  if (attempts?.until > now) {
    const seconds = Math.ceil((attempts.until - now) / 1000);
    throw new Error("Intenta de nuevo en " + seconds + " s.");
  }
  if (await checkPin(pin, verifier)) {
    await chrome.storage.local.remove("attempts");
    return;
  }
  const count = (attempts?.count ?? 0) + 1;
  const until = lockout(count, now);
  await chrome.storage.local.set({ attempts: { count, until } });
  throw new Error(until ? "Demasiados intentos. El PIN está bloqueado temporalmente." : "PIN incorrecto.");
}

async function replaceRules(domains) {
  const existing = await rules.getDynamicRules();
  await rules.updateDynamicRules({
    removeRuleIds: existing.map(rule => rule.id),
    addRules: blockingRules(domains, gate)
  });
}

async function revokePermissions() {
  const permissions = await rules.getSessionRules();
  await rules.updateSessionRules({ removeRuleIds: permissions.map(rule => rule.id) });
}

async function guardTab(tab, domains, permissions) {
  if (!matchingDomain(tab.url, domains)) return;
  if (permissions.some(rule => rule.id === tab.id &&
      new RegExp(rule.condition.regexFilter, "i").test(tab.url))) return;
  const current = await chrome.tabs.get(tab.id).catch(() => null);
  if (current?.url === tab.url && !current.pendingUrl) {
    await chrome.tabs.update(tab.id, { url: gate + "#" + tab.url });
  }
}

async function guardOpenTabs(domains) {
  const tabs = await chrome.tabs.query({ url: ["http://*/*", "https://*/*"] });
  await Promise.all(tabs.map(tab => guardTab(tab, domains, [])));
}

async function synchronize() {
  await revokePermissions();
  const { domains } = await configuration();
  await replaceRules(domains);
  await guardOpenTabs(domains);
}

function authorizeSender(sender, page) {
  return sender.id === chrome.runtime.id && sender.frameId === 0 &&
    sender.url?.split("#")[0] === page;
}

async function handle(message, sender) {
  const config = await configuration();
  const { domains, verifier, managed } = config;

  if (authorizeSender(sender, gate)) {
    const target = sender.url.slice(gate.length + 1);
    const domain = matchingDomain(target, domains);
    if (!domain || !sender.tab?.id) throw new Error("Este sitio ya no tiene un bloqueo activo.");
    if (message.type === "identify") return { domain: domain.replace(/^=/, ""), hasPin: Boolean(verifier) };
    if (message.type !== "unlock") throw new Error("Acción inválida.");

    await verify(message.pin, verifier);
    const { id } = sender.tab;
    const tab = await chrome.tabs.get(id);
    if (tab.url !== sender.url || tab.pendingUrl) throw new Error("La pestaña cambió durante la verificación.");
    await rules.updateSessionRules({ removeRuleIds: [id], addRules: [tabPermission(domain, id)] });
    try {
      await chrome.tabs.update(id, { url: target });
    } catch (error) {
      await rules.updateSessionRules({ removeRuleIds: [id] });
      throw error;
    }
    return {};
  }

  if (!authorizeSender(sender, options)) throw new Error("Acción inválida.");
  switch (message.type) {
    case "settings":
      return { domains, managed, hasPin: Boolean(verifier) };
    case "relock":
      await revokePermissions();
      await guardOpenTabs(domains);
      return {};
    case "save": {
      if (managed) throw new Error("La política de Chrome administra estos ajustes.");
      if (verifier) await verify(message.pin, verifier);
      const updatedDomains = normalizeDomains(message.domains);
      const updatedVerifier = message.newPin ? await createVerifier(message.newPin) : verifier;
      if (!updatedVerifier) throw new Error("Crea un PIN para activar el bloqueo.");
      await revokePermissions();
      await replaceRules(updatedDomains);
      try {
        await chrome.storage.local.set({ settings: { domains: updatedDomains, verifier: updatedVerifier } });
      } catch (error) {
        await replaceRules(domains);
        throw error;
      }
      await guardOpenTabs(updatedDomains);
      return {};
    }
    case "prepareDomains":
      if (!managed) throw new Error("La política administrada no está activa.");
      await verify(message.pin, verifier);
      return { Domains: normalizeDomains(message.domains) };
    case "export":
      if (managed || !domains.length) throw new Error("Agrega y guarda al menos un dominio.");
      await verify(message.pin, verifier);
      return { Domains: domains, PinVerifier: verifier };
    default:
      throw new Error("Acción inválida.");
  }
}

chrome.runtime.onMessage.addListener((message, sender, respond) => {
  if (!message || (!authorizeSender(sender, gate) && !authorizeSender(sender, options))) return;
  serialize(() => handle(message, sender)).then(
    data => respond({ data }),
    error => respond({ error: error.message })
  );
  return true;
});

chrome.runtime.onInstalled.addListener(() => run(synchronize));
chrome.runtime.onStartup.addListener(() => run(synchronize));
chrome.storage.onChanged.addListener((_changes, area) => {
  if (area === "managed") run(synchronize);
});
chrome.action.onClicked.addListener(() => chrome.runtime.openOptionsPage());
chrome.tabs.onRemoved.addListener(id => run(() => rules.updateSessionRules({ removeRuleIds: [id] })));
chrome.tabs.onReplaced.addListener((addedId, removedId) => run(async () => {
  await rules.updateSessionRules({ removeRuleIds: [removedId] });
  const { domains } = await configuration();
  const tab = await chrome.tabs.get(addedId).catch(() => null);
  if (tab) await guardTab(tab, domains, []);
}));

function guardNavigation({ tabId, frameId }) {
  if (frameId !== 0) return;
  run(async () => {
    const tab = await chrome.tabs.get(tabId).catch(() => null);
    if (!tab) return;
    const [{ domains }, permissions] = await Promise.all([
      configuration(), rules.getSessionRules({ ruleIds: [tabId] })
    ]);
    await guardTab(tab, domains, permissions);
  });
}

const webNavigation = { url: [{ schemes: ["http", "https"] }] };
chrome.webNavigation.onCommitted.addListener(guardNavigation, webNavigation);
chrome.webNavigation.onCompleted.addListener(guardNavigation, webNavigation);
