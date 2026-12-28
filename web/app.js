import { Map as WardMap, LngLatBounds } from './vendor/maplibre/maplibre-gl.mjs';

const el = (id) => document.getElementById(id);
const main = document.querySelector('main');
const mobile = matchMedia('(max-width:850px)');
const format = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2 });
const display = (value, unit = '') => (Number.isFinite(value) ? format.format(value) + unit : 'Unavailable');
const months = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
const daylight = { anchor: 'viewport', position: [1.3, 215, 35], intensity: 0.43 };
const solar = ['#b74349', '#ee5832', '#ff8527', '#ffc14b', '#fff291'];
const metrics = {
  capacity: { title: 'Roof capacity', unit: 'kWp', colors: solar },
  energy: {
    title: 'Annual generation',
    unit: 'kWh',
    colors: ['#176a83', '#18a4aa', '#59d5be', '#b9e68a', '#fff078'],
  },
  shade: {
    title: 'Inset roof shaded',
    unit: '%',
    colors: ['#fff1aa', '#a6dbdc', '#66ace0', '#706ed1', '#6444ab'],
  },
  payback: {
    title: 'Simple payback',
    unit: 'years',
    colors: ['#30d7b9', '#9ae197', '#ffd467', '#ff9854', '#ed5356'],
  },
};
let map, summary, wardBounds, samples, selected, hovered;
let layer = 'capacity',
  buildings = new Map(),
  pending,
  conditional,
  lastScenario;
let notification, inventory, currentStem, adviceVersion = 0;
const guides = new Map();
const provisional = () => summary.basis === 'provisional_RID';
const basis = () => provisional() ? 'Provisional' : 'Field-calibrated estimate';
const controls = document.querySelectorAll('[data-layer]');

async function read(file) {
  const response = await fetch('data/' + file);
  if (!response.ok) throw Error('Could not load ' + file);
  return response.json();
}

function notify(text, transient = true) {
  clearTimeout(notification);
  el('feedback').textContent = text;
  if (transient) notification = setTimeout(() => (el('feedback').textContent = ''), 3600);
}

function bounds(geometry) {
  const box = new LngLatBounds();
  const polygons = geometry.type === 'Polygon' ? [geometry.coordinates] : geometry.coordinates;
  for (const polygon of polygons) for (const point of polygon[0]) box.extend(point);
  return box;
}

function overview() {
  const totals = summary.totals;
  pending = totals.capacity_kwp == null;
  el('ward').textContent = summary.ward.name.replace(/^Ward (\d+) (.+)$/, '$2 · Ward $1');
  el('boundary').textContent = summary.ward.name + ' · ' + summary.ward.boundary_label;
  el('count').textContent = display(summary.buildings) + ' buildings · Historical limits (2018)';
  el('capacityLabel').textContent = pending ? 'Capacity ceiling' : basis() + ' capacity';
  const capacity = pending ? totals.capacity_ceiling_kwp : totals.capacity_kwp;
  el('total').innerHTML = display(capacity / 1000) + '<span>MWp</span>';
  const energy = pending ? totals.annual_kwh_high : totals.annual_kwh_expected;
  const emissions = pending ? totals.avoided_kg_co2_high : totals.avoided_kg_co2_expected;
  for (const [name, value, unit] of [
    ['Annual generation', energy / 1e6, 'GWh'],
    ['CO₂ avoided / yr', emissions / 1e6, 'kt'],
  ]) {
    const item = document.createElement('div');
    item.innerHTML = '<small>' + name + '</small><b>' + display(value) + ' <em>' + unit + '</em></b>';
    el('totals').append(item);
  }
  el('basis').lastElementChild.textContent = pending
    ? 'Upper estimates · Calibration pending'
    : 'Full-roof estimates · Method and limits';
  el('explanation').textContent = pending
    ? 'Ward totals use the full roof capacity ceiling and high annual generation and emissions estimates. Usable space awaits field measurements of rooftop obstructions. Payback estimates based on these ceilings are conditional.'
    : basis() + ' · Ward totals use full roof potential. We deduct ' + display(summary.obstruction * 100, '%') +
      (provisional() ? ' for obstacles using a German study (RID). Local measurements are pending. The range combines alternative losses with weather years.' : ' using a separate field sample.') +
      ' Household results cap the system at the target size. Check roof access, your bill and an installer quote before deciding.';
  const values = summary.monthlyYield;
  const peak = Math.max(...values);
  function showMonth(index) {
    el('chartNote').textContent =
      months[index] +
      ' · ' +
      display(values[index]) +
      ' kWh/kWp' +
      (values[index] === peak ? ' · Peak month' : '');
  }
  values.forEach((value, index) => {
    const bar = document.createElement('button');
    bar.setAttribute('aria-label', months[index] + ' ' + display(value) + ' kWh/kWp');
    bar.innerHTML = '<b></b>' + months[index][0];
    bar.firstChild.style.height = (80 * value) / peak + '%';
    bar.onfocus = bar.onmouseenter = bar.onclick = () => showMonth(index);
    el('chart').append(bar);
  });
  showMonth(values.indexOf(peak));
  for (const item of summary.scenarios) {
    const name = item.name.replaceAll('_', ' ');
    el('scenario').add(
      new Option(name[0].toUpperCase() + name.slice(1) + ' · ' + item.load + ' kWh/month', item.name),
    );
  }
  if (summary.scenarios.some(item => item.name === 'medium')) el('scenario').value = 'medium';
}

function mapStyle(ward) {
  const roadWidth = ['match', ['get', 'road'], ['primary', 'trunk', 'secondary'], 5, 'tertiary', 3, 1.4];
  return {
    version: 8,
    light: daylight,
    sources: {
      ward: { type: 'geojson', data: ward },
      context: { type: 'geojson', data: new URL('data/context.geojson', location.href).href },
      streets: { type: 'geojson', data: new URL('streets.geojson', location.href).href },
      inventory: {
        type: 'geojson',
        promoteId: 'building_id',
        data: { type: 'FeatureCollection', features: [] },
        maxzoom: 19,
      },
    },
    layers: [
      { id: 'land', type: 'background', paint: { 'background-color': '#161e28' } },
      {
        id: 'surroundings',
        type: 'fill',
        source: 'context',
        paint: { 'fill-color': '#293441', 'fill-outline-color': '#202935' },
      },
      {
        id: 'streets',
        type: 'line',
        source: 'streets',
        paint: {
          'line-width': [
            'interpolate',
            ['exponential', 2],
            ['zoom'],
            11,
            0.65,
            16,
            ['*', 1.7, roadWidth],
            20,
            ['*', 26, roadWidth],
          ],
          'line-color': ['match', ['get', 'road'], ['primary', 'trunk', 'secondary'], '#566171', '#394654'],
        },
      },
      { id: 'area', type: 'fill', source: 'ward', paint: { 'fill-color': '#667384', 'fill-opacity': 0.1 } },
      {
        id: 'boundary',
        type: 'line',
        source: 'ward',
        paint: { 'line-color': '#7ddad9', 'line-width': 1.8, 'line-dasharray': [5, 3] },
      },
      {
        id: 'footprint',
        type: 'line',
        source: 'inventory',
        layout: { visibility: 'none' },
        filter: ['==', ['get', 'building_id'], ''],
        paint: { 'line-color': '#55fcff', 'line-width': 3 },
      },
      {
        id: 'roofs',
        type: 'fill-extrusion',
        source: 'inventory',
        paint: {
          'fill-extrusion-height': ['get', 'height_m'],
          'fill-extrusion-color': '#fe923d',
          'fill-extrusion-vertical-gradient': true,
        },
      },
    ],
  };
}

function shade(p) {
  if (!p.inset_m2) return null;
  const key = el('day').value + ' ' + el('hour').value;
  const area = el('day').value ? samples[key].shaded_m2[p.building_id] : p.mean_shaded_m2;
  return Math.min(100, (100 * area) / p.inset_m2);
}

function metricValue(p) {
  if (layer === 'shade') return shade(p);
  if (layer === 'payback') return p.payback_years;
  if (layer === 'capacity') return pending ? p.capacity_ceiling_kwp : p.capacity_kwp;
  return pending ? p.annual_kwh_high : p.annual_kwh_expected;
}

function paint() {
  const { title, unit, colors } = metrics[layer];
  const features = Array.from(buildings.values(), ({ geometry, properties: p }) => ({
    type: 'Feature',
    geometry,
    properties: { building_id: p.building_id, height_m: p.height_m, value: metricValue(p) },
  }));
  const values = features
    .map((f) => f.properties.value)
    .filter(Number.isFinite)
    .sort((a, b) => a - b);
  // Quantiles keep the few largest roofs from hiding variation on smaller buildings.
  const stops =
    layer === 'shade'
      ? [0, 25, 50, 75, 100]
      : colors.map((_, i) => values[Math.round(((values.length - 1) * i) / (colors.length - 1))]);
  const unique = [...new Set(stops)].filter(Number.isFinite);
  const gradient = unique.flatMap((value, i) => [
    value,
    colors[Math.round((i * (colors.length - 1)) / (unique.length - 1 || 1))],
  ]);
  const ramp =
    unique.length > 1 ? ['interpolate', ['linear'], ['number', ['get', 'value'], 0], ...gradient] : colors[0];
  map.setPaintProperty('roofs', 'fill-extrusion-color', [
    'case',
    ['==', ['get', 'building_id'], selected || ''],
    '#55fcff',
    ['boolean', ['feature-state', 'hover'], false],
    '#fffafa',
    ['==', ['get', 'value'], null],
    '#758193',
    ramp,
  ]);
  map.getSource('inventory').setData({ type: 'FeatureCollection', features });
  const suffix = {
    capacity: pending ? ' ceiling' : '',
    energy: pending ? ' · high' : '',
    shade: '',
    payback: conditional ? ' · conditional' : '',
  };
  el('metric').textContent = (provisional() ? 'Provisional · ' : 'Est. · ') + title + suffix[layer];
  el('unit').textContent = unit;
  el('ramp').style.background =
    unique.length > 1
      ? 'linear-gradient(90deg,' + gradient.filter((_, i) => i % 2).join(',') + ')'
      : unique.length
        ? colors[0]
        : '#758193';
  const ticks = unique.length > 3 ? [unique[0], unique[2], unique.at(-1)] : unique;
  el('ticks').replaceChildren(
    ...ticks.map((value) => {
      const tick = document.createElement('span');
      tick.textContent = display(value);
      return tick;
    }),
  );
  el('missing').textContent = values.length < features.length ? 'Grey · unavailable' : '';
  el('time').hidden = layer !== 'shade';
  if (el('day').value) {
    const sun = samples[el('day').value + ' ' + el('hour').value];
    el('angle').textContent = display(sun.elevation, '° sun');
    map.setLight({ anchor: 'map', position: [1.3, sun.azimuth, 90 - sun.elevation], intensity: 0.43 });
  } else {
    el('angle').textContent = '';
    map.setLight(daylight);
  }
  controls.forEach((button) => button.setAttribute('aria-pressed', button.dataset.layer === layer));
  if (selected) renderDetails();
}

async function renderAdvice() {
  const version = ++adviceVersion;
  const lang = el('language').value;
  const node = el('advice');
  const block = buildings.get(selected).block;
  const key = currentStem + '-' + lang + '-' + block + '.json';
  node.lang = lang === 'english' ? 'en' : 'te';
  if (!guides.has(key)) {
    node.textContent = lang === 'english' ? 'Loading guide…' : 'లోడ్ అవుతోంది…';
    guides.set(key, read(key));
  }
  try {
    const entries = await guides.get(key);
    if (version === adviceVersion) node.textContent = entries[selected];
  } catch {
    guides.delete(key);
    if (version === adviceVersion) node.textContent = 'Guide unavailable. Reselect roof to retry. మళ్లీ ప్రయత్నించండి.';
  }
}

function renderDetails() {
  const p = buildings.get(selected).properties;
  const ceiling = p.sizing_basis === 'unobstructed_ceiling';
  el('selection').textContent = selected;
  const status = p.status.replaceAll('_', ' ');
  el('status').textContent =
    basis() + ' · ' + status[0].toUpperCase() + status.slice(1) + (ceiling ? ' · Calibration pending' : '');
  el('facts').replaceChildren();
  for (const [label, value, unit] of [
    ['Roof area', p.area_m2, ' m²'],
    [p.height_defaulted ? 'Height · ward median' : 'Height', p.height_m, ' m'],
    [el('day').value ? 'Shade · selected time' : 'Annual shade loss', shade(p), '%'],
    [
      ceiling ? 'Capacity ceiling' : 'Roof capacity',
      ceiling ? p.capacity_ceiling_kwp : p.capacity_kwp,
      ' kWp',
    ],
    ['Usable equivalent', p.usable_m2, ' m²'],
    ['Full roof / year', p.annual_kwh_expected, ' kWh'],
    ['Low / year', p.annual_kwh_low, ' kWh'],
    ['High / year', p.annual_kwh_high, ' kWh'],
    ['Scenario system', p.scenario_system_kwp, ' kWp'],
    ['Household / year', p.scenario_annual_kwh, ' kWh'],
    ['If subsidy eligible', p.if_eligible_payback_years, ' yr'],
    [ceiling ? 'Conditional payback' : 'Simple payback', p.payback_years, ' yr'],
  ]) {
    const row = document.createElement('div');
    row.innerHTML = '<dt>' + label + '</dt><dd>' + display(value, unit) + '</dd>';
    el('facts').append(row);
  }
  renderAdvice();
}

function padding() {
  return mobile.matches
    ? {
        top: 90,
        bottom: Math.round(parseFloat(getComputedStyle(main).getPropertyValue('--sheet'))),
        left: 10,
        right: 30,
      }
    : { left: document.querySelector('aside').offsetWidth + 32, top: 70, right: 70, bottom: 50 };
}

function panel(expanded) {
  main.classList.toggle('closed', !mobile.matches && !expanded);
  main.classList.toggle('expanded', mobile.matches && expanded);
  el('toggle').setAttribute('aria-expanded', expanded);
  el('handle').setAttribute('aria-expanded', expanded);
  el('panel').scrollTop = 0;
  map.setPadding(padding());
}

function selectBuilding(id) {
  selected = id;
  map.setFilter('footprint', ['==', ['get', 'building_id'], id || '']);
  el('details').hidden = !id;
  el('overview').hidden = !!id;
  panel(!mobile.matches);
  paint();
  if (id) {
    const box = bounds(buildings.get(id).geometry);
    map.easeTo({
      center: box.getCenter(),
      zoom: Math.min(el('blend').hidden ? 19 : 17.6, map.cameraForBounds(box, { padding: padding() }).zoom),
      duration: 750,
    });
  }
}

function rankings(features) {
  const ranked = features
    .map((f) => f.properties)
    .filter((p) => p.payback_rank != null)
    .sort((a, b) => a.payback_rank - b.payback_rank || a.building_id.localeCompare(b.building_id))
    .slice(0, 50);
  el('ranking').replaceChildren();
  for (const p of ranked) {
    const li = document.createElement('li'),
      button = document.createElement('button');
    li.value = p.payback_rank;
    button.textContent = p.building_id + ' · ' + display(p.payback_years) + ' years';
    button.onclick = () => {
      el('ranks').close();
      selectBuilding(p.building_id);
    };
    li.append(button);
    el('ranking').append(li);
  }
  conditional = features.filter((f) => f.properties.status === 'ceiling_only').length;
  el('conditional').textContent = basis() + ' · Domestic tariff · No subsidy assumed';
  el('rankNote').textContent = ranked.length
    ? basis() + ' · Shortest payback first. Equal household sizes often tie. IDs break ties for display.'
    : 'No assessed roofs qualify for ranking in this scenario.' +
      (conditional ? ' Conditional paybacks await obstruction calibration.' : '');
}

async function loadScenario() {
  const item = summary.scenarios[el('scenario').selectedIndex];
  notify('Loading ' + item.name.replaceAll('_', ' ') + ' scenario…', false);
  el('scenario').disabled = el('export').disabled = true;
  try {
    const rows = await read(item.stem + '.json');
    if (!rows.length || rows.length !== inventory.length) throw Error('No complete roof records for this scenario.');
    const features = rows.map((row,i) => {
      const f = inventory[i];
      if (f.properties.building_id !== row.building_id) throw Error('Inventory changed. Refresh the page.');
      return {geometry:f.geometry, properties:{...f.properties,...row}, block:Math.floor(i/100)};
    });
    currentStem = item.stem;
    el('top50').href = 'data/' + item.stem + '-top50.csv';
    buildings = new Map(features.map((f) => [f.properties.building_id, f]));
    rankings(features);
    paint();
    for (const ext of ['csv', 'geojson']) el(ext).href = 'data/' + item.stem + '.' + ext;
    el('downloadNote').textContent =
      summary.ward.name +
      ' · ' +
      el('scenario').selectedOptions[0].text +
      ' · ' +
      display(features.length) +
      ' roofs';
    el('query').disabled = false;
    lastScenario = item.name;
    notify('');
  } catch (error) {
    if (lastScenario) el('scenario').value = lastScenario;
    notify(error.message, false);
    console.error(error);
  } finally {
    el('scenario').disabled = false;
    el('export').disabled = !lastScenario;
  }
}

function search() {
  const query = el('query');
  const matches = el('matches');
  function find() {
    const term = query.value.trim().toLowerCase();
    return term ? [...buildings.keys()].filter((id) => id.endsWith(term)) : [];
  }
  function pick(id) {
    query.value = '';
    matches.hidden = true;
    query.blur();
    selectBuilding(id);
  }
  query.oninput = () => {
    const ids = find().slice(0, 5);
    matches.replaceChildren();
    for (const id of ids) {
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = id;
      button.onclick = () => pick(id);
      matches.append(button);
    }
    matches.hidden = !ids.length;
  };
  el('search').onsubmit = (event) => {
    event.preventDefault();
    const ids = find();
    if (ids.length === 1) pick(ids[0]);
    else notify(ids.length ? 'Enter more ending digits or select a match.' : 'No matching building ID.');
  };
  document.addEventListener('pointerdown', (e) => {
    if (!el('search').contains(e.target)) matches.hidden = true;
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') matches.hidden = true;
    if (e.key === '/' && e.target !== query && !document.querySelector('dialog[open]')) {
      e.preventDefault();
      query.focus();
    }
  });
}

function setupPanel() {
  for (const dialog of document.querySelectorAll('dialog')) {
    const close = document.createElement('button');
    close.innerHTML = '<i>close</i>';
    close.className = 'close';
    close.setAttribute('aria-label', 'Close');
    close.onclick = () => dialog.close();
    dialog.prepend(close);
  }
  for (const id of ['about', 'basis', 'credits']) el(id).onclick = () => el('info').showModal();
  el('rank').onclick = () => el('ranks').showModal();
  el('export').onclick = () => el('downloads').showModal();
  el('toggle').onclick = () => panel(main.classList.contains('closed'));
  const toggleSheet = () => panel(!main.classList.contains('expanded'));
  el('inspect').onclick = el('collapse').onclick = toggleSheet;
  let dragged = false;
  el('handle').onclick = (event) => {
    if (!dragged || event.detail === 0) toggleSheet();
  };
  let startY;
  el('handle').onpointerdown = (event) => {
    dragged = false;
    startY = event.clientY;
    el('handle').setPointerCapture(event.pointerId);
  };
  el('handle').onpointerup = (event) => {
    if (Math.abs(event.clientY - startY) > 15) {
      panel(event.clientY < startY);
      dragged = true;
    }
  };
  el('panel').onclick = (event) => {
    if (mobile.matches && !main.classList.contains('expanded') && !event.target.closest('button'))
      panel(true);
  };
  document.querySelector('.back').onclick = () => el('reset').click();
  el('language').onchange = renderAdvice;
  el('scenario').onchange = loadScenario;
  mobile.onchange = () => panel(!mobile.matches);
}

function setupLayers() {
  const dates = Object.keys(samples).map((key) => key.split(' '));
  el('day').add(new Option('Annual shade loss', ''));
  for (const day of new Set(dates.map((pair) => pair[0]))) {
    const [year, month, date] = day.split('-');
    el('day').add(new Option(date + ' ' + months[Number(month) - 1] + ' ' + year, day));
  }
  function hours() {
    el('hour').replaceChildren();
    for (const [day, time] of dates) {
      if (day === el('day').value) el('hour').add(new Option(time + ' IST', time));
    }
    el('hour').hidden = !el('day').value;
  }
  hours();
  el('day').onchange = () => {
    hours();
    paint();
  };
  el('hour').onchange = paint;
  controls.forEach(
    (button) =>
      (button.onclick = () => {
        layer = button.dataset.layer;
        if (layer !== 'shade') {
          el('day').value = '';
          hours();
        }
        paint();
      }),
  );
}

async function labels() {
  const response = await fetch('places.json');
  if (!response.ok) return;
  const places = await response.json();
  const names = document.createElement('div');
  names.id = 'places';
  main.prepend(names);
  for (const place of places) {
    place.node = document.createElement('span');
    place.node.textContent = place.name;
    names.append(place.node);
  }
  places.sort((a, b) => Number(b.kind === 'suburb') - Number(a.kind === 'suburb'));
  function position() {
    const occupied = [];
    for (const place of places) {
      const { x, y } = map.project(place.position);
      const visible =
        map.getZoom() < 17.5 &&
        (place.kind === 'suburb' || map.getZoom() > 14.8) &&
        x > 0 &&
        y > 0 &&
        x < main.clientWidth &&
        y < main.clientHeight &&
        !occupied.some((point) => Math.abs(point.x - x) < 195 && Math.abs(point.y - y) < 62);
      place.node.hidden = !visible;
      if (visible) {
        occupied.push({ x, y });
        place.node.style.transform = 'translate(' + x + 'px,' + y + 'px) translate(-50%,-50%)';
      }
    }
  }
  map.on('move', position);
  position();
}

function setupImagery() {
  const dialog = el('imagery');
  const submit = el('connect').querySelector('button');
  const slider = el('opacity');
  let request;
  let tryLocalKey = ['127.0.0.1', 'localhost', '[::1]'].includes(location.hostname);

  function blend() {
    el('blend').querySelector('output').value = slider.value + '%';
    map.setPaintProperty('roofs', 'fill-extrusion-opacity', slider.valueAsNumber / 100);
  }

  function switchBase(satellite) {
    map.setLayoutProperty('footprint', 'visibility', satellite ? 'visible' : 'none');
    for (const id of ['surroundings', 'streets', 'area']) {
      map.setLayoutProperty(id, 'visibility', satellite ? 'none' : 'visible');
    }
    if (map.getLayer('imagery')) {
      map.setLayoutProperty('imagery', 'visibility', satellite ? 'visible' : 'none');
    }
    el('imagery-credit').hidden = el('blend').hidden = !satellite;
    el('satellite').setAttribute('aria-pressed', satellite);
    el('vector').setAttribute('aria-pressed', !satellite);
    if (satellite) {
      el('imagery-credit').querySelector('img').src = 'https://api.maptiler.com/resources/logo.svg';
      blend();
      if (selected && map.getZoom() > 17.6) map.easeTo({ zoom: 17.6 });
    } else {
      map.setPaintProperty('roofs', 'fill-extrusion-opacity', 1);
    }
  }

  slider.oninput = blend;
  el('vector').onclick = () => switchBase(false);
  el('satellite').disabled = false;
  el('satellite').onclick = async () => {
    if (map.getLayer('imagery')) return switchBase(true);
    if (tryLocalKey) {
      tryLocalKey = false;
      el('satellite').disabled = true;
      try {
        const response = await fetch('data/maptiler.local.json', { cache: 'no-store' });
        if (response.ok) {
          const { key } = await response.json();
          if (typeof key === 'string' && key.trim()) {
            notify('Connecting to satellite imagery…', false);
            await connect(key.trim());
            notify('');
            if (map.getLayer('imagery')) return;
          }
        }
      } catch {
        // The local configuration is optional. Offer manual connection below.
      } finally {
        el('satellite').disabled = false;
      }
    }
    dialog.showModal();
  };
  dialog.onclose = () => {
    request?.abort();
    el('imagery-key').value = '';
    el('imagery-error').textContent = '';
  };
  el('connect').onsubmit = (event) => {
    event.preventDefault();
    const key = el('imagery-key').value.trim();
    if (key) connect(key);
  };
  async function connect(key) {
    request = new AbortController();
    submit.disabled = true;
    el('imagery-error').textContent = 'Connecting…';
    try {
      const url = new URL('https://api.maptiler.com/tiles/satellite-v2/tiles.json');
      url.searchParams.set('key', key);
      const response = await fetch(url, { signal: request.signal });
      if ([401, 403].includes(response.status)) {
        el('imagery-error').textContent = 'Check your key and its allowed website origins.';
        return;
      }
      if (!response.ok) throw Error();
      const { tiles, minzoom, maxzoom } = await response.json();
      if (!tiles?.length) throw Error();
      map.addSource('imagery', { type: 'raster', tiles, tileSize: 256, minzoom, maxzoom });
      map.addLayer({ id: 'imagery', type: 'raster', source: 'imagery' }, 'surroundings');
      switchBase(true);
      el('imagery-error').textContent = '';
      if (dialog.open) dialog.close();
    } catch (error) {
      if (error.name !== 'AbortError')
        el('imagery-error').textContent = 'Imagery unavailable. Check your connection and retry.';
    } finally {
      submit.disabled = false;
    }
  }
  map.on('error', (event) => {
    if (event.sourceId !== 'imagery') {
      console.error(event.error);
      return;
    }
    if (!map.getLayer('imagery')) return;
    switchBase(false);
    map.removeLayer('imagery');
    map.removeSource('imagery');
    notify('Satellite tiles unavailable. Select Satellite to reconnect.');
  });
}

function setupMap() {
  el('reset').onclick = () => {
    selectBuilding(null);
    const view = map.cameraForBounds(wardBounds, { padding: padding() });
    map.easeTo({ center: wardBounds.getCenter(), zoom: view.zoom - 0.25, bearing: 0, pitch: 0 });
    el('dimension').setAttribute('aria-pressed', 'false');
  };
  el('dimension').onclick = () => {
    const tilted = map.getPitch() > 0;
    map.easeTo({ pitch: tilted ? 0 : 48, bearing: tilted ? 0 : -22, duration: 600 });
  };
  map.on('pitch', () => el('dimension').setAttribute('aria-pressed', map.getPitch() > 0));
  map.on('rotate', () => (el('compass').style.transform = 'rotate(' + -map.getBearing() + 'deg)'));
  el('compass').onclick = () => map.resetNorth();
  el('plus').onclick = () => map.zoomIn();
  el('minus').onclick = () => map.zoomOut();
  map.on('click', ({ point }) => {
    const options = { layers: ['roofs'] };
    let [roof] = map.queryRenderedFeatures(point, options);
    if (!roof && mobile.matches) {
      const { x, y } = point;
      [roof] = map.queryRenderedFeatures(
        [
          [x - 4, y - 4],
          [x + 4, y + 4],
        ],
        options,
      );
    }
    if (roof) selectBuilding(roof.properties.building_id);
  });
  function leave() {
    if (hovered) map.setFeatureState({ source: 'inventory', id: hovered }, { hover: false });
    hovered = null;
    el('hover').hidden = true;
    map.getCanvas().style.cursor = '';
  }
  map.on('mousemove', 'roofs', (event) => {
    if (mobile.matches || map.isMoving()) return;
    const id = event.features[0].properties.building_id;
    if (hovered !== id) {
      leave();
      hovered = id;
      map.setFeatureState({ source: 'inventory', id }, { hover: true });
    }
    const tip = el('hover');
    tip.textContent =
      id + ' · ' + display(metricValue(buildings.get(id).properties), ' ' + metrics[layer].unit);
    tip.hidden = false;
    tip.style.left = Math.min(event.point.x + 13, main.clientWidth - tip.offsetWidth - 6) + 'px';
    tip.style.top = Math.max(0, event.point.y - tip.offsetHeight - 10) + 'px';
    map.getCanvas().style.cursor = 'pointer';
  });
  map.on('mouseleave', 'roofs', leave);
  map.on('movestart', leave);
}

async function start() {
  const [meta, ward, shadeSamples, roofs] = await Promise.all([
    read('summary.json'),
    read('ward.geojson'),
    read('shade.json'), read('inventory.json'),
  ]);
  if (!roofs.length || !meta.scenarios.length) throw Error('No buildings available for this ward.');
  inventory = roofs;
  summary = meta;
  samples = shadeSamples;
  overview();
  wardBounds = bounds(ward.features[0].geometry);
  map = new WardMap({
    container: 'map',
    style: mapStyle(ward),
    center: wardBounds.getCenter(),
    zoom: 15,
    canvasContextAttributes: { antialias: !mobile.matches },
    attributionControl: false,
  });
  await map.once('load');
  panel(!mobile.matches);
  const view = map.cameraForBounds(wardBounds, { padding: padding() });
  map.jumpTo({
    center: wardBounds.getCenter(),
    zoom: view.zoom + (mobile.matches ? 1.6 : 0.83),
    pitch: 48,
    bearing: -22,
  });
  if (!mobile.matches) {
    // Perspective stretches the near edge. Centre the projected outline in the map workspace.
    const outline = ward.features[0].geometry;
    const polygons = outline.type === 'Polygon' ? [outline.coordinates] : outline.coordinates;
    const points = polygons.flatMap((polygon) => polygon[0].map((coords) => map.project(coords)));
    const xs = points.map((point) => point.x),
      ys = points.map((point) => point.y);
    const middle = map.project(wardBounds.getCenter());
    const dx = (Math.max(...xs) + Math.min(...xs)) / 2 - middle.x;
    const dy = (Math.max(...ys) + Math.min(...ys)) / 2 - middle.y;
    map.panBy([dx, dy], { duration: 0 });
  }
  el('compass').style.transform = 'rotate(' + -map.getBearing() + 'deg)';
  labels().catch(console.error);
  setupLayers();
  setupMap();
  setupImagery();
  setupPanel();
  document.querySelectorAll('i').forEach(icon => icon.setAttribute('aria-hidden','true'));
  search();
  await loadScenario();
  if (new URLSearchParams(location.search).get('view') === 'satellite') el('satellite').click();
}
start().catch((error) => {
  notify('Map unavailable. Use the lightweight list or refresh.', false);
  const link = document.createElement('a');
  link.href = 'lite.html';
  link.textContent = ' Open list / తెలుగు';
  el('feedback').append(link);
  el('feedback').style.pointerEvents = 'auto';
  console.error(error);
});
