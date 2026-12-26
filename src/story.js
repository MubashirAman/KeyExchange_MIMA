import { label, method, signature } from "./lib";

const A = "Alice",
  B = "Bob",
  M = "Mallory";
export const verdict = {
  secure: "Both have the same secret key, the chat is private.",
  compromised: "Keys are different, Mallory is in the middle.",
  blocked: "Attack stopped by the signature check.",
};

export function story(r) {
  const a = r.alice,
    b = r.bob,
    d = r.delivery;
  const hidden = "Message text is only available during a live run.";
  const keys = {},
    received = {};
  let scrambled;
  return r.steps.map((s) => {
    const who = s.actor,
      name = label(r, who),
      peer = who === A ? B : A,
      other = label(r, peer);
    const lines = [];
    function line(role, action, value) {
      lines.push({ role, text: label(r, role) + " " + action, value });
    }
    function step(title, description, packet) {
      return { title, description, packet, lines };
    }
    switch (s.action) {
      case "setup":
        line(
          A,
          `starts the conversation and agrees on the method with ${b}.`,
          method,
        );
        return step(
          `${a} starts the conversation`,
          `${a} and ${b} agree on how to make a secret key together.`,
        );
      case "trust":
        for (const role of [A, B])
          line(role, "gets ready to check signatures.", signature);
        return step(
          "Both prepare to check signatures",
          "Each person already has a trusted way to check the other person’s signature.",
        );
      case "generate":
        keys[who] = s.data["Public key"];
        line(
          who,
          "creates a temporary private key.",
          `hidden, only ${name} knows it.`,
        );
        line(who, "creates a public key.", keys[who]);
        return step(
          `${name} creates two keys`,
          "The private key stays hidden. The public key is safe to send.",
        );
      case "send":
        received[peer] = keys[who];
        line(
          who,
          `sends the public key to ${other} over the network.`,
          keys[who],
        );
        return step(
          `${name} sends a public key`,
          `The key is on its way to ${other}.`,
          "Public key",
        );
      case "swap": {
        const source = s.to === A ? B : A,
          target = label(r, s.to),
          sender = label(r, source);
        received[s.to] = s.data["Replacement public"];
        line(M, `catches the public key from ${sender}.`, keys[source]);
        line(
          M,
          `creates a fake public key and sends it to ${target}.`,
          received[s.to],
        );
        line(
          s.to,
          r.authenticated
            ? `receives a key that appears to come from ${sender}.`
            : `thinks this key is from ${sender}, but it is Mallory’s.`,
          received[s.to],
        );
        return step(
          "Mallory swaps a public key",
          `Mallory keeps the key from ${sender} and sends her own to ${target}.`,
          "Fake public key",
        );
      }
      case "sign":
        line(
          who,
          `signs the public keys and sends the signature to ${other}.`,
          s.data.Signature,
        );
        return step(
          `${name} signs the keys`,
          `The signature shows which keys ${name} saw. ${other} can check whether they changed.`,
          "Digital signature",
        );
      case "verify": {
        const good = s.status === "success";
        line(
          who,
          `checks the signature from ${other}.`,
          good ? "Genuine signature" : "FAKE key · Signature does not match",
        );
        if (!good)
          line(who, "refuses the key. The chat stops and the attack fails.");
        return step(
          `${name} checks the signature`,
          good
            ? "The signed keys match."
            : "Mallory changed a key. The signature no longer matches, so the message stays unsent.",
        );
      }
      case "unsigned":
        for (const role of [A, B])
          line(
            role,
            "receives the public key and accepts it without checking who sent it.",
            received[role],
          );
        return step(
          "Both skip the identity check",
          "Neither person checks who sent the keys. A fake key could pass unnoticed.",
        );
      case "derive":
        line(who, "makes a secret key.", "Key ID · " + s.data["Key ID"]);
        return step(
          `${name} makes a secret key`,
          "The received public key and the private key work together to make it. Only its Key ID is shown.",
        );
      case "match":
        for (const role of [A, B]) {
          const id = s.keys[role].Session;
          if (r.attack)
            line(
              M,
              `shares a separate secret key with ${label(r, role)}.`,
              "Key ID · " + id,
            );
          else
            line(
              role,
              "has the same secret key as the other person.",
              "Key ID · " + id,
            );
        }
        return step(
          r.attack ? "Mallory has both keys" : "The keys match",
          verdict[r.status],
        );
      case "encrypt":
        scrambled = s.data.Ciphertext;
        line(A, "writes the message before encryption.", d?.sent ?? hidden);
        line(
          A,
          "encrypts it. This is the scrambled message after encryption.",
          scrambled,
        );
        line(
          A,
          "sends it over the network.",
          `${a} → Network → ${r.attack ? "Mallory → " : ""}${b}\n${scrambled}`,
        );
        return step(
          `${a} locks and sends the message`,
          "The secret key scrambles the words before they travel over the network.",
          "Scrambled message",
        );
      case "read":
        line(M, "catches the scrambled message.", scrambled);
        line(M, "decrypts it with her key and reads it.", d?.read ?? hidden);
        return step(
          "Mallory reads the message",
          `Mallory unlocks it with the key she shares with ${a}.`,
        );
      case "relay":
        scrambled = s.data.Ciphertext;
        line(
          M,
          !d
            ? "prepares the text to forward."
            : d.received === d.read
              ? "keeps the original words."
              : "changes the message.",
          d?.received ?? hidden,
        );
        line(M, `encrypts it again and sends it to ${b}.`, scrambled);
        return step(
          "Mallory sends a new scrambled message",
          `Mallory locks the text with the key she shares with ${b}.`,
          "Scrambled message",
        );
      case "receive":
        line(B, "receives the scrambled message.", scrambled);
        line(B, "decrypts it and reads the message.", d?.received ?? hidden);
        return step(
          `${b} unlocks the message`,
          r.attack
            ? `${b} reads what Mallory sent.`
            : `${b} reads the words ${a} wrote.`,
        );
      case "result":
        line(
          B,
          r.authenticated
            ? "stops the chat before any message is sent."
            : r.attack
              ? "received a message through Mallory."
              : `received the original message from ${a}.`,
          r.authenticated ? "Attack blocked" : (d?.received ?? hidden),
        );
        return step("Final result", verdict[r.status]);
    }
  });
}
