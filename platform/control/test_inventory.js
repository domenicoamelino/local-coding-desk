const ts=require('/tools/node_modules/typescript'), fs=require('node:fs')
const src=ts.createSourceFile('checks.ts',fs.readFileSync('/tmp/source.ts','utf8'),ts.ScriptTarget.Latest,true)
if(src.parseDiagnostics.length)throw Error('Invalid test source')
const entries=[]
function visit(node){
 if(ts.isCallExpression(node)&&/^(?:test|it)(?:\.(?:skip|todo|only))?$/.test(node.expression.getText(src))){
  const [name]=node.arguments, body=node.arguments.at(-1), checks=[]
  if(!name||!ts.isStringLiteralLike(name)||!body.body||node.expression.getText(src).includes('.')||node.arguments.length!==2)throw Error('Unsupported or skipped test')
  function assertions(x){
   if(ts.isCallExpression(x)&&/^(?:assert(?:\.|$)|expect$)/.test(x.expression.getText(src)))checks.push(x.getText(src))
   ts.forEachChild(x,assertions)
  }
  assertions(body.body)
  entries.push([name.text,checks])
 }
 ts.forEachChild(node,visit)
}
visit(src)
console.log(JSON.stringify(entries))
