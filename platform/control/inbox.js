const el=id=>document.getElementById(id)
const cards=[...document.querySelectorAll('.card')]
function filter(){
 let n=0
 for(const c of cards){
 c.hidden=!!((el('state').value&&el('state').value!==c.dataset.state)||(el('project').value&&el('project').value!==c.dataset.project)||!(c.innerText+' '+c.dataset.answer).toLowerCase().includes(el('search').value.toLowerCase().trim()))
 if(!c.hidden)n++
 }
 el('none').hidden=n>0
}
for(const k of ['search','project','state'])el(k).addEventListener('input',filter)
el('answer')?.addEventListener('input',e=>el('length').textContent=e.target.value.length+' / 4000')
const signature=()=>cards.map(c=>c.getAttribute('href')+c.dataset.state).sort().join()
setInterval(async()=>{if(document.hidden)return
 try{let r=await fetch('/agents/questions-index',{cache:'no-store'});if(r.ok)el('refresh').hidden=(await r.json()).sort().join()===signature()}catch{}
},15000)

for(const b of document.querySelectorAll('[data-fill]')) b.addEventListener('click',()=>{
 const a=el('answer')
 a.focus()
 a.setRangeText(b.dataset.fill,a.selectionStart,a.selectionEnd,'end')
 a.dispatchEvent(new Event('input'))
})
