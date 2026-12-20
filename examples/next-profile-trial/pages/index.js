import fs from 'node:fs'
import {useState} from 'react'
export async function getStaticProps(){
 const {evaluate}=await import('@mdx-js/mdx')
 const runtime=await import('react/jsx-runtime')
 const {renderToStaticMarkup}=await import('react-dom/server')
 async function render(file){
  const {default:Content}=await evaluate(fs.readFileSync('content/'+file,'utf8'),{...runtime,development:false})
  return renderToStaticMarkup(<Content/>)
 }
 return {props:{intro:await render('intro.md'),story:await render('story.mdx')}}
}
export default function Home({intro,story}){
 const [open,setOpen]=useState(false)
 return <main><small>FIELD NOTES　/　01</small><section dangerouslySetInnerHTML={{__html:intro}}/><section dangerouslySetInnerHTML={{__html:story}}/><button onClick={()=>setOpen(!open)}>Show details</button>{open&&<p>JavaScript hydrated</p>}<footer><a href="/about.html">About this trial</a></footer></main>
}
