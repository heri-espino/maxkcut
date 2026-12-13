// Dependency-free regression of the actual inline demo script.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const html = fs.readFileSync(__dirname + '/tetrahedron.html', 'utf8');
const script = html.split('<script>')[1].split('</script>')[0];
const elements = new Map();
const context2d = new Proxy({}, {get: () => () => {}});
const make = () => ({textContent:'', value:'0', classList:{toggle(){}},
  children:[], listeners:{}, clientWidth:640, clientHeight:460,
  appendChild(el){this.children.push(el); elements.set(el.id,el)},
  getContext(){return context2d}, setPointerCapture(){},
  addEventListener(type,fn){this.listeners[type]=fn}});
const get = id => {if(!elements.has(id))elements.set(id,make());return elements.get(id)};
const document = {getElementById:get,createElement:make};
const sandbox = vm.createContext({document,devicePixelRatio:1,ResizeObserver:class{observe(){}}});
vm.runInContext(script,sandbox);
assert.equal(get('cuts').children.length,7);
const signs = new Set(), scores=[];
for(const cut of get('cuts').children){
  cut.onclick(); signs.add(get('signs').textContent);scores.push(get('score').textContent);
  assert.equal(get('warning').textContent,'');
}
assert.equal(signs.size,7);
assert.deepEqual(scores.sort(),['3 / 4','3 / 4','3 / 4','3 / 4','4 / 4','4 / 4','4 / 4']);
assert.match(get('visited').textContent,/7 de 7/);
get('reset').onclick();assert.match(get('visited').textContent,/1 de 7/);
const canvas=get('scene');
const drag=()=>{canvas.listeners.pointerdown({clientX:0,clientY:0,pointerId:1});canvas.listeners.pointermove({clientX:80,clientY:45,pointerId:1});canvas.listeners.pointerup({pointerId:1})};
let before=get('normal').textContent;drag();assert.notEqual(get('normal').textContent,before);
get('cameraMode').onclick();before=get('normal').textContent;drag();assert.equal(get('normal').textContent,before);
get('reset').onclick();get('az').value=45;get('az').oninput();assert.match(get('warning').textContent,/frontera/);
console.log('PASS: seven cut classes, three maxima, boundary handling, pointer rotation, independent camera and reset.');
