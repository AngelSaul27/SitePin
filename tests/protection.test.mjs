import assert from "node:assert/strict";
import { test } from "node:test";
import {
  blockingRules, checkPin, createVerifier, lockout, matchingDomain,
  normalizeDomains, tabPermission
} from "../extension/protection.mjs";

test("normalizes domains and rejects URLs and wildcard input", () => {
  assert.deepEqual(normalizeDomains(["Example.COM.", "=MAIL.example.com", "café.mx"]), [
    "=mail.example.com", "example.com", "xn--caf-dma.mx"
  ]);
  for (const invalid of ["https://example.com", "*.example.com", "example.com/path", "intranet"]) {
    assert.throws(() => normalizeDomains([invalid]));
  }
});

test("exact rules protect a named host without its children, parent or siblings", () => {
  const domains = normalizeDomains(["=example.com", "=mail.example.com", "portal.example.com"]);
  const redirectRules = blockingRules(domains, "chrome-extension://test/locked.html")
    .filter(rule => rule.action.type === "redirect");
  const cases = [
    ["https://example.com/", "=example.com"],
    ["https://mail.example.com.:8443/", "=mail.example.com"],
    ["https://smtp.mail.example.com/", undefined],
    ["https://www.example.com/", undefined],
    ["https://files.portal.example.com/", "portal.example.com"]
  ];
  for (const [url, match] of cases) {
    assert.equal(matchingDomain(url, domains), match);
    assert.equal(redirectRules.some(rule => new RegExp(rule.condition.regexFilter).test(url)), Boolean(match));
  }
  const exactPermission = new RegExp(tabPermission("=mail.example.com", 42).condition.regexFilter);
  assert.equal(exactPermission.test("https://mail.example.com/"), true);
  assert.equal(exactPermission.test("https://smtp.mail.example.com/"), false);
});

test("overlapping rules prefer an exact host or the nearest subtree when unlocking", () => {
  const domains = normalizeDomains(["=mail.example.com", "example.com", "portal.example.com"]);
  assert.equal(matchingDomain("https://mail.example.com/", domains), "=mail.example.com");
  assert.equal(matchingDomain("https://files.portal.example.com/", domains), "portal.example.com");
  assert.equal(matchingDomain("https://blog.example.com/", domains), "example.com");
});

test("navigation rules agree with domain matching, including ports and trailing DNS dots", () => {
  const domains = ["example.com"];
  const [redirect, block] = blockingRules(domains, "chrome-extension://test/locked.html");
  const regex = new RegExp(redirect.condition.regexFilter, "i");
  for (const url of [
    "https://example.com/", "https://deep.mail.example.com.:8443/a?b=c",
    "https://example.com.evil.test/", "https://fakeexample.com/", "https://evil.test/example.com/"
  ]) {
    assert.equal(regex.test(url), Boolean(matchingDomain(url, domains)), url);
  }
  assert.deepEqual(block.condition.excludedResourceTypes, ["main_frame"]);
  const permission = tabPermission("example.com", 42);
  assert.deepEqual(permission.condition.tabIds, [42]);
  assert.ok(permission.condition.resourceTypes.includes("main_frame"));
  assert.ok(permission.priority > redirect.priority);
});

test("PIN verifiers are salted and lockout increases to a ceiling", async () => {
  const pin = "85027916";
  const first = await createVerifier(pin);
  const second = await createVerifier(pin);
  assert.notEqual(first, second);
  await assert.rejects(createVerifier("1234"));
  assert.equal(await checkPin(pin, first), true);
  assert.equal(await checkPin("85027917", first), false);
  assert.equal(lockout(4, 1000), 0);
  assert.equal(lockout(5, 1000), 61_000);
  assert.equal(lockout(6, 1000), 121_000);
  assert.equal(lockout(1000, 1000), 901_000);
});
