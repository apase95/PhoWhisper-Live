"use strict";
document.getElementById("submit").onclick = async () => {
  const output = document.getElementById("result");
  const button = document.getElementById("submit");
  try {
    const url = new URL(document.getElementById("endpoint").value);
    if (url.protocol !== "https:") throw new Error("Use an HTTPS Function URL.");
    const file = document.getElementById("audio").files[0];
    if (!file || file.size > 3500000) throw new Error("Choose a WAV file under 3.5 MB.");
    button.disabled = true;
    output.textContent = "Transcribing…";
    const bytes = new Uint8Array(await file.arrayBuffer());
    let binary = "";
    for (const byte of bytes) binary += String.fromCharCode(byte);
    const response = await fetch(url, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({audio: btoa(binary)})});
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Request failed");
    output.textContent = result.text;
  } catch (error) {
    output.textContent = error.message;
  } finally {
    button.disabled = false;
  }
};
