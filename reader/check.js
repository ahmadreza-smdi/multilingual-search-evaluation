"use strict";
function read(text, header) {
  if(text.length > 3000000) throw new Error("size");
  const lines=text.replace(/^\uFEFF/,"").replace(/\r\n/g,"\n").split("\n");
  if(lines.at(-1)==="") lines.pop();
  if(lines.shift()!==header) throw new Error("head");
  if(!lines.length || lines.length>10000) throw new Error("size");
  const out=new Map(), n=header.split(",").length;
  for(const [i,line] of lines.entries()) {
    const row=line.split(",");
    if(row.length!==n || !row.every(x=>/^[A-Za-z0-9][A-Za-z0-9._-]{0,95}$/.test(x)) || out.has(row[0])) {
      const problem=new Error("bad");
      problem.line=i+2;
      throw problem;
    }
    out.set(row[0], row.slice(1));
  }
  return out;
}

const keys=["manifest","original","edit","candidate"];
const headers=["case,language,expected","case,result","case,result","case,result"];
const bins=["never","fresh","gainLost","gainKept","open","fixed","bothLost","bothKept"];
function assess(inputs) {
  const maps=[];
  for(const [i,key] of keys.entries()) {
    try {
      const data=read(inputs[i],headers[i]);
      if(i && (data.size!==maps[0].size || [...data.keys()].some(k=>!maps[0].has(k)))) {
        throw new Error("wrong");
      }
      maps.push(data);
    } catch(e) { e.field=key; throw e; }
  }
  const sets=bins.map(()=>[]), scores=[0,0,0], rows=[];
  const [book,...runs]=maps;
  for(const [id,[language,expected]] of book) {
    const answers=runs.map(m=>m.get(id)[0]);
    const status=answers.map((value,i)=>{
      const right=Number(value===expected);
      scores[i]+=right;
      return right;
    }).reduce((n,k)=>2*n+k,0);
    sets[status].push(id);
    rows.push([id,language,expected,...answers,bins[status]].join(","));
  }
  const earlier=book.size-sets[0].length-sets[1].length;
  const lost=sets[2].length+sets[4].length+sets[6].length;
  return {scores,sets,rows,earlier,lost,total:book.size};
}

(() => {
  const copy=@COPY@, samples=@SAMPLES@;
  const el=id=>document.getElementById(id);
  const fields=keys.map(el);
  const language=()=>el("lang").value;
  const digits=n=>String(n).replace(/[0-9]/g,k=>({en:"0123456789",fa:"۰۱۲۳۴۵۶۷۸۹",ar:"٠١٢٣٤٥٦٧٨٩"})[language()][k]);
  const tr=(key,...values)=>copy[language()][key].replace(/\{(\d+)\}/g,(_,i)=>values[i]);
  let mode="dropoff", report=null, draft=headers.map(x=>x+"\n"), problem=null;
  function refresh() {
    document.documentElement.lang=language();
    document.documentElement.dir=language()==="en"?"ltr":"rtl";
    document.title=tr("tag")+" | Ahmadreza Samadi";
    for(const node of document.querySelectorAll("[data-copy]")) node.textContent=tr(node.dataset.copy);
    for(const key of ["dropoff","card","own"]) el(key).setAttribute("aria-pressed",String(key===mode));
    el("story").textContent=tr(mode+"Story");
    el("report").hidden=!report;
    el("trace").replaceChildren();
    el("warning").textContent=problem?tr(problem.field)+" · "+tr(problem.message,digits(problem.line||0)):"";
    for(const field of fields) field.setAttribute("aria-invalid",String(problem?.field===field.id));
    if(!report) {
      el("status").textContent=problem?"":tr("pending");
      return;
    }
    const {scores,sets,total,lost,earlier}=report;
    const message=!earlier?tr("empty"):lost?tr("regress",digits(lost),digits(earlier)):tr("kept",digits(earlier));
    el("status").textContent=tr("checked",digits(total))+" "+message;
    el("verdict").textContent=message;
    el("verdict").dataset.match=String(!lost && earlier>0);
    for(const [i,n] of scores.entries()) el("count"+i).textContent=digits(n)+" / "+digits(total);
    el("prior").textContent=tr("prior",digits(sets[2].length+sets[6].length),digits(scores[1]));
    el("caution").textContent=tr("missed",digits(total-scores[2]),digits(sets[0].length));
    for(const i of [4,2,6,5,1,7,3,0]) {
      const block=document.createElement("details"), label=document.createElement("summary");
      label.textContent=tr(bins[i])+" · "+digits(sets[i].length);
      block.append(label);
      if(sets[i].length) {
        const ids=document.createElement("p");
        ids.dir="ltr";
        ids.className="codes";
        ids.textContent=sets[i].slice(0,30).join(", ");
        block.append(ids);
        block.open=[2,4,6].includes(i);
      }
      el("trace").append(block);
    }
  }
  function check() {
    problem=null;report=null;
    try { report=assess(fields.map(f=>f.value)); }
    catch(e) { if(!e.field) throw e; problem=e; el("panel").open=true; }
    refresh();
    if(problem) el(problem.field).focus();
  }
  function select(key) {
    mode=key;
    el("panel").open=mode==="own";
    const values=mode==="own"?draft:[samples.manifest,samples.before,samples.after,samples[mode]];
    fields.forEach((f,i)=>{f.value=values[i];});
    if(mode!=="own") check();
    else {problem=null;report=null;refresh();}
  }
  for(const field of fields) field.addEventListener("input",()=>{
    mode="own";draft=fields.map(f=>f.value);problem=null;report=null;refresh();
  });
  for(const key of ["dropoff","card","own"]) el(key).addEventListener("click",()=>select(key));
  el("clear").addEventListener("click",()=>{draft=headers.map(x=>x+"\n");select("own");fields[0].focus();});
  el("check").addEventListener("click",check);
  el("lang").addEventListener("change",refresh);
  el("print").addEventListener("click",()=>{if(report) window.print();});
  el("save").addEventListener("click",()=>{
    if(!report) return;
    const body=["case,language,expected,original,edit,candidate,outcome",...report.rows,""].join("\r\n");
    const a=document.createElement("a");
    a.download="search-comparison.csv";
    a.href=URL.createObjectURL(new Blob([body],{type:"text/csv;charset=utf-8"}));
    document.body.append(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  });
  select("dropoff");
})();
