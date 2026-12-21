"""Offline system checks. Requires the pinned local browser image, no credentials."""
from pathlib import Path
import tempfile
import standalone_web as web

PAGE="""<!doctype html><meta name="viewport" content="width=device-width"><link rel="stylesheet" href="site.css">
<h1>Board</h1><button data-theme-open>Theme</button>
<dialog data-theme-panel><button data-theme-preset>Ocean</button><button data-theme-preset>Sun</button>
<input type=color data-theme-color><button data-theme-apply>Apply</button>
<button data-theme-export>Export</button><input type=file data-theme-import></dialog>
<script src="app.js"></script>"""
JS="""const d=document.querySelector('dialog'), color=d.querySelector('input')
function show(value){document.body.style.backgroundColor=value;localStorage.setItem('color',value);color.value=value}
show(localStorage.getItem('color')||'#ffffff')
document.querySelector('[data-theme-open]').onclick=()=>d.showModal()
d.querySelectorAll('[data-theme-preset]').forEach((el,i)=>el.onclick=()=>color.value=i?'#ffff99':'#5599cc')
d.querySelector('[data-theme-apply]').onclick=()=>{show(color.value);d.close()}
d.querySelector('[data-theme-export]').onclick=()=>{
 const a=document.createElement('a');a.download='theme.json'
 a.href=URL.createObjectURL(new Blob([JSON.stringify({color:color.value})],{type:'application/json'}));a.click()
}
d.querySelector('[data-theme-import]').onchange=async e=>{
 try{const v=JSON.parse(await e.target.files[0].text()).color;if(/^#[0-9a-f]{6}$/i.test(v))color.value=v}catch{}
}"""
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    page=root/'index.html'
    page.write_text('<header>'+'A'*150000+'<button id="importBtn"></button>\n<button id="exportBtn"></button></header>')
    anchors=web.anchors(root)
    assert '#importBtn at line 1' in anchors and '#exportBtn at line 2' in anchors and 'Oversized lines 1.' in anchors and len(anchors)<450
    page.write_text(PAGE+' '*485000)
    js=root/'app.js'
    js.write_text(JS)
    css=root/'site.css'
    css.write_text('body{color:#223344}')
    (root/'private.js').write_text('never include')
    spec=web.proposal(root,'Add customizable themes with predefined presets, persist, export and import JSON')
    assert spec['files']==['app.js','index.html','site.css'] and 'line' in web.anchors(root)
    def run(before):
        return web.run(root,spec,before,lambda:None,root/'lock')
    def fail(check, baseline):
        try:run(baseline)
        except web.BrowserFailure as err:
            print(err,flush=True)
            assert check in str(err)
        else:raise AssertionError(check)
    base=run(None)
    success=run(base)
    assert all(success[k] for k in ('custom','theme','persist','transfer'))
    print(web.summary(success),flush=True)
    js.write_text(JS.replace("show(localStorage.getItem('color')||","show("))
    fail('persistence',base)
    js.write_text(JS.replace('catch{}',"catch{color.value='#990000'}"))
    fail('malformed',base)
    js.write_text(JS.replace('if(/^#[0-9a-f]{6}$/i.test(v))',''))
    fail('wrong JSON shape',base)
    js.write_text(JS.replace('if(/^#[0-9a-f]{6}$/i.test(v))','if(v)'))
    fail('invalid theme color',base)
    js.write_text(JS+';throw Error("synthetic")')
    fail('initial render',base)
    js.write_text(JS)
    css.write_text('body{display:none}')
    fail('desktop',base)
    css.write_text('body{background:black!important;color:white}')
    spec.update(theme=False)
    fail('appearance',base)
    page.write_text(PAGE.replace('app.js','missing.js'))
    fail('initial render',None)
    js.unlink()
    js.symlink_to(page)
    try:web.assets(root)
    except ValueError:pass
    else:raise AssertionError('symlink')
    (root/'package.json').write_text('{}')
    assert web.proposal(root,'test') is None
print('PASS standalone web validation')
