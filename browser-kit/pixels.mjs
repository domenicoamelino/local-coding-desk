import fs from 'node:fs'
import path from 'node:path'
import {PNG} from 'pngjs'
import {InvalidTest} from './observations.mjs'

export function compare(first,last,tolerance=10){
  const a=PNG.sync.read(first),b=PNG.sync.read(last)
  if(a.width!==b.width||a.height!==b.height)throw new InvalidTest('Image dimensions changed. Compare a stable viewport or region.')
  const {width,height}=a
  const diff=new PNG({width,height})
  let changed=0
  for(let i=0;i<a.data.length;i+=4){
    let delta=0
    for(let k=0;k<4;k++)delta=Math.max(delta,Math.abs(a.data[i+k]-b.data[i+k]))
    const hit=delta>tolerance
    if(hit)changed++
    const gray=Math.round(205+b.data[i+1]*0.16)
    diff.data[i]=hit?225:gray
    diff.data[i+1]=hit?36:gray
    diff.data[i+2]=hit?88:gray
    diff.data[i+3]=255
  }
  return {changed,total:width*height,percent:100*changed/(width*height),tolerance,width,height,png:PNG.sync.write(diff)}
}
export function delta(dir,first,last,label,tolerance){
  const {png,...stats}=compare(fs.readFileSync(path.join(dir,first)),fs.readFileSync(path.join(dir,last)),tolerance)
  const file=label+'.png'
  fs.writeFileSync(path.join(dir,file),png)
  return {...stats,first,last,file}
}
export function downsize(data){
  const p=PNG.sync.read(data)
  const scale=Math.min(1,1280/p.width,800/p.height)
  if(scale===1)return data
  const out=new PNG({width:Math.max(1,Math.floor(p.width*scale)),height:Math.max(1,Math.floor(p.height*scale))})
  for(let y=0;y<out.height;y++)for(let x=0;x<out.width;x++){
    const i=4*(Math.floor(y/scale)*p.width+Math.floor(x/scale))
    p.data.copy(out.data,4*(y*out.width+x),i,i+4)
  }
  return PNG.sync.write(out)
}
