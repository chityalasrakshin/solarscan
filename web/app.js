import {Map as WardMap, LngLatBounds, NavigationControl} from './vendor/maplibre/maplibre-gl.mjs';

const el = id => document.getElementById(id);
const format = new Intl.NumberFormat('en-IN', {maximumFractionDigits: 2});
const display = value => value == null ? 'Awaiting assessment' : format.format(value);
let map, wardBounds, summary, buildings = new Map(), selected;

async function read(file) {
  const response = await fetch('data/' + file);
  if (!response.ok) throw Error('Could not load ' + file);
  return response.json();
}

function bounds(geometry) {
  const box = new LngLatBounds();
  const polygons = geometry.type === 'Polygon' ? [geometry.coordinates] : geometry.coordinates;
  for (const polygon of polygons) for (const point of polygon[0]) box.extend(point);
  return box;
}

function renderAdvice() {
  const language = el('language').value;
  el('advice').lang = language === 'english' ? 'en' : 'te';
  el('advice').textContent = buildings.get(selected).properties[language];
}

function selectBuilding(id, focus = true) {
  selected = id;
  const feature = buildings.get(id);
  const p = feature.properties;
  map.setFilter('selected', ['==', ['get', 'building_id'], id]);
  el('selection').textContent = id;
  const pending = p.sizing_basis === 'unobstructed_ceiling';
  const facts = [
    ['Roof capacity (kWp)' + (pending ? ' · ceiling' : ''), pending ? p.capacity_ceiling_kwp : p.capacity_kwp],
    ['Scenario system (kWp)', p.scenario_system_kwp],
    ['Scenario generation (kWh/year)', p.scenario_annual_kwh],
    ['Simple payback (years)' + (pending ? ' · conditional' : ''), p.payback_years]
  ];
  el('facts').replaceChildren();
  for (const [label, value] of facts) {
    const dt = document.createElement('dt'), dd = document.createElement('dd');
    dt.textContent = label;
    dd.textContent = value == null ? 'Unavailable' : display(value);
    el('facts').append(dt, dd);
  }
  el('homeowner').hidden = false;
  renderAdvice();
  if (focus) {
    map.fitBounds(bounds(feature.geometry), {padding: 50, maxZoom: 19, duration: 0});
    if (matchMedia('(max-width:780px)').matches) el('selection').scrollIntoView({block:'center'});
  }
}

async function loadScenario() {
  const item = summary.scenarios[el('scenario').selectedIndex];
  el('feedback').textContent = 'Loading ' + item.name + ' scenario…';
  el('scenario').disabled = true;
  const name = 'data/' + item.stem;
  const {features} = await read(item.stem + '.geojson');
  buildings = new Map(features.map(f => [f.properties.building_id, f]));
  const years = features.map(f => f.properties.payback_years).filter(Number.isFinite);
  const min = Math.min(...years), max = Math.max(...years);
  const ramp = min < max ? ['interpolate', ['linear'], ['get','payback_years'], min, '#10725c', max, '#ed9d37'] : '#10725c';
  map.setPaintProperty('roofs','fill-color',['case',['==',['get','payback_years'],null],'#899791',ramp]);
  // Keep bilingual paragraphs and unrelated export columns off the rendering worker.
  map.getSource('inventory').setData({type:'FeatureCollection',features:features.map(f => ({
    type:'Feature',geometry:f.geometry,properties:{building_id:f.properties.building_id,payback_years:f.properties.payback_years}
  }))});
  el('scale').textContent = years.length ? display(min) + ' – ' + display(max) + ' years' : 'No payback values';
  const ranked = features.map(f=>f.properties).filter(p=>p.payback_rank != null)
    .sort((a,b)=>a.payback_rank-b.payback_rank || a.building_id.localeCompare(b.building_id)).slice(0,50);
  el('ranking').replaceChildren();
  for (const p of ranked) {
    const li = document.createElement('li'), button = document.createElement('button');
    li.value = p.payback_rank;
    button.textContent = p.building_id + ' · ' + display(p.payback_years) + ' years';
    button.onclick = () => selectBuilding(p.building_id);
    li.append(button);
    el('ranking').append(li);
  }
  const conditional = features.filter(f=>f.properties.status === 'ceiling_only').length;
  el('rankNote').textContent = ranked.length ? 'Assessed roofs, shortest payback first.' : 'No assessed roofs have a payback rank in this scenario.';
  el('feedback').textContent = format.format(features.length) + ' buildings · ' + format.format(conditional) + ' conditional paybacks based on roof ceilings.';
  for (const ext of ['csv','geojson']) el(ext).href = name + '.' + ext;
  if (selected) selectBuilding(selected, false);
  el('scenario').disabled = false;
}

function report(error) {
  el('feedback').textContent = error.message;
  console.error(error);
}

async function start() {
  const [meta, ward] = await Promise.all([read('summary.json'), read('ward.geojson')]);
  summary = meta;
  el('ward').textContent = meta.ward.name;
  el('boundary').textContent = meta.ward.boundary_label;
  const pending = meta.totals.capacity_kwp == null;
  el('basis').textContent = pending ? 'Full-roof technical upper estimates. Expected totals await obstruction calibration.' : 'Expected full-roof technical potential.';
  for (const [label, value] of [
    ['Capacity (kWp)',pending ? meta.totals.capacity_ceiling_kwp : meta.totals.capacity_kwp],
    ['Annual generation (kWh)',pending ? meta.totals.annual_kwh_high : meta.totals.annual_kwh_expected],
    ['Annual avoided CO₂ (kg)',pending ? meta.totals.avoided_kg_co2_high : meta.totals.avoided_kg_co2_expected]]) {
    const card = document.createElement('div'), amount = document.createElement('b');
    amount.textContent = display(value);
    card.append(amount,label);
    el('totals').append(card);
  }
  for (const item of meta.scenarios) {
    el('scenario').add(new Option(item.name.replaceAll('_',' ') + ' · ' + item.load + ' kWh/month',item.name));
  }
  wardBounds = bounds(ward.features[0].geometry);
  map = new WardMap({container:'map',bounds:wardBounds,fitBoundsOptions:{padding:20},
    style:{version:8,sources:{ward:{type:'geojson',data:ward},inventory:{type:'geojson',data:{type:'FeatureCollection',features:[]}}},
      layers:[{id:'land',type:'background',paint:{'background-color':'#e4ebe2'}},
        {id:'ward',type:'line',source:'ward',paint:{'line-color':'#40564a','line-width':2}},
        {id:'roofs',type:'fill',source:'inventory',paint:{'fill-outline-color':'#f1f4ec'}},
        {id:'selected',type:'line',source:'inventory',filter:['==','building_id',''],paint:{'line-color':'#332574','line-width':4}}]}});
  map.addControl(new NavigationControl({showCompass:false}));
  await map.once('load');
  map.on('click','roofs',event=>selectBuilding(event.features[0].properties.building_id));
  el('reset').onclick = ()=>map.fitBounds(wardBounds,{padding:20});
  el('language').onchange = renderAdvice;
  el('search').onsubmit = event=>{
    event.preventDefault();
    const query = el('query').value.trim().toLowerCase();
    const matches = [...buildings.keys()].filter(id=>id.toLowerCase().endsWith(query));
    if (query && matches.length === 1) selectBuilding(matches[0]);
    el('feedback').textContent = matches.length === 1 ? 'Selected ' + matches[0] :
      matches.length ? 'Several IDs match. Enter more ending digits.' : 'No matching building ID.';
  };
  el('scenario').onchange = ()=>loadScenario().catch(report);
  await loadScenario();
}
start().catch(report);
