import fs from 'node:fs'
import path from 'node:path'
import os from 'node:os'
import {fileURLToPath} from 'node:url'
export const kit=path.dirname(fileURLToPath(import.meta.url))
export const state=process.env.DESK_BROWSER_STATE||path.join(os.homedir(),'.local-coding-desk','browser')
export const registry=path.join(state,'projects.json')
export const roots=()=>fs.existsSync(registry)?JSON.parse(fs.readFileSync(registry,'utf8')):[]
export function canonical(dir){
  if(!path.isAbsolute(dir)) throw Error('Specify an absolute authorized project folder')
  const root=fs.realpathSync.native(dir)
  if(!fs.statSync(root).isDirectory()||root===path.parse(root).root||root===os.homedir()) throw Error('Choose a project directory')
  return root
}
export {edge} from './edge.mjs'
export function target(dir){
  const root=canonical(dir)
  const project=roots().find(x=>x.root===root)
  if(!project) throw Error('Folder not authorized. Ask the owner to run desk-browser allow in the trusted project. Do not authorize it yourself.')
  return project
}
