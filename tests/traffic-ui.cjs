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

const costFixture={developer:'Coder',expertMeter:{input:2406,output:295,calls:1},attempts:[
 {duration:100,localUsage:{input:1465425,output:8130,calls:30}}],deliveryConfirmed:true}
const estimate=ctx.costSummary([costFixture],90)
assert.equal(estimate.expert.usd.toFixed(6),'0.031048')
assert.equal(estimate.expert.credits.toFixed(4),'0.7762')
assert.equal(estimate.full.toFixed(2),'2.06')
assert.equal(estimate.models.Coder.delivered,1)
assert.equal(estimate.models.Coder.verified,0)
assert.equal(ctx.costSummary([costFixture],0).full.toFixed(2),'12.08')
assert.equal(ctx.costSummary([],90).reduction,null)
assert.equal(ctx.costSummary([{...costFixture,attempts:[...costFixture.attempts,{duration:4}]}],0).missing,1)
console.log('Cost and credit scenarios passed')
