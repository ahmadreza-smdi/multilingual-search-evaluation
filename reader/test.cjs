// Run node reader/test.cjs from the repository root. No extra packages.
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict")
const core=fs.readFileSync(path.join(__dirname,"check.js"),"utf8").split("(() => {")[0]
const assess=require("node:vm").runInNewContext(core+"\nassess")
const samples=k=>fs.readFileSync(path.join(__dirname,"../sample",k+".csv"),"utf8")
const first=["manifest","before","after"].map(samples)
for(const name of ["dropoff","card"]){
 const x=assess([...first,samples(name)])
 assert.deepEqual(Array.from(x.scores),[79,83,name==="card"?86:83])
 assert.equal(x.earlier,85)
 assert.equal(x.lost,name==="card"?0:2)
 assert.equal(x.rows.length,144)
}
let all=0
for (let mask=0;mask<512;mask++) {
 const test=["case,language,expected\nq1,en,X\nq2,ar,X\nq3,fa,X"]
 const hits=Array.from({length:3},(_,j)=>Array.from({length:3},(_,i)=>!!(mask&(1<<(3*j+i)))))
 for(const run of hits)test.push("case,result\n"+run.map((v,i)=>"q"+(i+1)+","+(v?"X":"Y")).join("\n"))
 const r=assess(test)
 for(let i=0;i<3;i++) {
   let id="q"+(i+1),ix=(hits[0][i]?4:0)+(hits[1][i]?2:0)+(hits[2][i]?1:0)
   assert.ok(r.sets[ix].includes(id))
 }
 assert.equal(!r.lost,hits[2].every((v,i)=>v||!hits[0][i]&&!hits[1][i]))
 all++
}
for(const bad of ["case,result","case,result\nq,Z\nq,Y","case,result\nq,=1",samples("card")+"extra,x\n"]) {
 assert.throws(()=>assess([...first,bad]))
}
console.log("Checked two examples, "+all+" histories and four invalid files.")
