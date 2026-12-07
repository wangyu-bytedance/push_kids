const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const repo = '/Users/bytedance/Documents/push_kids';
const { listThemes } = require(repo + '/apps/miniprogram/presentation/theme/registry');
const { current, byBaseline } = require(repo + '/tools/frontend_viewports.json');
const width = Number(process.argv[2]);
const port = Number(process.argv[3] || 9662);
const smoke = process.argv.includes('--smoke');
const skipCapture = process.argv.includes('--no-screens');
const output = process.argv.find((value) => value.startsWith('--output='))?.split('=')[1];
const out = path.join(__dirname, output || (smoke ? 'smoke' : String(width)));
fs.mkdirSync(out, { recursive: true });

const socket = new WebSocket(`ws://127.0.0.1:${port}`), pending = new Map();
let seq = 0;
socket.onmessage = ({ data }) => {
  const response = JSON.parse(data), entry = pending.get(response.id);
  if (entry) { pending.delete(response.id); entry(response); }
};
function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = String(++seq);
    const timeout = setTimeout(() => { pending.delete(id); reject(Error(method + ' timed out')); }, method === 'App.captureScreenshot' ? 1800 : 9000);
    pending.set(id, (m) => { clearTimeout(timeout); m.error ? reject(Error(JSON.stringify(m.error))) : resolve(m.result); });
    socket.send(JSON.stringify({ id, method, params }));
  });
}
const call = async (fn, ...args) => (await send('App.callFunction', { functionDeclaration: fn, args })).result;
const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const selectors = ['.curriculum-note', '.curriculum-trigger', '.curriculum-title', '.curriculum-trail', '.curriculum-status', '.curriculum-panel',
  '.curriculum-label', '.curriculum-copy', '.curriculum-source', '.curriculum-source-text', '.curriculum-action', '.curriculum-actions', '.curriculum-textarea', '.pk-cta-bar', '.rec-kn', '.kn-ev'];
const native = `function(selectors){return new Promise(done=>{
  const page = getCurrentPages().slice(-1)[0], window = wx.getWindowInfo();
  const query = wx.createSelectorQuery();
  selectors.forEach(selector => query.selectAll(selector).boundingClientRect());
  query.selectViewport().scrollOffset();
  query.exec(rows=>done({route:page.route,theme:page.data.theme.id,window,base:wx.getAppBaseInfo().SDKVersion,
   nodes:selectors.flatMap((selector,i)=>(rows[i]||[]).map(node=>({selector,...node}))),
   scroll:rows[selectors.length],saving:page.data.saving,error:page.data.saveError}));
});}`;
const scroll = `function(){return new Promise(done=>wx.createSelectorQuery().select('.curriculum-note').boundingClientRect().selectViewport().scrollOffset().exec(rows=>{
  if (!rows[0]) return done(false);
  wx.pageScrollTo({scrollTop:Math.max(0,rows[0].top+rows[1].scrollTop-105),duration:0,complete:()=>done(true)});
}));}`;
const scene = `async function(theme, state) {
  const page=getCurrentPages().slice(-1)[0];
  const pureReview=state==='review-history', history=state==='history'||pureReview, review=state==='general-reference', old=state==='legacy';
  if(page.releaseCurriculumNativeSave) page.releaseCurriculumNativeSave();
  getApp().theme.setTheme(theme);
  const submission={id:'synthetic-note',child_id:'synthetic',source:'manual',state:history||old?'confirmed':'pending_confirmation',
    input_text:'练习辨读 ai、ei、ui。',time_label:'11 月 14 日 19:20', submitted_label:'11 月 14 日 19:20'};
  const confirmation = page.route === 'pages/submission/confirm';
  wx.setNavigationBarTitle({title: confirmation ? (history||old ? '学习记录' : '确认学习内容') : (history||old ? '学习记录详情' : '待处理记录')});
  const status=state==='unverified'?'unverified':state==='grade-reference'?'grade_reference':review||history?'general_reference':'textbook';
  const item={id:'synthetic-note-id',status,summary:review||history?'常规 cat → cats 与 bus → buses，不规则 tooth → teeth、child → children。':'辨读 ai、ei、ui。用一段比较长的中文检查换行和主题对比，跨行检查英文分段。',
    extension:'词语练习可试着读小船、船头、轮船，还能对照 -n / -ng 和 baby-to-babies。'.repeat(2),prompt:'读一读，再比较每组词。',
    sources:[{title:'小学语文拼音单元修订研究与教材版本中的练习栏目说明',url:'https://www.pep.com.cn/textbook.pdf',kind:status==='textbook'?'textbook':'reference',support:'both',book:'统编教材语文',volume:'上册',unit:'汉语拼音'}]};
  const draftPoint={name:'复韵母 ai、ei、ui',subject_name:'语文',category:'拼音',review_method:'口头回顾',estimated_minutes:3,
    direct_evidence:[{source:'parent_text',detail:'练习辨读 ai、ei、ui。'}]};
  page.applyThemePresentationFixture(JSON.stringify({loading:false, id:submission.id, submission, readOnly:history||old, editing:!history&&!old, canWrite:!history,
    statusLabel:history||old?'已确认':'待家长确认', statusTone:history||old?'suc':'att', titleText:'文字记录'}));
  if(history||old){
    page.setData({detailView:{hasRecord:true,summary:'整理了本次回看的内容。',knowledgeCount:2,curriculumReviews:[],
      knowledge:[{id:'known',name:'名词复数形式和常用词汇',category:'英语', evidence:'家长文字：回看英语中的词形变化。'},
        {id:'legacy',name:'旧条目',category:'语文',evidence:'家长文字：朗读一则小故事。'}]}});
    if(history){
      await page.prepareDraft({...submission,proposal:{summary:'材料',subject_name:'语文',knowledge_points:[draftPoint]},curriculum_notes:[{...item,knowledge_index:0}]},false);
      const note=page.data.proposal.knowledge_points[0].curriculum;
      const display={...note,targetName:'名词复数形式和常用词汇'};
      if (pureReview) page.setData({editing:false,proposal:null,detailView:{hasRecord:false,hasCurriculumReviews:true,knowledge:[],curriculumReviews:[
        {key:note.id,name:'名词复数形式和常用词汇',subjectName:'英语',curriculum:display}]}});
      else {
        const first=page.data.detailView.knowledge[0];
        page.setData({editing:false,proposal:null,'detailView.knowledge[0]':{...first,curriculum:display}});
      }
    }
    return;
  }
  const proposal={summary:'练习韵母辨读',subject_name:'语文',subject_kind:'learning',source:'文字',knowledge_points:review?[]:[draftPoint],
    todo_matches:review?[{review_id:'review',knowledge_name:'名词复数',subject_name:'英语',match_kind:'history_item',evidence:'家长文字'}]:[]};
  await page.prepareDraft({...submission,proposal,curriculum_notes:[{...item,...(review?{review_id:'review'}:{knowledge_index:0})}]},false);
}`;

async function click(selector, occurrence = 0) {
  const { pageId } = await send('App.getCurrentPage');
  const res = await send('Page.getElements', { pageId, selector });
  const item = res.elements[occurrence];
  if (!item) throw Error(`No native element ${selector}`);
  await send('Element.tap', { pageId, elementId: item.elementId });
  await pause(65);
}

const action = `function(name){const p=getCurrentPages().slice(-1)[0];
  const ev={currentTarget:{dataset:{id:'synthetic-note-id',field:'summary'}},detail:{value:'家长编辑。'}};
  if(name==='saving'){
    p.postConfirm=()=>new Promise((resolve)=>{p.releaseCurriculumNativeSave=resolve;});
    p.afterConfirm=()=>{};p.confirmDraft();
  }else if(name==='retry'){
    p.postConfirm=async()=>{throw Error('暂时未保存');};p.inputCurriculum(ev);p.finishCurriculum(ev);p.confirmDraft();
  } else if(name==='theme'){
    const before=p.data.proposal.knowledge_points[0].curriculum;
    const start=p.data.theme.id, next=start==='tech'?'original':'tech';
    const changed=getApp().theme.setTheme(next); const stored=wx.getStorageSync('pk.theme.v1');
    const retained=p.data.proposal.knowledge_points[0].curriculum;
    getApp().theme.setTheme(start);
    return {changed,stored,retained:before.open===retained.open && before.editFields[0].value===retained.editFields[0].value};
  } else if(name==='prepare-copy') {
    p.curriculumFixtureClipboard=wx.setClipboardData;
    p.curriculumFixtureToast=wx.showToast;
    p.curriculumFixtureLastClipboard=null;
    p.curriculumFixtureLastToast=null;
    wx.setClipboardData=(options)=>{p.curriculumFixtureLastClipboard=options.data;options.success();};
    wx.showToast=(options)=>{p.curriculumFixtureLastToast=options.title;};
    return true;
  } else if(name==='read-copy') {
    wx.setClipboardData=p.curriculumFixtureClipboard;
    wx.showToast=p.curriculumFixtureToast;
    return {data:p.curriculumFixtureLastClipboard,title:p.curriculumFixtureLastToast};
  }
  return true;
}`;

function validate(measured, state) {
  const { nodes, window } = measured, errors = [];
  const note = nodes.find((node) => node.selector === '.curriculum-note');
  if (state === 'legacy') return note ? ['legacy note rendered'] : [];
  if (!note) return ['missing note'];
  for (const node of nodes.filter(({ selector }) => selector.startsWith('.curriculum-'))) {
    const { selector, width, height, left, right, fontSize } = node;
    if (left < note.left - 1 || right > note.right + 1 || left < -1 || right > window.screenWidth + 1) errors.push(`containment ${selector}`);
    if (['.curriculum-trigger','.curriculum-action','.curriculum-textarea'].includes(selector) && (height < 43 || width < 43)) errors.push(`tap size ${selector} ${width}×${height}`);
    if (selector === '.curriculum-trigger' && Math.abs(width - note.width) > 1) errors.push(`disclosure width ${width} vs ${note.width}`);
    if (['.curriculum-title','.curriculum-copy','.curriculum-status','.curriculum-label','.curriculum-textarea'].includes(selector) && fontSize && parseFloat(fontSize) < 14) errors.push(`font size ${selector} ${fontSize}`);
  }
  const trigger = nodes.some(({selector}) => selector === '.curriculum-trigger');
  const panel = nodes.some(({selector}) => selector === '.curriculum-panel');
  const textareas = nodes.filter(({selector}) => selector === '.curriculum-textarea');
  const copies = nodes.filter(({selector}) => selector === '.curriculum-copy');
  if (trigger === ['unverified', 'removed'].includes(state)) errors.push('disclosure visibility');
  if (panel === ['collapsed','unverified'].includes(state)) errors.push('panel visibility');
  if (textareas.length !== (state==='editing'?3:0)) errors.push('editable field count');
  if (['textbook','grade-reference','general-reference','history','review-history','saving','retry','restored','copy'].includes(state) && copies.length < 4) errors.push('expanded field text absent');
  if ((state === 'saving') !== !!measured.saving) errors.push('saving state');
  if ((state === 'retry') !== !!measured.error) errors.push('retry state');
  const get = (name) => nodes.find(({selector}) => selector === name);
  const title=get('.curriculum-title'), trail=get('.curriculum-trail');
  if (title && trail && (trail.left - title.right < 5)) errors.push('disclosure label/status clearance');
  const sourceText=get('.curriculum-source-text'), sourceAction=nodes.find(({dataset}) => dataset.source === 0);
  if (sourceText && sourceAction && sourceAction.left - sourceText.right < 5) errors.push('citation and copy action clearance');
  if (state === 'editing') {
    const links=nodes.filter(({selector}) => selector === '.curriculum-action');
    for (let i=1;i<links.length;i++) if (links[i].left - links[i-1].right < 8) errors.push('editor action separation');
  }
  return errors;
}

async function waitForHost(host) {
  for (let i=0; i<30; i++) {
    const ready = await call('function(host){const p=getCurrentPages().slice(-1)[0];return p.route===host && typeof p.prepareDraft==="function";}', host);
    if (ready) return;
    await pause(150);
  }
  throw Error('Native host failed to load: '+host);
}

async function run() {
  const summary = [];
  let route = await call('function(){return getCurrentPages().slice(-1)[0].route;}');
  const routes = ['pages/submission/confirm','pages/record-detail/index'];
  const allStates = ['collapsed','textbook','grade-reference','general-reference','unverified','editing','removed','saving','retry','history','legacy'];
  const only = process.argv.find((value) => value.startsWith('--state='))?.split('=')[1];
  const states = only ? [only] : allStates;
  for (const host of smoke ? routes.slice(0,1) : routes) {
    if (route !== host) {
      await call('function(route){wx.reLaunch({url:"/"+route});return true;}', host);
      route = host;
    }
    await waitForHost(host);
    for (const {id} of smoke || process.argv.includes('--one-theme') ? listThemes().slice(0,1) : listThemes()) {
      for (const state of smoke ? ['textbook','editing','removed','saving','retry'] : states) {
        const name = `${host.split('/')[1]}--${id}--${state}`;
        try {
          await call(scene, id, state);
          await pause(45);
          await call(scroll);
          await pause(35);
          if (!['collapsed','unverified','legacy'].includes(state) && !process.argv.includes('--stay-closed')) await click('.curriculum-trigger');
          if (['editing','removed','retry','restored'].includes(state)) await click('.curriculum-action', 1);
          if (['removed','restored'].includes(state)) await click('.curriculum-action', 2);
          if (state==='restored') await click('.curriculum-action');
          if (['saving','retry'].includes(state)) await call(action, state);
          let copied;
          if (state==='copy') {
            await call(action, 'prepare-copy');
            try { await click('.curriculum-action'); }
            finally { copied = await call(action, 'read-copy'); }
          }
          let preference;
          if (state==='editing') preference = await call(action, 'theme');
          await pause(70);
          const result = await call(native, selectors);
          if (result.window.screenWidth !== width || result.window.screenHeight !== byBaseline[current][width] || result.route !== host || result.theme !== id) throw Error('viewport, host or theme mismatch');
          result.errors = validate(result,state);
          if (copied) {
            result.copied = copied;
            if (copied.data!=='https://www.pep.com.cn/textbook.pdf' || copied.title!=='已复制链接') result.errors.push('copy behavior');
          }
          if (preference) {
            result.preference = preference;
            if (!preference.retained || !preference.changed.persisted || preference.stored.id!==preference.changed.id) result.errors.push('theme switch mutated editing state');
          }
          if (!skipCapture) try {
            const png = await send('App.captureScreenshot');
            const bytes = Buffer.from(png.data, 'base64');
            result.screenshot = name + '.png';
            result.screenshotSha256 = createHash('sha256').update(bytes).digest('hex');
            fs.writeFileSync(path.join(out,name+'.png'),bytes);
          } catch (error) { result.screenshotError = error.message; }
          fs.writeFileSync(path.join(out,name+'.json'), JSON.stringify(result,null,2)+'\n');
          summary.push({name, errors:result.errors, screenshot:result.screenshot||null, screenshotError:result.screenshotError});
        }catch(error){ summary.push({name,errors:[error.message],screenshot:null}); }
        console.log(JSON.stringify(summary.at(-1)));
        fs.writeFileSync(path.join(out,'summary.json'), JSON.stringify(summary,null,2)+'\n');
      }
    }
  }
}

socket.onopen = () => run().then(()=>socket.close(),(error)=>{console.error(error);socket.close();process.exitCode=1;});
socket.onerror = () => { console.error('Automation socket error'); process.exitCode=1; };
