// Reusable DOM-stub harness for this session's testing. require() and use fakeEl/collect/allDescendants/makeDocWindow.
function fakeEl(tag) {
  const el = {
    tag, _children: [], _listeners: {}, dataset: {}, style: {}, checked: false, value: '', type: '', files: [], selected: false, disabled: false,
    classList: { _set: new Set(), toggle(c,f){ if(f===undefined){ if(el.classList._set.has(c)) el.classList._set.delete(c); else el.classList._set.add(c);} else { f?el.classList._set.add(c):el.classList._set.delete(c);} sync(); }, add(c){el.classList._set.add(c); sync();}, remove(c){el.classList._set.delete(c); sync();}, contains(c){ return el.classList._set.has(c); } },
    _innerHTML: '', _textContent: '',
    appendChild(c){el._children.push(c); return c;},
    append(...cs){cs.forEach(c=>el._children.push(c));},
    insertBefore(newEl, ref){ const i = el._children.indexOf(ref); if (i === -1) el._children.push(newEl); else el._children.splice(i, 0, newEl); return newEl; },
    addEventListener(ev,fn){(el._listeners[ev]=el._listeners[ev]||[]).push(fn);},
    click(){(el._listeners['click']||[]).forEach(fn=>fn({stopPropagation(){}}));},
    dispatchChange(){(el._listeners['change']||[]).forEach(fn=>fn({target:el}));},
    dispatchSubmit(){(el._listeners['submit']||[]).forEach(fn=>fn({preventDefault(){}}));},
    focus(){}, select(){}, scrollIntoView(){},
    blur(){ (el._listeners['blur']||[]).forEach(fn=>fn()); },
    querySelector(sel){ const all=[]; collect(el,all); if(sel[0]==='.'){const c=sel.slice(1); return all.find(e=>(e._className||'').split(' ').includes(c))||null;} return all.find(e=>e.tag===sel && e!==el)||null; },
    querySelectorAll(sel){ const all=[]; collect(el,all); if(sel[0]==='.'){const c=sel.slice(1); return all.filter(e=>(e._className||'').split(' ').includes(c));} return all.filter(e=>e.tag===sel && e!==el); },
    insertAdjacentHTML(pos,html){el._innerHTML+=html; parseChildren(el);},
    getContext(){ return { scale(){}, clearRect(){}, fillRect(){}, fillText(){}, measureText(){return{width:0};}, set fillStyle(v){}, set textAlign(v){}, set font(v){} }; },
    parentElement: { clientWidth: 800 },
  };
  function sync(){ el._className = [...el.classList._set].join(' '); }
  Object.defineProperty(el, 'options', { configurable: true, get() { return el._children.filter(c => c.tag === 'option'); } });
  Object.defineProperty(el,'innerHTML',{configurable:true, get(){return el._innerHTML;}, set(v){el._innerHTML=v; el._children=[]; parseChildren(el);}});
  Object.defineProperty(el,'textContent',{configurable:true, get(){return el._textContent;}, set(v){el._textContent=v;}});
  Object.defineProperty(el,'className',{configurable:true, get(){return el._className||'';}, set(v){el._className=v; el.classList._set=new Set(String(v).split(/\s+/).filter(Boolean));}});
  Object.defineProperty(el, 'children', { configurable: true, get() {
    return new Proxy(el._children, { get(t,p){ if(p==='length')return t.length; if(typeof p==='string'&&/^\d+$/.test(p))return t[p]; if(p===Symbol.iterator)return t[Symbol.iterator].bind(t); return t[p];}});
  }});
  return el;
}
function collect(el,r){(el._children||[]).forEach(c=>{if(c){r.push(c);collect(c,r);}});}
function parseChildren(el){ const re=/<(\w+)([^>]*)>/g; let m; while((m=re.exec(el._innerHTML))){ if(m[1]==='option')continue; const c=fakeEl(m[1]); const cm=m[2].match(/class="([^"]*)"/); if(cm)c._className=cm[1]; el._children.push(c);} }
function allDescendants(root) { const all = []; collect(root, all); return all; }

function makeRegistry(ids) {
  const registry = {};
  ids.forEach(id => { registry[id] = fakeEl('div'); });
  return registry;
}

function makeDocWindow(registry) {
  const store = {};
  const localStorage = { getItem: k => store[k]||null, setItem: (k,v)=>{store[k]=v;} };
  let hash = '';
  const listeners = [];
  const location = { get hash(){return hash;}, set hash(v){hash=v; listeners.forEach(fn=>fn());} };
  const document = {
    getElementById(id) { return registry[id] || fakeEl('div'); },
    createElement(tag) { return fakeEl(tag); },
    createTextNode(t) { return { tag:'#text', _textContent:t }; },
    documentElement: { attrs:{}, setAttribute(k,v){this.attrs[k]=v;}, removeAttribute(k){delete this.attrs[k];} },
    addEventListener(ev,fn){ if(ev==='click') (document._clickListeners = document._clickListeners||[]).push(fn); },
    querySelectorAll() { return []; },
  };
  const windowObj = { self:{}, matchMedia: () => ({ matches:false }), addEventListener(ev,fn){ if(ev==='hashchange') listeners.push(fn); } };
  windowObj.top = windowObj.self;
  global.confirm = () => true;
  global.alert = (m) => { throw new Error('unexpected alert: ' + m); };
  return { document, windowObj, localStorage, location, store };
}

module.exports = { fakeEl, collect, allDescendants, makeRegistry, makeDocWindow, parseChildren };
