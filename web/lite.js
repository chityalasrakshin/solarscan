const $ = id => document.getElementById(id);
let te = location.search === '?te', meta, rows = [], selected, request = 0;
const say = (en, telugu) => te ? telugu : en;
const num = n => n.toLocaleString('en-IN',{maximumFractionDigits:2});
const scenario = () => meta.scenarios[$('scenario').selectedIndex];
const message = text => $('message').textContent = text;
async function read(name) {
  const response = await fetch('data/'+name+'.json');
  if (!response.ok) throw Error(name);
  return response.json();
}
function render() {
  document.documentElement.lang = te ? 'te' : 'en';
  $('lang').textContent = say('తెలుగు','English');
  $('map').textContent = say('3D map','3D పటం');
  $('title').textContent = meta.ward.name + say(' · Historical boundary (2018)',' · పాత సరిహద్దు (2018)');
  const t = meta.totals;
  $('totals').textContent = say('Full roofs','మొత్తం పైకప్పులు')+' · '+num(meta.buildings)+' · '+num(t.capacity_kwp/1000)+' MWp · '+num(t.annual_kwh_expected/1e6)+' GWh · '+num(t.avoided_kg_co2_expected/1e6)+' kt CO₂ '+say('avoided yearly','వార్షిక తగ్గుదల');
  $('basis').textContent = (meta.basis === 'provisional_RID'
    ? say('Provisional estimates. German rooftop study used until field checks.','ప్రాథమిక అంచనాలు. స్థానిక కొలతలు వచ్చే వరకు జర్మనీ అధ్యయనం ఆధారం.')
    : say('Estimates with field calibration.','స్థానిక కొలతల ఆధారంగా అంచనాలు.')) +
    say(' Rankings assume domestic rates and no subsidy. Equal results are sorted by ID.',' ర్యాంకులు గృహ రేట్లతో, సబ్సిడీ లేకుండా లెక్కించాం. సమాన ఫలితాలకు ఐడీ క్రమం.');
  $('load').textContent = say('Monthly household use','ఇంటి నెలవారీ విద్యుత్ వాడకం');
  for (const [i,s] of meta.scenarios.entries()) $('scenario').options[i].text =
    s.load + ' kWh' + (s.name === 'low_zero_bill' ? say(' · Gruha Jyothi zero bill',' · గృహజ్యోతి సున్నా బిల్లు') : '');
  $('hint').textContent = say('Search by building ID or last digits','భవనం ఐడీ లేదా చివరి అంకెలతో వెతకండి');
  $('top').textContent = say('Top 50 CSV','మొదటి 50 CSV');
  const term = $('query').value.trim().toLowerCase();
  const subset = term ? rows.filter(r => r.building_id.endsWith(term)) : rows.filter(r=>r.payback_rank!=null);
  $('list').textContent = term ? say('Matching roofs','శోధన ఫలితాలు') : say('Top 50 by payback','పెట్టుబడి త్వరగా తిరిగి వచ్చే మొదటి 50');
  message(!subset.length ? say('No results. Try another ID or scenario.','ఫలితాలు లేవు. మరో ఐడీ లేదా వాడకం ఎంచుకోండి.') :
    term && subset.length>50 ? say('First 50 matches. Enter more digits.','మొదటి 50 ఫలితాలు. మరిన్ని అంకెలు ఇవ్వండి.') : '');
  $('results').replaceChildren(...subset.slice(0,50).map(r=>{
    const b = document.createElement('button');
    b.textContent = r.building_id + ' · '+ (r.payback_years == null ? say('Unranked','ర్యాంకు లేదు') : num(r.payback_years)+say(' years',' సంవత్సరాలు'));
    b.onclick = () => {selected = r.building_id; detail(true)};
    return b;
  }));
}
async function detail(focus) {
  const r = rows.find(r=>r.building_id===selected);
  $('detail').hidden = !r;
  if (!r) return;
  const key = ++request;
  $('id').textContent = selected;
  $('numbers').textContent = say('Estimated roof potential','పైకప్పు సామర్థ్యం అంచనా')+' · '+num(r.capacity_kwp)+' kWp · '+num(r.annual_kwh_expected)+say(' kWh/year',' kWh/ఏడాది');
  $('guide').textContent = say('Loading…','లోడ్ అవుతోంది…');
  if (focus) $('detail').focus();
  try {
    const block = await read(scenario().stem+'-'+say('english','telugu')+'-'+r.block);
    if (key===request) $('guide').textContent=block[selected];
  } catch { if(key===request) $('guide').textContent=say('Reselect to retry.','మళ్లీ ఎంచుకోండి.'); }
}
async function load() {
  const stem = scenario().stem;
  $('query').disabled = $('scenario').disabled = $('lang').disabled = true;
  $('detail').hidden = true;
  $('results').replaceChildren();
  message(say('Loading…','లోడ్ అవుతోంది…'));
  try {
    const raw = await read(stem);
    rows = raw.map((r,i)=>({...r,block:Math.floor(i/100)})).sort((a,b)=>
      (a.payback_rank??Infinity)-(b.payback_rank??Infinity)||a.building_id.localeCompare(b.building_id));
    $('csv').href='data/'+stem+'.csv';
    $('geo').href='data/'+stem+'.geojson';
    $('top').href='data/'+stem+'-top50.csv';
    render();
    detail(false);
    $('query').disabled = $('scenario').disabled = $('lang').disabled = false;
  } catch { message('Reload to retry. మళ్లీ లోడ్ చేయండి.'); }
}
try {
  meta=await read('summary');
  for(const s of meta.scenarios) $('scenario').add(new Option(s.name,s.name,false,s.name==='medium'));
  $('scenario').onchange=load;
  $('query').oninput=()=>{ selected=null; render(); detail(false); };
  $('lang').onclick=()=>{te=!te;render();detail(false)};
  await load();
} catch { message('Unable to load. పేజీని మళ్లీ లోడ్ చేయండి.'); }
