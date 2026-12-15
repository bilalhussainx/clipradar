// Step 3: narration per scene + word timings for captions.
// Providers: "deepgram" (Aura-2 TTS, needs DEEPGRAM_API_KEY), "piper" (free, offline, needs `pip install piper-tts`
// and a voice .onnx in PIPER_MODEL), "none" (silent; scene length from reading speed).
import { execFileSync } from "node:child_process";
import fs from "node:fs";

const DG = "https://api.deepgram.com/v1";

export function wavSeconds(file) {
  const b = fs.readFileSync(file);
  if (b.toString("ascii", 0, 4) !== "RIFF") throw new Error(`${file} is not a WAV file`);
  const byteRate = b.readUInt32LE(28);
  let off = 12;
  while (off + 8 <= b.length) {
    const id = b.toString("ascii", off, off + 4);
    let size = b.readUInt32LE(off + 4);
    if (id === "data") {
      if (size === 0 || size === 0xffffffff || off + 8 + size > b.length) size = b.length - off - 8; // streamed WAVs
      return size / byteRate;
    }
    off += 8 + size + (size % 2);
  }
  throw new Error(`${file}: no data chunk`);
}

async function deepgramSpeak(text, out, voiceModel) {
  const r = await fetch(`${DG}/speak?model=${encodeURIComponent(voiceModel)}&encoding=linear16&container=wav&sample_rate=24000`, {
    method: "POST",
    headers: { Authorization: `Token ${process.env.DEEPGRAM_API_KEY}`, "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  if (!r.ok) throw new Error(`Deepgram TTS ${r.status}: ${(await r.text()).slice(0, 300)}`);
  fs.writeFileSync(out, Buffer.from(await r.arrayBuffer()));
}

function piperSpeak(text, out, { model = process.env.PIPER_MODEL, lengthScale = 0.92 } = {}) {
  if (!model) throw new Error("Set PIPER_MODEL to a piper voice .onnx file (see README).");
  const py = process.env.PYTHON || (process.platform === "win32" ? "python" : "python3");
  execFileSync(py, ["-m", "piper", "-m", model, "-f", out, "--length-scale", String(lengthScale), "--sentence-silence", "0.12"], { input: text, stdio: ["pipe", "ignore", "pipe"] });
}

async function deepgramWords(file) {
  const r = await fetch(`${DG}/listen?model=nova-3&punctuate=true`, {
    method: "POST",
    headers: { Authorization: `Token ${process.env.DEEPGRAM_API_KEY}`, "Content-Type": "audio/wav" },
    body: fs.readFileSync(file),
  });
  if (!r.ok) return null;
  const j = await r.json();
  const words = j?.results?.channels?.[0]?.alternatives?.[0]?.words;
  return words?.length ? words.map((w) => ({ w: w.punctuated_word || w.word, start: w.start, end: w.end })) : null;
}

// Fallback timings: spread the script's own words over the audio by character length.
export function estimateWords(text, seconds, lead = 0.05) {
  const words = text.split(/\s+/).filter(Boolean);
  const weights = words.map((w) => w.length + 2 + (/[.,;:!?]$/.test(w) ? 4 : 0));
  const total = weights.reduce((a, b) => a + b, 0) || 1;
  const span = Math.max(0.1, seconds - lead - 0.1);
  let t = lead;
  return words.map((w, i) => {
    const d = (weights[i] / total) * span;
    const item = { w, start: t, end: t + d * 0.92 };
    t += d;
    return item;
  });
}

// Spoken words keep the script's spelling (Deepgram may write "79,000" as "seventy nine thousand"):
// if counts match, take the script's words with Deepgram's times.
function alignToScript(text, timed) {
  const words = text.split(/\s+/).filter(Boolean);
  if (!timed || timed.length !== words.length) return timed;
  return timed.map((t, i) => ({ ...t, w: words[i] }));
}

export async function voiceScene(text, outWav, { provider, voiceModel }) {
  if (provider === "none") {
    const seconds = Math.max(1.6, text.split(/\s+/).length / 2.7);
    return { audio: null, seconds, words: estimateWords(text, seconds) };
  }
  if (provider === "deepgram") await deepgramSpeak(text, outWav, voiceModel);
  else if (provider === "piper") piperSpeak(text, outWav);
  else throw new Error(`Unknown voice provider ${provider}`);
  const seconds = wavSeconds(outWav);
  let words = null;
  if (process.env.DEEPGRAM_API_KEY) words = alignToScript(text, await deepgramWords(outWav));
  return { audio: outWav, seconds, words: words || estimateWords(text, seconds) };
}

export function pickProvider(requested) {
  if (requested && requested !== "auto") return requested;
  if (process.env.DEEPGRAM_API_KEY) return "deepgram";
  if (process.env.PIPER_MODEL) return "piper";
  return "none";
}
