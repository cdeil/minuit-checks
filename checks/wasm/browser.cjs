// Start the static site first. This also downloads the optional Python packages.
const assert = require('node:assert/strict')
const playwright = require('playwright-core')
const base = process.env.BASE || 'http://127.0.0.1:8000/'

async function verify(page) {
  const exceptions = []
  page.on('pageerror', (error) => exceptions.push(error.message))
  page.setDefaultTimeout(90000)
  await page.goto(new URL('checks/', base).href)
  const verdict = page.locator('#verdict')
  for (const n of [15, 20]) {
    if (n === 20) await page.locator('#include').click()
    await verdict.filter({ hasText: 'of ' + n }).waitFor()
    assert.equal(await verdict.innerText(), n + ' of ' + n + ' checks match')
  }
  await page.goto(base)
  await page.getByText('Load Python & run').click()
  for (const method of ['migrad', 'simplex', 'hesse', 'minos']) {
    await page.locator('[data-method="' + method + '"]').click()
    await page.locator('#run-rows td.pass').nth(3).waitFor()
    for (const id of ['goofit', 'rust', 'fortran', 'iminuit']) {
      await page.locator('[data-engine="' + id + '"]').click()
      await page.locator('#frame').press('Home')
      assert.match(await page.locator('#counter').innerText(), /^Call 1 /)
    }
  }
  await page.goto(new URL('transforms/', base).href)
  for (const [i, outer] of [0, 0, 4, -2].entries()) {
    await page.locator('#cases button').nth(i).click()
    for (const [j, expected] of [2, outer].entries()) {
      await page.locator('#goals button').nth(j).click()
      await page.locator('#run-fit').click()
      const result = page.locator('#result').filter({ hasText: /calls|unavailable/ })
      await result.waitFor()
      const text = await result.innerText()
      assert.match(text, /^x = [^ ]+ · [1-9]\d* calls · valid$/)
      assert.ok(Math.abs(Number(text.split(' ')[2]) - expected) < 0.002, text)
    }
  }
  await page.goto(new URL('limits/#compare', base).href)
  await page.locator('#scipy').click()
  await page.locator('#scipy').waitFor({ state: 'hidden' })
  for (const [i, expected] of [1.5, 2, 0].entries()) {
    await page.locator('#examples button').nth(i).click()
    await page.waitForFunction(() => !document.querySelector('#fits').innerText.includes('Running…'))
    const rows = await page
      .locator('#fits tr')
      .evaluateAll((rows) => rows.map((r) => Array.from(r.cells, (c) => c.innerText)))
    assert.equal(rows.length, 9)
    for (const [name, first, x, miss, cost, calls, stop] of rows) {
      assert.ok(Number(calls) > 0, name)
      assert.ok(Number(cost) >= 0, name)
      if (i === 0)
        assert.equal(
          Number(first).toFixed(2),
          name.includes('Fortran') ? '953.63' : name.includes('MIGRAD') ? '953.67' : '1.50',
          name,
        )
      if (i === 1 && name === 'SciPy · TRF') {
        // SciPy 1.18.0 satisfies the cost-change test far from the minimum.
        assert.equal(stop, 'ftol')
        assert.equal(Number(x), 2e-10)
        assert.equal(Number(calls), 2)
      } else {
        const tolerance = name.includes('MIGRAD') ? 0.002 : 1e-8
        assert.ok(Math.abs(Number(x) - expected) < tolerance, name)
        assert.ok(Number(miss) < tolerance, name)
        assert.match(stop, /^(gtol|success)$/)
      }
    }
  }
  assert.deepEqual(exceptions, [])
}

async function main() {
  const engine = process.argv[2] || 'chromium'
  const browser = await playwright[engine].launch()
  try {
    await verify(await browser.newPage({ reducedMotion: 'reduce' }))
    console.log(engine, browser.version(), 'passed')
  } finally {
    await browser.close()
  }
}
main().catch((error) => {
  console.error(error)
  process.exitCode = 1
})
