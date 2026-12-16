// Run from project root with Node 18+ (development only).
const assert = require('node:assert/strict'), fs=require('node:fs')
const E = Function(fs.readFileSync('public/engine.js','utf8')+'\nreturn E')()
const fields=[{key:'items',label:'Услуги',type:'repeat'}]
const body='{{#each items}}— {{item}}{{/each}}'
for(const items of ['Монтаж\nПоддержка','Монтаж\r\n \r\nПоддержка',['Монтаж','Поддержка']]){
  assert.equal(E.render(body,fields,{items}),'— Монтаж\n— Поддержка')
  assert.equal(E.render(body,fields,{items},{html:true,markFields:true}),'— Монтаж<br>— Поддержка')
  assert.equal(E.render('{{items}}',fields,{items},{html:true}),'Монтаж<br>Поддержка')
}
assert.equal(E.render(body,fields,{items:'<img>\nA&B'},{html:true}),'— &lt;img&gt;<br>— A&amp;B')
assert.equal(E.render(body,fields,{items:'\n '}),'')
console.log('List tests OK')
