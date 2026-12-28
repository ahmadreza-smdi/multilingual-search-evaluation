(() => {
  const $=id=>document.getElementById(id), engine=SearchReview;
  let lang="en", mode="prior", limit=3, csv="", groups, report, focus="q095", steps=[], fileId=0;
  const t=(key,m={})=>payload.words[key][lang].replace(/{(\w+)}/g,(_,k)=>"\u2066"+m[k]+"\u2069");
  const span=(x,sign=false)=>{
    const n=v=>sign&&v>0?"+"+v:String(v);
    if(x[0]===x[1])return n(x[0]);
    if(lang==="en")return n(x[0])+" to "+n(x[1]);
    return "\u2067\u2066"+n(x[0])+"\u2069 "+t("to")+" \u2066"+n(x[1])+"\u2069\u2069";
  };
  const text=(id,s)=>{$(id).textContent=s};
  const elem=(name,s)=>{const el=document.createElement(name);el.textContent=s;return el};
  const setOptions=(id,items,value)=>{
    const sel=$(id);
    sel.replaceChildren(...items.map(([code,label])=>new Option(label,code)));
    sel.value=String(value);
  };
  const active=()=>report.cases.find(c=>c.q===focus);
  function clearFile(){
    ++fileId;
    $("upload").value="";$("paste").value="";text("inputmessage","");
    $("start").disabled=false;
  }
  function load(which,k,raw=""){
    const local=which==="file";
    const next=engine.parse(local?raw:payload.study);
    if(!local)for(const group of next)for(const item of group.items){
      item.target=item.j==="1";
      if(which==="none")item.j="?";
      else if(which==="full"||(which==="prior"&&item.a<=k))item.j=item.target?"1":"0";
    }
    const checked=engine.compare(next,k);
    groups=next;report=checked;mode=which;limit=k;csv=raw;steps=[];
    focus=local?(checked.cases.find(c=>c.next_article)||checked.cases[0]).q:"q095";
    text("status","");text("inputmessage","");
    render();
  }
  function status(c){
    if(c.outcomes.length===1)return t(c.outcomes[0]);
    return t(c.next_article?"open":"unchanged");
  }
  function detail(){
    const c=active(), demo=mode!=="file", query=demo?payload.queries[c.q]:null;
    $("case").value=c.q;
    text("situation",status(c)+" · "+c.q);
    const name=$("query");
    name.lang=query?query[0]:lang;
    name.textContent=query?query[1]:c.q;
    $("family").hidden=!demo;
    $("parallel").hidden=!demo||query[0]===lang;
    text("parallel",!$("parallel").hidden?payload.queries[payload.pairs[c.q][lang][0]][1]:"");
    $("languages").replaceChildren();
    if(demo){
      for(const code of ["en","fa","ar"]){
        const [qid,rankA,rankB]=payload.pairs[c.q][code];
        const btn=elem("button",({en:"English",fa:"فارسی",ar:"العربية"})[code]+" · ");
        btn.append(elem("bdi",qid+"   "+rankA+" → "+rankB));
        btn.disabled=qid===c.q;
        btn.onclick=()=>{focus=qid;detail();text("status","");$("case").focus({preventScroll:true});$("inspector").scrollIntoView({block:"start"})};
        $("languages").append(btn);
      }
    }
    text("context",((demo&&limit===3&&(c.q==="q095"||c.q==="q035"))?t(c.q)+" ":"")+
         t("possible")+" · "+c.outcomes.map(x=>t(x)).join(" / "));
    const rows=[];
    for(const item of c.items){
      const row=document.createElement("tr"), label=document.createElement("th");
      label.scope="row";
      const term=elem("bdi",demo?payload.articles[item.d]:item.d);
      term.lang=demo?item.d.slice(0,2):"en";
      label.append(term);
      if(demo&&item.d.slice(0,2)!==lang)label.append(elem("bdi",payload.articles[lang+item.d.slice(2)]));
      if(demo){
        const id=elem("small",item.d);id.dir="ltr";label.append(id);
      }
      row.append(label);
      for(const v of [item.a,item.b]){
        const rank=elem("td",v!==null&&v<=limit?String(v):"—");
        rank.dir="ltr";row.append(rank);
      }
      const opinion=elem("td",t({"1":"yes","0":"no","?":"unknown"}[item.j]));
      if(item.d===c.next_article)row.className="focus";
      if(item.j==="1")opinion.className="ok";
      if(item.j==="?")opinion.className="dim";
      row.append(opinion);rows.push(row);
    }
    $("rows").replaceChildren(...rows);
    text("hint",t("hint")+(c.next_article?"":" "+t("noMore")));
    $("ask").hidden=!c.next_article;
    if(c.next_article)text("prompt",t("ask",{id:c.next_article}));
    $("rule").hidden=!demo;$("finish").hidden=!demo;
    $("finish").disabled=report.summary.unresolved===0;
    $("next").disabled=!report.cases.some(q=>q.next_article&&q.q!==focus);
    $("undo").disabled=!steps.length;
  }
  function render(){
    document.documentElement.lang=lang;
    document.documentElement.dir=lang==="en"?"ltr":"rtl";
    document.title=t("heading")+" · Ahmadreza Samadi";
    $("language").value=lang;
    for(const el of document.querySelectorAll("[data-i]"))el.textContent=t(el.dataset.i);
    $("results").setAttribute("aria-label",t("counts",{n:report.summary.questions,g:span(report.summary.gains),l:span(report.summary.losses)}));
    const local=mode==="file", modes=["prior","target","none","full"];
    if(local)modes.unshift("file");
    setOptions("mode",modes.map(m=>[m,t(m)]),mode);
    const max=groups.reduce((n,g)=>Math.min(n,g.a.length,g.b.length),999);
    setOptions("k",Array.from({length:max},(_,i)=>[i+1,String(i+1)]),limit);
    text("origin",t(local?"local":"demo"));
    $("remove").hidden=!local&&!$("paste").value;
    const s=report.summary;
    $("stats").replaceChildren(...[["old",s.before],["new",s.after],["delta",s.change],["losses",s.losses]].map(([key,values])=>{
      const box=document.createElement("div"),value=elem("strong",span(values,key==="delta"));
      value.dir="ltr";value.style.textAlign=lang==="en"?"left":"right";
      box.append(elem("small",t(key)),value);return box;
    }));
    text("story",t("counts",{n:s.questions,g:span(s.gains),l:span(s.losses)}));
    text("progress",t(s.unresolved?"remaining":"done",{u:s.unresolved,p:s.unknown_pairs}));
    $("fill").style.width=100*(s.questions-s.unresolved)/s.questions+"%";
    text("explanation",t("explain",{i:span(s.independent_subtraction,true),c:span(s.change,true)}));
    const pending=report.cases.filter(c=>c.next_article),closed=report.cases.filter(c=>!c.next_article);
    setOptions("case",[...pending,...closed].map(c=>[c.q,c.q+" · "+status(c)]),focus);
    detail();
  }
  function advance(){
    const start=report.cases.findIndex(c=>c.q===focus);
    const rest=report.cases.slice(start+1).concat(report.cases.slice(0,start));
    const next=rest.find(c=>c.next_article);
    if(next){focus=next.q;detail();text("status","");}
  }
  function answer(value,complete=false){
    const edits=[];
    for(let i=0;i<report.cases.length;i++){
      const group=groups[i];
      if(!complete&&group.q!==focus)continue;
      let c=report.cases[i];
      while(c.next_article){
        const item=group.items.find(x=>x.d===c.next_article);
        if(item.j!=="?")throw Error("Reviewed pair");
        edits.push([item,item.j]);
        item.j=value==="rule"?(item.target?"1":"0"):value;
        if(!complete)break;
        c=engine.assess(group,limit);
      }
    }
    if(!edits.length)return;
    steps.push({focus,edits,limit});
    report=engine.compare(groups,limit);
    render();
    text("status",t(value==="rule"?"applied":"action",{n:edits.length})+" "+focus+" · "+status(active()));
    if(!active().next_article)(!$("next").disabled?$("next"):$("undo")).focus({preventScroll:true});
  }
  function download(body,kind){
    const url=URL.createObjectURL(new Blob([body],{type:"text/csv;charset=utf-8"}));
    const a=document.createElement("a");
    a.href=url;a.download="search-"+kind+"-top"+limit+".csv";a.click();
    setTimeout(()=>URL.revokeObjectURL(url),2000);
  }
  function error(err){
    const code=Object.hasOwn(payload.words,err.code)?err.code:"error";
    text("inputmessage",code==="error"?t("error"):t(code)+(err.row?" · "+err.row:"")+" "+t("error"));
  }
  $("language").onchange=e=>{lang=e.target.value;text("status","");text("inputmessage","");render()};
  $("mode").onchange=e=>{clearFile();load(e.target.value,Math.min(limit,16))};
  $("k").onchange=e=>{
    const k=Number(e.target.value);
    if(mode!=="file"){load(mode,k);return}
    limit=k;report=engine.compare(groups,k);text("status","");render();
  };
  $("case").onchange=e=>{focus=e.target.value;detail();text("status","")};
  $("next").onclick=advance;
  $("no").onclick=()=>answer("0");$("yes").onclick=()=>answer("1");
  $("rule").onclick=()=>answer("rule");$("finish").onclick=()=>answer("rule",true);
  $("undo").onclick=()=>{
    const step=steps.pop();
    if(!step)return;
    for(const [item,old]of step.edits)item.j=old;
    focus=step.focus;limit=step.limit??limit;
    report=engine.compare(groups,limit);
    render();text("status",t("undoDone"));
  };
  $("reset").onclick=()=>load(mode,limit,csv);
  $("sheet").onclick=()=>download(engine.sheet(groups),"rows");
  $("audit").onclick=()=>download(engine.audit(report),"report");
  $("custom").onclick=()=>{$("input").open=true;$("upload").focus()};
  $("remove").onclick=()=>{clearFile();$("input").open=false;load("prior",3);$("custom").focus()};
  $("paste").oninput=()=>{++fileId;$("start").disabled=false;$("remove").hidden=false;$("upload").value="";text("inputmessage","")};
  $("sample").onclick=()=>{
    clearFile();$("number").value="2";$("remove").hidden=false;
    $("paste").value=engine.head+"\nq1,a,1,1,0\nq1,b,2,-,1\nq1,c,-,2,?\n";
  };
  $("upload").onchange=async e=>{
    const f=e.target.files[0];
    if(!f)return;
    const id=++fileId;$("start").disabled=true;$("paste").value="";$("remove").hidden=false;
    try{
      if(f.size>2000000)throw {code:"size"};
      const data=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(await f.arrayBuffer());
      if(id!==fileId)return;
      engine.parse(data);
      $("paste").value=data;text("inputmessage",t("loaded"));
    }catch(err){if(id===fileId)error(err)}
    finally{if(id===fileId)$("start").disabled=false}
  };
  $("start").onclick=()=>{
    try{
      const k=Number($("number").value);
      if(!Number.isInteger(k)||k<1||k>999)throw {code:"limit"};
      load("file",k,$("paste").value);
      clearFile();$("input").open=false;$("case").focus({preventScroll:true});$("results").scrollIntoView({block:"start"});
    }catch(err){error(err)}
  };
  clearFile();load("prior",3);
})();
