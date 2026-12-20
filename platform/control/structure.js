const ts=require('/tools/node_modules/typescript')
const fs=require('fs')
const [name,text]=JSON.parse(fs.readFileSync('/src/input.json','utf8'))
const root=ts.createSourceFile(name,text,ts.ScriptTarget.Latest,true)
if(root.parseDiagnostics.length)throw Error('syntax')
const rows=[]
function walk(n){
 if(ts.isVariableStatement(n)&&n.declarationList.declarations.length===1&&(n.declarationList.flags&ts.NodeFlags.Const)){
  const d=n.declarationList.declarations[0], a=d.initializer
  if(ts.isIdentifier(d.name)&&a&&ts.isArrayLiteralExpression(a)&&a.elements.every(ts.isStringLiteral)){
   rows.push([d.name.text,a.elements.map(v=>v.text),a.getText(root),n.getText(root)])
  }
 }
 ts.forEachChild(n,walk)
}
walk(root)
console.log(JSON.stringify(rows))
