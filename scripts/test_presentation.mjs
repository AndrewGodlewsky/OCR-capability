// Exercise the shipped controller without browser automation.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import vm from 'node:vm';
import test from 'node:test';

const html = await readFile(new URL('../docs/presentation/index.html', import.meta.url), 'utf8');
function setup(hash = '', content = html) {
  const script = content.match(/<script>([\s\S]*?)<\/script>/)[1];
  function element() {
    const classes = new Set();
    return {style:{},hidden:true,attrs:{},handlers:{},tagName:'DIV',
      classList:{toggle(k,v){if(v === undefined) v = !classes.has(k);v ? classes.add(k) : classes.delete(k);},contains:k=>classes.has(k)},
      setAttribute(k,v){this.attrs[k]=v;},addEventListener(k,v){this.handlers[k]=v;}};
  }
  const slides = Array.from({length:(content.match(/<section class="slide/g)||[]).length}, (_,i)=>{
    const el=element();el.querySelector=()=>({content:{textContent:`Note ${i+1}`}});return el;
  });
  const elements=new Map();
  const get=id=>{if(!elements.has(id)) elements.set(id,element());return elements.get(id);};
  const listeners={};
  const window={innerWidth:1280,innerHeight:720,location:{hash},history:{replaceState(a,b,c){window.location.hash=c;}},addEventListener(k,v){listeners[k]=v;}};
  const document={querySelectorAll:()=>slides,getElementById:get,body:element(),addEventListener(k,v){listeners[k]=v;}};
  vm.runInNewContext(script,{window,document,Date,URL,Blob,setTimeout});
  return {slides,get,window,listeners,key(key,tagName='DIV'){let prevented=false;listeners.keydown({key,target:{tagName},preventDefault(){prevented=true;}});return prevented;}};
}
test('all 16 slides ship inline, with embedded fonts and no external runtime resources',()=>{
  assert.equal((html.match(/<section class="slide/g)||[]).length,16);
  assert.ok(html.includes('data:font/ttf;base64,'));
  assert.ok(!/<(?:script|link|img)[^>]+(?:src|href)=["']https?:/i.test(html));
  assert.ok(html.includes('SIL OPEN FONT LICENSE'));
});
test('navigation clamps at boundaries and makes inactive slides inert',()=>{
  const p=setup();assert.equal(p.get('count').textContent,'1 / 16');
  assert.equal(p.get('prev').disabled,true);
  p.key('End');assert.equal(p.get('count').textContent,'16 / 16');
  assert.equal(p.get('next').disabled,true);p.key('ArrowRight');
  assert.equal(p.get('count').textContent,'16 / 16');
  assert.ok(p.slides.slice(0,-1).every(s=>s.inert && s.attrs['aria-hidden']==='true'));
  p.key('Home');p.get('next').onclick();assert.equal(p.get('noteText').textContent,'Note 2');
});
test('deep links and notes update without reflowing the 16:9 stage',()=>{
  const p=setup('#9');assert.equal(p.get('count').textContent,'9 / 16');
  assert.equal(p.get('deckStage').style.transform,'translate(0px,0px) scale(0.6666666666666666)');
  p.window.innerWidth=390;p.window.innerHeight=844;p.listeners.resize();
  assert.ok(p.get('deckStage').style.transform.includes('scale(0.203125)'));
  p.key('n');assert.equal(p.get('notes').hidden,false);
  p.key('Escape');assert.equal(p.get('notes').hidden,true);
});
test('editing and focused controls do not accidentally advance slides',()=>{
  const p=setup();p.key('e');p.key('ArrowRight');
  assert.equal(p.get('count').textContent,'1 / 16');
  p.key('Escape');p.key(' ','BUTTON');assert.equal(p.get('count').textContent,'1 / 16');
  assert.equal(p.key(' '),true);assert.equal(p.get('count').textContent,'2 / 16');
});
test('swipes work and denied local-file history does not break navigation',()=>{
  const p=setup();p.window.history.replaceState=()=>{throw new Error('blocked');};
  p.get('deckStage').handlers.touchstart({touches:[{clientX:200}]});
  p.get('deckStage').handlers.touchend({changedTouches:[{clientX:80}]});
  assert.equal(p.get('count').textContent,'2 / 16');
});

const comparison = await readFile(new URL('../docs/presentation/comparison.html', import.meta.url), 'utf8');
const measured = JSON.parse(await readFile(new URL('../docs/benchmarks/layout-semantic-v2.json', import.meta.url), 'utf8'));
test('comparison deck contains complete measured results and offline resources',()=>{
  assert.equal(measured.complete,true);
  assert.equal(measured.cases.length,34);
  assert.equal((comparison.match(/<section class="slide/g)||[]).length,8);
  assert.ok(comparison.includes('data:font/ttf;base64,'));
  assert.ok(!/<(?:script|link|img)[^>]+(?:src|href)=["']https?:/i.test(comparison));
  for(const group of ['originals','variants']) {
    const s=measured.summary[group].grounded;
    assert.ok(comparison.includes(`${s.correct_fields} / ${s.expected_fields}`));
  }
  const ids=[...comparison.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
  assert.equal(ids.length,new Set(ids).size);
  assert.equal(comparison.match(/<script>([\s\S]*?)<\/script>/)[1],html.match(/<script>([\s\S]*?)<\/script>/)[1]);
});
test('comparison controller uses eight-slide boundaries and its own notes',()=>{
  const p=setup('#8',comparison);
  assert.equal(p.get('count').textContent,'8 / 8');
  assert.equal(p.get('next').disabled,true);
  p.key('Home');assert.equal(p.get('count').textContent,'1 / 8');
  p.get('next').onclick();assert.equal(p.get('noteText').textContent,'Note 2');
  assert.ok(p.slides[0].inert);
});

const confidence = await readFile(new URL('../docs/presentation/confidence.html', import.meta.url), 'utf8');

const azure = await readFile(new URL('../docs/azure/presentation.html', import.meta.url), 'utf8');
test('Azure management deck has twenty offline slides and the verified controller',()=>{
  assert.equal((azure.match(/<section class="slide/g)||[]).length,20);
  assert.equal(azure.match(/<script>([\s\S]*?)<\/script>/)[1],html.match(/<script>([\s\S]*?)<\/script>/)[1]);
  assert.ok(!/<(?:script|link|img)[^>]+(?:src|href)=["']https?:/i.test(azure));
  assert.ok(azure.includes('data:font/ttf;base64,'));
  assert.ok(azure.includes('SIL OPEN FONT LICENSE'));
});
test('Azure slide navigation, notes and narrow-screen scaling use the complete deck',()=>{
  const p=setup('#20',azure); assert.equal(p.get('count').textContent,'20 / 20');
  assert.equal(p.get('next').disabled,true); p.key('Home');
  assert.equal(p.get('count').textContent,'1 / 20'); p.key('n');
  assert.equal(p.get('notes').hidden,false);
  p.window.innerWidth=390;p.window.innerHeight=844;p.listeners.resize();
  assert.ok(p.get('deckStage').style.transform.includes('scale(0.203125)'));
});
const confidenceA = JSON.parse(await readFile(new URL('../docs/benchmarks/field-confidence-v2-a.json', import.meta.url), 'utf8'));
const confidenceC = JSON.parse(await readFile(new URL('../docs/benchmarks/field-confidence-v2-c.json', import.meta.url), 'utf8'));
const confidenceFit = JSON.parse(await readFile(new URL('../docs/benchmarks/field-confidence-v2-calibration.json', import.meta.url), 'utf8'));
const confidenceAudit = JSON.parse(await readFile(new URL('../docs/security/spike3-runtime-audit.json', import.meta.url), 'utf8'));
test('field-confidence briefing uses completed evidence and no external runtime assets',()=>{
  assert.equal(confidenceA.complete,true);assert.equal(confidenceC.complete,true);
  assert.equal(confidenceA.cases.length,34);assert.equal(confidenceC.cases.length,34);
  assert.equal(confidenceAudit.status,'complete');
  assert.equal((confidence.match(/<section class="slide/g)||[]).length,8);
  assert.ok(confidence.includes('data:font/ttf;base64,'));
  assert.ok(!/<(?:script|link|img)[^>]+(?:src|href)=["']https?:/i.test(confidence));
  const values=confidenceA.summary.originals;
  assert.ok(confidence.includes(`${values.proposal.correct_fields} / ${values.proposal.expected_fields}`));
  assert.ok(confidence.includes(`${values.grounded.correct_fields} / ${values.grounded.expected_fields}`));
  assert.equal(confidenceFit.artifact.status,'unavailable');
  assert.ok(confidence.includes('Production probabilities remain unavailable'));
  const ids=[...confidence.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
  assert.equal(ids.length,new Set(ids).size);
});
test('field-confidence deck uses the verified controller and eight-slide bounds',()=>{
  assert.equal(confidence.match(/<script>([\s\S]*?)<\/script>/)[1],html.match(/<script>([\s\S]*?)<\/script>/)[1]);
  const p=setup('#8',confidence);assert.equal(p.get('count').textContent,'8 / 8');
  p.key('Home');assert.equal(p.get('count').textContent,'1 / 8');
});
