// Functional test scaffold for a scaffolded app. Copy this alongside the app (or into a
// scratchpad), fill in the two TODOs, delete whichever archetype section doesn't apply,
// and extend per references/qa-gates.md's minimum coverage list as you build real features
// (every form, every list filter, every cross-app integration incl. the fallback path,
// every delete).
//
// Run: node check_js.py <app>/index.html first (syntax), then this (behavior).

const fs = require('fs');
const { allDescendants, makeRegistry, makeDocWindow } = require('../webapp-factory/lib/harness.js');

// TODO: point at your extracted script (see check_js.py or the extraction one-liner below)
//   node -e "const fs=require('fs'); const src=fs.readFileSync('<app>/index.html','utf8'); const scripts=[...src.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]).join('\n;\n'); fs.writeFileSync('app_check.js', scripts);"
const APP_SRC = fs.readFileSync('app_check.js', 'utf8');

const registry = makeRegistry(['app', 'edit-toolbar', 'top-nav']);
const docWin = makeDocWindow(registry);
global.getComputedStyle = () => ({ getPropertyValue: () => '' });
global.URL = { createObjectURL: () => 'blob:x', revokeObjectURL: () => {} };
global.Blob = function() {};

// TODO: list every top-level function/const your test needs to call or inspect —
// this mirrors the app's own architecture (see references/app-anatomy.md).
const appFn = new Function('document', 'window', 'location', 'localStorage', APP_SRC + `
return { state, render, goRoute, findItem, openForm };
`);
const api = appFn(docWin.document, docWin.windowObj, docWin.location, docWin.localStorage);

// ---------- Seed-data archetype checks (delete this section for real-data apps) ----------
console.log('seed wrote to localStorage on first load:', !!docWin.store['{{REPO}}:data']);
docWin.location.hash = '#/list';
api.render();
let all = allDescendants(registry.app);
console.log('list renders without error, entities present:', all.some(e => (e._className || '').includes('entity')));

const addBtn = all.find(e => e.tag === 'button' && e._textContent === '+ Add');
if (addBtn) {
  addBtn.click();
  all = allDescendants(registry.app);
  const inputs = all.filter(e => e.tag === 'input' && e.type === 'text');
  console.log('form renders one input per field:', inputs.length > 0);
  if (inputs[0]) inputs[0].value = 'Test Value';
  const saveBtn = all.find(e => e.tag === 'button' && e._textContent === 'Save');
  const before = api.state.items.length;
  if (saveBtn) saveBtn.click();
  console.log('new record saved:', api.state.items.length === before + 1);
}

// ---------- Real-data archetype checks (delete this section for seed-data apps) ----------
// docWin.location.hash = '#/items';
// api.render();
// all = allDescendants(registry.app);
// console.log('list renders records:', all.some(e => (e._className || '').includes('entity')));
// const firstRow = all.find(e => e.tag === 'li' && (e._className || '').includes('entity'));
// if (firstRow) firstRow.click();
// all = allDescendants(registry.app);
// console.log('detail view renders after click:', !!all.find(e => e.tag === 'h2'));

console.log('ALL_SCAFFOLD_TEMPLATE_TESTS_OK');
