// One file for the Cloudflare editor. Usage: node bundle.mjs <commit sha> <plink id or "none"> > worker.bundle.js
import fs from "node:fs";
const [sha, plink] = process.argv.slice(2), rd = f => fs.readFileSync(new URL(f, import.meta.url), "utf8");
if (!/^[0-9a-f]{40}$/.test(sha)) throw "need a full commit sha";
process.stdout.write(rd("./check.js").replace(/^export /gm, "") + rd("./worker.js").replace(/^import .*\n/m, "").replace(/^export async/m, "async").replace("__COMMIT__", sha).replace("__PLINK__", plink));
