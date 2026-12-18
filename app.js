/* Charlie, a pixel Rottweiler-Husky mix desktop pet. Plain JS, no libraries. */
(() => {
'use strict';

/* ---------- helpers ---------- */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const rnd = (a, b) => a + Math.random() * (b - a);
const rint = n => Math.floor(Math.random() * n);
const pick = a => a[Math.floor(Math.random() * a.length)];
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const sleep = ms => new Promise(r => setTimeout(r, ms));
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const pad2 = n => String(n).padStart(2, '0');
const dayKey = (d = new Date()) => d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate());
const fmtTime = s => { s = Math.max(0, Math.round(s)); return pad2(Math.floor(s / 60)) + ':' + pad2(s % 60); };
const uid = () => Math.random().toString(36).slice(2, 9);

/* ---------- features ---------- */
const SECTIONS = { home: 'Home and movement', chat: 'Chat', nudge: 'Nudges', modes: 'Modes', play: 'Play', extras: 'Extras' };
const FEATS = [
  ['cornerHome', 'home', 'Live in a bottom corner'],
  ['returnHome', 'home', 'Return to the corner after activity'],
  ['followCursor', 'home', 'Follow my cursor in browser and normal windows'],
  ['workQuiet', 'home', 'Sit quietly in VS Code and work apps'],
  ['fidgets', 'home', 'Idle fidgets (sit, yawn, nap)'],
  ['chat', 'chat', 'Chat replies'],
  ['commands', 'chat', 'Text commands'],
  ['sound', 'chat', 'Sounds (bark, bell jingle)'],
  ['bubbles', 'chat', 'Speech bubbles on the desktop'],
  ['n_water', 'nudge', 'Water nudges'],
  ['n_sleep', 'nudge', 'Sleep nudges'],
  ['n_break', 'nudge', 'Break nudges'],
  ['n_eyes', 'nudge', 'Eye rest nudges'],
  ['n_food', 'nudge', 'Food nudges'],
  ['timers', 'nudge', 'Custom timers'],
  ['myLines', 'nudge', 'My own lines'],
  ['focus', 'modes', 'Focus mode'],
  ['study', 'modes', 'Study with me (Pomodoro)'],
  ['sessions', 'modes', 'Count my study sessions'],
  ['leash', 'play', 'Walk mode on a leash'],
  ['fetch', 'play', 'Fetch'],
  ['tricks', 'play', 'Tricks'],
  ['g_catch', 'play', 'Game: Catch the treat'],
  ['g_hide', 'play', 'Game: Hide and seek'],
  ['g_tug', 'play', 'Game: Tug of war'],
  ['g_frisbee', 'play', 'Game: Frisbee'],
  ['g_simon', 'play', 'Game: Simon says'],
  ['g_bone', 'play', 'Game: Bone hunt'],
  ['rewards', 'play', 'Rewards gate hats, collars and tricks (off unlocks all)'],
  ['petting', 'extras', 'Petting (hearts and bell)'],
  ['treats', 'extras', 'Feeding treats'],
  ['bars', 'extras', 'Mood, hunger and energy bars'],
  ['friendship', 'extras', 'Friendship level'],
  ['streak', 'extras', 'Daily streak'],
  ['todo', 'extras', 'To-do list with treats'],
  ['recap', 'extras', 'End-of-day recap'],
];
const FEAT_KEYS = {
  cornerHome: 'corner home', returnHome: 'return', followCursor: 'follow following cursor', workQuiet: 'work quiet vscode',
  fidgets: 'fidget', chat: 'chat reply replies', commands: 'commands', sound: 'sound sounds bark bell noise', bubbles: 'bubbles bubble',
  n_water: 'water', n_sleep: 'sleep nudges bedtime', n_break: 'break', n_eyes: 'eye eyes', n_food: 'food eat', timers: 'timer timers', myLines: 'lines',
  focus: 'focus', study: 'study pomodoro', sessions: 'sessions', leash: 'leash walk', fetch: 'fetch ball', tricks: 'tricks',
  g_catch: 'catch', g_hide: 'hide seek', g_tug: 'tug', g_frisbee: 'frisbee', g_simon: 'simon', g_bone: 'bone',
  rewards: 'rewards', petting: 'pet petting', treats: 'treat treats feeding', bars: 'bars mood hunger energy', friendship: 'friendship level',
  streak: 'streak', todo: 'todo list tasks', recap: 'recap',
};

/* ---------- state ---------- */
const KEY = 'charlie.pet.v1';
const DEF = () => ({
  v: 1,
  set: {
    home: 'left', vibe: 'funny', ctx: 'browser', dnd: false, f: {},
    nudge: { water: { min: 45 }, sleep: { at: '23:00' }, break: { min: 60 }, eyes: { min: 20 }, food: { min: 240 } },
    custom: { water: [], sleep: [], break: [], eyes: [], food: [] },
    study: { work: 25, brk: 5, goal: 4 }, recapAt: '21:00', clickThrow: false,
  },
  prog: {
    xp: 0, treats: 3, equip: { hat: 'none', collar: 'red' }, streak: 0, lastDay: '', best: {},
    bars: { mood: 80, hunger: 80, energy: 90, t: Date.now() }, todo: [], timers: [], recapShown: '',
    today: { date: '', pets: 0, fed: 0, tasks: 0, sessions: 0, games: 0, nudges: 0, fetches: 0, tricks: 0, chats: 0 },
  },
});
function merge(def, src) {
  if (!src || typeof src !== 'object') return def;
  for (const k of Object.keys(src)) {
    if (def[k] && typeof def[k] === 'object' && !Array.isArray(def[k]) && src[k] && typeof src[k] === 'object') merge(def[k], src[k]);
    else if (typeof def[k] === typeof src[k] || def[k] === undefined) def[k] = src[k];
  }
  return def;
}
let S = DEF();
try { S = merge(DEF(), JSON.parse(localStorage.getItem(KEY) || 'null')); } catch (e) { S = DEF(); }
let saveT = 0;
const save = () => { clearTimeout(saveT); saveT = setTimeout(saveNow, 250); };
function saveNow() { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) { /* storage may be unavailable */ } }
const F = id => S.set.f[id] !== false;
const TD = () => {
  const t = S.prog.today;
  if (t.date !== dayKey()) Object.assign(t, { date: dayKey(), pets: 0, fed: 0, tasks: 0, sessions: 0, games: 0, nudges: 0, fetches: 0, tricks: 0, chats: 0 });
  return t;
};

/* ---------- progression ---------- */
const LV = [0, 15, 40, 80, 140, 220, 320, 450];
const LV_NAMES = ['Pup', 'Good boy', 'Best buddy', 'Ride or die', 'Top dog', 'Legend', 'Hall of fame', 'Goated'];
const level = () => { let l = 1; LV.forEach((t, i) => { if (S.prog.xp >= t) l = i + 1; }); return l; };
const HATS = [['none', 'No hat', 1], ['party', 'Party hat', 2], ['cap', 'Blue cap', 3], ['crown', 'Crown', 5]];
const COLLARS = [['red', 'Red', 1], ['blue', 'Blue', 2], ['gold', 'Gold', 4], ['rainbow', 'Rainbow', 6]];
const TRICKS = [['sit', 'Sit', 1], ['spin', 'Spin', 2], ['roll', 'Roll', 3], ['jump', 'Jump', 4]];
const unlocked = req => !F('rewards') || level() >= req;
function award(xp = 0, treats = 0, mood = 0) {
  const before = level();
  S.prog.xp += xp; S.prog.treats += treats;
  if (mood) bump('mood', mood);
  if (level() > before) {
    S.prog.treats += 2;
    toast('Friendship level ' + level() + ': ' + LV_NAMES[level() - 1] + '! +2 treats');
    bark(); heartBurst(4);
  }
  save(); renderAll();
}
function bump(k, v) { const b = S.prog.bars; b[k] = clamp(b[k] + v, 0, 100); }

/* ---------- sprite ---------- */
const COL = { T: '#c98c48', TD: '#9a6330', K: '#2a2321', CR: '#f1d9a6', PK: '#ff7b9c', E: '#120d0c', W: '#ffffff', GD: '#ffcf40' };
const COLLAR = { red: '#d9263f', blue: '#2f7bf0', gold: '#ffc83d' };
const RAINBOW = ['#e03a3a', '#ffb02e', '#46c46a', '#3a7bf0'];
function drawDog(ctx, o) {
  ctx.clearRect(0, 0, 32, 30);
  const oy = 6;
  const R = (x, y, w, h, c) => { ctx.fillStyle = c; ctx.fillRect(x, y + oy, w, h); };
  const f = o.frame | 0, pose = o.pose || 'stand';
  const collar = (x, y, w, h) => {
    if (o.collar === 'rainbow') { for (let i = 0; i < Math.max(w, h); i++) R(w >= h ? x + i : x, w >= h ? y : y + i, w >= h ? 1 : w, w >= h ? h : 1, RAINBOW[i % 4]); }
    else R(x, y, w, h, COLLAR[o.collar] || COLLAR.red);
  };
  const head = (hx, hy, mode) => {
    R(hx - 2, hy + 6, 7, 5, COL.T);                 // neck
    R(hx, hy + 1, 9, 8, COL.T); R(hx + 1, hy, 7, 1, COL.T); // skull
    R(hx - 1, hy, 3, 6, COL.TD); R(hx - 1, hy + 4, 3, 2, COL.K); R(hx, hy + 6, 2, 1, COL.K); // floppy ear
    R(hx + 6, hy + 5, 6, 4, COL.K);                 // black muzzle
    R(hx + 11, hy + 5, 2, 2, COL.E);                // nose
    if (o.tongue) { R(hx + 7, hy + 9, 5, 1, COL.K); R(hx + 8, hy + 9, 2, 3, COL.PK); }
    else R(hx + 6, hy + 9, 5, 1, COL.CR);
    if (o.glasses) { R(hx + 3, hy + 2, 5, 4, '#1f2b4d'); R(hx + 4, hy + 3, 3, 2, '#bfe3ff'); R(hx, hy + 3, 3, 1, '#1f2b4d'); }
    R(hx + 4, hy + 2, 3, 1, COL.K);                 // brow
    if (mode === 'closed' || o.blink) R(hx + 4, hy + 4, 3, 1, COL.E);
    else if (o.happy) { R(hx + 4, hy + 4, 1, 1, COL.E); R(hx + 5, hy + 3, 1, 1, COL.E); R(hx + 6, hy + 4, 1, 1, COL.E); }
    else { R(hx + 4, hy + 3, 2, 2, COL.E); R(hx + 4, hy + 3, 1, 1, COL.W); }
    collar(hx - 2, hy + 7, 5, 2); R(hx, hy + 9, 2, 2, COL.GD); // collar and bell
    hat(hx, hy);
  };
  const hat = (hx, hy) => {
    if (o.hat === 'party') { R(hx + 2, hy, 5, 1, '#ff5fa2'); R(hx + 3, hy - 1, 3, 1, '#ffd23f'); R(hx + 4, hy - 2, 1, 1, '#ff5fa2'); R(hx + 4, hy - 3, 1, 1, COL.W); }
    else if (o.hat === 'crown') { R(hx + 1, hy - 1, 7, 2, COL.GD); R(hx + 1, hy - 2, 1, 1, COL.GD); R(hx + 4, hy - 2, 1, 1, COL.GD); R(hx + 7, hy - 2, 1, 1, COL.GD); R(hx + 4, hy - 1, 1, 1, '#e03a5a'); }
    else if (o.hat === 'cap') { R(hx + 1, hy - 1, 7, 2, '#2f6fed'); R(hx + 7, hy, 5, 1, '#2f6fed'); R(hx + 4, hy - 2, 1, 1, '#1f4fb8'); }
  };

  if (pose === 'sit') {
    const hx = 16, hy = 3;
    R(1, 22 - (f % 2), 5, 2, COL.K);                                 // tail on the ground
    R(5, 14, 10, 9, COL.T); R(5, 13, 5, 6, COL.K); R(13, 12, 6, 11, COL.T);
    R(7, 22, 7, 2, COL.CR);
    R(18, 18, 2, 5, COL.TD); R(18, 23, 4, 1, COL.CR);
    R(15, 18, 3, 5, COL.T); R(15, 23, 5, 1, COL.CR);
    head(hx, hy);
    return;
  }
  if (pose === 'sleep') {
    const b = f % 2;
    R(0, 21, 4, 3, COL.K);
    R(3, 17 - b, 16, 7 + b, COL.T); R(4, 17 - b, 12, 3, COL.K);
    R(13, 22, 7, 2, COL.CR);
    const hx = 19, hy = 15;
    R(hx - 2, hy + 3, 5, 5, COL.T);
    R(hx, hy + 1, 8, 6, COL.T); R(hx - 1, hy + 1, 3, 5, COL.TD); R(hx - 1, hy + 4, 3, 2, COL.K);
    R(hx + 5, hy + 3, 6, 4, COL.K); R(hx + 10, hy + 3, 2, 2, COL.E);
    R(hx + 4, hy + 3, 3, 1, COL.E);
    R(hx + 3, hy + 7, 9, 2, COL.CR);
    collar(hx - 2, hy + 3, 2, 5, 0); R(hx - 2, hy + 7, 2, 2, COL.GD);
    if (o.hat === 'party') R(hx + 1, hy, 4, 1, '#ff5fa2');
    else if (o.hat === 'crown') R(hx + 1, hy, 6, 1, COL.GD);
    else if (o.hat === 'cap') { R(hx + 1, hy, 6, 1, '#2f6fed'); }
    return;
  }
  // stand, walk, run
  const run = pose === 'run', walk = pose === 'walk';
  const bob = run ? (f % 2 ? -1 : 0) : 0;
  const up = (o.happy || run) ? f % 2 : 1;
  R(3, 10 + bob, 3, 2, COL.K);
  if (up) R(2, 8 + bob, 2, 3, COL.K); else R(1, 11 + bob, 3, 2, COL.K);
  R(5, 11 + bob, 15, 7, COL.T); R(6, 11 + bob, 13, 3, COL.K); R(7, 17 + bob, 10, 1, COL.CR);
  // legs: [x, far?]
  const legs = [[9, 1], [15, 1], [6, 0], [18, 0]];
  const lift = walk ? [[0, 1, 1, 0], [0, 0, 0, 0], [1, 0, 0, 1], [0, 0, 0, 0]][f % 4] : [0, 0, 0, 0];
  const dxs = run ? (f % 2 ? [1, -1, 2, -2] : [-2, 1, -2, 2]) : [0, 0, 0, 0];
  const order = [0, 1, 2, 3];
  order.forEach(i => {
    const [x, far] = legs[i];
    const lx = x + dxs[i], top = 18 + bob, end = 23 - lift[i] - (run && (i === 1 || i === 3) && f % 2 ? 1 : 0);
    R(lx, top, 3, Math.max(1, end - top), far ? COL.TD : COL.T);
    R(lx, end, 4, 1, COL.CR);
  });
  head(19, 4 + bob);
}

/* ---------- audio ---------- */
let AC = null;
function actx() { try { AC = AC || new (window.AudioContext || window.webkitAudioContext)(); if (AC.state === 'suspended') AC.resume().catch(() => {}); } catch (e) { AC = null; } return AC; }
function tone(freq, dur = 0.12, type = 'square', vol = 0.05, delay = 0, slideTo = 0) {
  if (!F('sound')) return;
  const a = actx(); if (!a) return;
  const t = a.currentTime + delay, o = a.createOscillator(), g = a.createGain();
  o.type = type; o.frequency.setValueAtTime(freq, t);
  if (slideTo) o.frequency.exponentialRampToValueAtTime(slideTo, t + dur);
  g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  o.connect(g); g.connect(a.destination); o.start(t); o.stop(t + dur + 0.02);
}
const jingle = () => { tone(1760, .16, 'triangle', .06); tone(2349, .16, 'triangle', .05, .07); tone(2637, .2, 'triangle', .05, .14); };
const bark = () => { tone(420, .13, 'sawtooth', .06, 0, 170); tone(380, .12, 'sawtooth', .05, .17, 150); };
const blip = (n = 0) => tone(440 + n * 60, .09, 'square', .04);

/* ---------- stage and Charlie ---------- */
const stage = $('#stage'), dogEl = $('#dog'), dogFx = $('#dogfx'), dogCv = $('#dogCanvas'), dctx = dogCv.getContext('2d');
const itemsEl = $('#stageItems'), bubbleEl = $('#bubble');
const ST = { w: 700, h: 460, floor: 400, minY: 170 };
function measure() {
  const r = stage.getBoundingClientRect();
  ST.w = r.width || 700; ST.h = r.height || 460; ST.floor = ST.h - 50; ST.minY = Math.min(170, ST.floor - 30);
  C.x = clamp(C.x, 50, ST.w - 50); C.y = clamp(C.y, ST.minY, ST.floor);
}
const CTX = {
  browser: { label: 'Browser', follow: true, quiet: false, title: 'Browser: a very normal tab', cls: '' },
  normal: { label: 'Normal window', follow: true, quiet: false, title: 'Notes: groceries.txt', cls: 'doc' },
  vscode: { label: 'VS Code', follow: false, quiet: true, title: 'VS Code: main.py', cls: 'code' },
  work: { label: 'Work app', follow: false, quiet: true, title: 'Spreadsheet: Q4 budget', cls: 'doc' },
};
const C = {
  x: 90, y: 400, face: 1, pose: 'stand', rest: 'stand', frame: 0, ft: 0, tgt: null, goal: null, act: null, tok: 0,
  sleeping: false, sleepAuto: false, sleepStart: 0, focus: false, lastAct: Date.now(), happyUntil: 0, openUntil: 0,
  followUntil: 0, carry: null, leash: false, key: '', zT: 0,
};
const PTR = { x: 0, y: 0, t: 0, in: false, sp: 0, lx: 0, ly: 0, lt: 0 };
const homePos = () => ({ x: S.set.home === 'left' ? 90 : ST.w - 90, y: ST.floor });
const atHome = () => { const h = homePos(); return Math.hypot(C.x - h.x, C.y - h.y) < 8; };
const studyWork = () => P.phase === 'work';
const quietNow = () => C.focus || studyWork() || (F('workQuiet') && CTX[S.set.ctx].quiet);
const blockUnprompted = () => S.set.dnd || C.focus || studyWork();

function moveTo(x, y, sp = 85) {
  return new Promise(res => {
    if (C.tgt && C.tgt.res) C.tgt.res(false);
    C.goal = null;
    C.tgt = { x: clamp(x, 50, ST.w - 50), y: clamp(y, ST.minY, ST.floor), sp, res };
  });
}
function cancelAct() {
  if (C.tgt) { const r = C.tgt.res; C.tgt = null; if (r) r(false); }
  C.tok++; C.act = null; C.goal = null; C.carry = null; C.rest = 'stand';
  $$('.item.ball', itemsEl).forEach(b => b.remove());
}
function startAct() { wake(true); cancelAct(); C.act = ++C.tok; C.lastAct = Date.now(); return C.tok; }
const alive = t => C.tok === t;
function endAct(t) { if (alive(t)) { C.act = null; C.lastAct = Date.now(); C.rest = 'stand'; } }
function wake(silent) {
  if (!C.sleeping) return;
  C.sleeping = false; C.sleepAuto = false; C.rest = 'stand'; C.lastAct = Date.now();
  if (!silent) bark();
}

function update(dt) {
  const T = C.tgt || C.goal; let moving = false, sp = 0;
  if (T) {
    const dx = T.x - C.x, dy = T.y - C.y, d = Math.hypot(dx, dy), step = T.sp * dt;
    if (d <= step || d < 1) {
      C.x = T.x; C.y = T.y;
      if (C.tgt) { const r = C.tgt.res; C.tgt = null; if (r) r(true); } else C.goal = null;
    } else {
      C.x += dx / d * step; C.y += dy / d * step; moving = true; sp = T.sp;
      if (Math.abs(dx) > 2) C.face = dx > 0 ? 1 : -1;
    }
  }
  C.pose = moving ? (sp >= 130 ? 'run' : 'walk') : C.rest;
  C.ft += dt;
  const fd = C.pose === 'run' ? 0.09 : C.pose === 'walk' ? 0.15 : C.pose === 'sleep' ? 0.9 : 0.28;
  if (C.ft >= fd) { C.ft = 0; C.frame = (C.frame + 1) % 4; }
  C.x = clamp(C.x, 50, ST.w - 50); C.y = clamp(C.y, ST.minY, ST.floor);
}
const isGlasses = () => P.phase === 'work';
function render(t) {
  const now = Date.now();
  const happy = now < C.happyUntil || (F('bars') && S.prog.bars.mood > 75 && C.pose !== 'sleep');
  const o = {
    pose: C.pose, frame: C.frame, happy,
    tongue: C.pose === 'run' || now < C.openUntil || (happy && C.pose !== 'sleep' && C.pose !== 'walk'),
    glasses: isGlasses(), hat: S.prog.equip.hat, collar: S.prog.equip.collar, blink: (t % 4300) < 130,
  };
  const key = JSON.stringify(o);
  if (key !== C.key) { C.key = key; drawDog(dctx, o); }
  dogCv.classList.toggle('flip', C.face < 0);
  dogEl.style.transform = `translate(${(C.x - 64).toFixed(1)}px, ${(C.y - 120).toFixed(1)}px)`;
  dogEl.style.zIndex = String(10 + Math.floor(C.y));
  if (!bubbleEl.hidden) {
    const bw = bubbleEl.offsetWidth, bh = bubbleEl.offsetHeight;
    bubbleEl.style.left = clamp(C.x - 30, 6, ST.w - bw - 6) + 'px';
    bubbleEl.style.top = clamp(C.y - 120 - bh - 12, 30, ST.h) + 'px';
  }
  if (C.carry) C.carry.style.transform = `translate(${(C.x + C.face * 50 - 12).toFixed(1)}px, ${(C.y - 46 + (C.frame % 2) * 2).toFixed(1)}px)`;
  drawLeash();
}
function drawLeash() {
  const path = $('#leashPath'), hand = $('#leashHand');
  if (!C.leash || !PTR.in) { path.setAttribute('d', ''); hand.setAttribute('cx', -30); return; }
  const cx = C.x + C.face * 34, cy = C.y - 72;
  const mx = (cx + PTR.x) / 2, my = (cy + PTR.y) / 2 + Math.min(40, Math.hypot(cx - PTR.x, cy - PTR.y) * 0.25);
  path.setAttribute('d', `M${PTR.x.toFixed(0)},${PTR.y.toFixed(0)} Q${mx.toFixed(0)},${my.toFixed(0)} ${cx.toFixed(0)},${cy.toFixed(0)}`);
  hand.setAttribute('cx', PTR.x); hand.setAttribute('cy', PTR.y);
}

/* ---------- brain (idle behaviour) ---------- */
function brain(now) {
  if (now - PTR.t > 120) PTR.sp = 0;
  if (C.act || C.sleeping) return;
  const forced = now < C.followUntil;
  if (C.leash && F('leash')) {
    const ty = clamp(PTR.y, ST.minY, ST.floor), d = Math.hypot(PTR.x - C.x, ty - C.y), L = 110;
    if (PTR.in && d > L) {
      const sp = PTR.sp > 650 ? 205 : PTR.sp > 60 ? 95 : 70;
      C.goal = { x: PTR.x - (PTR.x - C.x) / d * L * 0.8, y: clamp(ty - (ty - C.y) / d * L * 0.8, ST.minY, ST.floor), sp };
      C.rest = 'stand'; C.lastAct = now;
    } else if (PTR.in) { C.goal = null; C.face = PTR.x >= C.x ? 1 : -1; C.rest = 'stand'; }
    return;
  }
  if (quietNow() && !forced) {
    C.rest = 'sit';
    if (F('cornerHome') && !atHome()) C.goal = { ...homePos(), sp: 95 };
    return;
  }
  const follows = (F('followCursor') && CTX[S.set.ctx].follow) || forced;
  if (follows && PTR.in && now - PTR.t < 5000) {
    const ty = clamp(PTR.y, ST.minY, ST.floor), d = Math.hypot(PTR.x - C.x, ty - C.y);
    C.lastAct = now; C.rest = 'stand';
    if (d > 130) C.goal = { x: PTR.x - Math.sign(PTR.x - C.x) * 90, y: ty, sp: d > 380 ? 205 : 90 };
    else { C.goal = null; C.face = PTR.x >= C.x ? 1 : -1; }
    return;
  }
  if (C.goal) return;
  if (F('cornerHome') && F('returnHome') && now - C.lastAct > 5000 && !atHome()) { C.goal = { ...homePos(), sp: 95 }; C.rest = 'stand'; return; }
  if (!F('fidgets')) { C.rest = 'stand'; return; }
  const idle = now - C.lastAct;
  if (idle > 9000 && C.rest === 'stand') C.rest = 'sit';
  if (Math.random() < 0.04) C.openUntil = now + 1400;
  if (idle > 75000 && F('bars') && S.prog.bars.energy < 70) { C.rest = 'sleep'; C.sleeping = true; C.sleepAuto = true; C.sleepStart = now; }
}

/* ---------- speech and chat ---------- */
let bubbleT = 0;
function showBubble(text, ms = 4500) {
  if (!F('bubbles')) return;
  bubbleEl.textContent = text; bubbleEl.hidden = false;
  clearTimeout(bubbleT); bubbleT = setTimeout(() => { bubbleEl.hidden = true; }, ms);
}
function logChat(who, text) {
  const box = $('#chatLog'), d = document.createElement('div');
  d.className = 'msg ' + (who === 'You' ? 'you' : who === 'Charlie' ? 'charlie' : 'sys');
  d.textContent = text; box.appendChild(d);
  while (box.children.length > 80) box.firstChild.remove();
  box.scrollTop = box.scrollHeight;
}
const sys = t => logChat('sys', t);
function reply(text, ms) { logChat('Charlie', text); if (!C.focus) showBubble(text, ms || 4500); }
function speak(text, ms) { if (blockUnprompted()) return false; logChat('Charlie', text); showBubble(text, ms || 5500); return true; }
let toastT = 0;
function toast(t, ms = 2800) { const el = $('#toast'); el.textContent = t; el.hidden = false; clearTimeout(toastT); toastT = setTimeout(() => { el.hidden = true; }, ms); }

const CHAT = {
  hi: [/^(hi|hey|hello|yo|sup|hiya|wassup|what'?s up|heyy+)\b/, ['yooo what\'s good', 'hiii bestie', 'sup. ready to be productive or nah', '*tail goes brrr* hey!!']],
  how: [/how (are|r) (you|u)|how'?s it going|hbu/, ['living my best pixel life fr', 'vibing. belly is a 7/10, ears are a 10/10', 'no complaints, just treats on my mind', 'doing great. a treat would make it ten out of ten']],
  praise: [/good (boy|dog|puppy|pup)|cutie|so cute|love you|best dog|adorable|handsome/, ['stoppp i\'m blushing under all this fur', 'say it again, louder', 'main character energy and it\'s me', 'ok that is the nicest thing since the last treat']],
  thanks: [/thank|thx|ty\b/, ['anytime fam', 'no worries, that\'s what pups are for', 'we love a team player']],
  bored: [/bored|nothing to do|entertain/, ['say fetch. say it. i dare you', 'we could play a game? bone hunt is elite', 'bored? i can do a spin. i can do two spins']],
  sad: [/sad|stressed|anxious|bad day|tired|exhausted|overwhelmed|cry|lonely|burnt/, ['hey, i\'m here. want a quiet sit together? say "focus mode"', 'rough one huh. water, stretch, then one tiny task. i believe in you', 'you don\'t have to be productive to be loved. also i love you', 'sending a big pup lean. one thing at a time okay']],
  hungry: [/i'?m hungry|i am hungry|lunch|dinner|snack/, ['go eat something real, i\'ll wait', 'feed the human first, then me', 'food is a valid use of time, no cap']],
  joke: [/joke|funny/, ['what do you call a pile of kittens? a meowtain. sorry i\'m a dog', 'why did the dog sit in the shade? he didn\'t want to be a hot dog', 'i told my human a joke about a bone. it was humerus']],
  who: [/who are you|your name|what are you/, ['i\'m Charlie, a certified good boy in 32 by 30 pixels', 'Charlie. rottweiler-husky mix pup. professional nudger']],
  bad: [/bad (dog|boy)|stupid|dumb|hate you|shut up/, ['bro that hurt my pixels', 'rude. i\'m choosing to forgive you after a treat', '*ears droop* ok...']],
  bye: [/bye|goodnight|good night|gtg|see you|cya/, ['later! i\'ll guard the corner', 'night night. i\'ll be here, being a good boy', 'peace out, hydrate first']],
  lol: [/lol|lmao|haha|funny|😂/, ['😂 i\'m just built different', 'that was the joke, yes', 'we are so back']],
};
const FALLBACK = ['ok fr fr', 'say more, i\'m listening with both floppy ears', 'that is wild. also treats?', 'valid. try a command like "fetch" or "sit"', 'no thoughts, just vibes', 'i understood about 40% of that and i\'m proud', 'bark. (translation: i agree)'];
function chitchat(q) {
  for (const k of Object.keys(CHAT)) if (CHAT[k][0].test(q)) return pick(CHAT[k][1]);
  if (S.prog.bars.hunger < 30) return pick(['i would answer but my tummy is making noises', 'feed me and we can talk', 'hungry... treat please?']);
  return pick(FALLBACK);
}

const HELP = 'Try: sit, walk, run, fetch, sleep, go home, follow me, focus mode, study with me, timer 10 tea, roll, spin, jump, treat, add task buy milk, recap, be chill, stop focus, turn off sounds, turn on nudges, do not disturb.';
function onChat(raw) {
  const t = raw.trim(); if (!t) return;
  logChat('You', t); TD().chats++;
  const q = t.toLowerCase().replace(/[!?.,]+$/g, '');
  if (C.focus) {
    if (/(stop|end|exit|off|quit|cancel|wake|nudge).*focus|focus.*(off|stop|end)|^(wake up|nudge)/.test(q)) { exitFocus(true); return; }
    sys('Charlie is in focus mode, so he stays silent. Click him, or type "stop focus", to nudge him awake.');
    return;
  }
  if (!F('chat') && !F('commands')) { sys('Chat and commands are both off. Turn them on in Switches.'); return; }
  if (F('commands') && runCommand(q, t)) { save(); return; }
  if (F('chat')) { reply(chitchat(q)); bump('mood', 0.5); }
  else sys('That is not a command, and chat replies are off.');
}

function parseDur(q) {
  const m = q.match(/(\d+(?:\.\d+)?)\s*(hours?|hrs?|h|minutes?|mins?|m|seconds?|secs?|s)?\b/);
  if (!m) return null;
  let n = parseFloat(m[1]); const u = (m[2] || 'm')[0];
  if (u === 'h') n *= 3600; else if (u === 's') n *= 1; else n *= 60;
  const rest = (q.slice(0, m.index) + ' ' + q.slice(m.index + m[0].length)).replace(/\b(set|start|a|an|the|timer|alarm|for|of|remind me|in|to|please|me|minutes?|mins?)\b/g, ' ').replace(/\s+/g, ' ').trim();
  return { sec: n, label: rest };
}

function setFeature(id, on) { S.set.f[id] = on; sideEffects(id); save(); applyFeatures(); }
function toggleByPhrase(on, phrase) {
  const p = phrase.replace(/\b(the|my|all|please|mode|reminders?|off|on)\b/g, ' ').replace(/\s+/g, ' ').trim();
  if (/^(everything|things|it all|all)?$/.test(phrase.replace(/\b(the|my|please)\b/g, '').trim()) || /everything|all of it/.test(phrase)) {
    S.set.dnd = on === false; applyDnd(); return 'Do not disturb is ' + (S.set.dnd ? 'on. No unprompted nudges.' : 'off.');
  }
  if (/^nudges?$/.test(p) || /^reminders?$/.test(p)) { FEATS.filter(f => f[0].startsWith('n_')).forEach(f => { S.set.f[f[0]] = on; }); applyFeatures(); return 'All nudges ' + (on ? 'on' : 'off') + '.'; }
  if (/^games?$/.test(p)) { FEATS.filter(f => f[0].startsWith('g_')).forEach(f => { S.set.f[f[0]] = on; }); applyFeatures(); return 'All games ' + (on ? 'on' : 'off') + '.'; }
  const words = p.split(' ').filter(w => w.length > 2);
  let best = null, bs = 0;
  for (const [id, , label] of FEATS) {
    const hay = (FEAT_KEYS[id] + ' ' + label.toLowerCase()).split(/\s+/);
    const score = words.filter(w => hay.some(h => h === w || h.startsWith(w) || w.startsWith(h) && h.length > 3)).length;
    if (score > bs) { bs = score; best = id; }
  }
  if (!best) return null;
  setFeature(best, on);
  return FEATS.find(f => f[0] === best)[2] + ' is ' + (on ? 'on' : 'off') + '.';
}

function runCommand(q, raw) {
  let m;
  if (/^(help|commands|what can you do)/.test(q)) { reply(HELP, 9000); return true; }
  if (/do not disturb|don'?t disturb|\bdnd\b/.test(q)) { S.set.dnd = !/\b(off|disable|stop)\b/.test(q); applyDnd(); reply(S.set.dnd ? 'DND on. i\'ll be quiet until you say so.' : 'DND off. nudges are back!'); return true; }
  if ((m = q.match(/\b(turn|switch)\s+(everything|things|it all|all)\s+(off|on)\b/))) { S.set.dnd = m[3] === 'off'; applyDnd(); reply(S.set.dnd ? 'everything quiet. DND on.' : 'DND off. i\'m back on duty!'); return true; }
  if ((m = q.match(/\b(turn|switch)\s+(off|on)\s+(.+)/)) || (m = q.match(/^(disable|enable)\s+()(.+)/))) {
    const on = m[2] === 'on' || m[1] === 'enable';
    const phrase = m[3];
    if (/focus/.test(phrase)) { if (on) enterFocus(); else exitFocus(true); return true; }
    if (/study|pomodoro/.test(phrase) && !on) { stopStudy(); reply('Study mode stopped.'); return true; }
    const r = toggleByPhrase(on, phrase);
    if (r) { reply(r); return true; }
    reply('I couldn\'t find a switch for "' + phrase + '". See the Switches tab.'); return true;
  }
  if (/^(be |vibe |mode )?\s*(chill|funny|unhinged)\b|\b(vibe|be)\s+(chill|funny|unhinged)/.test(q) && (m = q.match(/chill|funny|unhinged/))) {
    S.set.vibe = m[0]; renderNudgeUI(); save(); reply('vibe set to ' + m[0] + (m[0] === 'unhinged' ? ' 💀' : '.')); return true;
  }
  if (/\b(stop|end|quit|cancel|exit)\b.*\b(study|pomodoro)|\bstudy\b.*\b(off|stop|end)/.test(q)) { stopStudy(); reply('Study mode over. nice work!'); return true; }
  if (/\b(stop|end|quit|exit)\b.*\bfocus|\bfocus\b.*(off|stop)/.test(q)) { exitFocus(true); return true; }
  if (/\b(stop|stay|enough|chill)\b/.test(q) && !/(sit|timer)/.test(q) && /^(stop|enough|that'?s enough|chill)$/.test(q)) { cancelAct(); C.leash = false; syncLeash(); reply('ok ok, stopping'); return true; }
  if (/\bfocus\b/.test(q)) { enterFocus(); return true; }
  if (/\bstudy\b|pomodoro/.test(q)) { startStudy(); return true; }
  if (/\btimer\b|remind me in|\balarm\b/.test(q)) {
    const d = parseDur(q);
    if (!d || !d.sec) { reply('how long? try "timer 10 tea" or "timer 90 seconds"'); return true; }
    addTimer(d.label || 'Timer', d.sec); return true;
  }
  if ((m = raw.match(/^(?:add|new)\s+(?:a\s+)?(?:task|todo|to-do)[:\s]+(.+)/i))) { addTodo(m[1]); return true; }
  if (/\brecap\b|summary of (my|the) day/.test(q)) { if (!F('recap')) reply('recap is switched off'); else showRecap(); return true; }
  if (/go home|\bhome\b|your corner|your spot|go to bed|to your bed/.test(q)) { cmdGoHome(); return true; }
  if (/follow me|come here|\bcome\b|\bfollow\b/.test(q)) { cmdFollow(); return true; }
  if (/\bfetch\b|\bball\b/.test(q)) { cmdFetch(); return true; }
  if (/\b(sleep|nap|goodnight|good night|bedtime)\b/.test(q) && !/sleep (reminder|nudge)/.test(q)) { cmdSleep(); return true; }
  if (/\bwalk\b/.test(q)) { if (/leash|mode/.test(q)) { toggleLeash(true); reply('walk mode on. move your cursor over my desktop!'); } else cmdWalk(false); return true; }
  if (/\brun\b|\bzoom\b|\bzoomies\b/.test(q)) { cmdWalk(true); return true; }
  for (const [id, label, req] of TRICKS) if (new RegExp('\\b' + id + '\\b').test(q)) { doTrick(id, label, req); return true; }
  if (/\b(pet|pat|scratch|belly)\b/.test(q)) { petDog(); return true; }
  if (/treat|feed|\bsnack for you\b/.test(q) && !/hungry/.test(q)) { feedDog(); return true; }
  if (/\b(games?|play)\b/.test(q)) { switchTab('play'); reply('pick a game on the Play tab!'); return true; }
  if (/\bmood|level|streak|stats\b/.test(q)) {
    reply('Lv ' + level() + ' ' + LV_NAMES[level() - 1] + ', ' + S.prog.streak + ' day streak, mood ' + Math.round(S.prog.bars.mood) + ', hunger ' + Math.round(S.prog.bars.hunger) + ', energy ' + Math.round(S.prog.bars.energy) + '.', 7000); return true;
  }
  return false;
}

/* ---------- commands: movement ---------- */
function randSpot(minDist = 160) {
  for (let i = 0; i < 12; i++) { const x = rnd(70, ST.w - 70), y = rnd(ST.minY, ST.floor); if (Math.hypot(x - C.x, y - C.y) > minDist) return { x, y }; }
  return { x: ST.w / 2, y: ST.floor - 10 };
}
async function cmdGoHome() {
  const t = startAct(); reply('heading home!');
  const h = homePos(); await moveTo(h.x, h.y, 130);
  if (alive(t)) { C.face = S.set.home === 'left' ? 1 : -1; } endAct(t);
}
function cmdFollow() {
  wake(true); cancelAct(); C.followUntil = Date.now() + 60000; C.lastAct = Date.now();
  if (quietNow() && !C.focus) reply('ok, following you for a minute even though i\'m in work mode');
  else reply('on your heels for the next minute, boss');
}
async function cmdWalk(fast) {
  const t = startAct(); reply(fast ? 'ZOOOOM' : 'walkies!');
  const sp = fast ? 215 : 85;
  for (let i = 0; i < (fast ? 3 : 2) && alive(t); i++) { const s = randSpot(); await moveTo(s.x, s.y, sp); await sleep(fast ? 250 : 700); }
  if (alive(t) && F('cornerHome') && F('returnHome')) { const h = homePos(); await moveTo(h.x, h.y, sp); }
  if (alive(t)) { C.happyUntil = Date.now() + 3000; bump('mood', 3); bump('energy', -3); } endAct(t);
}
async function cmdSleep() {
  const t = startAct(); reply('nap time... zzz');
  if (F('cornerHome') && !atHome()) { const h = homePos(); await moveTo(h.x, h.y, 100); }
  if (!alive(t)) return;
  C.act = null; C.rest = 'sleep'; C.sleeping = true; C.sleepAuto = false;
}
function enterFocus() {
  if (!F('focus')) { reply('focus mode is switched off'); return; }
  wake(true); cancelAct(); C.focus = true; C.leash = false; syncLeash(); bubbleEl.hidden = true;
  $('#focusBtn').textContent = 'Nudge Charlie (end focus)';
  logChat('Charlie', 'Focus mode on. I\'ll sit here silently. Click me when you want to nudge me back.');
  toast('Focus mode on. Charlie is silent.'); updateStatus();
}
function exitFocus(fromChat) {
  if (!C.focus) return;
  C.focus = false; C.lastAct = Date.now(); $('#focusBtn').textContent = 'Start focus mode';
  reply('yo you nudged me! focus mode off. ' + pick(['proud of you', 'how\'d it go?', 'hydrate?']));
  bark(); updateStatus();
}

/* ---------- petting and feeding ---------- */
function heartBurst(n = 3) {
  for (let i = 0; i < n; i++) {
    const h = document.createElement('div'); h.className = 'heart'; h.textContent = '♥';
    h.style.left = (C.x + rnd(-30, 30)) + 'px'; h.style.top = (C.y - 105 + rnd(-10, 10)) + 'px'; h.style.animationDelay = (i * 0.12) + 's';
    itemsEl.appendChild(h); setTimeout(() => h.remove(), 1500 + i * 120);
  }
}
let lastPet = 0;
function petDog() {
  if (C.focus) { exitFocus(); return; }
  if (!F('petting')) { reply('petting is switched off'); return; }
  wake(true); C.lastAct = Date.now(); C.happyUntil = Date.now() + 4000;
  heartBurst(4); jingle(); TD().pets++;
  bump('mood', 4);
  if (Date.now() - lastPet > 4000) { S.prog.xp += 1; lastPet = Date.now(); }
  if (Math.random() < 0.35) reply(pick(['yesss right there', 'best human fr', 'my bell is ringing, i\'m so happy', 'more pets pls', '*tail helicopter*']), 2500);
  save(); renderAll();
}
function feedDog() {
  if (!F('treats')) { reply('treats are switched off'); return; }
  if (S.prog.treats < 1) { reply('no treats left! finish a task or win a game to earn some'); return; }
  wake(true); S.prog.treats--; TD().fed++;
  bump('hunger', 25); bump('mood', 6); bump('energy', 3);
  C.lastAct = Date.now(); C.happyUntil = Date.now() + 5000; C.openUntil = Date.now() + 1200;
  S.prog.xp += 3; heartBurst(3); bark(); reply(pick(['NOM NOM. best. day. ever.', 'treat acquired, loyalty +100', 'chef\'s kiss', 'crunchy. thank you!']));
  save(); renderAll();
}

/* ---------- tricks ---------- */
async function doTrick(id, label, req) {
  if (!F('tricks')) { reply('tricks are switched off'); return; }
  if (!unlocked(req)) { reply('i haven\'t learned ' + label.toLowerCase() + ' yet. friendship level ' + req + ' unlocks it.'); return; }
  const t = startAct();
  if (id === 'sit') { C.rest = 'sit'; reply('sitting like a pro'); await sleep(3200); }
  else {
    dogFx.className = 'dogfx fx-' + id; reply({ roll: 'roll roll roll!', spin: 'wheee spin!', jump: 'hup!' }[id], 2000); blip(2);
    await sleep(850); dogFx.className = 'dogfx';
  }
  if (alive(t)) { TD().tricks++; S.prog.xp += 1; bump('mood', 3); bump('energy', -2); C.happyUntil = Date.now() + 2500; }
  endAct(t); save(); renderAll();
}

/* ---------- items, fetch ---------- */
const SPRITES = {
  ball: { map: ['..gggg..', '.gwggwg.', 'gwggggwg', 'gggggggg', 'gggggggg', 'gwggggwg', '.gwggwg.', '..gggg..'], pal: { g: '#b6e04a', w: '#f6ffd0' } },
  bone: { map: ['ww....ww', 'wwwwwwww', 'ww....ww', '........'], pal: { w: '#f6f1e4' } },
};
function makeItem(kind, size = 24) {
  const spr = SPRITES[kind], el = document.createElement('div'); el.className = 'item ' + kind;
  el.style.width = el.style.height = size + 'px';
  const c = document.createElement('canvas'); c.width = 8; c.height = 8; const x = c.getContext('2d');
  spr.map.forEach((row, y) => [...row].forEach((ch, i) => { if (ch !== '.') { x.fillStyle = spr.pal[ch]; x.fillRect(i, y, 1, 1); } }));
  el.appendChild(c); itemsEl.appendChild(el); return el;
}
function flyItem(el, from, to, ms) {
  return new Promise(res => {
    const t0 = performance.now();
    const step = now => {
      const k = clamp((now - t0) / ms, 0, 1), x = from.x + (to.x - from.x) * k, y = from.y + (to.y - from.y) * k - Math.sin(k * Math.PI) * 120;
      el.style.transform = `translate(${x - 12}px, ${y - 12}px)`;
      if (k < 1 && el.isConnected) requestAnimationFrame(step); else res();
    };
    requestAnimationFrame(step);
  });
}
async function cmdFetch(tx, ty) {
  if (!F('fetch')) { reply('fetch is switched off'); return; }
  const t = startAct();
  const from = PTR.in ? { x: PTR.x, y: PTR.y } : { x: S.set.home === 'left' ? 230 : ST.w - 230, y: ST.floor - 60 };
  const to = tx != null ? { x: clamp(tx, 70, ST.w - 70), y: clamp(ty, ST.minY, ST.floor) } : randSpot(220);
  const ball = makeItem('ball'); reply(pick(['BALL?! yes!!', 'i\'m on it!', 'throw it throw it']), 1800);
  await flyItem(ball, from, { x: to.x, y: to.y - 10 }, 750);
  if (!alive(t)) { ball.remove(); return; }
  ball.style.transform = `translate(${to.x - 12}px, ${to.y - 22}px)`;
  bark(); await moveTo(to.x, to.y, 215);
  if (!alive(t)) { ball.remove(); return; }
  C.carry = ball; C.openUntil = Date.now() + 99999;
  const back = { x: clamp(from.x - Math.sign(from.x - C.x || 1) * 80, 70, ST.w - 70), y: clamp(from.y + 40, ST.minY, ST.floor) };
  await moveTo(back.x, back.y, 190);
  C.openUntil = 0;
  if (!alive(t)) { ball.remove(); return; }
  C.carry = null; ball.style.transform = `translate(${C.x + C.face * 50 - 12}px, ${C.y - 20}px)`;
  C.happyUntil = Date.now() + 3500; reply(pick(['got it! who\'s a good boy? me', 'delivery complete', 'again again again']), 2500); jingle();
  await sleep(1400); ball.remove();
  if (alive(t)) { TD().fetches++; S.prog.xp += 2; bump('mood', 5); bump('energy', -4); }
  endAct(t); save(); renderAll();
}

/* ---------- leash ---------- */
function syncLeash() {
  const b = $('#leashBtn'); b.textContent = C.leash ? 'Stop walk' : 'Start walk';
  stage.style.cursor = C.leash ? 'none' : '';
  updateStatus();
}
function toggleLeash(force) {
  if (!F('leash')) { reply('walk mode is switched off'); return; }
  C.leash = typeof force === 'boolean' ? force : !C.leash;
  if (C.leash) { if (C.focus) exitFocus(); cancelAct(); wake(true); C.goal = null; }
  else { C.goal = null; C.lastAct = Date.now(); bump('mood', 4); S.prog.xp += 2; save(); }
  syncLeash();
}

/* ---------- nudges ---------- */
const NUDGE = {
  water: { label: 'Water', min: 45, tag: 'Drink water' },
  sleep: { label: 'Sleep', at: '23:00', tag: 'Time to wind down' },
  break: { label: 'Break', min: 60, tag: 'Take a break' },
  eyes: { label: 'Eye rest', min: 20, tag: 'Rest your eyes' },
  food: { label: 'Food', min: 240, tag: 'Eat something' },
};
const LINES = {
  water: {
    chill: ['Water time. Tiny sips count.', 'Quick hydration check. Take a sip?', 'Your water bottle misses you.', 'A glass of water would be lovely right now.'],
    funny: ['Sip sip hooray. Your cells are on a dry streak.', 'I drink from puddles and I\'m still doing better than you. Water!', 'You are 60% water. Top it up, human.', 'Plot twist: the glass is meant to be empty. Refill it.'],
    unhinged: ['DRINK WATER OR THE SPREADSHEET WINS 💀', 'bro you are a raisin in a hoodie. hydrate.', 'water. now. i have seen your tab count and i am scared.', 'your kidneys just filed a missing person report for water'],
  },
  sleep: {
    chill: ['It\'s getting late. Maybe start winding down.', 'Bedtime soon. Screens off when you\'re ready.', 'Rest is productive too. Time for bed?', 'Sleepy pup says: sleepy human, go to bed.'],
    funny: ['It\'s past your bedtime and I have the zoomies. Both of us should sleep.', 'The pillow called. It says you owe it a visit.', 'Sleep is free and has amazing graphics. Go.', 'I would nap on your keyboard but you\'re not done yet. Wrap it up!'],
    unhinged: ['GO TO BED. THE TASK WILL STILL BE THERE AND SO WILL YOUR EYE BAGS 💀', 'it is giving 3am gremlin. horizontal. now.', 'sleep is the cheat code and you keep skipping the tutorial', 'future you is begging. please. bed.'],
  },
  break: {
    chill: ['You\'ve been at it a while. Stand up and stretch.', 'Break time. Walk around for five minutes.', 'Step away for a moment. The work will wait.', 'Roll your shoulders. Take a breath.'],
    funny: ['Stand up! Your chair has started to recognise your shape.', 'Break o\'clock. I\'ll hold the tab, you go stretch.', 'Even laptops cool down. Take five.', 'Walkies for you. Not me. I\'m comfy.'],
    unhinged: ['STAND UP YOU ARE BECOMING FURNITURE 💀', 'touch grass or at least touch a hallway', 'your spine is writing a strongly worded email. take a break.', 'five minutes. leave the laptop. i\'ll scream if you don\'t.'],
  },
  eyes: {
    chill: ['Look at something far away for 20 seconds.', 'Eye rest: blink a few times and look out the window.', 'Give your eyes a short break from the screen.', '20-20-20: 20 feet away, 20 seconds.'],
    funny: ['Look at something 20 feet away. A tree. A wall. A dog. Me, ideally.', 'Your eyes are on 1% battery. Look away for 20 seconds.', 'Blink! Yes, on purpose. You forgot.', 'Stare into the distance like a main character for 20 seconds.'],
    unhinged: ['BLINK. BLINK RIGHT NOW. YOU\'RE A STATUE 💀', 'your eyeballs are crispy. look at literally anything else.', 'screen gaze detected. look away or i bark.', 'eyes: dry. screen: bright. me: concerned. look away!'],
  },
  food: {
    chill: ['Have you eaten recently? A snack could help.', 'Time for a proper meal, if you haven\'t yet.', 'Food break. Something warm, maybe?', 'Your brain runs on food. Go refuel.'],
    funny: ['I smell a snack opportunity. Go find one and share the crumbs.', 'Your stomach and I are both staring at the fridge.', 'Meal time. Chips do not count as a food group.', 'Eat something real. Dogs eat twice a day, you can manage once.'],
    unhinged: ['EAT. A. MEAL. THE VENDING MACHINE IS NOT A FOOD GROUP 💀', 'you\'re running on vibes and spite. add calories.', 'hungry human detected. initiate sandwich protocol.', 'go eat or i start chewing the router'],
  },
};
const NX = { water: 0, sleep: 0, break: 0, eyes: 0, food: 0, sleepFired: '' };
function resetNx(type) {
  if (type === 'sleep') return;
  NX[type] = Date.now() + S.set.nudge[type].min * 60000;
}
function nudgeInit() { ['water', 'break', 'eyes', 'food'].forEach(resetNx); }
function nudgeLine(type) {
  const pool = LINES[type][S.set.vibe].slice();
  if (F('myLines')) pool.push(...S.set.custom[type]);
  return pick(pool);
}
function fireNudge(type, test) {
  const line = nudgeLine(type);
  if (!test) TD().nudges++;
  logChat('Charlie', line); showBubble(line, 8000); bark();
  const b = $('#nudgeBanner');
  b.innerHTML = '<h4>' + esc(NUDGE[type].tag) + '</h4><p>' + esc(line) + '</p><div class="row"><button class="btn small primary" data-a="done" type="button">Done</button><button class="btn small" data-a="snooze" type="button">Snooze 10 min</button></div>';
  b.hidden = false; b.dataset.type = type;
  clearTimeout(b._t); b._t = setTimeout(() => { b.hidden = true; }, 20000);
  C.happyUntil = Date.now() + 2000; C.openUntil = Date.now() + 1500; save(); renderAll();
}
$('#nudgeBanner').addEventListener('click', e => {
  const a = e.target.closest('button'); if (!a) return;
  const b = $('#nudgeBanner'), type = b.dataset.type;
  if (a.dataset.a === 'snooze') { if (type !== 'sleep') NX[type] = Date.now() + 10 * 60000; else NX.sleepFired = ''; }
  else { S.prog.xp += 1; bump('mood', 2); heartBurst(2); }
  b.hidden = true; renderAll();
});
function tickNudges(now) {
  const blocked = blockUnprompted();
  for (const type of ['water', 'break', 'eyes', 'food']) {
    if (!F('n_' + type)) continue;
    if (now >= NX[type]) {
      if (blocked) { NX[type] = now + 60000; continue; }
      resetNx(type); fireNudge(type);
    }
  }
  if (F('n_sleep')) {
    const [hh, mm] = S.set.nudge.sleep.at.split(':').map(Number), d = new Date();
    const at = new Date(d.getFullYear(), d.getMonth(), d.getDate(), hh || 0, mm || 0).getTime();
    const since = now - at;
    if (since >= 0 && since < 3 * 3600000 && now >= (NX.sleepNext || 0) && !blocked) { NX.sleepNext = now + 30 * 60000; fireNudge('sleep'); }
    if (since < 0) NX.sleepNext = 0;
  }
}

/* ---------- custom timers ---------- */
function addTimer(label, sec) {
  if (!F('timers')) { reply('custom timers are switched off'); return; }
  S.prog.timers.push({ id: uid(), label: label.slice(0, 40), end: Date.now() + sec * 1000, total: sec });
  reply('timer set: ' + label + ' for ' + (sec >= 60 ? Math.round(sec / 60) + ' min' : sec + ' sec')); save(); renderTimers();
}
function tickTimers(now) {
  if (!F('timers')) return;
  const due = S.prog.timers.filter(t => now >= t.end);
  if (!due.length) return;
  S.prog.timers = S.prog.timers.filter(t => now < t.end);
  due.forEach(t => {
    const msg = '"' + t.label + '" is done!';
    if (!S.set.dnd && !C.focus) { logChat('Charlie', 'Timer up: ' + t.label + '!'); showBubble('Timer up: ' + t.label + '!', 7000); bark(); jingle(); }
    else logChat('sys', 'Timer finished: ' + t.label);
    const b = $('#nudgeBanner');
    b.innerHTML = '<h4>Timer</h4><p>' + esc(msg) + '</p><div class="row"><button class="btn small primary" data-a="done" type="button">OK</button></div>';
    b.dataset.type = 'timer'; b.hidden = false;
  });
  save(); renderTimers();
}

/* ---------- study and Pomodoro ---------- */
const P = { phase: 'idle', left: 0, paused: false, round: 0 };
function startStudy() {
  if (!F('study')) { reply('study mode is switched off'); return; }
  if (C.focus) exitFocus();
  const st = S.set.study;
  if (P.phase !== 'idle') { P.paused = false; renderStudy(); return; }
  cancelAct(); wake(true); C.leash = false; syncLeash();
  P.phase = 'work'; P.left = st.work * 60; P.paused = false; P.round = 0;
  logChat('Charlie', 'Glasses on. Study session 1 of ' + st.goal + ': ' + st.work + ' minutes. Let\'s go.');
  showBubble('glasses on. let\'s study!', 3500); blip(3); switchTab('modes'); renderStudy(); updateStatus();
}
function stopStudy() { P.phase = 'idle'; P.paused = false; P.left = 0; P.round = 0; renderStudy(); updateStatus(); }
function tickStudy() {
  if (P.phase === 'idle' || P.paused) return;
  P.left--;
  if (P.left > 0) { if (P.phase === 'work') renderStudyTime(); else renderStudyTime(); return; }
  const st = S.set.study;
  if (P.phase === 'work') {
    P.round++;
    if (F('sessions')) TD().sessions++;
    S.prog.xp += 8; S.prog.treats += 1; bump('mood', 4); bump('energy', -6);
    if (P.round >= st.goal) {
      P.phase = 'idle'; logChat('Charlie', 'Goal hit! ' + st.goal + ' sessions done. I\'m so proud. Take a real break.'); showBubble('GOAL HIT. ' + st.goal + ' sessions!', 8000);
      bark(); jingle(); heartBurst(5);
    } else {
      P.phase = 'break'; P.left = st.brk * 60;
      const m = 'Session ' + P.round + ' done! Break for ' + st.brk + ' min. +1 treat';
      logChat('Charlie', m); showBubble(m, 8000); bark(); jingle(); heartBurst(3);
    }
  } else {
    P.phase = 'work'; P.left = st.work * 60;
    const m = 'Break over. Session ' + (P.round + 1) + ' of ' + st.goal + '. Glasses back on.';
    logChat('Charlie', m); showBubble(m, 6000); blip(4);
  }
  save(); renderAll(); updateStatus();
}

/* ---------- needs ---------- */
function tickBars(dt) {
  const b = S.prog.bars;
  b.hunger = clamp(b.hunger - dt / 360, 0, 100);
  b.energy = clamp(b.energy + (C.sleeping ? dt / 6 : -dt / 600), 0, 100);
  b.mood = clamp(b.mood - dt / 480 - (b.hunger < 25 ? dt / 240 : 0) + (C.sleeping ? 0 : 0), 0, 100);
  b.t = Date.now();
}
let lastWhine = 0;
function whine(now) {
  if (!F('bars') || blockUnprompted() || now - lastWhine < 20 * 60000) return;
  const b = S.prog.bars;
  if (b.hunger < 25) { lastWhine = now; speak('my tummy is making noises... treat?', 6000); }
  else if (b.energy < 15) { lastWhine = now; speak('so sleepy... can i nap?', 6000); }
}
function zees(now) {
  if (!C.sleeping || now - C.zT < 1700) return;
  C.zT = now;
  const z = document.createElement('div'); z.className = 'zee'; z.textContent = 'Z';
  z.style.left = (C.x + C.face * 50) + 'px'; z.style.top = (C.y - 90) + 'px'; itemsEl.appendChild(z); setTimeout(() => z.remove(), 1900);
}

/* ---------- to-do ---------- */
function addTodo(text) {
  text = text.trim().slice(0, 80); if (!text) return;
  if (!F('todo')) { reply('the to-do list is switched off'); return; }
  S.prog.todo.push({ id: uid(), text, done: false }); save(); renderTodo(); reply('added: ' + text + '. finish it and i owe you a treat!', 4000);
}
function toggleTodo(id) {
  const t = S.prog.todo.find(x => x.id === id); if (!t) return;
  t.done = !t.done;
  if (t.done && !t.paid) { t.paid = true; TD().tasks++; S.prog.treats += 1; S.prog.xp += 4; bump('mood', 5); heartBurst(3); jingle(); reply(pick(['task crushed! here\'s a treat for you to give me', 'W. treat earned', 'you did the thing!!']), 3500); }
  save(); renderAll();
}

/* ---------- recap ---------- */
function openModal(title, bodyHtml, actions) {
  $('#modalTitle').textContent = title; $('#modalBody').innerHTML = bodyHtml;
  const a = $('#modalActions'); a.innerHTML = '';
  actions.forEach(([label, fn, cls]) => { const b = document.createElement('button'); b.type = 'button'; b.className = 'btn ' + (cls || ''); b.textContent = label; b.addEventListener('click', () => { closeModal(); if (fn) fn(); }); a.appendChild(b); });
  $('#modal').hidden = false; const first = a.querySelector('button'); if (first) first.focus();
}
function closeModal() { $('#modal').hidden = true; }
function showRecap() {
  const t = TD(), L = level();
  const rows = [['Pets', t.pets], ['Treats fed', t.fed], ['Tasks finished', t.tasks], ['Study sessions', t.sessions], ['Games played', t.games], ['Fetches', t.fetches], ['Tricks', t.tricks], ['Nudges answered', t.nudges], ['Messages sent', t.chats]];
  const score = t.pets + t.fed * 2 + t.tasks * 3 + t.sessions * 4 + t.games * 2;
  const msg = score > 25 ? 'Absolute legend day. I\'m exhausted and so proud.' : score > 8 ? 'Solid day. We did stuff and I got pets. 10/10.' : 'Quiet day. Tomorrow we do one small thing together, deal?';
  openModal('Charlie\'s recap for today',
    '<div class="recap">' + rows.map(r => '<span>' + r[0] + '</span><b>' + r[1] + '</b>').join('') + '</div><p style="margin-top:12px">' + esc(msg) + '</p><p class="meta">Friendship level ' + L + ' (' + LV_NAMES[L - 1] + '). Streak: ' + S.prog.streak + ' day' + (S.prog.streak === 1 ? '' : 's') + '.</p>',
    [['Good night, Charlie', null, 'primary']]);
  bark();
}
function checkRecap(now) {
  if (!F('recap') || S.set.dnd || C.focus || !$('#modal').hidden) return;
  const d = new Date(), [hh, mm] = S.set.recapAt.split(':').map(Number);
  if (S.prog.recapShown !== dayKey() && (d.getHours() > hh || (d.getHours() === hh && d.getMinutes() >= mm))) { S.prog.recapShown = dayKey(); save(); showRecap(); }
}

/* ---------- mini games ---------- */
const GAMES = {
  catch: { title: 'Catch the treat', blurb: 'Run under the treats. Dodge socks.', run: gCatch },
  hide: { title: 'Hide and seek', blurb: 'Find him in the boxes.', run: gHide },
  tug: { title: 'Tug of war', blurb: 'Tap fast to win the rope.', run: gTug },
  frisbee: { title: 'Frisbee', blurb: 'Time your throw.', run: gFrisbee },
  simon: { title: 'Simon says', blurb: 'Copy the trick order.', run: gSimon },
  bone: { title: 'Bone hunt', blurb: 'Dig with Charlie\'s nose.', run: gBone },
};
let gameClean = null, gameId = '';
const dogURL = o => { const c = document.createElement('canvas'); c.width = 32; c.height = 30; drawDog(c.getContext('2d'), Object.assign({ pose: 'stand', hat: S.prog.equip.hat, collar: S.prog.equip.collar }, o)); return c.toDataURL(); };
function openGame(id) {
  if (!F('g_' + id)) return;
  closeGame(); gameId = id; wake(true); C.lastAct = Date.now();
  $('#gameTitle').textContent = GAMES[id].title; $('#gameLayer').hidden = false;
  const body = $('#gameBody'); body.innerHTML = '';
  gameClean = GAMES[id].run(body, (score, o) => finishGame(id, score, o || {}));
  $('#gameExit').focus();
}
function closeGame() { if (gameClean) { try { gameClean(); } catch (e) { /* ignore */ } gameClean = null; } $('#gameLayer').hidden = true; $('#gameBody').innerHTML = ''; }
function finishGame(id, score, o) {
  if (gameClean) { try { gameClean(); } catch (e) { /* ignore */ } gameClean = null; }
  const xp = o.xp ?? 5, treats = o.treats ?? 0;
  const best = S.prog.best[id] || 0, isBest = score > best;
  if (isBest) S.prog.best[id] = score;
  TD().games++; award(xp, treats, 8); bump('energy', -4);
  const body = $('#gameBody');
  body.innerHTML = '<div class="result"><div class="big">' + esc(score) + '</div><p>' + esc(o.line || 'Nice one!') + '</p><p class="meta">' + (isBest ? 'New best!' : 'Best: ' + best) + ' · +' + xp + ' friendship' + (treats ? ', +' + treats + ' treat' + (treats > 1 ? 's' : '') : '') + '</p><div class="row wrap" style="justify-content:center"><button class="btn primary" id="gAgain" type="button">Play again</button><button class="btn" id="gDone" type="button">Back to desktop</button></div></div>';
  $('#gAgain').addEventListener('click', () => openGame(id)); $('#gDone').addEventListener('click', closeGame); $('#gAgain').focus();
  jingle(); C.happyUntil = Date.now() + 4000;
}

function gCatch(body, end) {
  body.innerHTML = '<div class="gstat"><span id="gcS">Score 0</span><span id="gcT">25s</span></div><canvas class="arena" id="gc" width="360" height="300"></canvas><p class="hint">Move your mouse or finger, or press the arrow keys. Treats +2, bones +1, socks -2.</p>';
  const cv = $('#gc'), cx = cv.getContext('2d'); cx.imageSmoothingEnabled = false;
  const spr = document.createElement('canvas'); spr.width = 32; spr.height = 30; const sx = spr.getContext('2d');
  let px = 180, score = 0, tl = 25, items = [], spawn = 0, last = performance.now(), run = true, raf = 0, fr = 0, face = 1; const keys = {};
  const mv = e => { const r = cv.getBoundingClientRect(); const nx = clamp((e.clientX - r.left) / r.width * 360, 40, 320); face = nx >= px ? 1 : -1; px = nx; };
  cv.addEventListener('pointermove', mv); cv.addEventListener('pointerdown', mv);
  const kd = e => { keys[e.key] = 1; if (e.key.startsWith('Arrow')) e.preventDefault(); }, ku = e => { keys[e.key] = 0; };
  window.addEventListener('keydown', kd); window.addEventListener('keyup', ku);
  function tick(t) {
    if (!run) return;
    const dt = Math.min(0.05, (t - last) / 1000); last = t; tl -= dt; spawn -= dt; fr += dt;
    if (keys.ArrowLeft) { px -= 260 * dt; face = -1; } if (keys.ArrowRight) { px += 260 * dt; face = 1; } px = clamp(px, 40, 320);
    if (spawn <= 0) { spawn = rnd(0.3, 0.6); const r = Math.random(); items.push({ x: rnd(20, 340), y: -10, v: rnd(110, 200), k: r < 0.2 ? 'sock' : r < 0.5 ? 'treat' : 'bone' }); }
    for (const it of items) {
      it.y += it.v * dt;
      if (!it.got && it.y > 228 && it.y < 280 && Math.abs(it.x - px) < 38) { it.got = 1; score += it.k === 'sock' ? -2 : it.k === 'treat' ? 2 : 1; if (it.k === 'sock') tone(120, .15, 'sawtooth', .05); else blip(it.k === 'treat' ? 3 : 1); }
    }
    items = items.filter(i => !i.got && i.y < 310);
    cx.fillStyle = '#20285a'; cx.fillRect(0, 0, 360, 300); cx.fillStyle = '#2f3b78'; cx.fillRect(0, 285, 360, 15);
    for (const it of items) {
      if (it.k === 'bone') { cx.fillStyle = '#f6f1e4'; cx.fillRect(it.x - 10, it.y - 3, 20, 6); cx.fillRect(it.x - 12, it.y - 7, 6, 6); cx.fillRect(it.x - 12, it.y + 1, 6, 6); cx.fillRect(it.x + 6, it.y - 7, 6, 6); cx.fillRect(it.x + 6, it.y + 1, 6, 6); }
      else if (it.k === 'treat') { cx.fillStyle = '#e8923c'; cx.fillRect(it.x - 9, it.y - 9, 18, 18); cx.fillStyle = '#8a4d17'; cx.fillRect(it.x - 5, it.y - 5, 4, 4); cx.fillRect(it.x + 2, it.y + 1, 4, 4); }
      else { cx.fillStyle = '#b9bccf'; cx.fillRect(it.x - 8, it.y - 12, 14, 18); cx.fillRect(it.x - 8, it.y + 4, 22, 8); cx.fillStyle = '#e0384e'; cx.fillRect(it.x - 8, it.y - 6, 14, 3); }
    }
    drawDog(sx, { pose: 'run', frame: Math.floor(fr * 9), happy: true, hat: S.prog.equip.hat, collar: S.prog.equip.collar });
    cx.save(); cx.translate(px, 0); cx.scale(face, 1); cx.drawImage(spr, -48, 300 - 90 - 4, 96, 90); cx.restore();
    $('#gcS').textContent = 'Score ' + score; $('#gcT').textContent = Math.max(0, Math.ceil(tl)) + 's';
    if (tl <= 0) { run = false; end(Math.max(0, score), { xp: clamp(Math.round(score / 2), 2, 14), treats: score >= 20 ? 1 : 0, line: score >= 20 ? 'Elite snack catching.' : 'Good hustle. Those socks are sneaky.' }); return; }
    raf = requestAnimationFrame(tick);
  }
  raf = requestAnimationFrame(tick);
  return () => { run = false; cancelAnimationFrame(raf); window.removeEventListener('keydown', kd); window.removeEventListener('keyup', ku); };
}

function gHide(body, end) {
  const W = 4, H = 3; let round = 0, score = 0, tries = 3, spot = [0, 0], lock = false;
  body.innerHTML = '<div class="gstat"><span id="hsR"></span><span id="hsT"></span></div><div class="hsgrid" id="hsGrid"></div><p class="hint" id="hsH"></p>';
  const grid = $('#hsGrid'), info = $('#hsH'); let alive2 = true;
  function next() {
    round++; if (round > 3) { end(score, { xp: 3 + score * 3, treats: score >= 3 ? 1 : 0, line: 'Found ' + score + ' of 3 rounds.' }); return; }
    spot = [rint(W), rint(H)]; tries = 3; lock = false;
    $('#hsR').textContent = 'Round ' + round + ' of 3'; $('#hsT').textContent = tries + ' tries';
    info.textContent = 'Charlie is hiding in one box. Hot means right next to him.';
    grid.innerHTML = '';
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const b = document.createElement('button'); b.type = 'button'; b.textContent = 'Box'; b.setAttribute('aria-label', 'Box row ' + (y + 1) + ' column ' + (x + 1));
      b.addEventListener('click', () => pickBox(b, x, y)); grid.appendChild(b);
    }
  }
  function reveal(b, ok) { b.innerHTML = '<img alt="Charlie" src="' + dogURL({ pose: 'sit', happy: true, tongue: true }) + '">'; b.className = ''; if (ok) blip(5); }
  function pickBox(b, x, y) {
    if (lock || b.disabled) return;
    if (x === spot[0] && y === spot[1]) { lock = true; score++; reveal(b, true); info.textContent = 'Found him!'; jingle(); setTimeout(() => alive2 && next(), 1000); return; }
    tries--; b.disabled = true; const d = Math.abs(x - spot[0]) + Math.abs(y - spot[1]);
    const h = d <= 1 ? 'hot' : d <= 2 ? 'warm' : 'cold'; b.className = h; b.textContent = h; blip(-2);
    $('#hsT').textContent = tries + ' tries'; info.textContent = 'Not there. That box is ' + h + '.';
    if (tries <= 0) { lock = true; info.textContent = 'Out of tries. He was in this box:'; $$('button', grid)[spot[1] * W + spot[0]].disabled = false; reveal($$('button', grid)[spot[1] * W + spot[0]], false); setTimeout(() => alive2 && next(), 1400); }
  }
  next();
  return () => { alive2 = false; };
}

function gTug(body, end) {
  body.innerHTML = '<div class="gstat"><span>Tap, click or press Space</span><span id="tgT">20s</span></div><div class="tug"><div class="rope"></div><div class="mark" style="left:50%"></div><div class="knob" id="tgK" style="left:50%"></div><span class="you">You</span><img alt="Charlie pulling" src="' + dogURL({ pose: 'stand', happy: true }) + '"></div><button class="btn primary" id="tgB" type="button" style="width:100%;padding:16px">PULL!</button><p class="hint">Pull the knot to your side (left) before the time runs out.</p>';
  let pos = 50, tl = 20, t = 0, done = false;
  const B = $('#tgB'), K = $('#tgK');
  const pull = () => { if (done) return; pos -= 3.6; blip(Math.round(rnd(0, 3))); };
  B.addEventListener('pointerdown', e => { e.preventDefault(); pull(); });
  const kd = e => { if (e.code === 'Space' && !e.repeat) { e.preventDefault(); pull(); } };
  window.addEventListener('keydown', kd);
  const iv = setInterval(() => {
    t += 0.1; tl -= 0.1; pos += 1.5 + 1.1 * Math.sin(t * 1.7) + Math.random() * 0.9 + t * 0.03;
    pos = clamp(pos, 0, 100); K.style.left = (6 + pos * 0.88) + '%'; $('#tgT').textContent = Math.max(0, Math.ceil(tl)) + 's';
    if (!done && (pos <= 6 || tl <= 0 || pos >= 94)) {
      done = true; clearInterval(iv); const win = pos < 50;
      end(win ? Math.round(100 - pos) : 0, { xp: win ? 8 : 3, treats: win ? 1 : 0, line: win ? 'You won the rope! He wants a rematch.' : 'Charlie wins this one. Growl.' });
    }
  }, 100);
  return () => { done = true; clearInterval(iv); window.removeEventListener('keydown', kd); };
}

function gFrisbee(body, end) {
  let n = 0, score = 0, m = 0, dir = 1, c = 0.5, w = 0.14, run = true, lock = false, raf = 0, last = performance.now();
  body.innerHTML = '<div class="gstat"><span id="fbN"></span><span id="fbS"></span></div><div class="frisbee-dog"><img id="fbD" alt="Charlie" src="' + dogURL({ pose: 'stand' }) + '"></div><div class="meterbar"><div class="zone" id="fbZ"></div><div class="mk" id="fbM"></div></div><button class="btn primary" id="fbB" type="button" style="width:100%;padding:14px">Throw!</button><p class="hint" id="fbH">Press Throw (or Space) when the gold marker is inside the green zone.</p>';
  function setup() { n++; c = rnd(0.2, 0.8); w = Math.max(0.05, 0.15 - n * 0.015); $('#fbN').textContent = 'Throw ' + n + ' of 5'; $('#fbS').textContent = 'Catches ' + score; const z = $('#fbZ'); z.style.left = ((c - w) * 100) + '%'; z.style.width = (w * 200) + '%'; lock = false; }
  function throwIt() {
    if (lock || !run) return; lock = true;
    const ok = Math.abs(m - c) <= w; const d = $('#fbD');
    if (ok) { score++; $('#fbH').textContent = 'Caught it mid-air!'; d.src = dogURL({ pose: 'stand', happy: true, tongue: true }); d.className = 'fx-jump'; jingle(); } else { $('#fbH').textContent = 'Missed. The frisbee flew into a bush.'; tone(140, .2, 'sawtooth', .05); }
    setTimeout(() => { if (!run) return; d.className = ''; d.src = dogURL({ pose: 'stand' }); if (n >= 5) { run = false; end(score, { xp: 2 + score * 2, treats: score >= 4 ? 1 : 0, line: score + ' of 5 caught.' }); } else setup(); }, 1000);
  }
  const B = $('#fbB'); B.addEventListener('click', throwIt);
  const kd = e => { if (e.code === 'Space' && !e.repeat) { e.preventDefault(); throwIt(); } }; window.addEventListener('keydown', kd);
  function tick(t) { if (!run) return; const dt = Math.min(0.05, (t - last) / 1000); last = t; if (!lock) { m += dir * dt * (0.9 + n * 0.18); if (m >= 1) { m = 1; dir = -1; } if (m <= 0) { m = 0; dir = 1; } } $('#fbM').style.left = (m * 100) + '%'; raf = requestAnimationFrame(tick); }
  setup(); raf = requestAnimationFrame(tick);
  return () => { run = false; cancelAnimationFrame(raf); window.removeEventListener('keydown', kd); };
}

function gSimon(body, end) {
  const pads = [['Sit', '#5aa0ff', 262], ['Spin', '#ff7bb0', 330], ['Roll', '#5fd391', 392], ['Jump', '#ffd23f', 523]];
  let seq = [], idx = 0, input = false, alive3 = true;
  body.innerHTML = '<div class="gstat"><span id="smS">Round 1</span><span id="smH">Watch Charlie</span></div><div class="pads" id="smP"></div><p class="hint">Charlie shows a trick order. Tap the pads in the same order.</p>';
  const P2 = $('#smP');
  pads.forEach((p, i) => { const b = document.createElement('button'); b.type = 'button'; b.style.background = p[1]; b.textContent = p[0]; b.addEventListener('click', () => press(i)); P2.appendChild(b); });
  const btn = i => P2.children[i];
  async function flash(i) { btn(i).classList.add('lit'); tone(pads[i][2], .3, 'triangle', .08); await sleep(380); btn(i).classList.remove('lit'); await sleep(160); }
  async function show() {
    input = false; $('#smH').textContent = 'Watch Charlie'; $('#smS').textContent = 'Round ' + seq.length;
    await sleep(600); for (const i of seq) { if (!alive3) return; await flash(i); }
    if (!alive3) return; input = true; idx = 0; $('#smH').textContent = 'Your turn';
  }
  function add() { seq.push(rint(4)); show(); }
  async function press(i) {
    if (!input || !alive3) return; await flash(i); if (!alive3) return;
    if (i !== seq[idx]) { input = false; tone(110, .4, 'sawtooth', .06); const sc = seq.length - 1; end(sc, { xp: 2 + sc * 2, treats: sc >= 6 ? 1 : 0, line: sc >= 1 ? 'Remembered ' + sc + ' round' + (sc > 1 ? 's' : '') + '.' : 'Oops, first one! Try again.' }); return; }
    idx++; if (idx >= seq.length) { input = false; $('#smH').textContent = 'Nice!'; await sleep(700); if (alive3) add(); }
  }
  add();
  return () => { alive3 = false; };
}

function gBone(body, end) {
  const N = 6; let digs = 9, bone = [rint(N), rint(N)], over = false;
  body.innerHTML = '<div class="gstat"><span>Digs left</span><b id="bnD">9</b></div><div class="bonegrid" id="bnG"></div><p class="hint" id="bnH">Arrows point toward the bone. Gold is close, blue is far.</p>';
  const grid = $('#bnG');
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const b = document.createElement('button'); b.type = 'button'; b.setAttribute('aria-label', 'Dig row ' + (y + 1) + ' column ' + (x + 1)); b.textContent = '';
    b.addEventListener('click', () => {
      if (over || b.disabled) return; b.disabled = true; digs--; $('#bnD').textContent = digs;
      if (x === bone[0] && y === bone[1]) { over = true; b.className = 'win'; b.textContent = '★'; jingle(); setTimeout(() => end(digs + 1, { xp: 4 + digs, treats: digs >= 4 ? 1 : 0, line: 'Bone found with ' + digs + ' digs to spare.' }), 900); return; }
      const dx = bone[0] - x, dy = bone[1] - y, d = Math.hypot(dx, dy);
      b.textContent = Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? '→' : '←') : (dy > 0 ? '↓' : '↑');
      b.className = d <= 1.5 ? 'near' : d > 3.5 ? 'far' : ''; blip(-1);
      if (digs <= 0) { over = true; $('#bnH').textContent = 'No digs left. The bone was buried deeper than that.'; setTimeout(() => end(0, { xp: 2, line: 'Better luck next time.' }), 1100); }
    });
    grid.appendChild(b);
  }
  return () => { over = true; };
}

/* ---------- rendering UI ---------- */
function renderChips() {
  const L = level();
  $('#chipLevel').textContent = 'Lv ' + L + ' ' + LV_NAMES[L - 1];
  $('#chipStreak').textContent = S.prog.streak + ' day' + (S.prog.streak === 1 ? '' : 's') + ' streak';
  $('#chipTreats').textContent = S.prog.treats + ' treat' + (S.prog.treats === 1 ? '' : 's');
}
function renderBars() {
  const b = S.prog.bars, box = $('#bars');
  const rows = [['Mood', b.mood], ['Fullness', b.hunger], ['Energy', b.energy]];
  if (!box.children.length) rows.forEach(() => box.insertAdjacentHTML('beforeend', '<div class="bar"><span></span><div class="meter"><span></span></div><b></b></div>'));
  rows.forEach(([n, v], i) => {
    const r = box.children[i]; r.children[0].textContent = n; const f = r.querySelector('.meter span'); f.style.width = v + '%';
    f.className = v < 25 ? 'low' : v < 50 ? 'mid' : ''; r.children[2].textContent = Math.round(v);
  });
}
function renderFriend() {
  const L = level(), cur = LV[L - 1], nxt = LV[L];
  $('#lvName').textContent = LV_NAMES[L - 1]; $('#lvNum').textContent = 'Level ' + L;
  $('#xpFill').style.width = (nxt ? (S.prog.xp - cur) / (nxt - cur) * 100 : 100) + '%';
  $('#xpText').textContent = nxt ? (S.prog.xp - cur) + ' / ' + (nxt - cur) + ' to level ' + (L + 1) : 'Max level. Charlie would die for you.';
  $('#streakText').textContent = S.prog.streak + ' day' + (S.prog.streak === 1 ? '' : 's') + ' in a row. Come back tomorrow to keep it going.';
}
function renderWardrobe() {
  $('#wardNote').textContent = F('rewards') ? 'Friendship level ' + level() + '. Locked items open as you level up.' : 'Rewards are off, so everything is unlocked.';
  const build = (box, list, kind) => {
    box.innerHTML = '';
    list.forEach(([id, label, req]) => {
      const ok = unlocked(req), b = document.createElement('button'); b.type = 'button'; b.className = 'chipbtn';
      b.textContent = ok ? label : label + ' (Lv ' + req + ')'; b.disabled = !ok; b.setAttribute('aria-pressed', S.prog.equip[kind] === id);
      b.addEventListener('click', () => { S.prog.equip[kind] = id; C.key = ''; save(); renderWardrobe(); });
      box.appendChild(b);
    });
  };
  build($('#hatRow'), HATS, 'hat'); build($('#collarRow'), COLLARS, 'collar');
}
function renderTricks() {
  const box = $('#trickRow'); box.innerHTML = '';
  TRICKS.forEach(([id, label, req]) => {
    const ok = unlocked(req), b = document.createElement('button'); b.type = 'button'; b.className = 'chipbtn';
    b.textContent = ok ? label : label + ' (Lv ' + req + ')'; b.disabled = !ok; b.addEventListener('click', () => doTrick(id, label, req)); box.appendChild(b);
  });
}
function renderGames() {
  const box = $('#gameGrid'); box.innerHTML = '';
  Object.entries(GAMES).forEach(([id, g]) => {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'chipbtn'; b.dataset.feat = 'g_' + id;
    b.innerHTML = '<span>' + esc(g.title) + '</span><small>' + esc(g.blurb) + (S.prog.best[id] ? ' Best ' + S.prog.best[id] : '') + '</small>';
    b.addEventListener('click', () => openGame(id)); box.appendChild(b);
  });
}
function renderTodo() {
  const ul = $('#todoList'); ul.innerHTML = '';
  if (!S.prog.todo.length) ul.innerHTML = '<li class="meta"><span>Nothing yet. Add a task above.</span></li>';
  S.prog.todo.forEach(t => {
    const li = document.createElement('li'); li.className = t.done ? 'done' : '';
    li.innerHTML = '<input type="checkbox" aria-label="Done"' + (t.done ? ' checked' : '') + '><span>' + esc(t.text) + '</span><button class="btn small ghost" type="button" aria-label="Delete task">Delete</button>';
    li.querySelector('input').addEventListener('change', () => toggleTodo(t.id));
    li.querySelector('button').addEventListener('click', () => { S.prog.todo = S.prog.todo.filter(x => x.id !== t.id); save(); renderTodo(); });
    ul.appendChild(li);
  });
}
function renderTimers() {
  const ul = $('#timerList'); ul.innerHTML = '';
  if (!S.prog.timers.length) ul.innerHTML = '<li class="meta"><span>No timers running.</span></li>';
  S.prog.timers.forEach(t => {
    const li = document.createElement('li');
    li.innerHTML = '<span>' + esc(t.label) + '</span><b data-end="' + t.end + '" class="tleft"></b><button class="btn small ghost" type="button">Cancel</button>';
    li.querySelector('button').addEventListener('click', () => { S.prog.timers = S.prog.timers.filter(x => x.id !== t.id); save(); renderTimers(); });
    ul.appendChild(li);
  });
  updateTimerTimes();
}
function updateTimerTimes() { $$('.tleft').forEach(b => { b.textContent = fmtTime((+b.dataset.end - Date.now()) / 1000); }); }
function renderLines() {
  const ul = $('#lineList'); ul.innerHTML = '';
  let any = false;
  Object.keys(NUDGE).forEach(type => S.set.custom[type].forEach((line, i) => {
    any = true; const li = document.createElement('li');
    li.innerHTML = '<span><b>' + esc(NUDGE[type].label) + ':</b> ' + esc(line) + '</span><button class="btn small ghost" type="button">Delete</button>';
    li.querySelector('button').addEventListener('click', () => { S.set.custom[type].splice(i, 1); save(); renderLines(); });
    ul.appendChild(li);
  }));
  if (!any) ul.innerHTML = '<li class="meta"><span>No lines yet. Yours get mixed in with Charlie\'s.</span></li>';
}
function renderNudgeUI() {
  $$('input[name=vibe]').forEach(r => { r.checked = r.value === S.set.vibe; });
  const box = $('#nudgeList');
  if (!box.children.length) {
    Object.entries(NUDGE).forEach(([type, n]) => {
      const row = document.createElement('div'); row.className = 'nrow'; row.dataset.feat = 'n_' + type; row.id = 'nr-' + type;
      row.innerHTML = '<label class="sw"><input type="checkbox" data-fid="n_' + type + '"><span class="knob" aria-hidden="true"></span><strong>' + n.label + '</strong></label><span></span><div class="ctl">' +
        (type === 'sleep' ? 'Bedtime <input type="time" data-nt="sleep" value="' + S.set.nudge.sleep.at + '">' : 'Every <input type="number" min="1" max="720" data-nt="' + type + '" value="' + S.set.nudge[type].min + '"> min') +
        '<span class="next" id="nx-' + type + '"></span><button class="btn small" type="button" data-test="' + type + '">Test</button></div>';
      box.appendChild(row);
    });
  }
  $('#lineType').innerHTML = Object.entries(NUDGE).map(([t, n]) => '<option value="' + t + '">' + n.label + '</option>').join('');
}
function updateNextLabels() {
  const now = Date.now();
  Object.keys(NUDGE).forEach(type => {
    const el = $('#nx-' + type); if (!el) return;
    if (!F('n_' + type)) { el.textContent = 'off'; return; }
    if (type === 'sleep') { el.textContent = 'at ' + S.set.nudge.sleep.at; return; }
    el.textContent = 'next in ' + fmtTime((NX[type] - now) / 1000);
  });
}
function renderStudyTime() { $('#pomoTime').textContent = fmtTime(P.phase === 'idle' ? S.set.study.work * 60 : P.left); }
function renderStudy() {
  renderStudyTime();
  const st = S.set.study;
  $('#pomoPhase').textContent = P.phase === 'idle' ? 'Ready' : (P.phase === 'work' ? 'Working, session ' + (P.round + 1) + ' of ' + st.goal : 'Break') + (P.paused ? ' (paused)' : '');
  $('#pomoPause').textContent = P.paused ? 'Resume' : 'Pause';
  $('#pomoStart').disabled = P.phase !== 'idle';
  $('#pomoCount').textContent = 'Sessions finished today: ' + TD().sessions;
  ['pomoWork', 'pomoBreak', 'pomoGoal'].forEach(id => { $('#' + id).disabled = P.phase !== 'idle'; });
}
function updateStatus() {
  const s = $('#status'), items = [];
  items.push('<span>' + (C.sleeping ? 'Sleeping' : C.focus ? 'Focus mode' : C.leash ? 'Walk mode' : atHome() ? 'At home' : 'Out and about') + '</span>');
  if (P.phase !== 'idle') items.push('<span class="hot">Study ' + fmtTime(P.left) + (P.phase === 'break' ? ' break' : '') + '</span>');
  if (S.set.dnd) items.push('<span class="hot">DND</span>');
  items.push('<span>' + esc(CTX[S.set.ctx].label) + '</span>');
  s.innerHTML = items.join('');
}
function renderCtx() {
  const box = $('#ctxBtns'); box.innerHTML = '';
  Object.entries(CTX).forEach(([id, c]) => {
    const b = document.createElement('button'); b.type = 'button'; b.textContent = c.label; b.setAttribute('aria-pressed', S.set.ctx === id);
    b.addEventListener('click', () => { S.set.ctx = id; C.lastAct = Date.now(); C.goal = null; save(); renderCtx(); renderWin(); updateStatus(); if (!S.set.dnd) toast(c.quiet ? 'Charlie sits quietly in his corner' : 'Charlie can follow your cursor'); });
    box.appendChild(b);
  });
  $('#cornerBtn').textContent = 'Corner: ' + S.set.home;
}
function renderWin() {
  const c = CTX[S.set.ctx], w = $('#fakeWin'); w.className = 'fakewin ' + c.cls;
  w.innerHTML = '<div class="bar"><i></i><i></i><i></i><b>' + esc(c.title) + '</b></div><div class="body">' +
    (c.cls === 'code' ? '<div class="ln a" style="width:40%"></div><div class="ln" style="width:70%"></div><div class="ln b" style="width:55%"></div><div class="ln" style="width:30%"></div><div class="ln a" style="width:62%"></div>' :
      '<div class="ln" style="width:80%"></div><div class="ln" style="width:92%"></div><div class="ln" style="width:60%"></div><div class="ln" style="width:75%"></div>') + '</div>';
}
function renderAll() { renderChips(); renderBars(); renderFriend(); renderWardrobe(); renderTricks(); renderGames(); renderStudy(); applyFeatures(); }

/* ---------- switches ---------- */
function renderSwitches() {
  const box = $('#switchList'); box.innerHTML = '';
  Object.entries(SECTIONS).forEach(([sec, name]) => {
    const g = document.createElement('div'); g.className = 'card swgroup';
    g.innerHTML = '<div class="head"><h3>' + name + '</h3><span class="row"><button class="btn small ghost" type="button" data-secset="' + sec + '|0">All off</button><button class="btn small ghost" type="button" data-secset="' + sec + '|1">All on</button></span></div>';
    FEATS.filter(f => f[1] === sec).forEach(([id, , label]) => {
      g.insertAdjacentHTML('beforeend', '<label class="sw"><input type="checkbox" data-fid="' + id + '"><span class="knob" aria-hidden="true"></span><span>' + esc(label) + '</span></label>');
    });
    box.appendChild(g);
  });
}
function sideEffects(id) {
  if (!F(id)) {
    if (id === 'leash' && C.leash) toggleLeash(false);
    if (id === 'focus' && C.focus) exitFocus();
    if (id === 'study') stopStudy();
    if (id === 'bubbles') bubbleEl.hidden = true;
    if (id === 'followCursor') C.goal = null;
    if (id.startsWith('g_') && gameId === id.slice(2)) closeGame();
  }
  if (id.startsWith('n_') && F(id)) resetNx(id.slice(2));
  C.key = '';
}
function setSection(sec, on) {
  FEATS.filter(f => f[1] === sec).forEach(f => { S.set.f[f[0]] = on; sideEffects(f[0]); });
  save(); applyFeatures(); toast(SECTIONS[sec] + ': all ' + (on ? 'on' : 'off'));
}
const SEC_TAB = { chat: 'chat', nudge: 'nudge', modes: 'modes', play: 'play', extras: 'extras' };
function applyFeatures() {
  $$('[data-feat]').forEach(el => { const on = F(el.dataset.feat); el.classList.toggle('is-off', !on); if ('inert' in el && !el.classList.contains('nrow')) el.inert = !on; });
  $$('[data-fid]').forEach(i => { i.checked = F(i.dataset.fid); });
  $('#dnd').checked = S.set.dnd; $('#dnd2').checked = S.set.dnd;
  $('#clickThrow').checked = !!S.set.clickThrow;
  $('#recapAt').value = S.set.recapAt;
  const st = S.set.study; $('#pomoWork').value = st.work; $('#pomoBreak').value = st.brk; $('#pomoGoal').value = st.goal;
  $('#chipLevel').hidden = !F('friendship'); $('#chipStreak').hidden = !F('streak'); $('#chipTreats').hidden = !F('treats');
  updateNextLabels(); updateStatus();
}
function applyDnd() { document.body.classList.toggle('is-dnd', S.set.dnd); $('#dnd').checked = S.set.dnd; $('#dnd2').checked = S.set.dnd; if (S.set.dnd) bubbleEl.hidden = true; save(); updateStatus(); }

function confirmBox(title, text, onYes) { openModal(title, '<p>' + esc(text) + '</p>', [['Cancel', null, ''], ['Yes, do it', onYes, 'danger']]); }
function resetSettings() {
  const keep = S.prog; S = DEF(); S.prog = keep; S.set.f = {}; nudgeInit(); P.phase = 'idle';
  if (C.focus) C.focus = false; if (C.leash) { C.leash = false; syncLeash(); }
  save(); renderNudgeUI(); renderLines(); renderCtx(); renderWin(); applyDnd(); renderAll(); toast('Settings reset');
}
function resetAll() { S = DEF(); S.prog.bars.t = Date.now(); P.phase = 'idle'; C.focus = false; C.leash = false; syncLeash(); startDay(); nudgeInit(); save(); renderNudgeUI(); renderLines(); renderCtx(); renderWin(); renderTodo(); renderTimers(); applyDnd(); renderAll(); $('#chatLog').innerHTML = ''; toast('Everything erased'); }

/* ---------- tabs ---------- */
function switchTab(id) {
  $$('.tabs button').forEach(b => b.setAttribute('aria-selected', b.dataset.tab === id));
  $$('.tabpanel').forEach(p => { p.hidden = p.id !== 'tab-' + id; });
}

/* ---------- day and streak ---------- */
function startDay() {
  const today = dayKey(), p = S.prog;
  if (p.lastDay !== today) {
    const y = new Date(); y.setDate(y.getDate() - 1);
    p.streak = p.lastDay === dayKey(y) ? p.streak + 1 : 1; p.lastDay = today;
  }
  TD();
}

/* ---------- main loops ---------- */
let last = performance.now(), brainT = 0;
function frame(t) {
  const dt = Math.min(0.05, (t - last) / 1000); last = t;
  update(dt); render(t);
  brainT += dt; if (brainT > 0.2) { brainT = 0; brain(Date.now()); }
  requestAnimationFrame(frame);
}
let secN = 0;
function tickSecond() {
  const now = Date.now(); secN++;
  if (S.prog.today.date !== dayKey()) { startDay(); renderAll(); }
  tickBars(1); tickStudy(); tickTimers(now); tickNudges(now); whine(now); zees(now); checkRecap(now);
  if (C.sleeping && C.sleepAuto && (S.prog.bars.energy >= 98 || now - C.sleepStart > 90000)) { wake(true); }
  renderBars(); updateNextLabels(); updateTimerTimes(); updateStatus(); renderChips();
  if (P.phase !== 'idle') renderStudyTime();
  if (secN % 20 === 0) saveNow();
}

/* ---------- events ---------- */
stage.addEventListener('pointermove', e => {
  const r = stage.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, now = performance.now();
  const dt = Math.max(1, now - PTR.lt); PTR.sp = PTR.sp * 0.6 + Math.hypot(x - PTR.lx, y - PTR.ly) / dt * 1000 * 0.4;
  PTR.x = x; PTR.y = y; PTR.lx = x; PTR.ly = y; PTR.lt = now; PTR.t = Date.now(); PTR.in = true;
});
stage.addEventListener('pointerleave', () => { PTR.in = false; });
stage.addEventListener('pointerdown', e => {
  if (e.target.closest('.dog,.taskbar,.banner,.gamelayer')) return;
  if (S.set.clickThrow && F('fetch') && !C.focus) { const r = stage.getBoundingClientRect(); cmdFetch(e.clientX - r.left, e.clientY - r.top); }
});
dogEl.addEventListener('click', () => { if (C.sleeping) { wake(); reply('huh? i\'m up!'); return; } petDog(); });
dogEl.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); petDog(); } });

$$('.tabs button').forEach(b => b.addEventListener('click', () => switchTab(b.dataset.tab)));
$('#chatForm').addEventListener('submit', e => { e.preventDefault(); const i = $('#chatInput'); const v = i.value; i.value = ''; actx(); onChat(v); });
['sit', 'walk', 'run', 'fetch', 'sleep', 'go home', 'follow me', 'focus mode', 'study with me', 'timer 5 stretch', 'help'].forEach(c => {
  const b = document.createElement('button'); b.type = 'button'; b.className = 'chipbtn'; b.textContent = c; b.addEventListener('click', () => { actx(); onChat(c); }); $('#quick').appendChild(b);
});
$$('input[name=vibe]').forEach(r => r.addEventListener('change', () => { S.set.vibe = r.value; save(); }));
document.addEventListener('change', e => {
  const t = e.target;
  if (t.dataset && t.dataset.fid) { setFeature(t.dataset.fid, t.checked); renderAll(); }
  else if (t.dataset && t.dataset.nt) {
    const type = t.dataset.nt;
    if (type === 'sleep') { S.set.nudge.sleep.at = t.value || '23:00'; NX.sleepNext = 0; } else { S.set.nudge[type].min = clamp(parseInt(t.value, 10) || NUDGE[type].min, 1, 720); t.value = S.set.nudge[type].min; resetNx(type); }
    save(); updateNextLabels();
  }
});
document.addEventListener('click', e => {
  const t = e.target.closest('button'); if (!t) return;
  if (t.dataset.test) { actx(); fireNudge(t.dataset.test, true); }
  if (t.dataset.secset) { const [sec, v] = t.dataset.secset.split('|'); setSection(sec, v === '1'); }
  if (t.dataset.secoff) setSection(t.dataset.secoff, false);
});
$('#dnd').addEventListener('change', e => { S.set.dnd = e.target.checked; applyDnd(); });
$('#dnd2').addEventListener('change', e => { S.set.dnd = e.target.checked; applyDnd(); });
$('#lineForm').addEventListener('submit', e => { e.preventDefault(); const v = $('#lineText').value.trim(); if (!v) return; S.set.custom[$('#lineType').value].push(v.slice(0, 120)); $('#lineText').value = ''; save(); renderLines(); });
$('#timerForm').addEventListener('submit', e => { e.preventDefault(); const m = clamp(parseFloat($('#timerMin').value) || 10, 1, 720); addTimer($('#timerLabel').value.trim() || 'Timer', m * 60); $('#timerLabel').value = ''; });
$('#focusBtn').addEventListener('click', () => { if (C.focus) exitFocus(); else enterFocus(); });
$('#pomoStart').addEventListener('click', startStudy);
$('#pomoPause').addEventListener('click', () => { if (P.phase === 'idle') return; P.paused = !P.paused; renderStudy(); });
$('#pomoReset').addEventListener('click', stopStudy);
['pomoWork', 'pomoBreak', 'pomoGoal'].forEach(id => $('#' + id).addEventListener('change', e => {
  const k = { pomoWork: 'work', pomoBreak: 'brk', pomoGoal: 'goal' }[id]; S.set.study[k] = clamp(parseInt(e.target.value, 10) || S.set.study[k], 1, id === 'pomoGoal' ? 12 : 120); e.target.value = S.set.study[k]; save(); renderStudy();
}));
$('#leashBtn').addEventListener('click', () => toggleLeash());
$('#ballBtn').addEventListener('click', () => { actx(); cmdFetch(); });
$('#clickThrow').addEventListener('change', e => { S.set.clickThrow = e.target.checked; save(); });
$('#petBtn').addEventListener('click', () => { actx(); petDog(); });
$('#feedBtn').addEventListener('click', () => { actx(); feedDog(); });
$('#todoForm').addEventListener('submit', e => { e.preventDefault(); addTodo($('#todoText').value); $('#todoText').value = ''; });
$('#recapBtn').addEventListener('click', showRecap);
$('#recapAt').addEventListener('change', e => { S.set.recapAt = e.target.value || '21:00'; save(); });
$('#cornerBtn').addEventListener('click', () => { S.set.home = S.set.home === 'left' ? 'right' : 'left'; $('#cornerBtn').textContent = 'Corner: ' + S.set.home; C.goal = null; if (F('cornerHome')) { const h = homePos(); C.goal = { ...h, sp: 120 }; } save(); });
$('#gameExit').addEventListener('click', closeGame);
$('#resetSettings').addEventListener('click', () => confirmBox('Reset settings?', 'Every switch, nudge time and custom line goes back to its default. Friendship, treats and your to-do list stay.', resetSettings));
$('#resetAll').addEventListener('click', () => confirmBox('Erase everything?', 'This deletes all settings, friendship, streak, treats and tasks. It cannot be undone.', resetAll));
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') { if (!$('#modal').hidden) closeModal(); else if (!$('#gameLayer').hidden) closeGame(); }
});
window.addEventListener('resize', measure);
window.addEventListener('beforeunload', saveNow);
document.addEventListener('visibilitychange', () => { if (document.hidden) saveNow(); });
if (window.ResizeObserver) new ResizeObserver(measure).observe(stage);

/* ---------- init ---------- */
function init() {
  startDay();
  const b = S.prog.bars, away = clamp((Date.now() - (b.t || Date.now())) / 1000, 0, 8 * 3600);
  b.hunger = clamp(b.hunger - away / 360, 0, 100); b.mood = clamp(b.mood - away / 480, 0, 100); b.energy = clamp(b.energy + away / 900, 0, 100);
  if (away > 4 * 3600 && b.hunger < 40) b.mood = Math.min(b.mood, 55);
  drawDog($('#logoDog').getContext('2d'), { pose: 'sit', happy: true, tongue: true, hat: 'none', collar: 'red' });
  renderSwitches(); renderNudgeUI(); renderLines(); renderCtx(); renderWin(); renderTodo(); renderTimers(); renderAll(); switchTab('chat');
  measure(); const h = homePos(); C.x = h.x; C.y = h.y; C.face = S.set.home === 'left' ? 1 : -1;
  nudgeInit(); applyDnd(); syncLeash(); $('#focusBtn').textContent = 'Start focus mode';
  let first = true;
  try { first = !localStorage.getItem(KEY + '.seen'); localStorage.setItem(KEY + '.seen', '1'); } catch (e) { /* ignore */ }
  logChat('sys', 'Charlie lives in the ' + S.set.home + ' corner. Say hi, pet him, or type "help".');
  setTimeout(() => { if (!blockUnprompted()) { const g = first ? 'hi!! i\'m Charlie. click me for pets, or type "help".' : S.prog.streak > 1 ? 'day ' + S.prog.streak + ' together! let\'s go' : 'you\'re back!!'; logChat('Charlie', g); showBubble(g, 5000); } }, 700);
  setInterval(tickSecond, 1000);
  requestAnimationFrame(frame);
}
init();
})();
