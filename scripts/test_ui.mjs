// Exercise the actual page handlers without browser control or third-party dependencies.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import vm from 'node:vm';
import test from 'node:test';

const html = await readFile(new URL('../spikes/baseline/src/docjson/static/index.html', import.meta.url), 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
function element() {
  return {value:'',files:[],textContent:'',className:'',disabled:false,hidden:false,
    children:[],replaceChildren(){this.children=[];},append(child){this.children.push(child);}};
}
async function extractedPage(best=false) {
  const elements = new Map();
  const get = id => {if(!elements.has(id)) elements.set(id,element());return elements.get(id);};
  get('sample').value='invoice';get('variant').value='native';
  const result = {status:'accepted',payload:{id:'INV-1'},candidate:{id:'INV-1'},issues:[],
    evidence:{'/id':{page:1,text:'INV-1'}},pages:[{number:1,engine:'pdfplumber',text:'ID: INV-1'}],
    metadata:{page_count:1,seconds:0.1}};
  const bestResult = {...result,status:'best_effort',payload:null,data:{id:'INV-1'},
    fields:{'/id':{confidence:{score:0.9,kind:'model_score',calibrated:false}}},containers:{},
    validation:{valid:true},model:{status:'experimental_suggestions'}};
  const requests=[];
  const context = vm.createContext({document:{getElementById:get,createElement:element},
    Blob,File,FormData,URL,setTimeout,
    fetch:async (url,options) => {requests.push({url,options});return {ok:true,json:async()=>url==='/v1/extract-best-effort'?bestResult:url==='/v1/extract'?result:{type:'object'},
      blob:async()=>new Blob(['%PDF-fictional'])};}});
  vm.runInContext(script,context);
  await get('load').onclick();
  if(best){get('mode').value='best-effort';get('contract-kind').value='template';get('schema').value='{"id":""}';}
  await get('run').onclick();
  assert.equal(get('download').disabled,false);
  assert.equal(get('payload-download').hidden,best);
  get.requests=requests;
  get.setFetch=fn=>{context.fetch=fn;};
  return get;
}

test('changing the selected document invalidates its old accepted download', async()=>{
  const get=await extractedPage();
  get('sample').value='shipping-document';await get('load').onclick();
  assert.equal(get('download').disabled,true);
  assert.equal(get('payload-download').hidden,true);
  assert.equal(get('evidence').children.length,0);
  assert.ok(!get('payload').textContent.includes('INV-1'));
});

test('editing the schema invalidates previous results',async()=>{
  const get=await extractedPage();get('schema').value='{}';get('schema').oninput();
  assert.equal(get('download').disabled,true);
  assert.equal(get('payload-download').hidden,true);
});

test('best effort submits a template and never exposes accepted download',async()=>{
  const get=await extractedPage(true);
  const request=get.requests.at(-1);
  assert.equal(request.url,'/v1/extract-best-effort');
  assert.equal(request.options.body.get('template'),'{"id":""}');
  assert.equal(request.options.body.get('schema'),null);
  assert.equal(get('payload-download').hidden,true);
  assert.equal(get('data-download').hidden,false);
  assert.ok(get('field-metadata').textContent.includes('calibrated'));
  get('mode').value='strict';get('mode').onchange();
  assert.equal(get('data-download').hidden,true);
  assert.equal(get('download').disabled,true);
});

function deferred(){let resolve;const promise=new Promise(r=>{resolve=r;});return {promise,resolve};}

test('cannot extract old inputs while an example is loading',async()=>{
  const get=await extractedPage();const pending=deferred();const calls=[];
  get.setFetch(async(url)=>{calls.push(url);await pending.promise;return {ok:true,json:async()=>({type:'object'}),blob:async()=>new Blob(['%PDF-new'])};});
  const loading=get('load').onclick();
  const extracting=get('run').onclick();
  assert.ok(!calls.includes('/v1/extract'));
  pending.resolve();await loading;await extracting;
  assert.equal(get('download').disabled,true);
  assert.equal(get('payload-download').hidden,true);
});

test('late schema file cannot overwrite newer edited inputs',async()=>{
  const get=await extractedPage();const pending=deferred();
  get('schema-file').files=[{text:()=>pending.promise}];
  const loading=get('schema-file').onchange();
  get('schema').value='{"newer":true}';get('schema').oninput();
  pending.resolve('{"old":true}');await loading;
  assert.equal(get('schema').value,'{"newer":true}');
  assert.equal(get('download').disabled,true);
});
