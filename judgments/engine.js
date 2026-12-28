/* Ahmadreza Samadi. Plain local data. One relevance decision per question–article pair. */
"use strict";
const SearchReview=(()=>{
  const head="query_id,article_id,before,after,judgment";
  const id=/^[a-zA-Z0-9][a-zA-Z0-9._-]{0,47}$/;
  const rank=/^[1-9][0-9]{0,2}$/;
  const cmp=(a,b)=>a<b?-1:a>b?1:0;
  const fail=(code,row)=>{throw Object.assign(new Error(code),{code,row})};
  function parse(text){
    if(typeof text!=="string"||new TextEncoder().encode(text).length>2000000)fail("size");
    const lines=text.replace(/^\uFEFF/,"").replace(/\r\n/g,"\n").replace(/\n$/,"").split("\n");
    if(lines[0]!==head||lines.length<2||lines.length>10001)fail("header");
    const groups=new Map();
    for(let i=1;i<lines.length;i++){
      const fields=lines[i].split(","), [q,d,old,now,j]=fields;
      if(fields.length!==5||!id.test(q)||!id.test(d)||!["0","1","?"].includes(j)||
         (old==="-"&&now==="-")||[old,now].some(s=>s!=="-"&&!rank.test(s)))fail("record",i+1);
      if(!groups.has(q))groups.set(q,new Map());
      const set=groups.get(q);
      if(set.has(d))fail("duplicate",i+1);
      set.set(d,{q,d,a:old==="-"?null:Number(old),b:now==="-"?null:Number(now),j});
    }
    const all=[];
    for(const [q,byId] of groups){
      const items=[...byId.values()];
      const ordered=k=>{
        const seq=items.filter(d=>d[k]!=null).sort((l,r)=>l[k]-r[k]);
        if(!seq.length||seq.some((x,i)=>x[k]!==i+1))fail("ranks",q);
        return seq;
      };
      all.push({q,items,a:ordered("a"),b:ordered("b")});
    }
    return all.sort((a,b)=>cmp(a.q,b.q));
  }
  function assess(g,k){
    if(!Number.isInteger(k)||k<1||k>999)fail("limit");
    if(g.a.length<k||g.b.length<k)fail("short",g.q);
    const a=g.a.slice(0,k),b=g.b.slice(0,k),items=[...new Set([...a,...b])];
    const x=a.some(t=>t.j==="1"),y=b.some(t=>t.j==="1");
    const possibilities=new Set();
    // With no positive assignment, only one new positive at a time and all positive,
    // we see every possible pair of yes/no screen outcomes for this question.
    function observe(before,after){
      possibilities.add(before?(after?"both":"loss"):(after?"gain":"neither"));
    }
    observe(x,y);
    const unknown=items.filter(t=>t.j==="?"),inA=t=>t.a!==null&&t.a<=k,inB=t=>t.b!==null&&t.b<=k;
    for(const item of unknown)observe(x||inA(item),y||inB(item));
    const canA=x||unknown.some(inA),canB=y||unknown.some(inB);
    observe(canA,canB);
    const outcomes=["loss","gain","both","neither"].filter(v=>possibilities.has(v));
    const values=outcomes.map(v=>v==="loss"?-1:v==="gain"?1:0);
    const low=Math.min(...values),high=Math.max(...values);
    let next=null;
    if(low!==high){
      next=unknown.find(t=>inA(t)&&!inB(t)&&!x)||
           unknown.find(t=>inB(t)&&!inA(t)&&!y)||
           unknown.find(t=>inA(t)&&inB(t));
      if(!next)fail("internal");
    }
    return {q:g.q,items,outcomes,low,high,before:[+x,+canA],after:[+y,+canB],
            unknown:unknown.length,next_article:next?.d??null};
  }
  function compare(all,k){
    if(!all.length)fail("header");
    const cases=all.map(g=>assess(g,k));
    const sum=f=>cases.reduce((a,c)=>a+f(c),0);
    const sides=key=>[0,1].map(i=>sum(c=>c[key][i]));
    const bounds=t=>[sum(c=>+(c.outcomes.length===1&&c.outcomes[0]===t)),sum(c=>+c.outcomes.includes(t))];
    const before=sides("before"),after=sides("after");
    return {cases,summary:{limit:k,questions:cases.length,before,after,
      change:[sum(c=>c.low),sum(c=>c.high)],
      independent_subtraction:[after[0]-before[1],after[1]-before[0]],
      gains:bounds("gain"),losses:bounds("loss"),unknown_pairs:sum(c=>c.unknown),
      unresolved:sum(c=>+(c.low!==c.high))}};
  }
  function sheet(groups){
    const row=x=>[x.q,x.d,x.a??"-",x.b??"-",x.j].join(",");
    return [head,...groups.flatMap(g=>g.items.map(row))].join("\n")+"\n";
  }
  function audit(report){
    return ["query_id,limit,possible_outcomes,min_change,max_change,next_article",
      ...report.cases.map(c=>[c.q,report.summary.limit,c.outcomes.join("|"),c.low,c.high,c.next_article??""].join(","))].join("\n")+"\n";
  }
  return {head,parse,assess,compare,sheet,audit};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=SearchReview;
