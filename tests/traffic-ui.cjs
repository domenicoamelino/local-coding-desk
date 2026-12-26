// Run from the repository root with node tests/traffic-ui.cjs
const assert=require('node:assert/strict')
const vm=require('node:vm')
const ctx={}
vm.runInNewContext(require('fs').readFileSync('apps/server/web/traffic.js','utf8'),ctx)
function job(stages,status){
 return ctx.progress({phase:'owner_approval',approved:true,events:stages.map(stage=>({stage})),report:status?{status}:null,developer:'Qwen'})
}
const blocked=job(['start','baseline','stage_end','end'],'blocked')
assert.equal(blocked.i,1)
assert.equal(blocked.mode,'failed')
assert.ok(!blocked.who.includes('Qwen'))
assert.equal(job(['baseline','developer','inference']).i,2)
assert.equal(job(['baseline','developer','verify']).i,3)
assert.equal(job(['developer','syntax','end'],'blocked').mode,'failed')
assert.equal(job(['developer','verify','end'],'owner_review').mode,'waiting')
assert.equal(ctx.progress({phase:'owner_review'}).mode,'done')
console.log('Traffic stages OK')

assert.equal(ctx.progress({phase:'question',runs:[]}).mode,'waiting')
assert.equal(ctx.progress({phase:'question',runs:['a']}).i,4)
