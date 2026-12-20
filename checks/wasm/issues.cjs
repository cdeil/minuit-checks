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
  async function checkTarget() {
    await page.waitForFunction(() => {
      const top = document.querySelector(':target').getBoundingClientRect().top
      return top >= document.querySelector('header').getBoundingClientRect().bottom && top < innerHeight
    })
  }
  const topics = page.locator('.topics a[href^="#"]')
  const headings = await page.locator('h2 .permalink').allTextContents()
  assert.deepEqual([...(await topics.allTextContents()), 'Merged fixes'], headings)
  for (const link of await topics.all()) {
    const id = await link.getAttribute('href')
    const heading = page.locator(id + ' h2 a')
    assert.equal(await heading.getAttribute('href'), id)
    await link.click()
    assert.equal(new URL(page.url()).hash, id)
    await checkTarget()
    await page.locator(id + ' .back').click()
    assert.equal(new URL(page.url()).hash, '#topics')
  }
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
  await checkTarget()
  assert.equal(await page.locator('#hesse h2').innerText(), 'HESSE probes')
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
  await page.goto(new URL('limits/#compare', base).href)
  await page.reload()
  await page.locator('#hrows button').first().waitFor()
  await page.locator('#stress-rows tr').first().waitFor()
  await checkTarget()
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
