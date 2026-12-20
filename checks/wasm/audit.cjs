// Run with the Playwright setup in README.md. Only uses static resources on the site.
const assert = require('node:assert/strict')
const playwright = require('playwright-core')
const base = process.env.BASE || 'http://127.0.0.1:8000/'
const paths = ['', 'transforms/', 'code/', 'architecture/', 'history/', 'checks/', 'issues/', 'reading/']
async function verify(page) {
  const errors = []
  page.setDefaultTimeout(15000)
  page.on('pageerror', (e) => errors.push(e.message))
  page.on('response', (r) => {
    if (r.status() >= 400 && r.url().startsWith(base)) errors.push(r.url())
  })
  const get = (selector) => page.locator(selector)
  const open = async (path) => {
    await page.goto(new URL(path, base).href)
    const nav = await get('header nav a').evaluateAll((nodes) => nodes.map((el) => el.href))
    assert.deepEqual(
      nav,
      paths.map((s) => new URL(s, base).href),
    )
    assert.equal(await get('header nav [aria-current]').count(), 1)
    assert.equal(await get('header nav a').nth(2).innerText(), 'Code')
  }
  async function checkLayout() {
    assert.equal(await page.evaluate(() => document.body.scrollWidth > innerWidth), false, page.url())
    assert.equal(
      await page.evaluate(() =>
        [...document.querySelectorAll('header a')].some(
          (a) => a.getBoundingClientRect().right > innerWidth + 1,
        ),
      ),
      false,
      'nav ' + page.url(),
    )
  }
  await open('transforms/')
  assert.deepEqual(await get('.stages .axis-name').allTextContents(), ['x', 'u', 'F', 'x', 'F', 'u'])
  assert.match(await get('#inverse').innerText(), /asin.*−0.524/)
  const cost = async () => Number((await get('#outcome').innerText()).slice(4))
  for (const [i, x] of [0, 0, 4, 0].entries()) {
    await get('#cases button').nth(i).click()
    await get('#goals button').first().click()
    assert.equal(await get('#x').innerText(), 'x = 1')
    assert.equal(await cost(), 1)
    assert.equal(await get('.stages svg circle').count(), 3)
    const edge = i === 3 ? '#move' : '#turn'
    await get(edge).click()
    assert.equal(await get('#x').innerText(), 'x = ' + x)
    assert.equal(await get('#internal').innerText(), 'dF/du = ' + (i === 3 ? '−4' : '0'))
    assert.equal(await cost(), 4)
    if (i !== 3) {
      await get('#move').click()
      assert.equal(await cost(), 3.61)
    }
    await get('#optimum').click()
    assert.equal(await cost(), 0)
    await get('#goals button').last().click()
    await get(edge).click()
    assert.equal(await cost(), 4)
    if (i !== 3) {
      await get('#move').click()
      assert.equal(await cost(), 4.41)
    }
    await get('#optimum').click()
    assert.equal(await cost(), i === 3 ? 0 : 4)
    await checkLayout()
  }
  await get('[data-test="1"]').click()
  assert.match(await get('#lesson').innerText(), /Staying/)
  await get('#goals button').first().click()
  assert.equal(await get('#x').innerText(), 'x = 0')
  assert.match(await get('#lesson').innerText(), /cost still falls/)
  await get('#goals button').last().click()
  assert.equal(await get('#x').innerText(), 'x = 0')
  assert.match(await get('#lesson').innerText(), /Staying/)
  await get('#swing').click()
  assert.equal(await get('#swing').innerText(), 'Pause')
  await get('#turn').click()
  assert.equal(await get('#swing').innerText(), 'Play')
  assert.equal(await get('#naive').innerText(), '0')
  assert.equal(Number(await get('#stable').innerText()), 5e-19)
  await get('#tiny').press('End')
  assert.ok(Number(await get('#naive').innerText()) > 0)
  await open('transforms/precision.html')
  await get('#results tr').first().waitFor()
  assert.deepEqual(await get('#wasm td').allTextContents(), ['Wasm · live', '24', '53', '113'])
  const converted = async () => (await get('#results td:nth-child(2)').allTextContents()).map(Number)
  assert.deepEqual(await converted(), [0, 1.000000005e-18, 1e-18, 1.000000005e-18])
  for (const [i, type] of ['float', 'double', 'long double'].entries()) {
    await get('#type').selectOption({ label: type })
    await get('#range button').first().click()
    const result = await converted()
    assert.equal(result[0] === 0, i < 2)
    assert.ok(Math.abs(result[2] / 1e-18 - 1) < 1e-6)
    assert.equal(result[3], 1.000000005e-18)
    await get('#range button').last().click()
    assert.equal((await converted()).length, 3)
    assert.equal((await converted())[2], 1e-18)
    await checkLayout()
  }
  await get('#power').press('Home')
  await get('#range button').first().click()
  assert.equal((await converted())[0], 0)
  assert.equal((await converted())[2], 1e-36)
  await checkLayout()
  await open('transforms/maps.html')
  await get('#engine tr').first().waitFor()
  assert.deepEqual(await get('#engine tr:last-child td').allTextContents(), ['Outer 1% · double', '542', '542', '542'])
  assert.equal(await get('#maps tr').count(), 7)
  assert.equal(await get('#direct tr').count(), 5)
  assert.match(await get('#counts').innerText(), /466 \/ 474 \/ 474/)
  for (const n of [0, 1]) {
    await get('#limits button').nth(n).click()
    for (let i = 0; i < 4; i++) {
      const curve = get('#options button').nth(i)
      await curve.click()
      assert.equal(await curve.getAttribute('aria-pressed'), 'true')
      assert.equal(await get('#mapplot polyline').count(), 4)
      assert.doesNotMatch(await get('#mapplot').innerHTML(), /NaN|undefined|Infinity/)
      assert.ok((await get('#formula').innerText()).includes(await curve.locator('b').innerText()))
      await checkLayout()
    }
  }
  for (const [platform, gradient, expected] of [
    ['Mac', 'Analytic gradient', '446'],
    ['Mac', 'Numerical gradient', '426'],
    ['Linux', 'Analytic gradient', '534'],
    ['Linux', 'Numerical gradient', '470'],
  ]) {
    await get('#platform').selectOption({ label: platform })
    await get('#grad').selectOption({ label: gradient })
    assert.equal(await get('#maps tr:first-child td').nth(1).innerText(), expected)
    assert.equal(await get('#direct tr:nth-child(3) td').nth(2).innerText(), '128')
    await checkLayout()
  }
  await open('transforms/turn.html')
  await get('#internal circle').first().waitFor()
  assert.match(await get('#answer').innerText(), /3.00000/)
  assert.match(await get('#values').innerText(), /x=3.00000/)
  await get('#jump').click()
  assert.match(await get('#values').innerText(), /x=2.99400/)
  assert.equal(await get('#call').innerText(), 'Call 23 / 47')
  assert.match(await get('#answer').innerText(), /1.50001/)
  await get('#cases button').first().click()
  assert.match(await get('#answer').innerText(), /1.49972/)
  await get('#play').click()
  assert.equal(await get('#play').innerText(), 'Pause')
  await get('#play').click()
  await get('#frame').press('End')
  assert.equal(await get('#call').innerText(), 'Call 29 / 29')
  for (const id of ['physical', 'internal']) {
    assert.doesNotMatch(await get('#' + id).innerHTML(), /NaN|undefined|Infinity/)
  }
  await checkLayout()
  await open('scaling/')
  await get('#root tr').first().waitFor()
  assert.equal(await get('.subnav [aria-current]').count(), 1)
  assert.equal(await get('#gammapy tr').count(), 3)
  assert.equal(await get('#gammapy tr').first().locator('td').last().innerText(), '0.1')
  await get('#policy button').first().click()
  assert.equal(await get('#gammapy tr').first().locator('td').last().innerText(), '0.097392')
  assert.match(await get('#gammapy tr').last().innerText(), /953.674/)
  await get('#policy button').last().click()
  assert.match(await get('#gammapy tr').last().innerText(), /953.674/)
  for (const bounds of ['free', 'lower', 'box', 'wide']) {
    await get('#bounds').selectOption(bounds)
    const first = await get('#root td:first-of-type').allTextContents()
    assert.deepEqual(first, Array(3).fill(bounds === 'wide' ? '953.674' : '0.3'))
    assert.equal(await get('#root .inaccurate').count(), ['free', 'lower'].includes(bounds) ? 1 : 0)
    await checkLayout()
  }
  assert.deepEqual(await get('#bars b').allTextContents(), ['220', '76', '10', '5'])
  await open('scaling/angle.html')
  await get('#root svg').waitFor()
  assert.equal(await get('#root-error').innerText(), 'σ = 0.54737')
  assert.match(await get('#reason').innerText(), /Step choice/)
  assert.equal(await get('#results tr:last-child td').first().innerText(), '8')
  await get('#starts button').first().click()
  assert.equal(await get('#results tr:last-child td').first().innerText(), '0')
  for (const value of ['4', '1e9', '1e12', '1e14', '1e16', '1e24', '1e32']) {
    await get('#width').selectOption(value)
    assert.equal(await get('#scaled-error').innerText(), 'σ = 1')
    assert.equal(await get('.sample svg circle').count(), 6)
    assert.equal(await get('.sample .inaccurate').count(), Number(Number(value) >= 1e12))
    await checkLayout()
  }
  assert.match(await get('#reason').innerText(), /Rounding matters/)
  await open('scaling/photons.html')
  await get('#profile svg').waitFor()
  assert.equal(await get('.subnav [aria-current]').count(), 1)
  assert.deepEqual(await get('#intervals tr').last().locator('td').allTextContents(), ['0', '0.074271', '24'])
  assert.match(await get('#intervals tr').nth(1).innerText(), /Invalid.*212/)
  await get('#example').click()
  assert.match(await get('#estimate').innerText(), /6.5528/)
  assert.match(await get('#result').innerText(), /missed the minimum/)
  assert.equal(await get('#intervals td[colspan]').count(), 2)
  await get('#scale').selectOption('step')
  assert.match(await get('#estimate').innerText(), /4.4999/)
  await get('#range').selectOption('4')
  assert.match(await get('#result').innerText(), /upper limit/)
  for (const n of ['3', '10', '11', '25', '40', '55']) {
    await get('#on').selectOption(n)
    for (const range of ['none', '4', '1000000000']) {
      await get('#range').selectOption(range)
      for (const scale of ['power', 'step']) {
        await get('#scale').selectOption(scale)
        assert.equal(await get('#profile polyline').count(), 1)
        assert.doesNotMatch(await get('#profile').innerHTML(), /NaN|undefined|Infinity/)
        if (range === '1000000000') assert.match(await get('#first').innerText(), /953.67/)
        await checkLayout()
      }
    }
  }
  await open('code/')
  await get('#counts button').first().waitFor()
  assert.deepEqual(await get('#counts button').allTextContents(), [
    'Fortran MINUIT',
    'ROOT C++',
    'iminuit',
    'minuit2-rs',
  ])
  await checkLayout()
  await open('limits/')
  await get('#stress-rows tr').first().waitFor()
  assert.match(await get('#stress-rows').innerText(), /0.99994/)
  await get('#stress-upper').selectOption('0')
  assert.match(await get('#stress-rows').innerText(), /1.00859/)
  await get('#presets button').last().click()
  assert.ok(Math.abs(Number(await get('#unguarded').innerText()) - 1.5) < 0.0001)
  await checkLayout()
  await open('history/')
  await get('#replay').waitFor()
  for (const [i, n] of [527, 1533, 289, 15].entries()) {
    await get('.projects button').nth(i).click()
    assert.ok((await get('#scope').innerText()).replaceAll(',', '').includes(String(n)))
    await checkLayout()
  }
  assert.match(await get('#scope').innerText(), /15 revisions/)
  await get('#play').click()
  await get('#play').click()
  assert.equal(await get('#period').innerText(), '1996')
  assert.equal(await get('#commits a').count(), 11)
  assert.match(await get('#commits a').first().getAttribute('href'), /cernlib.*[.]F#L/)
  await get('#unchanged').check()
  assert.equal(await get('#fortran-log tbody tr').count(), 63)
  await get('#limits').check()
  assert.equal(await get('#events tbody tr:not(.limit):visible').count(), 0)
  await get('#years button').first().waitFor()
  const urls = new Set()
  for (const b of await get('#years button').all()) {
    await b.click()
    assert.equal(await b.innerText(), await get('#report-title').innerText())
    for (const url of await get('#threads a').evaluateAll((as) => as.map((a) => a.href))) urls.add(url)
  }
  assert.equal(urls.size, 85)
  await open('issues/#smoothing')
  await get('#box-body tr').first().waitFor()
  for (const [i, n] of [0, 114, 0].entries()) {
    await get('#boxes button').nth(i).click()
    assert.equal(Number(await get('#box-body tr').nth(1).locator('td').nth(1).innerText()), n)
    assert.equal(await get('#box-plot circle[fill="#b64412"]').count(), n)
    await checkLayout()
  }
  await open('architecture/#profile-results')
  assert.equal(await get('.priorities details[open]').count(), 1)
  assert.deepEqual(await get('.priorities strong').allTextContents(), [
    'iminuit',
    'iminuit',
    'iminuit',
    'ROOT C++ & iminuit',
    'ROOT C++',
    'iminuit',
  ])
  await get('#profile-results summary').click()
  assert.equal(await get('.priorities details[open]').count(), 0)
  await get('#members .measure').first().waitFor()
  await get('#metric button').last().click()
  assert.match((await get('#layers').innerText()).replaceAll(',', ''), /12287/)
  const routes = new Set()
  for (const b of await get('#operation button').all()) {
    await b.click()
    routes.add(await get('#route').innerText())
  }
  assert.equal(routes.size, 4)
  await get('#layers button').last().click()
  assert.ok(await get('#slices').isVisible())
  await checkLayout()
  assert.deepEqual(errors, [])
}
async function main() {
  const engine = process.argv[2] || 'chromium'
  const browser = await playwright[engine].launch()
  try {
    for (const width of [1280, 815, 375, 320]) {
      const page = await browser.newPage({ viewport: { width, height: 820 } })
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
