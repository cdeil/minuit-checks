// SPDX-License-Identifier: Apache-2.0
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { readFileSync } from "node:fs";
import { minimize } from "../../../docs/wasm/basin.js";

globalThis.fetch = async (url) => new Response(await readFile(url), {
  headers: { "Content-Type": "application/wasm" },
});
const lines = readFileSync(0, "utf8").trim().split("\n");
assert.equal(lines.length, 5);
for (const line of lines) {
  const [start, upper, target, native] = JSON.parse(line);
  const { first, x, fval, calls, valid } = await minimize(start, upper, target);
  assert.deepEqual([first, x, fval, calls, +valid], native);
  assert.ok(valid);
  assert.equal(first, start);
  assert.equal(x, Math.min(upper, Math.max(0, target)));
  assert.equal(fval, (x - target) ** 2);
  console.log({ start, upper, target, first, x, fval, calls, valid });
}
