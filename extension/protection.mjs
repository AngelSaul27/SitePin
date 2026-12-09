const iterations = 600_000;
const scheme = "https?";
const separator = "(?::[0-9]+)?(?:[/?#]|$)";
const resourceTypes = [
  "main_frame", "sub_frame", "stylesheet", "script", "image", "font", "object",
  "xmlhttprequest", "ping", "csp_report", "media", "websocket", "webtransport",
  "webbundle", "other"
];

export function validPin(pin) {
  return typeof pin === "string" && /^[0-9]{8,20}$/.test(pin);
}

function normalizeDomain(value) {
  const input = value.trim();
  if (!input || /[\s/:@?#*\\%]/u.test(input)) throw new Error("Escribe solo nombres de dominio.");
  const host = new URL("https://" + input).hostname.replace(/\.$/, "");
  const label = /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/;
  if (host.length > 253 || !host.includes(".") || !host.split(".").every(part => label.test(part)) ||
      /^(?:\d+\.){3}\d+$/.test(host)) {
    throw new Error("Dominio inválido. Usa un nombre como ejemplo.com.");
  }
  return host;
}

export function normalizeDomains(entries) {
  if (!Array.isArray(entries) || entries.length > 64 || entries.some(entry => typeof entry !== "string")) {
    throw new Error("Usa hasta 64 dominios.");
  }
  return [...new Set(entries.map(entry => {
    const value = entry.trim();
    return value.startsWith("=") ? "=" + normalizeDomain(value.slice(1)) : normalizeDomain(value);
  }))].sort();
}

export function matchingDomain(href, domains) {
  try {
    const url = new URL(href);
    if (!["https:", "http:"].includes(url.protocol) || url.username || url.password) return;
    const host = url.hostname.replace(/\.$/, "");
    if (domains.includes("=" + host)) return "=" + host;
    let closest;
    for (const domain of domains) {
      if ((host === domain || host.endsWith("." + domain)) && (!closest || domain.length > closest.length)) {
        closest = domain;
      }
    }
    return closest;
  } catch {
    return;
  }
}

function pattern(domain, protocols = scheme) {
  const exact = domain.startsWith("=");
  const host = (exact ? domain.slice(1) : domain).replaceAll(".", "\\.");
  const subdomains = exact ? "" : "(?:[^./:@?#]+\\.)*";
  return "^" + protocols + "://(?:[^/?#]*@)?" + subdomains + host + "\\.?" + separator;
}

export function blockingRules(domains, gate) {
  return domains.flatMap((domain, index) => [
    {
      id: index * 2 + 1,
      priority: 1,
      action: { type: "redirect", redirect: { regexSubstitution: gate + "#\\1" } },
      condition: { regexFilter: "(" + pattern(domain) + ".*)", resourceTypes: ["main_frame"] }
    },
    {
      id: index * 2 + 2,
      priority: 1,
      action: { type: "block" },
      condition: { regexFilter: pattern(domain, "(?:https?|wss?)"), excludedResourceTypes: ["main_frame"] }
    }
  ]);
}

export function tabPermission(domain, tabId) {
  return {
    id: tabId,
    priority: 2,
    action: { type: "allow" },
    condition: { regexFilter: pattern(domain, "(?:https?|wss?)"), tabIds: [tabId], resourceTypes }
  };
}

function hex(bytes) {
  return Array.from(bytes, byte => byte.toString(16).padStart(2, "0")).join("");
}

async function digest(pin, salt) {
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(pin), "PBKDF2", false, ["deriveBits"]);
  const bytes = Uint8Array.from(salt.match(/../g), byte => parseInt(byte, 16));
  return hex(new Uint8Array(await crypto.subtle.deriveBits(
    { name: "PBKDF2", hash: "SHA-256", iterations, salt: bytes }, key, 256
  )));
}

export function validVerifier(value) {
  return typeof value === "string" && /^[0-9a-f]{32}:[0-9a-f]{64}$/.test(value);
}

export async function createVerifier(pin) {
  if (!validPin(pin)) throw new Error("El PIN debe tener entre 8 y 20 dígitos.");
  const salt = hex(crypto.getRandomValues(new Uint8Array(16)));
  return salt + ":" + await digest(pin, salt);
}

export async function checkPin(pin, verifier) {
  if (!validPin(pin) || !validVerifier(verifier)) return false;
  const [salt, expected] = verifier.split(":");
  const actual = await digest(pin, salt);
  let difference = 0;
  for (let index = 0; index < expected.length; index++) {
    difference |= expected.charCodeAt(index) ^ actual.charCodeAt(index);
  }
  return difference === 0;
}

export function lockout(failures, now) {
  const minutes = failures < 5 ? 0 : Math.min(15, 2 ** (failures - 5));
  return minutes ? now + minutes * 60_000 : 0;
}
