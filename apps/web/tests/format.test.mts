import { test } from "node:test"
import assert from "node:assert/strict"
import { pct, result, label, describeScenario } from "../lib/format.ts"

test("distinguishes no measurements and zero success", () => {
  assert.equal(pct(null), "—")
  assert.equal(pct(0), "0%")
  assert.equal(pct(0.75), "75%")
})
test("displays fees, loyalty and escalation", () => {
  assert.equal(result('{"decision":"quote","fee":30,"hour":14}'), "Fino alle 14 · 30 €")
  assert.equal(result('{"decision":"quote","fee":0,"hour":14}'), "Fino alle 14 · 0 €")
  assert.match(result('{"decision":"escalate"}'), /operatore/)
})
test("shows approved and pending as separate states", () => {
  assert.notEqual(label("pending_approval"), label("approved"))
})
test("labels operational scenarios without inventing time constraints", () => {
  assert.equal(describeScenario({ source: "boundary", hour: 14 }, true), "Ora limite · ore 14")
  assert.equal(describeScenario({ source: "boundary", hour: 14, loyal: true }, false), "Ospite fidelizzato")
})
test("shows the evaluated phrase and its negative control", () => {
  const name = describeScenario({ source: "negation", prompt: "Non procedere con biancheria" }, false)
  assert.equal(name, "Richiesta negata · “Non procedere con biancheria”")
})
