// Additional offline evidence for single-click interactions. Emit counts only.
const { chromium } = require('/opt/kit/node_modules/playwright')
const fs = require('node:fs')
const {steps, width} = JSON.parse(fs.readFileSync('/request/checks.json'))
const clicks = steps.filter(x => x.action === 'click')
if (clicks.length !== 1 || steps.some(x => !['check','click'].includes(x.action))) {
  throw Error('This probe supports a single click with checks only')
}
async function inspect() {
  const browser = await chromium.launch({chromiumSandbox:process.env.LCD_BROWSER_ISOLATION !== 'offline-container'})
  try {
    const page = await browser.newPage({viewport:{width,height:800},serviceWorkers:'block'})
    await page.route('**/*', route => route.request().url().startsWith('file:///project/') ? route.continue() : route.abort())
    await page.goto('file:///project/index.html')
    const snapshot = async () => {
      await page.mouse.move(0,0)
      await page.evaluate(() => document.fonts.ready)
      await page.waitForTimeout(300)
      return page.locator('body, body *').evaluateAll(nodes => nodes.filter(n=>n.getClientRects().length).map(n=>{
        const {x,y,width,height}=n.getBoundingClientRect()
        const s=getComputedStyle(n)
        const text=Array.from(n.childNodes).filter(c=>c.nodeType===3).map(c=>c.textContent).join('')
        return {id:n.tagName+'#'+n.id,rect:[x,y,width,height],colors:[s.color,s.backgroundColor,s.borderColor],text}
      }))
    }
    const before=await snapshot()
    await page.locator(clicks[0].selector).click()
    const after=await snapshot()
    const changes=k=>before.filter((row,i)=>JSON.stringify(row[k])!==JSON.stringify(after[i]?.[k])).length
    const target=steps.at(-1)
    if(!before.length || !['text','textContent'].includes(target.property))throw Error('Missing final text check')
    const changed=before.filter((row,i)=>row.text!==after[i]?.text)
    console.log(JSON.stringify({visible_before:before.length,visible_after:after.length,
      identity_changes:changes('id'),position_or_size_changes:changes('rect'),
      foreground_background_or_border_color_changes:changes('colors'),direct_text_changes:changed.length,
      only_expected_text_changed:changed.length===1 && changed[0].id===await page.locator(target.selector).evaluate(n=>n.tagName+'#'+n.id)
        && (await page.locator(target.selector).textContent()).trim()===target.expected}))
  } finally {await browser.close()}
}
inspect().catch(()=>{console.error('Geometry check unavailable');process.exitCode=1})
