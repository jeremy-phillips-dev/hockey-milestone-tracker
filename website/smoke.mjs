import { strict as assert } from 'node:assert'
import { chromium } from 'playwright-core'
import { preview } from 'vite'

const server = await preview({ preview: { host: '127.0.0.1', port: 4197 } })
const failures = []
let browser
try {
  browser = await chromium.launch({ channel: 'chrome', headless: true })
  for (const width of [1360, 390, 320]) {
    const page = await browser.newPage({ viewport: { width, height: 920 }, permissions: ['clipboard-write', 'clipboard-read'] })
    page.setDefaultTimeout(5000)
    page.on('pageerror', error => failures.push(error.message))
    await page.goto(server.resolvedUrls.local[0])
    await page.locator('.watch').first().waitFor()
    await page.evaluate(() => document.fonts.ready)
    if (process.env.CAPTURE) await page.screenshot({ path: `../data/dashboard-${width}.png` })
    const checkWidth = async () => assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `Overflow: ${page.url()} at ${width}`)
    await checkWidth()
    const button = label => page.getByRole('button', { name: label, exact: true })
    await button('Regular season').click()
    await button('Team report').click()
    await page.locator('dialog .tabs button').last().click()
    await button('Copy report').click()
    await page.getByText('Copied to clipboard').waitFor()
    const copy = await page.evaluate(() => navigator.clipboard.readText())
    assert.ok(copy.includes('Regular season') && copy.includes('MILESTONE WATCH'))
    await page.keyboard.press('Escape')
    await button('Goals').click()
    await page.locator('.panel').filter({hasText: 'Franchise leaders'}).getByText('View all').click()
    await page.locator('th[aria-sort="descending"]').getByText('G', {exact:true}).waitFor()
    assert.equal(await button('All players').getAttribute('aria-pressed'), 'true')
    for (const [label, heading] of [['Players', 'Players'], ['Milestones','Milestones'], ['Records','Record book'], ['Team history','Team history']]) {
      if (width < 990) await button('Navigation').click()
      await page.locator('nav').getByText(label).click()
      await page.getByRole('heading', { name: heading, exact: true }).first().waitFor()
      await checkWidth()
      if (label === 'Players') {
        await page.locator('th[aria-sort="descending"]').getByText('PTS', { exact: true }).waitFor()
        assert.equal(await button('Active roster').getAttribute('aria-pressed'), 'true')
        await button('P/GP').click()
        await button('Goalies').click()
        await page.locator('table th').last().click()
        await button('Scoring').click()
        await page.locator('td .person').first().click()
        await page.getByText('Season by season').waitFor()
        await button('Playoffs').click()
        await checkWidth()
      } else if (label === 'Milestones') {
        await page.getByRole('link', {name:'Reached'}).click()
        await page.locator('input').fill('_no_match_')
        await page.getByText('No dated achievements in this selection.').waitFor()
      }
    }
    await page.close()
    console.log(`Checked navigation, scopes, records and clipboard at ${width}px`)
  }
  assert.deepEqual(failures, [])
} finally {
  await browser?.close()
  await server.close()
}
