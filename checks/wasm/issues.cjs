// Run against the local server with the same Playwright setup as browser.cjs.
const assert = require('node:assert/strict')
const playwright = require('playwright-core')
const base = process.env.BASE || 'http://127.0.0.1:8000/'
async function verify(page) {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  page.setDefaultTimeout(15000)
  await page.goto(new URL('issues/', base).href)
  await page.locator('#levels .cell').first().waitFor()
  const outside = () => page.locator('#levels tbody td:nth-child(2)').allTextContents()
  assert.deepEqual(await outside(), ['4 / 8', '0 / 8', '0 / 8'])
  await page.getByText('64 points', { exact: true }).click()
  assert.deepEqual(await outside(), ['60 / 64', '0 / 64', '24 / 64'])
  for (const [index, count] of [60, 0, 24].entries()) {
    await page.locator('#levels .cell').nth(index).click()
    assert.equal(await page.locator('#circle circle[fill="#ad4317"]').count(), count)
  }
  assert.match(await page.locator('#orbit-note').innerText(), /\+43\.86/)
  await page.locator('#samples').press('End')
  assert.match(await page.locator('#orbit-note').innerText(), /-48\.72/)
  await page.locator('a[href="../limits/#hesse"]').click()
  await page.locator('#hrows button').first().waitFor()
  for (const [i, mode] of [
    [4, 'folds back'],
    [3, 'straddle'],
    [0, 'straddle'],
    [5, 'folds back'],
  ]) {
    await page.locator('#hrows button').nth(i).click()
    assert.ok((await page.locator('#probe-note').innerText()).includes(mode))
    assert.equal(await page.locator('#probes circle').count(), 3)
  }
  await page.getByRole('link', { name: 'Issues', exact: true }).click()
  await page.locator('#levels .cell').first().waitFor()
  assert.equal(await page.evaluate(() => document.body.scrollWidth > innerWidth), false)
  assert.deepEqual(errors, [])
}
async function main() {
  const engine = process.argv[2] || 'chromium'
  const browser = await playwright[engine].launch()
  try {
    for (const width of [1280, 375]) {
      const page = await browser.newPage({ viewport: { width, height: 800 } })
      await verify(page)
      await page.close()
    }
    console.log(engine, browser.version(), 'passed')
  } finally {
    await browser.close()
  }
}
main().catch((e) => {
  console.error(e)
  process.exitCode = 1
})
