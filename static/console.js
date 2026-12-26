// Helpers and shared demo state. All dynamic content uses textContent, not raw HTML.
// Find a document element by its unique HTML id.
const $ = id => document.getElementById(id);
// Resolve a promise after the specified delay, allowing the demo to progress asynchronously.
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
// Retain the active demo actors and run number across API calls.
let customer, order, shop, run = 0;
// Retain fetched audit events, pagination cursor, selection and request lock.
let replayEvents = [], cursor = 0, selected = null, manualSelection = false, replayBusy = false, labData;
// Create a DOM element safely without interpolating server data as HTML.
const tag = (name, value, className) => {
  // Bind node for the current operation.
  const node = document.createElement(name);
  // Replace the indicated UI element’s visible text with the current value.
  if(value !== undefined) node.textContent = value;
  // Evaluate this guard; execute the following action only when its condition matches.
  if(className) node.className = className;
  // Return the computed value to the calling UI helper.
  return node;
// Close the current block, callback or expression.
};
// HTTP helper preserves token, JSON, and idempotency header behavior.
// Asynchronous api operation; await HTTP/stream results before updating state.
async function api(path, user, body, extra = {}) {
  // Bind headers for the current operation.
  const headers = {'Content-Type':'application/json', ...extra};
  // Send the verified actor’s bearer token with the protected HTTP request.
  if(user) headers.Authorization = 'Bearer ' + user.token;
  // Request the indicated server URL and await its HTTP response.
  const res = await fetch('/api/' + path, {method:body === undefined ? 'GET' : 'POST', body:JSON.stringify(body), headers});
  // Bind data for the current operation.
  const data = await res.json();
  // Evaluate this guard; execute the following action only when its condition matches.
  if(!res.ok) throw Error(data.error?.message || 'Request failed');
  // Return the computed value to the calling UI helper.
  return data;
// Close the current block, callback or expression.
}
// Paint status and schematic rider progress from the live order snapshot.
// Render the live tracking snapshot.
function show(o) {
  // Bind n for the current operation.
  const n = {PLACED:o.paid?2:1,ACCEPTED:3,READY:o.rider_id?5:4,PICKED_UP:6,DELIVERED:7}[o.status];
  // Find matching DOM elements for the upcoming UI update.
  const steps = document.querySelectorAll('#steps li');
  // Apply the shown state or DOM operation.
  steps.forEach((el,i) => el.classList.toggle('done',i<n));
  // Replace the indicated UI element’s visible text with the current value.
  $('state').textContent = n ? steps[n-1].textContent : o.status;
  // Replace the indicated UI element’s visible text with the current value.
  $('eta').textContent = o.eta_minutes == null ? '—' : o.eta_minutes + ' min';
  // Update the indicated DOM attribute to reflect current state.
  $('bike').setAttribute('visibility',o.location||n===7?'visible':'hidden');
  // Bind f for the current operation.
  const f = n===7?1:o.location?Math.min(1,Math.max(0,(o.location.lng-78.45)/.03)):0;
  // Update the visualization’s CSS property using the measured value.
  $('bike').style.transform = 'translate('+(100+420*f)+'px,'+(241-175*f)+'px)';
// Close the current block, callback or expression.
}
// Read SSE frames using authenticated fetch; the demo does not put tokens in URLs.
// Asynchronous stream operation; await HTTP/stream results before updating state.
async function stream(path, seq, actor) {
  // Send the verified actor’s bearer token with the protected HTTP request.
  const res = await fetch('/api/'+path+'/track',{headers:{Authorization:'Bearer '+actor.token}});
  // Evaluate this guard; execute the following action only when its condition matches.
  if(!res.ok) throw Error('Tracking unavailable');
  // Bind reader for the current operation.
  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
  // Bind buf for the current operation.
  let buf = '';
  // Begin an operation whose errors are handled below.
  try {
    // Continue reading while this is the active demo run.
    while(seq === run) {
      // Bind {value,done} for the current operation.
      const {value,done} = await reader.read();
      // Evaluate this guard; execute the following action only when its condition matches.
      if(done) return;
      // Evaluate this guard; execute the following action only when its condition matches.
      if(seq !== run) return;
      // Apply the shown state or DOM operation.
      buf += value;
      // Bind frames for the current operation.
      const frames = buf.split('\n\n');
      // Apply the shown state or DOM operation.
      buf = frames.pop();
      // Iterate through the supplied collection or bounded polling sequence.
      for(const frame of frames) if(frame.startsWith('data: ')) show(JSON.parse(frame.slice(6)));
    // Close the current block, callback or expression.
    }
  // Always release the request/stream or restore controls after success or failure.
  } finally { await reader.cancel(); }
// Close the current block, callback or expression.
}
// Convert machine-readable event categories to compact human-readable labels.
// Map machine-readable lifecycle and dispatch reasons to friendly UI labels.
const labels = {PLACED:'Order placed',PAID:'Payment verified',ACCEPTED:'Kitchen accepted',READY:'Ready for dispatch',WAITING:'Waiting for a rider',OFFERED:'Offer created',EXPIRED:'Offer expired',DECLINED:'Offer declined',RIDER_OFFLINE:'Rider signed off',ASSIGNED:'Rider accepted',ETA:'ETA recorded',PICKED_UP:'Picked up',DELIVERED:'Delivered',CANCELLED:'Cancelled',SELECTED:'Selected',FULL:'At capacity',RECENT_OFFER:'Cooldown',LOWER_RANK:'Lower rank',OUTSIDE_RADIUS:'Outside radius'};
// Bind label for the current operation.
const label = key => labels[key] || key;
// Render the selected persisted event and candidate evidence.
function renderEvent(event, target) {
  // Replace the target’s old child elements with fresh rendered content.
  target.replaceChildren(tag('h3',label(event.kind)));
  // Bind d for the current operation.
  const d = event.detail;
  // Evaluate this guard; execute the following action only when its condition matches.
  if(event.kind === 'OFFERED' || event.kind === 'WAITING') {
    // Insert the constructed DOM content into its target, using safe text nodes.
    target.append(tag('p',d.selected ? 'Nearest eligible rider: '+d.selected : 'No eligible rider; queued for retry.'));
    // Bind chips for the current operation.
    const chips = tag('div',undefined,'details');
    // Insert the constructed DOM content into its target, using safe text nodes.
    chips.append(tag('span',d.radius_km+' km search','pill'),tag('span',d.surge?'Surge active':'Normal search','pill'),tag('span',d.eligible_scanned+' fresh riders scanned','pill'));
    // Insert the constructed DOM content into its target, using safe text nodes.
    target.append(chips);
    // Bind counts for the current operation.
    const counts = Object.entries(d.counts).map(([k,v])=>label(k)+': '+v).join(' · ');
    // Insert the constructed DOM content into its target, using safe text nodes.
    target.append(tag('p',counts||'No fresh rider matched the search.'));
    // Evaluate this guard; execute the following action only when its condition matches.
    if(d.candidates.length) {
      // Bind wrap for the current operation.
      const wrap = tag('div',undefined,'table-scroll');
      // Bind table for the current operation.
      const table = tag('table');
      // Bind head for the current operation.
      const head = table.createTHead().insertRow();
      // Insert the constructed DOM content into its target, using safe text nodes.
      for(const name of ['Rider','Distance','Reserved / capacity','Decision']) head.append(tag('th',name));
      // Bind body for the current operation.
      const body = table.createTBody();
      // Iterate through the supplied collection or bounded polling sequence.
      for(const r of d.candidates) {
        // Bind row for the current operation.
        const row = body.insertRow();
        // Insert the constructed DOM content into its target, using safe text nodes.
        row.append(tag('td',r.rider),tag('td',r.meters+' m'),tag('td',r.used+' / '+r.capacity),tag('td',label(r.reason),r.reason==='SELECTED'?'selected':''));
      // Close the current block, callback or expression.
      }
      // Insert the constructed DOM content into its target, using safe text nodes.
      wrap.append(table);
      // Insert the constructed DOM content into its target, using safe text nodes.
      target.append(wrap,tag('p','Showing a bounded candidate sample; all scanned outcomes are counted above.'));
    // Close the current block, callback or expression.
    }
  // Close the current block, callback or expression.
  } else if(event.kind==='ETA') {
    // Insert the constructed DOM content into its target, using safe text nodes.
    target.append(tag('p',d.minutes===null?'No current estimate · stale or offline rider':d.minutes+' minutes estimated'));
  // Close the current block, callback or expression.
  } else {
    // Insert the constructed DOM content into its target, using safe text nodes.
    target.append(tag('p',d.rider?'Rider '+d.rider+(d.offer?' · offer '+d.offer:''):'Order lifecycle event recorded.'));
  // Close the current block, callback or expression.
  }
// Close the current block, callback or expression.
}
// Rebuild the chronological clickable replay timeline.
function renderHistory() {
  // Bind box for the current operation.
  const box = $('history-list');
  // Replace the target’s old child elements with fresh rendered content.
  box.replaceChildren();
  // Insert the constructed DOM content into its target, using safe text nodes.
  if(!replayEvents.length) {box.append(tag('p','No events yet.'));return;}
  // Evaluate this guard; execute the following action only when its condition matches.
  if(!manualSelection||selected===null||!replayEvents.some(e=>e.seq===selected)) {
    // Apply the shown state or DOM operation.
    selected = [...replayEvents].reverse().find(e=>e.kind==='OFFERED')?.seq || replayEvents[replayEvents.length-1].seq;
  // Close the current block, callback or expression.
  }
  // Iterate through the supplied collection or bounded polling sequence.
  for(const e of replayEvents) {
    // Bind b for the current operation.
    const b = tag('button',undefined,'event-button');
    // Update the indicated DOM attribute to reflect current state.
    b.setAttribute('aria-pressed',String(e.seq===selected));
    // Insert the constructed DOM content into its target, using safe text nodes.
    b.append(tag('span',label(e.kind)),tag('small',new Date(e.at*1000).toLocaleTimeString([], {hour12:false})));
    // Register the user action handler that invokes this operation.
    b.onclick = () => {selected=e.seq;manualSelection=true;renderHistory();};
    // Insert the constructed DOM content into its target, using safe text nodes.
    box.append(b);
  // Close the current block, callback or expression.
  }
  // Apply the shown state or DOM operation.
  renderEvent(replayEvents.find(e=>e.seq===selected),$('event-detail'));
// Close the current block, callback or expression.
}
// Cursors retrieve new records without replacing the user's current event selection.
// Asynchronous refresh replay operation; await HTTP/stream results before updating state.
async function refreshReplay() {
  // Evaluate this guard; execute the following action only when its condition matches.
  if(!order || !shop || replayBusy) return;
  // Apply the shown state or DOM operation.
  replayBusy = true;
  // Bind seq for the current operation.
  const seq = run;
  // Begin an operation whose errors are handled below.
  try {
    // Call the indicated JSON endpoint; surface errors rather than assuming success.
    const result = await api('orders/'+order.id+'/replay?after='+cursor,shop);
    // Evaluate this guard; execute the following action only when its condition matches.
    if(seq!==run) return;
    // Evaluate this guard; execute the following action only when its condition matches.
    if(result.events.length) {
      // Apply the shown state or DOM operation.
      replayEvents.push(...result.events);
      // Apply the shown state or DOM operation.
      cursor=result.next_after;
      // Apply the shown state or DOM operation.
      renderHistory();
    // Close the current block, callback or expression.
    }
  // Replace the indicated UI element’s visible text with the current value.
  } catch(e) {if(seq===run) $('event-detail').textContent=e.message;}
  // Always release the request/stream or restore controls after success or failure.
  finally {replayBusy=false;}
// Close the current block, callback or expression.
}
// Poll aggregate metrics, handling a disabled sandbox without hiding failures.
// Asynchronous refresh metrics operation; await HTTP/stream results before updating state.
async function refreshMetrics() {
  // Begin an operation whose errors are handled below.
  try {
    // Request the indicated server URL and await its HTTP response.
    const h = await fetch('/health').then(res=>res.json());
    // Evaluate this guard; execute the following action only when its condition matches.
    if(!h.ok) throw Error('Service unavailable');
    // Apply the shown state or DOM operation.
    $('health-light').classList.add('good');
    // Replace the indicated UI element’s visible text with the current value.
    $('health-text').textContent = 'Service online';
    // Replace the indicated UI element’s visible text with the current value.
    if(!h.demo) {$('health-text').textContent='Evaluation disabled';$('go').disabled=true;$('lab-run').disabled=true;return;}
    // Call the indicated JSON endpoint; surface errors rather than assuming success.
    const m = await api('demo/metrics');
    // Replace the indicated UI element’s visible text with the current value.
    $('online').textContent=m.online_riders;
    // Replace the indicated UI element’s visible text with the current value.
    $('active').textContent=m.active_offers;
    // Replace the indicated UI element’s visible text with the current value.
    $('due').textContent=m.due_jobs;
    // Replace the indicated UI element’s visible text with the current value.
    $('oldest').textContent='Oldest wait '+m.oldest_wait_seconds+'s';
    // Replace the indicated UI element’s visible text with the current value.
    $('p95').textContent=m.p95_ms===null?'—':m.p95_ms+' ms';
    // Replace the indicated UI element’s visible text with the current value.
    $('errors').textContent=m.server_errors+' server errors / '+m.sample_count+' samples';
  // Display the failure instead of presenting inaccurate success.
  } catch(e) {
    // Apply the shown state or DOM operation.
    $('health-light').classList.remove('good');
    // Replace the indicated UI element’s visible text with the current value.
    $('health-text').textContent='Metrics unavailable';
  // Close the current block, callback or expression.
  }
// Close the current block, callback or expression.
}
// Register the user action handler that invokes this operation.
$('refresh').onclick=refreshMetrics;
// Register the user action handler that invokes this operation.
$('replay-refresh').onclick=refreshReplay;
// Schedule periodic refreshes to keep the console current.
setInterval(refreshMetrics,3000);
// Schedule periodic refreshes to keep the console current.
setInterval(refreshReplay,1000);
// Apply the shown state or DOM operation.
refreshMetrics();
// Support asks the existing local intent router and displays grounded responses.
// Register the user action handler that invokes this operation.
document.querySelectorAll('.ask').forEach(b=>b.onclick=async()=>{
  // Call the indicated JSON endpoint; surface errors rather than assuming success.
  try {$('answer').textContent=(await api('support/ask',customer,{order_id:order.id,question:b.textContent})).answer;}
  // Replace the indicated UI element’s visible text with the current value.
  catch(e) {$('answer').textContent=e.message;}
// Close the current block, callback or expression.
});
// The guided order deliberately exercises each required state transition.
// Register the user action handler that invokes this operation.
$('go').onclick=async()=>{
  // Bind go for the current operation.
  const go=$('go');
  // Enable or disable the control based on the current asynchronous operation.
  go.disabled=true;
  // Replace the indicated UI element’s visible text with the current value.
  go.textContent='Delivery in progress…';
  // Bind seq for the current operation.
  const seq=++run;
  // Replace the indicated UI element’s visible text with the current value.
  $('info').textContent='Creating test actors…';
  // Replace the indicated UI element’s visible text with the current value.
  $('answer').textContent='Answers use the current order record.';
  // Apply the shown state or DOM operation.
  replayEvents=[];cursor=0;selected=null;manualSelection=false;order=null;shop=null;
  // Replace the target’s old child elements with fresh rendered content.
  $('history-list').replaceChildren(tag('p','Waiting for order events…'));
  // Replace the target’s old child elements with fresh rendered content.
  $('event-detail').replaceChildren(tag('h3','No event selected'));
  // Enable or disable the control based on the current asynchronous operation.
  document.querySelectorAll('.ask').forEach(b=>b.disabled=true);
  // Bind r, rp; for the current operation.
  let r, rp;
  // Begin an operation whose errors are handled below.
  try {
    // Bind near for the current operation.
    const near={lat:17.4,lng:78.45};
    // Call the indicated JSON endpoint; surface errors rather than assuming success.
    const actors=await api('eval/actors',null,{customers:1,restaurants:1,riders:1,rider_capacity:2,near});
    // Apply the shown state or DOM operation.
    customer=actors.customers[0];shop=actors.restaurants[0];r=actors.riders[0];rp='riders/'+r.id+'/';
    // Bind move for the current operation.
    const move=f=>api(rp+'location',r,{lat:17.4+.015*f,lng:78.45+.03*f});
    // Apply the shown state or DOM operation.
    await move(0);
    // Call the indicated JSON endpoint; surface errors rather than assuming success.
    order=await api('orders',customer,{restaurant_id:shop.id,total:299,delivery:{lat:17.415,lng:78.48}},{'Idempotency-Key':crypto.randomUUID()});
    // Replace the indicated UI element’s visible text with the current value.
    $('ref').textContent='Order #'+order.id.slice(0,8);
    // Apply the shown state or DOM operation.
    show(order);
    // Enable or disable the control based on the current asynchronous operation.
    $('replay-refresh').disabled=false;
    // Bind p for the current operation.
    const p='orders/'+order.id, step=(status,user)=>api(p+'/status',user,{status});
    // Replace the indicated UI element’s visible text with the current value.
    stream(p,seq,customer).catch(e=>{if(seq===run)$('info').textContent=e.message;});
    // Enable or disable the control based on the current asynchronous operation.
    document.querySelectorAll('.ask').forEach(b=>b.disabled=false);
    // Replace the indicated UI element’s visible text with the current value.
    $('info').textContent='Watching for live order updates.';
    // Call the indicated JSON endpoint; surface errors rather than assuming success.
    await sleep(950);await api('demo/pay/'+order.id,customer,{});
    // Wait between simulated lifecycle/location updates.
    await sleep(950);await step('ACCEPTED',shop);
    // Wait between simulated lifecycle/location updates.
    await sleep(950);await step('READY',shop);
    // Bind offer; for the current operation.
    let offer;
    // Iterate through the supplied collection or bounded polling sequence.
    for(let i=0;i<75&&!offer;i++) {
      // Wait between simulated lifecycle/location updates.
      await sleep(500);
      // Call the indicated JSON endpoint; surface errors rather than assuming success.
      offer=(await api(rp+'offers',r)).offers.find(v=>v.order_id===order.id);
    // Close the current block, callback or expression.
    }
    // Evaluate this guard; execute the following action only when its condition matches.
    if(!offer) throw Error('No offer received. Try again on an idle evaluation instance.');
    // Call the indicated JSON endpoint; surface errors rather than assuming success.
    await api(rp+'offers/'+offer.offer_id+'/accept',r,{});
    // Wait between simulated lifecycle/location updates.
    await sleep(1050);await step('PICKED_UP',r);
    // Iterate through the supplied collection or bounded polling sequence.
    for(let i=1;i<=10;i++){await sleep(700);await move(i/10);}
    // Wait between simulated lifecycle/location updates.
    await sleep(750);
    // Apply the shown state or DOM operation.
    show(await step('DELIVERED',r));
    // Replace the indicated UI element’s visible text with the current value.
    $('info').textContent='Delivery complete. Capacity released.';
  // Replace the indicated UI element’s visible text with the current value.
  } catch(e) {$('info').textContent=e.message;}
  // Always release the request/stream or restore controls after success or failure.
  finally {
    // Call the indicated JSON endpoint; surface errors rather than assuming success.
    if(r && rp) {try {await api(rp+'offline',r,{});}catch(e){console.warn(e.message);}}
    // Apply the shown state or DOM operation.
    await refreshReplay();
    // Apply the shown state or DOM operation.
    refreshMetrics();
    // Replace the indicated UI element’s visible text with the current value.
    go.disabled=false;go.textContent='Run another demo';
  // Close the current block, callback or expression.
  }
// Close the current block, callback or expression.
};
// The recovery lab renders the actual scenario output and per-order audit examples.
// Render the selected fault scenario order and its recorded events.
function renderLabOrder() {
  // Bind example for the current operation.
  const example=labData.examples.find(e=>e.order_id===$('lab-order').value);
  // Bind detail for the current operation.
  const detail=$('lab-detail');
  // Replace the target’s old child elements with fresh rendered content.
  detail.replaceChildren();
  // Evaluate this guard; execute the following action only when its condition matches.
  if(!example) return;
  // Iterate through the supplied collection or bounded polling sequence.
  for(const event of example.events) {
    // Bind block for the current operation.
    const block=tag('div',undefined,'lab-event');
    // Apply the shown state or DOM operation.
    renderEvent(event,block);
    // Insert the constructed DOM content into its target, using safe text nodes.
    detail.append(block);
  // Close the current block, callback or expression.
  }
// Close the current block, callback or expression.
}
// Register the user action handler that invokes this operation.
$('lab-order').onchange=renderLabOrder;
// Register the user action handler that invokes this operation.
$('lab-run').onclick=async()=>{
  // Enable or disable the control based on the current asynchronous operation.
  const button=$('lab-run');button.disabled=true;
  // Replace the indicated UI element’s visible text with the current value.
  $('lab-result').textContent='Running isolated dispatch scenario…';
  // Begin an operation whose errors are handled below.
  try {
    // Call the indicated JSON endpoint; surface errors rather than assuming success.
    labData=await api('demo/recovery');
    // Bind d for the current operation.
    const d=labData;
    // Bind values for the current operation.
    const values=[d.before,d.recovered,d.after,d.duplicate_offers];
    // Replace the indicated UI element’s visible text with the current value.
    $('lab-stats').querySelectorAll('strong').forEach((el,i)=>el.textContent=values[i]);
    // Replace the indicated UI element’s visible text with the current value.
    $('lab-result').textContent=d.affected+' affected orders; '+d.recovered+' reoffered. Peak reservations '+d.peak_reservations+' / '+d.capacity+' per rider. Scenario '+d.runtime_ms+' ms (in-memory, cached).';
    // Apply the shown state or DOM operation.
    $('lab-chart').hidden=false;
    // Iterate through the supplied collection or bounded polling sequence.
    for(const name of ['before','after']) {
      // Update the visualization’s CSS property using the measured value.
      $(name+'-bar').style.width=(100*d[name]/d.orders)+'%';
      // Replace the indicated UI element’s visible text with the current value.
      $(name+'-label').textContent=d[name];
    // Close the current block, callback or expression.
    }
    // Bind select for the current operation.
    const select=$('lab-order');
    // Replace the target’s old child elements with fresh rendered content.
    select.replaceChildren(...d.examples.map(e=>{const option=tag('option','Order '+e.order_id);option.value=e.order_id;return option;}));
    // Apply the shown state or DOM operation.
    $('lab-select-wrap').hidden=false;
    // Apply the shown state or DOM operation.
    renderLabOrder();
  // Replace the indicated UI element’s visible text with the current value.
  } catch(e) {$('lab-result').textContent=e.message;}
  // Enable or disable the control based on the current asynchronous operation.
  finally {button.disabled=false;}
// Close the current block, callback or expression.
};
