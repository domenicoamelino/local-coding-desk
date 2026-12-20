import * as React from 'react'
import {createRoot} from 'react-dom/client'
import {cents, occurrences, rangeMessage} from './money'

type Row={id:number,description:string,category:string,day:string,cents:number}
const euros=(v:number)=>new Intl.NumberFormat('en-IE',{style:'currency',currency:'EUR'}).format(v/100)
const today=new Date().toISOString().slice(0,10)
function ExpenseBook(){
 const [items,setItems]=React.useState<Row[]>([])
 const [months,setMonths]=React.useState<Record<string,number>>({})
 const [err,setErr]=React.useState('')
 const [msg,setMsg]=React.useState('')
 const [busy,setBusy]=React.useState(false)
 const [month,choose]=React.useState(today.slice(0,7))
 async function load(){
   const res=await fetch('/api/expenses')
   if(!res.ok) throw Error('Cannot load expenses')
   const data=await res.json()
   setItems(data.items);setMonths(data.months)
 }
 React.useEffect(()=>{load().catch(e=>setErr(e.message))},[])
 async function add(e:React.FormEvent<HTMLFormElement>){
   e.preventDefault()
   const f=e.currentTarget,d=new FormData(f),day=String(d.get('day'))
   setBusy(true);setErr('');setMsg('')
   try{
    const description=String(d.get('description')).trim()
    if(!description)throw Error('Enter a description')
    const entry={description,occurrences: occurrences(String(d.get('occurrences'))),category:d.get('category'),day,cents:cents(String(d.get('amount')))}
    const res=await fetch('/api/expenses',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(entry)})
    if(!res.ok)throw Error('Expense rejected')
    const result=await res.json()
    setMsg(rangeMessage(result.first_day,result.last_day))
    f.reset();choose(day.slice(0,7));await load()
   }catch(e){setErr(String(e))}finally{setBusy(false)}
 }
 const rows=items.filter(x=>x.day.startsWith(month))
 const total=months[month]||0
 const categories=['Food','Travel','Home','Other', 'Health']
 return <main>
 <style>{'body{background:#f6f5f0;color:#153832;font:16px system-ui;margin:0}main{max-width:920px;margin:6vh auto;padding:20px}header{background:#134a42;color:white;padding:28px;border-radius:20px}h1{font-size:clamp(34px,6vw,56px);margin:8px 0}article,form,section{display:flex;align-items:center;gap:12px;flex-wrap:wrap}article{padding:16px 0;border-bottom:1px solid #d5dad5}article strong,section b{margin-left:auto}form,aside{background:white;border-radius:16px;padding:20px;margin:20px 0}input,select,button{padding:12px;font:inherit;border:1px solid #b9c9bd;border-radius:9px;min-width:0;max-width:100%}button{background:#d6f392;border:none;font-weight:bold;color:#173732;cursor:pointer}small{letter-spacing:2px}progress{accent-color:#197869;flex:1;min-width:60px}aside section{padding:7px 0}aside span{width:64px}header input{margin-left:auto}label{display:grid;gap:5px;font-size:14px}form{align-items:flex-end}em{color:#a23423}'}</style>
 <header><section><small>EXPENSE MANAGER</small><input type="month" aria-label="Filter month" value={month} onChange={e=>choose(e.target.value||today.slice(0,7))}/></section><h1>{euros(total)}</h1>Monthly spending · {rows.length} entries</header>
 <form onSubmit={add}><label>Description<input name="description" maxLength={100} required/></label><label>Euro amount<input name="amount" size={9} inputMode="decimal" required/></label><label>Category<select name="category">{categories.map(c=><option key={c}>{c}</option>)}</select></label><label>Date<input name="day" type="date" defaultValue={today} required/></label><label>Months<input type='number' name='occurrences' required min='1' max='12' defaultValue='1'/></label><small>Full amount each month</small><button disabled={busy}>Add expense</button></form>
 {err&&<em role="alert">{err}</em>}
 {msg&&<p role="status">{msg}</p>}
 <aside>{categories.map(c=>{const n=rows.filter(x=>x.category===c).reduce((a,x)=>a+x.cents,0);return <section key={c}><span>{c}</span><progress value={n} max={total||1}/><b>{euros(n)}</b></section>})}</aside>
 <h2>Transactions</h2>{rows.length===0&&<p>No expenses for this month.</p>}{rows.map(x=><article key={x.id}>{x.day} · {x.category} · {x.description}<strong>{euros(x.cents)}</strong></article>)}
 </main>
}
createRoot(document.getElementById('root')!).render(<ExpenseBook/>)
