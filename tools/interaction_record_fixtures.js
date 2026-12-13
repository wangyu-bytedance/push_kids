// Offline presentation inputs only. Real record/receipt controllers are never copied here.
const scenes = [
  "record-learning-empty", "record-learning-text", "record-learning-one", "record-learning-nine",
  "record-learning-legacy", "record-learning-failed", "record-mistake-empty", "record-mistake-one",
  "record-mistake-nine", "record-mistake-viewer", "record-mistake-processing", "record-mistake-receipt",
  "record-mistake-pending", "record-mistake-missing", "record-mistake-detail", "record-mistake-photo",
  "record-mistake-learn", "record-mistake-failed"
];
const assets = [
  "record-books.webp", "record-camera.webp", "settings-activity.png", "settings-daily.png",
  "settings-travel.png", "calendar-still-life.png", "report-growth.png"
].map(name => "/assets/illustrations/" + name).concat(["/assets/themes/garden.jpg", "/assets/themes/ocean.jpg"]);
const child = {id:"synthetic",name:"小满",avatar:"满",active:true};
const subject = {id:"math",name:"数学"};
const entry = (id,state,label) => ({item_id:id,number:id,state,label,stem:"计算 3 × 4。",
  preview:"计算 3 × 4。",answer:null,can_decide:state!=="saved"});
const saved = {...entry("1","saved","AI 判错"),question_id:"synthetic-question",attempt_id:"synthetic-attempt"};
const pending = entry("2","pending","请家长核对");
const missing = entry("3","incomplete","待补图");
const excluded = entry("4","excluded","未收录 · 补选");
const detail = {id:saved.question_id,child_id:child.id,attempt_id:saved.attempt_id,revision:4,
  input_id:"synthetic-batch",item_id:"1",expected_revision:3,can_decide:true,
  question:"计算 3 × 4。",answer:null,reason:null,reference_answer:"12",basis:"ai_checked",evidence:"AI 判错",
  expected:"12",explanation:"3个4相加得到12，原作答与参考结果不一致。",
  sources:[{id:"synthetic-photo"}],links:[{concept_id:"synthetic-concept",name:"乘法",point:"乘法的意义"}]};

function fixture(name) {
  if (!scenes.includes(name)) throw Error("Unknown interaction records scene: " + name);
  const mistakeMode=name.startsWith("record-mistake-");
  const data={loading:false,error:"",children:[child],childId:child.id,childIndex:0,canWrite:true,
    mistakeMode,text:"",hasText:false,photos:[],saving:false,uploadProgress:0,submitError:"",
    autoEnabled:true,resultTitle:"",submittedId:"",anotherEvent:false,pendingCount:0,
    voiceState:"idle",voiceBusy:false,voiceOverflowOpen:false,voiceOverflowText:"",uploadArtFailed:false,
    gradeConfirmation:null,gradeConfirmationVisible:false,
    m:{photos:[],regions:[],numbers:"",index:0,page:0,subjects:[subject],mode:"assisted",assisted:true,
      question:"",answer:"",note:"",error:"",receipt:null,busy:false,again:false,recovery:false,
      focus:null,detail:null,detailLoading:false,learnOpen:false,learnConfirmed:false,notice:""}};
  const expected={counts:{".m-switch":1,".record-cta":1},minCounts:{".btn":1},
    hidden:[".time-card"],nativeDevice:"SYNTHETIC_ONLY"};
  const photos=name.endsWith("-nine")?assets:name.endsWith("-one")?[assets[0]]:[];
  if (mistakeMode) data.m.photos=photos;
  else data.photos=photos;
  if (name==="record-learning-text" || name==="record-learning-legacy") {
    data.text="今天学习了乘法的意义。";data.hasText=true;
  }
  if (name==="record-learning-legacy") data.autoEnabled=false;
  if (name==="record-learning-failed") {
    data.text="学习了分与合";data.hasText=true;data.submitError="提交未完成，材料已保留";
    expected.minCounts[".btn"]=2;
  }
  if (mistakeMode && !["record-mistake-empty","record-mistake-one","record-mistake-nine","record-mistake-viewer"].includes(name)) {
    data.m.photos=[assets[0]];
    data.m.receipt={id:"synthetic-batch",revision:3,phase:"partial",entries:[saved,pending,missing,excluded],
      saved_ids:[saved.question_id],pending:["2","3"],saved_count:1,pending_count:1,incomplete_count:1,excluded_count:1};
    expected.counts[".record-cta"]=0;
  }
  if (name==="record-mistake-viewer") {
    data.canWrite=false;expected.counts[".record-cta"]=0;expected.minCounts={};
  }
  if (name==="record-mistake-processing") {
    data.m.busy=true;data.m.receipt.phase="processing";
  }
  if (name==="record-mistake-pending") data.m.focus=pending;
  if (name==="record-mistake-missing") data.m.focus=missing;
  if (["record-mistake-detail","record-mistake-photo","record-mistake-learn"].includes(name)) {
    data.m.focus=saved;data.m.detail=detail;
    expected.minCounts[".btn"]=4;
  }
  if (name==="record-mistake-learn") {
    data.m.learnOpen=true;data.m.learnDate="2026-12-12";data.m.learnToday="2026-12-12";
    expected.counts[".pk-sheet"]=1;expected.counts[".m-learn-close"]=1;
    expected.learnConfirmed=false;
  }
  if (data.m.focus) {
    expected.counts[".pk-sheet"]=1;
    expected.counts[".m-detail-sheet"]=data.m.learnOpen?0:1;
    expected.counts[".m-detail-close"]=data.m.learnOpen?0:1;
  }
  if (name==="record-mistake-failed") {
    data.m.error="识别未完成，可重试或直接填写。";data.m.recovery=true;
    data.m.receipt={id:"synthetic-batch",revision:1,phase:"failed",entries:[],saved_ids:[],pending:[]};
    expected.counts[".record-cta"]=1;
  }
  if (photos.length) expected.counts[".pimg"]=photos.length;
  if (name.endsWith("-empty")) expected.counts[".up-tile"]=1;
  const item={name,route:"pages/records/index",data,category:"interaction",expected};
  // The system image viewer has no serializable page-data equivalent. The runner
  // may perform this native wx action; without it this case proves the source CTA only.
  if (name==="record-mistake-photo") item.nativeAction={method:"previewImage",args:[{current:assets[0],urls:[assets[0]]}]};
  return JSON.parse(JSON.stringify(item));
}
module.exports={scenes,fixture};
