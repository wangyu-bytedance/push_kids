// Synthetic state data for tools/mistake_native.js --assisted. No real submissions.
const scenes = ["upload","receipt","processing","saving","pending","unavailable","conflict","include",
  "missing","allCorrect","failed","corrected","done","detail","teacher","readonly","long","history","historyList",
  "learning","list","viewer","empty","offline","loading","longChild","today","reports","settings"];
function assistedFixture(name, build) {
  if (["list","viewer","empty","offline","loading","longChild"].includes(name)) {
    const item=build(name==="longChild"?"list":name);
    if(name==="longChild") item.page.children=[{...item.page.children[0],name:"用于检查长昵称的孩子"}];
    return item;
  }
  if(["detail","teacher","readonly","long","history","historyList"].includes(name)) {
    const item=build(["history","historyList","teacher"].includes(name)?"detail":name),q=item.page.q;
    Object.assign(q,{evidence:"AI 判错",expected:"12",explanation:"3 × 4 = 12，与作答 11 不同。",
      reference_answer:null,answer:"11",can_decide:name!=="readonly",links:[]});
    if (name!=="long") q.question="计算 3 × 4。";
    if (name==="teacher") Object.assign(q,{evidence:"老师错标",mark:"×",expected:null,explanation:null});
    if(name==="historyList") Object.assign(item.page,{panel:"history",entries:["AI 判错","老师错标","家长确认","家长指定"].map((evidence,i)=>({attempt_id:String(i),date:"2026-12-12",answer:"11",evidence}))});
    if (name==="history") Object.assign(item.page,{previous:{...q},panel:"attempt"});
    return item;
  }
  const item=build("record"), {page}=item, {m}=page;
  if (["reports","settings","today"].includes(name)) {
    item.route="pages/"+name+"/index";
    Object.assign(page,{isManager:true,child:page.children[0],report:{},days:7,metrics:[],dailyTasks:[],
      addedLearning:[],addedActivities:[],archivedChildren:[],baseLearning:[],activityRows:[],
      dayLabel:"12 月 12 日 星期六",dashboard:{day:"2026-12-12",todo_count:0,daily_tasks:{total_count:0,items:[]},
        daily_summary:{record_count:0},schedule_items:[],optional_activity_suggestions:[]},
      hero:{total:0,required:0,minutes:0,ticks:[],note:"按自己的节奏，一点点来"},sections:{},sectionMeta:{}});
    return item;
  }
  if(name==="learning"){
    Object.assign(page,{mistakeMode:false,text:"今天学习了乘法。",date:"2026-12-12",time:"17:30"});
    return item;
  }
  const entry=(n,label,state,stem)=>({item_id:String(n),number:String(n),label,state,stem,preview:stem,can_decide:true});
  const pending={...entry(3,"请家长核对","pending","把 24 个苹果平均分给 4 人，每人分几个？"),answer:"6"};
  const marked=entry(1,"老师错标","saved","45 ÷ 5　作答 8");
  const saved=entry(2,"AI 判错","saved","3 × 4　作答 11");
  const excluded=entry(4,"未收录 · 补选","excluded","0.5 和 1/2 相等吗？");
  const missing=entry(5,"待补图","incomplete","请补充题干和图示");
  const entries=({
    allCorrect:[excluded,{...excluded,item_id:"2",number:"2"}],done:[saved,marked,excluded],
    corrected:[pending,marked,{...saved,label:"未收录 · 补选",state:"excluded"},excluded,missing]
  })[name] || [pending,marked,saved,excluded,missing];
  const receipt={phase:"partial",entries,pending:[],saved_ids:[]};
  for(const state of ["pending","incomplete","excluded","saved"])
    receipt[state+"_count"]=entries.filter(x=>x.state===state).length;
  Object.assign(m,{assisted:true,mode:"assisted",photos:["/assets/illustrations/record-books.webp"],
    busy:["processing","saving"].includes(name),receipt:name==="upload"?null:receipt,
    focus:({pending,saving:pending,unavailable:{...pending,reason:"unavailable"},include:excluded,missing,conflict:pending})[name]||null});
  if (name==="processing") m.receipt={phase:"processing"};
  if (name==="conflict") Object.assign(m,{error:"结果已更新，请刷新后再核对。",conflict:true});
  if (name==="failed") Object.assign(m,{error:"识别失败，材料已保留。请重试或手动录入。",receipt:{phase:"failed",entries:[],saved_ids:[],pending:[]}});
  return item;
}
// Run production notebook/records lifecycles in a copy using synthetic, read-only APIs.
async function navigationLifecycle(call, send, themes) {
  const results=[];
  const go=route=>send("App.callWxMethod",{method:"switchTab",args:[{url:"/pages/"+route+"/index"}]});
  async function expectRoute(name,mode) {
    const state=await call(`async function(name,mode){
      let last;
      for(let i=0;i<100;i++){
        const app=getApp(),p=getCurrentPages().slice(-1)[0];
        if(p){
          const d=p.data;
          last={route:p.route,child:d.childId,mode:d.mistakeMode,loaded:!d.loading,theme:d.theme.id,
            chosen:d.m&&d.m.mode,receipt:!!(d.m&&d.m.receipt),issue:!!d.error,
            intent:!!app.globalData.recordIntent,transport:app.notebookFixture().transport};
          if(p.route==='pages/'+name+'/index'&&last.loaded&&last.child==='synthetic'&&!last.intent
            &&(mode===null||last.mode===mode)&&(!mode||last.chosen==='assisted'))return last;
        }
        await new Promise(r=>setTimeout(r,40));
      }
      return {error:last};
    }`,[name,mode]);
    if(state.error||state.transport||state.issue) throw Error("Native lifecycle mismatch "+JSON.stringify(state));
    return state;
  }
  for (const theme of themes) {
    await call("function(id){getApp().theme.setTheme(id);return true}",[theme.id]);
    await go("mistakes");
    const list=await expectRoute("mistakes",null);
    await call("function(){getCurrentPages().slice(-1)[0].add();return true}");
    const add=await expectRoute("records",true);
    await call(`function(){
      const p=getCurrentPages().slice(-1)[0];
      p.setData({'m.receipt':{phase:'saved',saved_ids:[],pending:[]},text:'合成学习输入'});
      return true;
    }`);
    await go("today");
    await call(`function(){
      const p=getCurrentPages().slice(-1)[0];p.setData({childId:'synthetic'});p.recordLearning();return true;
    }`);
    const learning=await expectRoute("records",false);
    const preserved=await call("function(){return getCurrentPages().slice(-1)[0].data.text==='合成学习输入'}");
    if(!preserved||!learning.receipt||[list,add,learning].some(x=>x.theme!==theme.id))
      throw Error("Theme or draft changed "+theme.id);
    await call("function(){getCurrentPages().slice(-1)[0].setData({text:''});return true}");
    results.push({theme:theme.id,list,add,learning,preserved});
  }
  return results;
}
module.exports={scenes,assistedFixture,navigationLifecycle};
