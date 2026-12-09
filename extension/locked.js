import { request } from "./ui.js";

const form = document.querySelector("form");
const pin = document.querySelector("#pin");
const status = document.querySelector("#status");
const submit = form.querySelector("button");

try {
  const { domain, hasPin } = await request("identify");
  const label = document.querySelector("#domain");
  label.textContent = domain;
  label.hidden = false;
  if (hasPin) {
    form.hidden = false;
    pin.focus();
  } else {
    status.textContent = "Falta configurar el PIN. Contacta a quien administra Chrome.";
  }
} catch (error) {
  status.textContent = error.message;
}

form.addEventListener("submit", async event => {
  event.preventDefault();
  submit.disabled = true;
  status.textContent = "";
  try {
    await request("unlock", { pin: pin.value });
  } catch (error) {
    status.textContent = error.message;
  } finally {
    pin.value = "";
    submit.disabled = false;
    pin.focus();
  }
});
