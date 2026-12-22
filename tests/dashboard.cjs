// Test the exact inline JavaScript with a small DOM substitute, without a server.
const fs = require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const html=fs.readFileSync('Retention_Dashboard.html','utf8')
const elements={}
for (const match of html.matchAll(/ id="([^"]+)"/g)){
 assert(!elements[match[1]])
 elements[match[1]]={id:match[1]}
}
const nav=[...html.matchAll(/ data-view="([^"]+)"/g)].map(m=>({dataset:{view:m[1]},setAttribute(k,v){this[k]=v}}))
const panels=nav.map(b=>elements[b.dataset.view])
const document={getElementById:id=>elements[id],querySelectorAll:q=>q==='nav button'?nav:panels}
elements.cost.value=9
elements.margin.value=300
vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],{document})
assert.match(elements.metrics.innerHTML,/₹4.85/)
assert.match(elements.rates.innerHTML,/63.60%/)
assert.match(elements.cohorts.innerHTML,/6.97 pp/)
assert.match(elements.model.innerHTML,/0.531/)
assert.equal(nav.length,3)
for (const b of nav){
 b.onclick()
 assert.deepEqual(panels.filter(x=>!x.hidden).map(x=>x.id),[b.dataset.view])
}
for (const row of fs.readFileSync('results/economics.csv','utf8').trim().split(/\r?\n/).slice(1)){
 const [cost,margin,lo,net,hi,be,pass]=row.split(',')
 elements.cost.value=cost
 elements.margin.value=margin
 elements.cost.oninput()
 elements.margin.oninput()
 assert(elements.metrics.innerHTML.includes('₹'+Math.abs(+net).toFixed(2)))
 assert.equal(elements.decision.textContent==='Hold the rollout',pass==='False')
}
elements.reset.onclick()
assert.equal(elements.cost.value,9)
assert.equal(elements.margin.value,300)
console.log('Passed all three tabs, nine scenarios and reset.')
