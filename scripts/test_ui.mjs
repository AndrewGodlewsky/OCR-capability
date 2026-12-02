// Exercise the actual page handlers without browser control or third-party dependencies.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import vm from 'node:vm';
import test from 'node:test';

const html = await readFile(new URL('../src/docjson/static/index.html', import.meta.url), 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
function element() {
  return {value:'',files:[],textContent:'',className:'',disabled:false,hidden:false,
    children:[],replaceChildren(){this.children=[];},append(child){this.children.push(child);}};
}
async function extractedPage() {
  const elements = new Map();
  const get = id => {if(!elements.has(id)) elements.set(id,element());return elements.get(id);};
  get('sample').value='invoice';get('variant').value='native';
  const result = {status:'accepted',payload:{id:'INV-1'},candidate:{id:'INV-1'},issues:[],
    evidence:{'/id':{page:1,text:'INV-1'}},pages:[{number:1,engine:'pdfplumber',text:'ID: INV-1'}],
    metadata:{page_count:1,seconds:0.1}};
  const context = vm.createContext({document:{getElementById:get,createElement:element},
    Blob,File,FormData,URL,setTimeout,
    fetch:async url => ({ok:true,json:async()=>url==='/v1/extract'?result:{type:'object'},
      blob:async()=>new Blob(['%PDF-fictional'])})});
  vm.runInContext(script,context);
  await get('load').onclick();await get('run').onclick();
  assert.equal(get('download').disabled,false);
  assert.equal(get('payload-download').hidden,false);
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
