export const actors = ["Alice", "Mallory", "Bob"];
export const method = "Diffie-Hellman (DH-2048)";
export const signature = "Ed25519 digital signature";
export const modes = {
  S1: "Key exchange (normal, safe)",
  S3: "Man-in-the-middle attack (no authentication)",
  S5: "Key exchange with authentication (attack is caught and blocked)",
};
export const sample = {
  scenario: "S3",
  method: "DH-2048",
  attack: true,
  authenticated: false,
  alice: "Alice",
  bob: "Bob",
  message: "Meet at the library at 4 pm.",
  replacement: "Meet at the library at 6 pm.",
};
export function preset(p, s) {
  return {
    ...p,
    scenario: s,
    method: "DH-2048",
    attack: ["S3", "S5"].includes(s),
    authenticated: s === "S5",
  };
}
export function label(r, a) {
  return a === "Alice" ? r.alice : a === "Bob" ? r.bob : a;
}
export async function api(path, body) {
  const res = await fetch(
    "/api/" + path,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : {},
  );
  const data = await res.json();
  if (!res.ok)
    throw Error(data.error?.message || "Request failed. Check your inputs.");
  return data;
}
