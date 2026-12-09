export async function request(type, payload = {}) {
  const reply = await chrome.runtime.sendMessage({ type, ...payload });
  if (!reply) throw new Error("Chrome no pudo comunicarse con la extensión.");
  if (reply.error) throw new Error(reply.error);
  return reply.data;
}
