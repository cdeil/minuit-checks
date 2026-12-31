// Run with the Playwright setup in README.md.
const assert = require('node:assert/strict')
const pw = require('playwright-core')
const base = process.env.BASE || 'http://127.0.0.1:8000/'
const type = process.argv[2] || 'chromium'

async function verify(page, width) {
  const events = []
  page.setDefaultTimeout(10000)
  page.on('pageerror', (e) => events.push(e.message))
  page.on('response', (r) => {
    if (r.status() >= 400 && r.url().startsWith(base)) events.push(r.url())
  })
  const get = (id) => page.locator('#' + id)
  const open = async (url) => {
    await page.goto(new URL(url, base).href)
    await get('explorer').waitFor({ state: 'visible' })
  }
  const layout = async () => {
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false, page.url())
    assert.equal(
      await page.evaluate(() =>
        [...document.querySelectorAll('header a, .filters label')].some(
          (a) => a.getBoundingClientRect().right > innerWidth + 1,
        ),
      ),
      false,
    )
  }
  await open('fit-cases/')
  await layout()
  assert.equal(await get('score').innerText(), '376 / 449 passed')
  assert.equal(await page.locator('#comparison tr').count(), 15)
  assert.equal(await page.locator('#cases tr').count(), 449)
  await page.locator('#legend .loss').click()
  assert.equal(await get('amount').innerText(), '6 cases')
  await get('suite').selectOption('holdout')
  assert.equal(await get('amount').innerText(), '1 case')
  assert.equal(await get('name').innerText(), 'holdout/oscillation/32/zero')
  await page.locator('[data-example="oscillation"]').click()
  assert.equal(await get('budget').inputValue(), '300')
  assert.equal(await get('score').innerText(), '0 / 1 passed')
  await page.locator('#repeat summary').click()
  assert.match(await get('command').innerText(), /structured\.py --suite holdout .*32\/zero.*--budgets 300/)
  await page.locator('button[data-policy="derivative"]').click()
  assert.equal(await get('score').innerText(), '1 / 1 passed')
  await layout()
  await page.locator('[data-example="edge"]').click()
  assert.match(await get('finding').innerText(), /22 calls used coordinates outside/)
  await get('outcome').selectOption('outside')
  assert.equal(await get('amount').innerText(), '1 case')
  assert.match(await get('source').getAttribute('href'), /bounded\/fixtures.py$/)
  await layout()
  await page.locator('[data-example="trig"]').click()
  assert.equal(await get('name').innerText(), 'classic/trigonometric/3/10x')
  assert.equal(await get('score').innerText(), '0 / 1 passed')
  await page.locator('button[data-policy="paired"]').click()
  assert.equal(await get('score').innerText(), '1 / 1 passed')
  assert.match(await get('command').innerText(), /generalization\/paired\.py --suite classic/)
  assert.match(await get('source').getAttribute('href'), /classic\/fixtures.py$/)
  assert.match(await get('script').getAttribute('href'), /generalization\/paired.py$/)
  await layout()
  await page.locator('[data-example="nist"]').click()
  assert.equal(await page.locator('#cases tr').count(), 54)
  await page.locator('#cases tr button').nth(3).click()
  const name = await get('name').innerText()
  assert.equal(new URL(page.url()).searchParams.get('case'), name)
  await page.reload()
  await get('explorer').waitFor({ state: 'visible' })
  assert.equal(await get('name').innerText(), name)
  await get('search').fill('zzzz')
  assert.equal(await get('detail').isHidden(), true)
  assert.equal(await get('empty').isVisible(), true)
  await get('reset').click()
  await get('dimension').selectOption('100')
  assert.ok((await page.locator('#cases tr').count()) > 0)
  await layout()
  await open('fit-cases/?policy=missing&budget=666&case=unknown')
  assert.equal(await get('policy').inputValue(), 'structured')
  assert.equal(await get('budget').inputValue(), '10000')
  assert.deepEqual(events, [])
  console.log(type, width, 'ok')
}
;(async () => {
  const browser = await pw[type].launch()
  try {
    for (const width of [1280, 768, 375, 320]) {
      const page = await browser.newPage({ viewport: { width, height: 820 } })
      await verify(page, width)
      await page.close()
    }
  } finally {
    await browser.close()
  }
})().catch((err) => {
  console.error(err)
  process.exitCode = 1
})
