// Run via the same local server and browser setup as fit-cases.cjs.
const assert = require('node:assert/strict')
const pw = require('playwright-core')
const base = process.env.BASE || 'http://127.0.0.1:8000/'
const type = process.argv[2] || 'chromium'

async function verify(page, width) {
  const errors = []
  page.setDefaultTimeout(7500)
  page.on('pageerror', (e) => errors.push(e.message))
  page.on('response', (r) => {
    if (r.status() >= 400 && r.url().startsWith(base)) errors.push(r.url())
  })
  await page.goto(new URL('fit-cases/rounding.html', base).href)
  await page.locator('#lab').waitFor({ state: 'visible' })
  const text = (id) => page.locator('#' + id).innerText()
  const checkLayout = async () => {
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false)
    assert.equal(
      await page.evaluate(() =>
        [
          ...document.querySelectorAll('.probe button, .probe td, .interpretation td, .options button, .plots svg'),
        ].some((el) => el.getBoundingClientRect().right > innerWidth + 1),
      ),
      false,
    )
  }
  await checkLayout()
  assert.equal(await page.locator('#seen path').count(), 1)
  assert.equal(await page.locator('#exact path').count(), 2)
  assert.equal(await text('after-left'), '0.000')
  assert.equal(await text('after-right'), '0.000')
  assert.ok(Number(await text('before-left')) < Number(await text('before-right')))
  if (process.env.ROUND_SHOTS) {
    await page.screenshot({ path: process.env.ROUND_SHOTS + '/' + type + '-' + width + '.png', fullPage: true })
  }
  await page.locator('[data-offset="64.5"]').click()
  assert.equal(await page.locator('#seen path').count(), 2)
  assert.ok(Number(await text('after-left')) < Number(await text('after-right')))
  await page.locator('[data-pick="-1"]').click()
  assert.ok(Number(await text('after-left')) > Number(await text('after-right')))
  await page.locator('[data-pick="0"]').click()
  assert.equal(await text('before-left'), await text('before-right'))
  await page.locator('#x').press('End')
  assert.equal(await text('position'), '0.022500')
  await page.locator('[data-offset="0"]').click()
  assert.equal(await text('before-right'), await text('after-right'))
  await page.locator('[data-offset="8192.5"]').click()
  assert.equal(await text('after-left'), '976.563')
  await page.locator('[data-pick="1"]').click()
  assert.equal(await text('position'), '−0.021107')
  await checkLayout()
  assert.deepEqual(errors, [])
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
