export class InvalidTest extends Error {}
export function classify(e){
  if(e instanceof InvalidTest||e?.name==='ZodError'||/strict mode violation|not a valid selector|Unexpected token.*selector|Unknown engine|InvalidSelector|selectOption:.*not a/.test(e.message))return 'invalid-test'
  if(/Timeout|waiting for locator/i.test(e.message)&&/locator\.|element/.test(e.message))return 'selector-or-visibility'
  return 'infrastructure'
}
export async function inspect(page,step){
  const locator=page.locator(step.selector||'body')
  const prop=step.property?.trim()||''
  if(step.action==='check'&&(!prop||step.expected===undefined))throw new InvalidTest('Check needs property and expected. For visibility use visible and "true".')
  if(['visible','isVisible','checked','disabled'].includes(prop)&&step.action==='check'&&!['true','false'].includes(step.expected))throw new InvalidTest('Use the exact string true or false for '+prop)
  if(['visible','isVisible'].includes(prop))return String(await locator.isVisible())
  if(step.action==='check')await locator.waitFor({state:'visible'})
  const result=await locator.evaluate((el,p)=>{
    if(!p)return {value:Array.from(el.querySelectorAll('button,input,select,textarea,a,[role=dialog],output'))
      .filter(x=>x.getClientRects().length).slice(0,60).map(x=>[x.tagName,x.id?'#'+x.id:'',x.getAttribute('aria-label')||x.innerText||x.type].join(' ').slice(0,100)).join('\n')}
    const dom={text:()=> (el.innerText||el.textContent||'').trim(),textContent:()=>el.textContent,
      innerText:()=>el.innerText,className:()=>el.getAttribute('class')||'',tagName:()=>el.tagName,
      type:()=>el.type,value:()=>el.value,checked:()=>el.checked,disabled:()=>el.disabled,id:()=>el.id}
    if(Object.hasOwn(dom,p)){
      const v=dom[p]()
      return v==null?{error:'This element has no '+p+'. Check the selector or inspect its tagName.'}:{value:String(v)}
    }
    const key=p.replace(/^style\./,'')
    const name=key.startsWith('--')?key:key.replace(/[A-Z]/g,c=>'-'+c.toLowerCase())
    if(!name.startsWith('--')&&(!/^[a-z-]+$/.test(name)||!CSS.supports(name,'initial')))return {error:'Unsupported property '+p+'. Use text, textContent, className, tagName, visible, value or computed CSS such as background-color. Correct the test before changing application code.'}
    const value=getComputedStyle(el).getPropertyValue(name)
    return value===''?{error:'No computed value for '+name+'. Inspect the element and property first.'}:{value}
  },prop)
  if(result.error)throw new InvalidTest(result.error)
  if(result.value.length>1200&&step.action==='check')throw new InvalidTest('Text exceeds 1200 characters. Select a smaller element.')
  return result.value.slice(0,1200)
}
