// procibattle GUI: browse kits, edit an asset or recipe with a live 3D preview,
// and build packs. Talks to the JSON API in procibattle/gui/server.py.

import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { TransformControls } from 'three/addons/controls/TransformControls.js';

const $ = (sel) => document.querySelector(sel);
const FORMAT = 'procibattle.recipe/1';
const DEG = Math.PI / 180;

// --------------------------------------------------------------------------- helpers

function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'class') el.className = v;
    else if (k in el && typeof v !== 'string') el[k] = v;
    else el.setAttribute(k, v === true ? '' : v);
  }
  for (const kid of kids.flat()) if (kid !== null && kid !== undefined && kid !== false)
    el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  return el;
}

function status(text, bad = false) {
  const el = $('#status');
  el.textContent = text;
  el.classList.toggle('bad', bad);
}

async function call(method, path, body) {
  const res = await fetch(path, {method, headers: body ? {'Content-Type': 'application/json'} : {},
                                 body: body ? JSON.stringify(body) : undefined});
  if (!res.ok) {
    let msg = res.statusText;
    try { msg = (await res.json()).error; } catch { /* not json */ }
    throw new Error(msg);
  }
  return res.headers.get('Content-Type').includes('json') ? res.json() : res.blob();
}

const clone = (x) => JSON.parse(JSON.stringify(x));
const sanitize = (name) => name.replace(/\s/g, '_').replace(/[\[\]\.:\/]/g, '');  // as three.js names nodes

function debounce(fn, ms) {
  let t;
  return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); };
}

// --------------------------------------------------------------------------- state

const state = {
  cat: null,          // /api/kits
  assets: new Map(),  // id -> asset info
  kit: null,          // browse filter
  spec: null,         // {asset, variant, seed, params} being edited
  recipe: null,       // the recipe being edited, or null
  step: -1,           // the selected recipe step
  meta: null,         // summary of the last build
  glb: null,          // its bytes, for download
  pack: [],           // pack items
};

// --------------------------------------------------------------------------- viewer

class Viewer {
  constructor(canvas) {
    this.canvas = canvas;
    this.renderer = new THREE.WebGLRenderer({canvas, antialias: true});
    this.renderer.setPixelRatio(window.devicePixelRatio);
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x1b1e24);
    this.camera = new THREE.PerspectiveCamera(40, 1, 0.05, 2000);
    this.camera.position.set(8, 6, 10);
    this.controls = new OrbitControls(this.camera, canvas);
    this.controls.enableDamping = true;
    this.scene.add(new THREE.HemisphereLight(0xdfe8ff, 0x30343e, 1.6));
    const sun = new THREE.DirectionalLight(0xffffff, 2.0);
    sun.position.set(5, 10, 7);
    this.scene.add(sun);
    this.grid = new THREE.GridHelper(40, 20, 0x3fd0e8, 0x30343e);
    this.grid.material.opacity = 0.35;
    this.grid.material.transparent = true;
    this.scene.add(this.grid);
    this.loader = new GLTFLoader();
    this.textures = new Map();
    this.timer = new THREE.Timer();
    this.mixer = null;
    this.actions = {};
    this.root = null;
    this.markers = [];
    this.style = 'textured';
    this.wire = false;
    this.showSockets = true;
    this.playing = true;
    this.gizmo = new TransformControls(this.camera, canvas);
    this.gizmo.addEventListener('dragging-changed', (e) => {
      this.controls.enabled = !e.value;
      if (!e.value && this.onGizmo) this.onGizmo(this.proxy);
    });
    this.proxy = new THREE.Object3D();
    this.scene.add(this.proxy);
    this.scene.add(this.gizmo.getHelper());
    this.raycaster = new THREE.Raycaster();
    canvas.addEventListener('pointerdown', (e) => this.pick(e));
    new ResizeObserver(() => this.resize()).observe(canvas.parentElement);
    this.renderer.setAnimationLoop(() => this.frame());
  }

  resize() {
    const {clientWidth: w, clientHeight: hgt} = this.canvas.parentElement;
    this.renderer.setSize(w, hgt, false);
    this.camera.aspect = w / Math.max(hgt, 1);
    this.camera.updateProjectionMatrix();
  }

  frame() {
    this.timer.update();
    const dt = this.timer.getDelta();
    if (this.mixer && this.playing) this.mixer.update(dt);
    this.controls.update();
    this.renderer.render(this.scene, this.camera);
  }

  async load(bytes, meta, refit) {
    const gltf = await this.loader.parseAsync(bytes.buffer, '');
    if (this.root) this.scene.remove(this.root);
    this.root = gltf.scene;
    this.scene.add(this.root);
    this.root.traverse((o) => {
      if (o.isMesh) for (const m of [o.material].flat()) {
        m.userData.textured = m.map;
        m.userData.emissive = m.emissive.clone();
      }
    });
    this.mixer = new THREE.AnimationMixer(this.root);
    this.actions = {};
    for (const clip of gltf.animations) this.actions[clip.name] = this.mixer.clipAction(clip);
    this.markSockets(meta);
    this.applyStyle(meta.atlas);
    this.setWire(this.wire);
    if (refit) this.fit();
    return Object.keys(this.actions);
  }

  // a round length about `share` of the model's size, for new pieces
  extent(share) {
    if (!this.root) return 1;
    const size = new THREE.Box3().setFromObject(this.root).getSize(new THREE.Vector3());
    return Math.max(Math.round(Math.max(size.x, size.y, size.z) * share * 10) / 10, 0.1);
  }

  fit() {
    if (!this.root) return;
    const box = new THREE.Box3().setFromObject(this.root);
    const size = box.getSize(new THREE.Vector3()).length() || 1;
    const centre = box.getCenter(new THREE.Vector3());
    this.controls.target.copy(centre);
    const dir = new THREE.Vector3(0.9, 0.6, 1.1).normalize();
    this.camera.position.copy(centre).addScaledVector(dir, size * 1.5);
    this.camera.near = size / 500;
    this.camera.far = size * 20;
    this.camera.updateProjectionMatrix();
    const g = Math.max(10, Math.ceil(size / 2) * 2);
    this.grid.scale.setScalar(g / 40);
  }

  play(name) {
    for (const a of Object.values(this.actions)) a.stop();
    if (this.actions[name]) this.actions[name].play();
  }

  markSockets(meta) {
    this.markers = [];
    const names = new Map(Object.keys(meta.sockets || {}).map((n) => [sanitize('socket_' + n), n]));
    const size = new THREE.Box3().setFromObject(this.root).getSize(new THREE.Vector3()).length();
    const r = Math.min(Math.max(size * 0.012, 0.03), 0.4);
    this.root.traverse((o) => {
      const name = names.get(o.name);
      if (!name) return;
      const cone = new THREE.Mesh(new THREE.ConeGeometry(r, r * 2.4, 10),
                                  new THREE.MeshBasicMaterial({color: 0x3fd0e8, depthTest: false, transparent: true,
                                                               opacity: 0.7}));
      cone.position.y = r * 1.2;  // pointing out along the socket's normal (+Y)
      cone.renderOrder = 10;
      cone.userData.socket = name;
      cone.visible = this.showSockets;
      o.add(cone);
      this.markers.push(cone);
    });
  }

  setSockets(on) {
    this.showSockets = on;
    for (const m of this.markers) m.visible = on;
  }

  texture(url) {
    if (!this.textures.has(url)) {
      const t = new THREE.TextureLoader().load(url);
      t.flipY = false;
      t.colorSpace = THREE.SRGBColorSpace;
      this.textures.set(url, t);
    }
    return this.textures.get(url);
  }

  applyStyle(atlas) {
    if (!this.root) return;
    const flat = this.style === 'flat' ? this.texture(`/api/atlas/${atlas}.png?style=flat&tile=64`) : null;
    this.root.traverse((o) => {
      if (!o.isMesh || o.userData.socket) return;
      for (const m of [o.material].flat()) {
        const tex = this.style === 'clay' ? null : flat || m.userData.textured;
        m.map = tex;
        if (m.name === 'atlas_emissive') m.emissiveMap = tex;
        const clay = this.style === 'clay';
        m.color.setHex(clay ? 0xc8c4bc : 0xffffff);
        m.emissive.copy(clay ? new THREE.Color(0) : m.userData.emissive);
        m.needsUpdate = true;
      }
    });
  }

  setStyle(style, atlas) { this.style = style; this.applyStyle(atlas); }

  setWire(on) {
    this.wire = on;
    if (!this.root) return;
    this.root.traverse((o) => {
      if (o.isMesh && !o.userData.socket) for (const m of [o.material].flat()) m.wireframe = on;
    });
  }

  pick(e) {
    if (!this.onSocket || !this.showSockets || !this.markers.length) return;
    const r = this.canvas.getBoundingClientRect();
    const p = new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    this.raycaster.setFromCamera(p, this.camera);
    const hit = this.raycaster.intersectObjects(this.markers, false)[0];
    if (hit) this.onSocket(hit.object.userData.socket);
  }

  // a gizmo on a proxy object at pos (metres) / rot (degrees); onGizmo gets it back after each drag
  showGizmo(pos, rot, mode, onGizmo) {
    this.proxy.position.set(...pos);
    this.proxy.rotation.set(rot[0] * DEG, rot[1] * DEG, rot[2] * DEG);
    this.gizmo.attach(this.proxy);
    this.gizmo.setMode(mode);
    this.onGizmo = onGizmo;
  }

  hideGizmo() {
    this.gizmo.detach();
    this.onGizmo = null;
  }
}

const viewer = new Viewer($('#canvas'));

// --------------------------------------------------------------------------- building

function currentSpec() {
  if (state.recipe) return {recipe: state.recipe, seed: state.spec.seed, variant: state.spec.variant};
  return {asset: state.spec.asset, variant: state.spec.variant, seed: state.spec.seed, params: state.spec.params};
}

let buildCount = 0;
let lastKey = null;

async function rebuild() {
  if (!state.spec) return;
  const ticket = ++buildCount;
  $('#busy').hidden = false;
  try {
    const out = await call('POST', '/api/build', {...currentSpec(), style: 'textured'});
    if (ticket !== buildCount) return;  // a newer build is on its way
    const bytes = Uint8Array.from(atob(out.glb), (c) => c.charCodeAt(0));
    const key = state.recipe ? 'recipe:' + state.recipe.base.asset : state.spec.asset + ':' + state.spec.variant;
    const clips = await viewer.load(bytes, out.meta, key !== lastKey);
    lastKey = key;
    state.meta = out.meta;
    state.glb = bytes;
    const sel = $('#clip');
    const keep = sel.value;
    sel.replaceChildren(...clips.map((c) => h('option', {value: c}, c)));
    if (!clips.length) sel.append(h('option', {value: ''}, 'no animation'));
    sel.value = clips.includes(keep) ? keep : clips.find((c) => c !== 'idle') || clips[0] || '';
    viewer.play(sel.value);
    const m = out.meta;
    $('#info').textContent = `${m.name} · ${m.triangles.toLocaleString()} triangles · ${m.parts.length} parts · ` +
      `${Object.keys(m.sockets).length} sockets · atlas ${m.atlas}`;
    status('Built ' + m.name);
    if (state.recipe) renderSteps();  // part, socket and material lists follow the model
  } catch (err) {
    if (ticket === buildCount) status(err.message, true);
  } finally {
    if (ticket === buildCount) $('#busy').hidden = true;
  }
}

const rebuildSoon = debounce(rebuild, 220);

// --------------------------------------------------------------------------- controls

function paramControl(name, p, value, onChange) {
  const label = h('label', {title: p.doc || name}, name);
  if (p.type === 'choice') {
    const sel = h('select', {onchange: () => onChange(sel.value)}, p.choices.map((c) => h('option', {value: c}, c)));
    sel.value = value;
    return h('div', {class: 'ctl wide'}, label, sel);
  }
  if (p.type === 'bool') {
    const box = h('input', {type: 'checkbox', checked: !!value, onchange: () => onChange(box.checked)});
    return h('div', {class: 'ctl wide'}, label, box);
  }
  const step = p.type === 'int' ? 1 : ((p.hi ?? 10) - (p.lo ?? 0)) / 200;
  const num = h('input', {type: 'number', value, step});
  if (p.lo === null || p.hi === null) {
    num.addEventListener('change', () => onChange(Number(num.value)));
    return h('div', {class: 'ctl wide'}, label, num);
  }
  const range = h('input', {type: 'range', min: p.lo, max: p.hi, step, value});
  range.addEventListener('input', () => { num.value = range.value; onChange(Number(range.value)); });
  num.addEventListener('change', () => { range.value = num.value; onChange(Number(num.value)); });
  return h('div', {class: 'ctl'}, label, range, num);
}

function seedControl() {
  const num = h('input', {type: 'number', value: state.spec.seed, min: 0, step: 1});
  const range = h('input', {type: 'range', min: 0, max: 999, step: 1, value: state.spec.seed});
  const set = (v) => { state.spec.seed = v; num.value = v; range.value = v; rebuildSoon(); };
  range.addEventListener('input', () => set(Number(range.value)));
  num.addEventListener('change', () => set(Number(num.value)));
  const dice = h('button', {class: 'small', title: 'A random seed', onclick: () => set(Math.floor(Math.random() * 1000))}, 'Random');
  return [h('div', {class: 'ctl'}, h('label', {}, 'seed'), range, num), h('div', {class: 'row'}, dice,
          h('span', {class: 'hint'}, 'A new seed changes the model and every added part.'))];
}

function renderEdit() {
  const s = state.spec;
  const base = state.recipe ? state.recipe.base : s;
  const asset = state.assets.get(base.asset);
  const src = $('#source');
  src.replaceChildren(
    h('h3', {}, state.recipe ? 'Recipe' : 'Asset'),
    h('div', {}, h('b', {}, asset.id), ' ', h('span', {class: 'hint'}, asset.doc || '')));
  const ctl = $('#controls');
  ctl.replaceChildren();
  const vsel = h('select', {onchange: () => { base.variant = vsel.value; if (!state.recipe) s.variant = vsel.value;
                                              rebuildSoon(); }},
                 asset.variants.map((v) => h('option', {value: v}, v)));
  vsel.value = base.variant || asset.variants[0];
  ctl.append(h('div', {class: 'ctl wide'}, h('label', {}, 'variant'), vsel), ...seedControl());
  base.params = base.params || {};
  for (const [name, p] of Object.entries(asset.params)) {
    const bound = base.params[name];
    if (typeof bound === 'string' && bound.startsWith('$')) {  // set by a recipe param, below
      ctl.append(h('div', {class: 'ctl wide'}, h('label', {}, name), h('span', {class: 'hint'}, bound)));
      continue;
    }
    ctl.append(paramControl(name, p, base.params[name] ?? p.default, (v) => { base.params[name] = v; rebuildSoon(); }));
  }
  if (state.recipe) {
    const named = Object.keys(state.recipe.variants || {});
    if (named.length) {
      const rsel = h('select', {onchange: () => { s.variant = rsel.value || null; rebuildSoon(); }},
                     ['', ...named].map((v) => h('option', {value: v}, v || '(params below)')));
      rsel.value = s.variant || '';
      ctl.append(h('div', {class: 'ctl wide'}, h('label', {}, 'recipe variant'), rsel));
    }
    const rp = state.recipe.params || {};
    for (const [name, p] of Object.entries(rp)) {
      const info = {type: Number.isInteger(p.default) ? 'int' : typeof p.default === 'number' ? 'float' : 'choice',
                    lo: p.lo ?? null, hi: p.hi ?? null, doc: p.doc, choices: p.choices};
      s.params = s.params || {};
      ctl.append(paramControl('$' + name, info, s.params[name] ?? p.default, (v) => {
        s.params[name] = v; state.recipe.params[name].default = v; rebuildSoon(); }));
    }
  }
  renderRecipe();
}

// --------------------------------------------------------------------------- recipes

function startRecipe() {
  const s = state.spec;
  const asset = state.assets.get(s.asset);
  state.recipe = {format: FORMAT, name: `${asset.name}_custom`, seed: s.seed, doc: '',
                  base: {asset: s.asset, variant: s.variant, params: clone(s.params || {})}, steps: []};
  s.variant = null;  // from here on the variant is one of the recipe's own (none yet)
  s.params = {};
  state.step = -1;
  renderEdit();
  rebuildSoon();
}

function openRecipe(r) {
  state.recipe = clone(r);
  const asset = state.assets.get(r.base.asset);
  state.spec = {asset: r.base.asset, variant: null, seed: r.seed || 0, params: {}};
  r.base.variant = r.base.variant || asset.variants[0];
  state.step = -1;
  lastKey = null;
  showTab('edit');
  renderEdit();
  rebuild();
}

const STEP_KINDS = {
  add: () => ({id: uniqueId('part'), add: 'kitbash/cap', variant: null, at: {anchor: [0.5, 1, 0.5]}}),
  primitive: () => ({id: uniqueId('shape'), primitive: 'box', size: Array(3).fill(viewer.extent(0.25)),
                     material: layoutSlots()[0],
                     at: {anchor: [0.5, 1, 0.5]}}),
  remove: () => ({id: uniqueId('cut'), remove: (state.meta?.parts || [''])[0]}),
  swap: () => ({id: uniqueId('paint'), swap: {'*': layoutSlots()[0]}, parts: '*'}),
  detail: () => ({id: uniqueId('detail'), detail: {wear: 0.3}}),
};

function uniqueId(base) {
  const ids = new Set(state.recipe.steps.map((s) => s.id));
  let k = 1;
  while (ids.has(`${base}${k}`)) k++;
  return `${base}${k}`;
}

const layoutSlots = () => state.cat.layouts[state.meta?.atlas || 'rts'] || [];
const kindOf = (step) => Object.keys(STEP_KINDS).find((k) => k in step);

function renderRecipe() {
  const box = $('#recipe');
  box.replaceChildren();
  if (!state.recipe) {
    box.append(h('h3', {}, 'Make it your own'),
               h('p', {class: 'hint'}, 'Start a recipe from this asset to add parts, primitives and kitbash pieces, ' +
                 'remove parts and change materials. Recipes are saved in the recipes folder and become new assets.'),
               h('button', {class: 'primary', onclick: startRecipe}, 'Start a recipe'));
    return;
  }
  const r = state.recipe;
  const name = h('input', {value: r.name, onchange: () => { r.name = name.value; }});
  const doc = h('input', {value: r.doc || '', placeholder: 'what it is', onchange: () => { r.doc = doc.value; }});
  box.append(
    h('h3', {}, 'Steps'),
    h('div', {class: 'row'}, ...Object.keys(STEP_KINDS).map((k) =>
      h('button', {class: 'small', onclick: () => { r.steps.push(STEP_KINDS[k]()); state.step = r.steps.length - 1;
                                                     renderSteps(); rebuildSoon(); }}, '+ ' + k))),
    h('div', {id: 'steps'}),
    h('h3', {}, 'Save'),
    h('div', {class: 'ctl wide'}, h('label', {}, 'name'), name),
    h('div', {class: 'ctl wide'}, h('label', {}, 'about'), doc),
    h('div', {class: 'row'},
      h('button', {class: 'primary', onclick: saveRecipe}, 'Save recipe'),
      h('button', {onclick: toggleJson}, 'Edit JSON'),
      h('button', {onclick: () => { state.recipe = null; viewer.hideGizmo(); renderEdit(); rebuildSoon(); }}, 'Drop recipe')),
    h('div', {id: 'json'}));
  renderSteps();
}

function renderSteps() {
  const box = $('#steps');
  if (!box) return;
  const r = state.recipe;
  box.replaceChildren(...r.steps.map((step, i) => stepCard(step, i)));
  if (!r.steps.length) box.append(h('p', {class: 'hint'}, 'No steps yet: add one above.'));
  syncGizmo();
}

function move(i, d) {
  const s = state.recipe.steps;
  if (i + d < 0 || i + d >= s.length) return;
  [s[i], s[i + d]] = [s[i + d], s[i]];
  state.step = i + d;
  renderSteps();
  rebuildSoon();
}

function stepCard(step, i) {
  const kind = kindOf(step);
  const on = i === state.step;
  const summary = {add: () => `${step.add} ${step.variant || ''}`, primitive: () => `${step.primitive} ${step.material}`,
                   remove: () => step.remove, swap: () => Object.entries(step.swap).map(([a, b]) => `${a}→${b}`).join(', '),
                   detail: () => Object.keys(step.detail).join(', ')}[kind]();
  const card = h('div', {class: 'step' + (on ? ' on' : '')},
    h('header', {onclick: () => { state.step = on ? -1 : i; renderSteps(); }},
      h('b', {}, `${step.id}`), h('span', {class: 'hint'}, `${kind}: ${summary}`),
      h('button', {class: 'small', title: 'Up', onclick: (e) => { e.stopPropagation(); move(i, -1); }}, '↑'),
      h('button', {class: 'small', title: 'Down', onclick: (e) => { e.stopPropagation(); move(i, 1); }}, '↓'),
      h('button', {class: 'small', title: 'Delete', onclick: (e) => {
        e.stopPropagation(); state.recipe.steps.splice(i, 1); state.step = -1; renderSteps(); rebuildSoon(); }}, '✕')));
  if (on) card.append(h('div', {class: 'body'}, stepForm(step, kind)));
  return card;
}

function select(options, value, onChange, extra = [], blank = '(default)') {
  const sel = h('select', {onchange: () => onChange(sel.value)},
                [...extra, ...options].map((o) => h('option', {value: o}, o || blank)));
  if (value !== undefined && value !== null && ![...extra, ...options].includes(value)) sel.prepend(h('option', {value}, value));
  sel.value = value ?? '';
  return sel;
}

function vec(values, onChange, step = 0.1) {
  const inputs = values.map((v, k) => h('input', {type: 'number', step, value: v,
    onchange: () => { values[k] = Number(inputs[k].value); onChange(values); }}));
  return h('div', {class: 'vec'}, inputs);
}

const row = (label, ...el) => h('div', {class: 'ctl wide'}, h('label', {}, label), ...el);
const changed = () => rebuildSoon();

function stepForm(step, kind) {
  const out = [];
  const idIn = h('input', {value: step.id, onchange: () => { step.id = idIn.value; renderSteps(); changed(); }});
  out.push(row('id', idIn));
  if (kind === 'add') {
    const ids = [...state.assets.keys()].filter((id) => !(state.recipe && id === `custom/${state.recipe.name}`));
    const asset = state.assets.get(step.add);
    out.push(row('asset', select(ids, step.add, (v) => { step.add = v; step.variant = null; step.params = {};
                                                          renderSteps(); changed(); })));
    out.push(row('variant', select(asset ? asset.variants : [], step.variant || '', (v) => {
      step.variant = v || null; changed(); }, ['', 'random'])));
    if (asset) for (const [name, p] of Object.entries(asset.params)) {
      step.params = step.params || {};
      out.push(paramControl(name, p, step.params[name] ?? p.default, (v) => { step.params[name] = v; changed(); }));
    }
  } else if (kind === 'primitive') {
    out.push(row('shape', select(state.cat.primitives, step.primitive, (v) => { step.primitive = v; changed(); })));
    out.push(row('size', vec(step.size, (v) => { step.size = v; changed(); })));
    out.push(row('material', select(layoutSlots(), step.material, (v) => { step.material = v; changed(); })));
  } else if (kind === 'remove') {
    const parts = (state.meta?.parts || []);
    out.push(row('parts', select(parts, step.remove, (v) => { step.remove = v; changed(); })));
    out.push(h('p', {class: 'hint'}, 'In the JSON a glob like "lamp_*" removes many parts.'));
  } else if (kind === 'swap') {
    const [from, to] = Object.entries(step.swap)[0] || ['*', layoutSlots()[0]];
    const set = (a, b) => { step.swap = {[a]: b}; changed(); };
    out.push(row('from', select(state.meta?.materials || [], from, (v) => set(v, to), ['*'])));
    out.push(row('to', select(layoutSlots(), to, (v) => set(from, v))));
    const parts = h('input', {value: step.parts || '*', onchange: () => { step.parts = parts.value; changed(); }});
    out.push(row('on parts', parts));
  } else if (kind === 'detail') {
    const d = step.detail;
    out.push(paramControl('wear', {type: 'float', lo: 0, hi: 1}, d.wear ?? 0, (v) => { d.wear = v; changed(); }));
    const sc = Array.isArray(d.scale) ? d.scale : [d.scale ?? 1, d.scale ?? 1, d.scale ?? 1];
    out.push(row('scale', vec(sc, (v) => { d.scale = v; changed(); })));
  }
  if (kind === 'add' || kind === 'primitive') out.push(...placementForm(step));
  return out;
}

function placementForm(step) {
  const at = step.at = step.at || {};
  const mode = 'socket' in at ? 'socket' : 'pos' in at ? 'pos' : 'anchor';
  const out = [];
  const setMode = (m) => {
    for (const k of ['socket', 'anchor', 'pos', 'offset', 'drop', 'socket_of']) delete at[k];
    if (m === 'socket') at.socket = Object.keys(state.meta?.sockets || {})[0] || 'top';
    if (m === 'anchor') at.anchor = [0.5, 1, 0.5];
    if (m === 'pos') at.pos = [0, 0, 0];
    renderSteps();
    changed();
  };
  out.push(h('h3', {}, 'Placement'));
  out.push(row('at', select(['anchor', 'socket', 'pos'], mode, setMode)));
  if (mode === 'socket') {
    const socks = Object.keys(state.meta?.sockets || {});
    out.push(row('socket', select(socks, at.socket, (v) => { at.socket = v; changed(); })));
    out.push(h('p', {class: 'hint'}, 'Or click a socket marker in the view.'),
             row('own socket', h('input', {value: at.socket_of || 'base',
                 onchange: (e) => { at.socket_of = e.target.value; changed(); }})));
  } else if (mode === 'anchor') {
    out.push(...['x', 'y', 'z'].map((ax, k) => paramControl('bounds ' + ax, {type: 'float', lo: 0, hi: 1}, at.anchor[k],
      (v) => { at.anchor[k] = v; changed(); })));
    at.offset = at.offset || [0, 0, 0];
    out.push(row('offset', vec(at.offset, (v) => { at.offset = v; changed(); })));
    const drop = h('input', {type: 'checkbox', checked: !!at.drop, onchange: () => { at.drop = drop.checked; changed(); }});
    out.push(row('drop onto surface', drop));
  } else {
    out.push(row('position', vec(at.pos, (v) => { at.pos = v; changed(); syncGizmo(); })));
    out.push(h('div', {class: 'row'},
      h('button', {class: 'small', onclick: () => { gizmoMode = 'translate'; syncGizmo(); }}, 'Move gizmo'),
      h('button', {class: 'small', onclick: () => { gizmoMode = 'rotate'; syncGizmo(); }}, 'Rotate gizmo')));
  }
  out.push(row('part', select(state.meta?.parts || [], at.part || '', (v) => { if (v) at.part = v; else delete at.part;
                                                                         changed(); }, [''], '(whole model)')));
  step.rot = step.rot || [0, 0, 0];
  out.push(row('rotate (deg)', vec(step.rot, (v) => { step.rot = v; changed(); }, 5)));
  out.push(paramControl('spin', {type: 'float', lo: -180, hi: 180}, at.spin ?? 0, (v) => { at.spin = v; changed(); }));
  out.push(paramControl('scale', {type: 'float', lo: 0.1, hi: 5}, typeof step.scale === 'number' ? step.scale : 1,
                        (v) => { step.scale = v; changed(); }));
  const rep = step.repeat || {};
  const repMode = 'ring' in rep ? 'ring' : 'scatter' in rep ? 'scatter' : 'step' in rep ? 'step' : 'none';
  out.push(h('h3', {}, 'Repeat'));
  out.push(row('pattern', select(['none', 'ring', 'scatter', 'step'], repMode, (m) => {
    if (m === 'none') delete step.repeat;
    else step.repeat = {count: rep.count || 4, ...(m === 'step' ? {step: [1, 0, 0]} : {[m]: 1.0})};
    renderSteps(); changed(); })));
  if (repMode !== 'none') {
    out.push(paramControl('count', {type: 'int', lo: 1, hi: 32}, rep.count || 1, (v) => { rep.count = v; changed(); }));
    if (repMode === 'step') out.push(row('step', vec(rep.step, (v) => { rep.step = v; changed(); })));
    else out.push(paramControl('radius', {type: 'float', lo: 0, hi: 20}, rep[repMode], (v) => { rep[repMode] = v; changed(); }));
  }
  const pinned = step.seed !== undefined;
  const pin = h('input', {type: 'checkbox', checked: pinned, onchange: () => {
    if (pin.checked) step.seed = state.spec.seed; else delete step.seed; renderSteps(); changed(); }});
  out.push(row('pin its seed', pin, pinned ? h('input', {type: 'number', value: step.seed,
    onchange: (e) => { step.seed = Number(e.target.value); changed(); }}) : null));
  return out;
}

let gizmoMode = 'translate';

function syncGizmo() {
  const step = state.recipe?.steps[state.step];
  if (!step || !step.at || !('pos' in step.at)) { viewer.hideGizmo(); return; }
  viewer.showGizmo(step.at.pos, step.rot || [0, 0, 0], gizmoMode, (obj) => {
    step.at.pos = obj.position.toArray().map((v) => Math.round(v * 100) / 100);
    step.rot = [obj.rotation.x, obj.rotation.y, obj.rotation.z].map((v) => Math.round(v / DEG));
    renderSteps();
    rebuildSoon();
  });
}

viewer.onSocket = (name) => {
  const step = state.recipe?.steps[state.step];
  if (!step || !step.at) { status(`Socket ${name}: select an add or primitive step to place it here`); return; }
  for (const k of ['anchor', 'pos', 'offset', 'drop']) delete step.at[k];
  step.at.socket = name;
  status(`${step.id} goes on socket ${name}`);
  renderSteps();
  rebuildSoon();
};

function toggleJson() {
  const box = $('#json');
  if (box.childElementCount) { box.replaceChildren(); return; }
  const ta = h('textarea', {}, JSON.stringify(state.recipe, null, 2));
  box.append(ta, h('div', {class: 'row'}, h('button', {onclick: () => {
    try {
      state.recipe = JSON.parse(ta.value);
      state.step = -1;
      renderEdit();
      rebuildSoon();
    } catch (err) { status('JSON: ' + err.message, true); }
  }}, 'Apply JSON')));
}

async function saveRecipe() {
  const r = state.recipe;
  try {
    const out = await call('PUT', `/api/recipes/${encodeURIComponent(r.name)}`, r);
    status(`Saved ${out.saved}: it is now the asset ${out.id}`);
    await loadCatalogue();
  } catch (err) { status('Not saved: ' + err.message, true); }
}

// --------------------------------------------------------------------------- browse

function editAsset(id, variant) {
  const a = state.assets.get(id);
  if (a.recipe) { openRecipe(a.recipe); return; }
  state.recipe = null;
  state.step = -1;
  state.spec = {asset: id, variant: variant || a.variants[0], seed: 0, params: {}};
  viewer.hideGizmo();
  showTab('edit');
  renderEdit();
  rebuild();
}

function renderKits() {
  const chips = $('#kits');
  chips.replaceChildren(...state.cat.kits.map((k) =>
    h('button', {class: k.kit === state.kit ? 'on' : '', onclick: () => { state.kit = k.kit; renderKits(); renderGrid(); }},
      `${k.kit} (${k.assets.length})`)));
}

function renderGrid() {
  const q = $('#search').value.trim().toLowerCase();
  const items = [];
  for (const k of state.cat.kits) {
    if (!q && k.kit !== state.kit) continue;
    for (const a of k.assets) {
      if (q && !(a.id.includes(q) || a.variants.some((v) => v.includes(q)) || a.tags.some((t) => t.includes(q)))) continue;
      const variants = q ? a.variants.filter((v) => v.includes(q) || a.id.includes(q)) : a.variants;
      for (const v of variants.length ? variants : a.variants.slice(0, 1)) items.push([a, v]);
    }
  }
  $('#grid').replaceChildren(...items.slice(0, 400).map(([a, v]) =>
    h('div', {class: 'card', title: a.doc, onclick: () => editAsset(a.id, v)},
      h('img', {loading: 'lazy', alt: '', src: `/api/thumb?asset=${encodeURIComponent(a.id)}&variant=${encodeURIComponent(v)}&size=160`}),
      h('b', {}, v), h('small', {}, a.id))));
}

// --------------------------------------------------------------------------- variations

let varBase = 0;

async function showVariations(more = false) {
  if (!state.spec) return;
  const dlg = $('#var-dialog');
  if (!dlg.open) dlg.showModal();
  varBase = more ? varBase + 9 : state.spec.seed + 1;
  const grid = $('#var-grid');
  grid.replaceChildren();
  for (let k = 0; k < 9; k++) {
    const seed = varBase + k;
    const img = h('img', {alt: `seed ${seed}`});
    grid.append(h('figure', {onclick: () => { state.spec.seed = seed; dlg.close(); renderEdit(); rebuild(); }},
                  img, h('figcaption', {}, `seed ${seed}`)));
    call('POST', '/api/render', {...currentSpec(), seed, size: 200, style: viewer.style})
      .then((blob) => { img.src = URL.createObjectURL(blob); })
      .catch((err) => { img.alt = err.message; });
  }
}

// --------------------------------------------------------------------------- pack

function addToPack() {
  if (!state.spec) return;
  const spec = clone(currentSpec());
  const label = state.recipe ? `recipe ${state.recipe.name}` : `${spec.asset} ${spec.variant}`;
  state.pack.push({label, spec, variants: null, seeds: String(state.spec.seed)});
  renderPack();
  status(`Added ${label} to the pack`);
}

function renderPack() {
  $('#pack-count').textContent = state.pack.length ? `(${state.pack.length})` : '';
  const body = $('#pack-items tbody');
  body.replaceChildren(...state.pack.map((item, i) => {
    const seeds = h('input', {value: item.seeds, onchange: () => { item.seeds = seeds.value; }});
    const isAsset = !item.spec.recipe;
    const vs = h('select', {disabled: !isAsset, onchange: () => { item.variants = vs.value === 'all' ? 'all' : null; }},
                 h('option', {value: 'this'}, isAsset ? item.spec.variant : 'default'), isAsset ? h('option', {value: 'all'}, 'all') : null);
    vs.value = item.variants === 'all' ? 'all' : 'this';
    return h('tr', {}, h('td', {}, item.label), h('td', {}, vs), h('td', {}, seeds),
             h('td', {}, h('button', {class: 'small', onclick: () => { state.pack.splice(i, 1); renderPack(); }}, '✕')));
  }));
  if (!state.pack.length) body.append(h('tr', {}, h('td', {colspan: 4, class: 'hint'}, 'Nothing yet.')));
}

async function buildPack() {
  if (!state.pack.length) { status('The pack is empty', true); return; }
  const items = state.pack.map((it) => ({spec: it.spec, seeds: it.seeds, variants: it.variants}));
  const options = {formats: [...document.querySelectorAll('input[name=fmt]:checked')].map((b) => b.value),
                   style: $('#pack-style').value, tile: Number($('#pack-tile').value), vpm: Number($('#pack-vpm').value),
                   clips: $('#pack-clips').checked};
  const bar = $('#pack-progress');
  const link = $('#pack-link');
  link.hidden = true;
  bar.hidden = false;
  try {
    let job = await call('POST', '/api/pack', {items, options});
    while (job.status !== 'done' && job.status !== 'failed') {
      await new Promise((r) => setTimeout(r, 300));
      job = await call('GET', `/api/jobs/${job.id}`);
      bar.max = Math.max(job.total, 1);
      bar.value = job.done;
      $('#pack-state').textContent = `${job.done} / ${job.total}`;
    }
    if (job.status === 'failed') throw new Error(job.error);
    link.href = `/api/jobs/${job.id}/pack.zip`;
    link.hidden = false;
    status(`Pack ready: ${job.total} models`);
  } catch (err) {
    status('Pack failed: ' + err.message, true);
  } finally {
    bar.hidden = true;
  }
}

// --------------------------------------------------------------------------- start

function showTab(name) {
  for (const b of document.querySelectorAll('nav button')) b.classList.toggle('on', b.dataset.tab === name);
  for (const t of document.querySelectorAll('.tab')) t.classList.toggle('on', t.id === name);
  if (name === 'edit') viewer.resize();
}

async function loadCatalogue() {
  state.cat = await call('GET', '/api/kits');
  state.assets = new Map(state.cat.kits.flatMap((k) => k.assets.map((a) => [a.id, a])));
  state.kit = state.kit || state.cat.kits.find((k) => k.kit === 'cyber')?.kit || state.cat.kits[0].kit;
  renderKits();
  renderGrid();
  $('#pack-kit').replaceChildren(...state.cat.kits.map((k) => h('option', {value: k.kit}, k.kit)));
  for (const sel of [$('#style'), $('#pack-style')]) {
    const keep = sel.value;
    sel.replaceChildren(...state.cat.styles.map((s) => h('option', {value: s}, s)));
    sel.value = keep || 'textured';
  }
}

function wire() {
  for (const b of document.querySelectorAll('nav button')) b.addEventListener('click', () => showTab(b.dataset.tab));
  $('#search').addEventListener('input', debounce(renderGrid, 150));
  $('#clip').addEventListener('change', (e) => viewer.play(e.target.value));
  $('#play').addEventListener('click', (e) => { viewer.playing = !viewer.playing; e.target.textContent = viewer.playing ? 'Pause' : 'Play'; });
  $('#style').addEventListener('change', (e) => viewer.setStyle(e.target.value, state.meta?.atlas));
  $('#wire').addEventListener('change', (e) => viewer.setWire(e.target.checked));
  $('#sockets').addEventListener('change', (e) => viewer.setSockets(e.target.checked));
  $('#fit').addEventListener('click', () => viewer.fit());
  $('#variations').addEventListener('click', () => showVariations());
  $('#var-more').addEventListener('click', () => showVariations(true));
  $('#var-close').addEventListener('click', () => $('#var-dialog').close());
  $('#add-pack').addEventListener('click', addToPack);
  $('#download').addEventListener('click', () => {
    if (!state.glb) return;
    const a = h('a', {href: URL.createObjectURL(new Blob([state.glb], {type: 'model/gltf-binary'})),
                      download: `${state.meta.name}.glb`});
    a.click();
  });
  $('#pack-add-kit').addEventListener('click', () => {
    const kit = state.cat.kits.find((k) => k.kit === $('#pack-kit').value);
    for (const a of kit.assets) {
      const spec = a.recipe ? {recipe: a.recipe, seed: 0} : {asset: a.id, variant: a.variants[0], seed: 0};
      state.pack.push({label: a.id, spec, variants: a.recipe ? null : 'all', seeds: '0'});
    }
    renderPack();
  });
  $('#pack-build').addEventListener('click', buildPack);
}

wire();
renderPack();
loadCatalogue().then(() => status('Pick an asset to edit it')).catch((err) => status(err.message, true));
