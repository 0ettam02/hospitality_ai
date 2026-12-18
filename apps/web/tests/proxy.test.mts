import { test } from "node:test"
import assert from "node:assert/strict"

async function destination(origin: string) {
  const prior = process.env.API_INTERNAL
  process.env.API_INTERNAL = origin
  try {
    const { default: config } = await import("../next.config.mjs?test=" + encodeURIComponent(origin))
    const [rule] = await config.rewrites()
    return rule.destination
  } finally {
    if (prior === undefined) delete process.env.API_INTERNAL
    else process.env.API_INTERNAL = prior
  }
}

test("routes browser requests only to the same host or Compose API", async () => {
  for (const host of ["127.0.0.1", "localhost", "api"]) {
    assert.equal(await destination("http://" + host + ":8000"), "http://" + host + ":8000/api/v1/:path*")
  }
})

test("refuses an external backend or embedded credentials", async () => {
  for (const url of ["https://untrusted.example", "http://api.example", "http://user@localhost", "file:///tmp"]) {
    await assert.rejects(destination(url), /API_INTERNAL/)
  }
})
