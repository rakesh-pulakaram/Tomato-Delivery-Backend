// This optional Node 18+ smoke test exercises actual console handlers against live HTTP.
// It uses a deliberately small DOM stand-in, so it does not verify CSS, accessibility or browser rendering.
// Bind fs for the current operation.
const fs = require('node:fs');
// Bind vm for the current operation.
const vm = require('node:vm');
// Bind assert for the current operation.
const assert = require('node:assert/strict');
// Bind { randomUUID } for the current operation.
const { randomUUID } = require('node:crypto');
// Bind base for the current operation.
const base = process.argv[2] || 'http://127.0.0.1:8000';

// Represent just the DOM methods the console's renderers use.
// Apply the shown state or DOM operation.
class Element {
  // Apply the shown state or DOM operation.
  constructor(name='div', value='') {
    // Apply the shown state or DOM operation.
    this.name=name; this.value=''; this.children=[]; this.content=value; this.style={}; this.attrs={};
    // Apply the shown state or DOM operation.
    this.classList={add(){},remove(){},toggle(){}};
  // Close the current block, callback or expression.
  }
  // Replace the indicated UI element’s visible text with the current value.
  set textContent(value) {this.content=String(value);this.children=[];}
  // Replace the indicated UI element’s visible text with the current value.
  get textContent() {return this.content+this.children.map(c=>c.textContent).join('');}
  // Insert the constructed DOM content into its target, using safe text nodes.
  append(...items) {this.children.push(...items);}
  // Replace the target’s old child elements with fresh rendered content.
  replaceChildren(...items) {this.content='';this.children=items;if(items[0]?.name==='option')this.value=items[0].value;}
  // Update the indicated DOM attribute to reflect current state.
  setAttribute(key,value) {this.attrs[key]=value;}
  // Insert the constructed DOM content into its target, using safe text nodes.
  createTHead() {const x=new Element('thead');this.append(x);return x;}
  // Insert the constructed DOM content into its target, using safe text nodes.
  createTBody() {const x=new Element('tbody');this.append(x);return x;}
  // Insert the constructed DOM content into its target, using safe text nodes.
  insertRow() {const x=new Element('tr');this.append(x);return x;}
  // Find matching DOM elements for the upcoming UI update.
  querySelectorAll(selector) {return this.children.filter(c=>c.name===selector);}
// Close the current block, callback or expression.
}

// Construct the required HTML IDs, sample status labels and button labels from the source contract.
// Bind html for the current operation.
const html=fs.readFileSync('index.html','utf8');
// Bind ids for the current operation.
const ids=Object.fromEntries([...html.matchAll(/\bid="([^"]+)"/g)].map(m=>[m[1],new Element()]));
// Bind statusLabels for the current operation.
const statusLabels=['Order placed','Payment verified','Kitchen accepted','Ready for pickup','Rider assigned','Out for delivery','Delivered'];
// Bind status for the current operation.
const status=statusLabels.map(label=>new Element('li',label));
// Bind asks for the current operation.
const asks=['Where is my order?','Why is it late?'].map(label=>new Element('button',label));
// Insert the constructed DOM content into its target, using safe text nodes.
for(let i=0;i<4;i++) ids['lab-stats'].append(new Element('strong','—'));
// Bind document for the current operation.
const document={
  // Apply the shown state or DOM operation.
  getElementById:id=>{assert.ok(ids[id],id);return ids[id];},
  // Apply the shown state or DOM operation.
  createElement:name=>new Element(name),
  // Find matching DOM elements for the upcoming UI update.
  querySelectorAll:selector=>({'#steps li':status,'.ask':asks}[selector]||[])
// Close the current block, callback or expression.
};

// Isolate console JavaScript, provide real fetch and shorten demo delays without mocking the queue.
// Bind context for the current operation.
const context=vm.createContext({
  // Apply the shown state or DOM operation.
  document,console,
  // Request the indicated server URL and await its HTTP response.
  fetch:(url,opts)=>fetch(base+url,opts),
  // Apply the shown state or DOM operation.
  crypto:{randomUUID},
  // Apply the shown state or DOM operation.
  TextDecoderStream,
  // Apply the shown state or DOM operation.
  setTimeout:(callback,delay)=>setTimeout(callback,Math.min(delay,120)),
  // Schedule periodic refreshes to keep the console current.
  setInterval:()=>0
// Close the current block, callback or expression.
});
// Apply the shown state or DOM operation.
vm.runInContext(fs.readFileSync('static/console.js','utf8'),context);

// Run each major handler and verify that actual backend responses reach the presentation logic.
// Apply the shown state or DOM operation.
(async()=>{
  // Register the user action handler that invokes this operation.
  await ids.go.onclick();
  // Replace the indicated UI element’s visible text with the current value.
  assert.equal(ids.state.textContent,'Delivered',ids.info.textContent);
  // Replace the indicated UI element’s visible text with the current value.
  assert.ok(ids['history-list'].textContent.includes('Offer created'));
  // Replace the indicated UI element’s visible text with the current value.
  assert.ok(ids['event-detail'].textContent.includes('Nearest eligible rider'));
  // Register the user action handler that invokes this operation.
  await asks[0].onclick();
  // Replace the indicated UI element’s visible text with the current value.
  assert.ok(ids.answer.textContent.includes('DELIVERED'));
  // Register the user action handler that invokes this operation.
  await ids['lab-run'].onclick();
  // Replace the indicated UI element’s visible text with the current value.
  assert.ok(ids['lab-result'].textContent.includes('20 reoffered'));
  // Replace the indicated UI element’s visible text with the current value.
  assert.equal(ids['lab-stats'].children[3].textContent,'0');
  // Apply the shown state or DOM operation.
  assert.equal(ids['lab-order'].children.length,20);
  // Apply the shown state or DOM operation.
  ids['lab-order'].value=ids['lab-order'].children[0].value;
  // Register the user action handler that invokes this operation.
  ids['lab-order'].onchange();
  // Replace the indicated UI element’s visible text with the current value.
  assert.ok(ids['lab-detail'].textContent.includes('Rider signed off'));
  // Apply the shown state or DOM operation.
  console.log('PASS console logic: checkout, replay, support, recovery results via real HTTP (DOM stand-in, not a browser)');
// Close the current block, callback or expression.
})().catch(error=>{console.error(error);process.exitCode=1;});
