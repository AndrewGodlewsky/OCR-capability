import { readFile } from 'node:fs/promises';
import vm from 'node:vm';
import test from 'node:test';
import assert from 'node:assert/strict';

const context = {};
vm.runInNewContext(await readFile(new URL('../docs/azure/cost-model.js', import.meta.url), 'utf8'), context);
const defaults = { pages: 10000, inputTokens: 10000, outputTokens: 2000, inputRate: 1.925,
  outputRate: 15.4, extractionRate: 5, contextRate: 1, retryPercent: 10, platform: 1500,
  pagesPerDocument: 4, reviewPercent: 20, reviewMinutes: 3, reviewerRate: 40 };
const close = (actual, expected) => assert.ok(Math.abs(actual - expected) < 1e-7, `${actual} != ${expected}`);
test('cost includes every processing attempt and separate document-based human review', () => {
  const r = context.AzureCost.estimate(defaults);
  close(r.attemptPages, 11000); close(r.processing, 616.55);
  close(r.cloud, 2116.55); close(r.reviewHours, 25); close(r.review, 1000);
  close(r.total, 3116.55);
});
test('zero volume keeps allocated platform cost but no processing or reviewer cost', () => {
  const r = context.AzureCost.estimate({...defaults, pages: 0});
  close(r.processing, 0); close(r.review, 0); close(r.total, 1500);
  assert.equal(r.perPage, null);
});
test('tokens scale separately and retries do not multiply human-review documents', () => {
  const a = context.AzureCost.estimate(defaults);
  const b = context.AzureCost.estimate({...defaults, retryPercent: 0, inputTokens: 0, outputTokens: 0});
  close(b.processing, 60); close(a.review, b.review);
});
test('invalid, nonfinite, and nonsensical calculator inputs fail visibly', () => {
  for (const change of [{pages:-1}, {inputRate:NaN}, {reviewPercent:101}, {pagesPerDocument:0}, {retryPercent:Infinity}]) {
    assert.throws(() => context.AzureCost.estimate({...defaults, ...change}));
  }
});

const proposal = await readFile(new URL('../docs/azure/proposal.html', import.meta.url), 'utf8');
test('delivered proposal embeds the tested model and never loads external runtime resources', async () => {
  const model = await readFile(new URL('../docs/azure/cost-model.js', import.meta.url), 'utf8');
  assert.ok(proposal.replace(/\r\n/g,'\n').includes(model.replace(/\r\n/g,'\n')));
  assert.ok(proposal.includes('data:font/ttf;base64,'));
  assert.ok(!/<(?:script|link|img|iframe)[^>]+(?:src|href)=["']https?:/i.test(proposal));
  assert.ok(!/\b(?:fetch|XMLHttpRequest|WebSocket|sendBeacon)\s*\(/.test(proposal));
  assert.ok(proposal.includes('SIL OPEN FONT LICENSE'));
  const ids = [...proposal.matchAll(/\bid="([^"]+)"/g)].map(m => m[1]);
  assert.equal(ids.length, new Set(ids).size);
  for (const [, target] of proposal.matchAll(/href="#([^"]+)"/g)) assert.ok(ids.includes(target), target);
});
test('actual embedded controls recalculate, clear stale totals on invalid input and reset', () => {
  const inputs = [...proposal.matchAll(/<input name="([^"]+)"[^>]*value="([^"]+)"/g)].map(m=>({name:m[1],value:m[2],initial:m[2]}));
  const elements = new Map();
  const element = id => { if(!elements.has(id)) elements.set(id,{textContent:'',handlers:{},addEventListener(k,v){this.handlers[k]=v;}}); return elements.get(id); };
  const form = element('costForm');
  form.querySelectorAll = () => inputs;
  form.reset = () => inputs.forEach(i=>i.value=i.initial);
  const c = {document:{getElementById:element},Intl};
  vm.runInNewContext(proposal.match(/<script>([\s\S]*?)<\/script>/)[1],c);
  assert.equal(element('totalValue').textContent,'$3,116.55');
  inputs.find(i=>i.name==='pages').value=''; form.handlers.input();
  assert.equal(element('totalValue').textContent,'—');
  assert.match(element('costError').textContent,/Invalid pages/);
  element('resetCosts').handlers.click();
  assert.equal(element('totalValue').textContent,'$3,116.55');
});
test('source-backed scenario table and policy qualifications remain in the delivered proposal', () => {
  for(const value of ['$179.01','$616.55','$1,458.00','$61,655.00','shadow mode','reasoning tokens','Model abuse-monitoring data','separate blob and queue private endpoints']) assert.ok(proposal.includes(value),value);
});
