#!/usr/bin/env python3
"""SD map: census tracts + ATTOM neighborhoods at 4 levels (m/n/b embedded, s lazy) with choropleth + filters."""
import json, pathlib
HERE=pathlib.Path(__file__).resolve().parent; GIS=HERE/'gis'
OUT=HERE/'sd_census_neighborhoods_map.html'

tracts=GIS.joinpath('sd_census_tracts.geojson').read_text()
nb_m=GIS.joinpath('sd_attom_nbhd_m.geojson').read_text()
nb_n=GIS.joinpath('sd_attom_nbhd_n.geojson').read_text()
nb_b=GIS.joinpath('sd_attom_nbhd_b.geojson').read_text()
n_tracts=len(json.loads(tracts)['features'])

ATTRS=[('median_household_income','Median household income','usd'),
('housing_owner_households_median_value','Median home value','usd'),
('avg_household_income','Avg household income','usd'),('household_income_per_capita','Income per capita','usd'),
('housing_median_rent','Median rent','usd'),('population_in_poverty_pct','Poverty rate','pct'),
("education_bach_degree_pct","Bachelor's degree",'pct'),('education_grad_degree_pct','Graduate degree','pct'),
('housing_units_owner_occupied_pct','Owner-occupied','pct'),('housing_units_renter_occupied_pct','Renter-occupied','pct'),
('housing_units_vacant_pct','Vacant units','pct'),('households_family_pct','Family households','pct'),
('occupation_white_collar_pct','White-collar jobs','pct'),('transportation_work_from_home_pct','Work from home','pct'),
('transportation_public_pct','Public transit','pct'),('median_age','Median age','f1'),
('household_size_avg','Avg household size','f1'),('median_length_of_residence_yr','Median tenure (yrs)','f1'),
('median_travel_time_to_work_mi','Median commute (min)','f1'),('housing_median_built_yr','Median year built','int'),
('population','Population','int'),('population_density_sq_mi','Pop. density /sq mi','int'),
('crime_index','Crime index (100=US avg)','int'),('air_pollution_index','Air pollution index','int'),
('area_sq_mi','Area (sq mi)','f2')]
attrs_js=json.dumps([{'key':k,'label':l,'fmt':f} for k,l,f in ATTRS])

HTML=r"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>San Diego — ATTOM Neighborhoods &amp; Census Tracts</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>
  html,body{margin:0;height:100%;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
  #map{position:absolute;inset:0;background:#e9eef2}
  .panel{position:absolute;top:12px;right:12px;z-index:1000;width:302px;max-height:calc(100% - 24px);
    overflow:auto;background:#fff;border-radius:12px;box-shadow:0 6px 24px rgba(0,0,0,.18);padding:14px 16px;font-size:13px;color:#1f2937}
  .panel h1{font-size:15px;margin:0 0 2px;font-weight:700}
  .panel .sub{color:#6b7280;font-size:11.5px;margin:0 0 12px}
  .row{display:flex;align-items:center;gap:8px;margin:7px 0}
  .row label{cursor:pointer;user-select:none;display:flex;align-items:center;gap:8px;flex:1}
  .swatch{width:16px;height:16px;border-radius:3px;flex:none}
  .sw-nb{background:rgba(249,115,22,.18);border:1.5px solid #ea580c}
  .sw-tract{background:rgba(37,99,235,.08);border:1.5px solid #2563eb}
  .field{margin:11px 0 4px}
  .field label{display:block;font-weight:600;font-size:11.5px;color:#374151;margin-bottom:4px;text-transform:uppercase;letter-spacing:.03em}
  select,input[type=text],input[type=number]{width:100%;box-sizing:border-box;padding:7px 9px;border:1px solid #d1d5db;border-radius:8px;font-size:13px;background:#fff;color:#111827}
  select:focus,input:focus{outline:none;border-color:#2563eb;box-shadow:0 0 0 3px rgba(37,99,235,.15)}
  .btn{width:100%;margin-top:12px;padding:8px;border:0;border-radius:8px;background:#111827;color:#fff;font-size:13px;font-weight:600;cursor:pointer}
  .btn:hover{background:#374151}
  .hint{color:#9ca3af;font-size:11px;margin-top:11px;line-height:1.45}
  .count{color:#6b7280;font-size:11px;margin-left:auto}
  .leaflet-tooltip{font-weight:600}
  hr{border:0;border-top:1px solid #eef1f4;margin:12px 0}
  #legend{margin-top:8px;display:none}
  #legendBar{height:12px;border-radius:3px;border:1px solid #e5e7eb;background:linear-gradient(90deg,#440154,#414487,#2a788e,#22a884,#7ad151,#fde725)}
  .legrow{display:flex;justify-content:space-between;font-size:10.5px;color:#6b7280;margin-top:3px}
  #rangeWrap{display:none;margin-top:10px}
  .rangeIn{display:flex;align-items:center;gap:6px}.rangeIn input{width:50%}.rangeIn span{color:#9ca3af}
  #shownCount{font-size:11px;color:#374151;margin-top:6px;font-weight:600}
  .poptbl{border-collapse:collapse;font-size:11.5px;margin-top:4px}
  .poptbl td{padding:1px 8px 1px 0;white-space:nowrap}.poptbl td.v{font-weight:600;text-align:right}
  .leaflet-popup-content{max-height:320px;overflow:auto}
</style></head><body>
<div id="map"></div>
<div class="panel" id="panel">
  <h1>San Diego</h1>
  <p class="sub">ATTOM neighborhoods &amp; 2023 census tracts</p>
  <div class="row"><span class="swatch sw-nb"></span><label><input type="checkbox" id="chkNb" checked> Neighborhoods</label><span class="count" id="nbCount"></span></div>
  <div class="row"><span class="swatch sw-tract"></span><label><input type="checkbox" id="chkTract"> Census tracts</label><span class="count">__NTRACT__</span></div>
  <hr>
  <div class="field">
    <label for="levelSelect">Neighborhood level</label>
    <select id="levelSelect">
      <option value="m">Macro districts (14)</option>
      <option value="n" selected>Neighborhoods (189)</option>
      <option value="b">Sub-neighborhoods (193)</option>
      <option value="s">Street level (12,925) — heavier</option>
    </select>
  </div>
  <div class="field">
    <label for="colorBy">Color neighborhoods by</label>
    <select id="colorBy"><option value="">None (flat)</option></select>
    <div id="legend"><div id="legendBar"></div><div class="legrow"><span id="legMin"></span><span id="legMid"></span><span id="legMax"></span></div></div>
    <div id="rangeWrap"><label style="margin-top:10px">Filter range</label>
      <div class="rangeIn"><input type="number" id="rMin" step="any"><span>–</span><input type="number" id="rMax" step="any"></div>
      <div id="shownCount"></div></div>
  </div>
  <hr>
  <div class="field" id="findWrap"><label for="nbSelect">Find neighborhood</label>
    <select id="nbSelect"><option value="">All…</option></select></div>
  <div class="field"><label for="tractInput">Find census tract</label>
    <input type="text" id="tractInput" list="tractList" placeholder="e.g. 83.12 or 06073…" autocomplete="off"><datalist id="tractList"></datalist></div>
  <button class="btn" id="resetBtn">Reset view</button>
  <p class="hint">Switch the neighborhood level (coarse → street), then color by any attribute and drag the
  range filter. Click a shape for its full ATTOM profile. Street level lazy-loads and works best when the
  file is served (it may not load via a double-clicked file). Basemap needs internet.</p>
</div>
<script id="tracts-data" type="application/json">__TRACTS__</script>
<script id="nbm-data" type="application/json">__NB_M__</script>
<script id="nbn-data" type="application/json">__NB_N__</script>
<script id="nbb-data" type="application/json">__NB_B__</script>
<script>
const TRACTS=JSON.parse(document.getElementById('tracts-data').textContent);
const DATA={m:JSON.parse(document.getElementById('nbm-data').textContent),
            n:JSON.parse(document.getElementById('nbn-data').textContent),
            b:JSON.parse(document.getElementById('nbb-data').textContent)};
const LEVEL_COUNT={m:14,n:189,b:193,s:12925};
const ATTRS=__ATTRS__; const ATTR_BY={}; ATTRS.forEach(a=>ATTR_BY[a.key]=a);

const map=L.map('map',{preferCanvas:true,zoomControl:true}).setView([32.9,-117.1],10);
L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png',{
  attribution:'&copy; <a href="https://openstreetmap.org">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a> | Boundaries &amp; stats: ATTOM · Census TIGER 2023',
  subdomains:'abcd',maxZoom:19}).addTo(map);
map.createPane('tractPane').style.zIndex=410; map.createPane('nbPane').style.zIndex=420;

function fmtVal(v,fmt){ if(v==null||v!==v)return '—';
  if(fmt==='usd')return '$'+Math.round(v).toLocaleString();
  if(fmt==='pct')return v.toFixed(1)+'%'; if(fmt==='int')return Math.round(v).toLocaleString();
  if(fmt==='f1')return v.toFixed(1); if(fmt==='f2')return v.toFixed(2); return ''+v; }
const VIR=[[68,1,84],[65,68,135],[42,120,142],[34,168,132],[122,209,81],[253,231,37]];
function ramp(t){t=Math.max(0,Math.min(1,t));const s=t*(VIR.length-1),i=Math.min(VIR.length-2,Math.floor(s)),f=s-i;
  const a=VIR[i],b=VIR[i+1];return `rgb(${Math.round(a[0]+(b[0]-a[0])*f)},${Math.round(a[1]+(b[1]-a[1])*f)},${Math.round(a[2]+(b[2]-a[2])*f)})`;}
function pctile(arr,p){const s=[...arr].sort((x,y)=>x-y);const i=(s.length-1)*p,lo=Math.floor(i),hi=Math.ceil(i);return s[lo]+(s[hi]-s[lo])*(i-lo);}

// ---- census tracts ----
let selTract=null;
const tractStyle={pane:'tractPane',color:'#2563eb',weight:0.6,fillColor:'#2563eb',fillOpacity:0.03};
const tractHi={color:'#1d4ed8',weight:3,fillColor:'#3b82f6',fillOpacity:0.35};
const tractLayer=L.geoJSON(TRACTS,{pane:'tractPane',style:()=>Object.assign({},tractStyle),
  onEachFeature:(f,l)=>{const p=f.properties;l._tract=String(p.tract);l._geoid=String(p.geoid);
    l.bindTooltip('Tract '+p.tract,{sticky:true});
    l.bindPopup('<b>Census Tract '+p.tract+'</b><br>GEOID: '+p.geoid+'<br>'+p.area_sqmi+' sq mi');
    l.on('mouseover',()=>{if(l!==selTract)l.setStyle({weight:2,color:'#1d4ed8',fillOpacity:0.1});});
    l.on('mouseout',()=>{if(l!==selTract)tractLayer.resetStyle(l);});}});

// ---- neighborhoods (swappable level) ----
let activeNb=null,curLevel='n',curAttr=null,dom=[0,1],selNb=null;
const flatNb={pane:'nbPane',color:'#ea580c',weight:1.0,fillColor:'#f97316',fillOpacity:0.14};
function passRange(v){if(!curAttr)return true; if(v==null||v!==v)return false;
  const lo=parseFloat(rMin.value),hi=parseFloat(rMax.value);
  if(!isNaN(lo)&&v<lo)return false; if(!isNaN(hi)&&v>hi)return false; return true;}
function styleOne(l){
  if(l===selNb){l.setStyle({color:'#111827',weight:3.4,stroke:true,fill:true});return;}
  if(!curAttr){l.setStyle(flatNb);return;}
  const v=l.feature.properties[curAttr];
  if(!passRange(v)){l.setStyle({stroke:false,fill:false});return;}
  if(v==null||v!==v){l.setStyle({pane:'nbPane',stroke:true,fill:true,color:'#9ca3af',weight:0.5,fillColor:'#d1d5db',fillOpacity:0.4});return;}
  const t=(v-dom[0])/((dom[1]-dom[0])||1);
  l.setStyle({pane:'nbPane',stroke:true,fill:true,color:'#334155',weight:0.5,fillColor:ramp(t),fillOpacity:0.75});
}
function restyleNb(){ if(!activeNb)return; let shown=0;
  activeNb.eachLayer(l=>{const v=l.feature.properties[curAttr]; if(curAttr?passRange(v):true)shown++; styleOne(l);});
  shownCount.textContent=curAttr?(shown+' of '+LEVEL_COUNT[curLevel].toLocaleString()+' shown'):(LEVEL_COUNT[curLevel].toLocaleString()+' areas');
}
function popupHtml(p){let h='<b>'+p.name+'</b>'+(p.city&&p.city!==p.name?'<br><span style="color:#6b7280">'+p.city+'</span>':'')+'<table class="poptbl">';
  ATTRS.forEach(a=>{h+='<tr><td>'+a.label+'</td><td class="v">'+fmtVal(p[a.key],a.fmt)+'</td></tr>';}); return h+'</table>';}
function buildNbLayer(fc){return L.geoJSON(fc,{pane:'nbPane',style:()=>Object.assign({},flatNb),
  onEachFeature:(f,l)=>{l._name=f.properties.name;
    l.bindTooltip(f.properties.name,{sticky:true}); l.bindPopup(popupHtml(f.properties),{maxWidth:280});
    l.on('mouseover',()=>{if(l===selNb)return; l.setStyle({weight:(l.options.weight||1)+1.4});});
    l.on('mouseout',()=>{if(l===selNb)return; styleOne(l);});}});}

function applyDomain(){ const a=ATTR_BY[curAttr]; if(!a){legend.style.display='none';rangeWrap.style.display='none';return;}
  const vals=DATA[curLevel].features.map(f=>f.properties[curAttr]).filter(v=>v!=null&&v===v);
  if(!vals.length){legend.style.display='none';rangeWrap.style.display='none';return;}
  dom=[pctile(vals,0.05),pctile(vals,0.95)];
  legend.style.display='block'; rangeWrap.style.display='block';
  legMin.textContent=fmtVal(dom[0],a.fmt); legMid.textContent=fmtVal((dom[0]+dom[1])/2,a.fmt); legMax.textContent=fmtVal(dom[1],a.fmt);
  rMin.value=Math.floor(Math.min(...vals)); rMax.value=Math.ceil(Math.max(...vals));
}
function populateFind(fc){ nbSelect.innerHTML='<option value="">All…</option>';
  if(fc.features.length>600){ findWrap.style.display='none'; return; }
  findWrap.style.display='';
  [...new Set(fc.features.map(f=>f.properties.name))].sort((a,b)=>(''+a).localeCompare(''+b))
    .forEach(n=>{const o=document.createElement('option');o.value=n;o.textContent=n;nbSelect.appendChild(o);});
}
function mountLevel(fc){ if(activeNb)map.removeLayer(activeNb); selNb=null;
  activeNb=buildNbLayer(fc); if(chkNb.checked)activeNb.addTo(map);
  nbCount.textContent=LEVEL_COUNT[curLevel].toLocaleString();
  populateFind(fc); if(curAttr)applyDomain(); restyleNb();
}
function setLevel(lvl){ curLevel=lvl;
  if(DATA[lvl]){ mountLevel(DATA[lvl]); }
  else { shownCount.textContent='loading street level…'; levelSelect.disabled=true;
    fetch('gis/sd_attom_nbhd_'+lvl+'.geojson').then(r=>{if(!r.ok)throw 0;return r.json();})
      .then(fc=>{DATA[lvl]=fc; levelSelect.disabled=false; mountLevel(fc);})
      .catch(()=>{ levelSelect.disabled=false; curLevel='n'; levelSelect.value='n';
        shownCount.textContent='Street level needs the map served (see hint).'; mountLevel(DATA['n']); });
  }
}

// ---- color-by ----
const colorBy=document.getElementById('colorBy'),legend=document.getElementById('legend'),
  rangeWrap=document.getElementById('rangeWrap'),rMin=document.getElementById('rMin'),rMax=document.getElementById('rMax'),
  shownCount=document.getElementById('shownCount'),legMin=document.getElementById('legMin'),legMid=document.getElementById('legMid'),
  legMax=document.getElementById('legMax'),nbCount=document.getElementById('nbCount'),findWrap=document.getElementById('findWrap');
ATTRS.forEach(a=>{const o=document.createElement('option');o.value=a.key;o.textContent=a.label;colorBy.appendChild(o);});
function setAttr(key){curAttr=key||null; if(selNb)clearNb();
  if(!curAttr){legend.style.display='none';rangeWrap.style.display='none';restyleNb();return;}
  applyDomain(); if(!map.hasLayer(activeNb)){activeNb.addTo(map);chkNb.checked=true;} restyleNb();}
colorBy.onchange=e=>setAttr(e.target.value);
let rtTimer=null; function restyleDebounced(){clearTimeout(rtTimer);rtTimer=setTimeout(restyleNb,110);}
rMin.oninput=restyleDebounced; rMax.oninput=restyleDebounced;
levelSelect.onchange=e=>setLevel(e.target.value);

// ---- find ----
const nbSelect=document.getElementById('nbSelect');
TRACTS.features.map(f=>f.properties.tract).sort((a,b)=>parseFloat(a)-parseFloat(b))
  .forEach(t=>{const o=document.createElement('option');o.value=t;document.getElementById('tractList').appendChild(o);});
function clearNb(){const p=selNb;selNb=null;if(p)styleOne(p);}
function selectNeighborhood(name){clearNb(); if(!name){map.fitBounds(nbBounds());return;}
  if(!map.hasLayer(activeNb)){activeNb.addTo(map);chkNb.checked=true;}
  activeNb.eachLayer(l=>{if(l._name===name){selNb=l;styleOne(l);l.bringToFront();map.fitBounds(l.getBounds().pad(0.15));l.openPopup();}});}
nbSelect.onchange=e=>selectNeighborhood(e.target.value);
function nbBounds(){return activeNb.getBounds();}
function clearTract(){if(selTract){tractLayer.resetStyle(selTract);selTract=null;}}
function selectTract(val){clearTract(); val=(val||'').trim(); if(!val)return;
  if(!map.hasLayer(tractLayer)){tractLayer.addTo(map);chkTract.checked=true;}
  let done=false; tractLayer.eachLayer(l=>{if(!done&&(l._tract===val||l._geoid===val)){done=true;selTract=l;
    l.setStyle(tractHi);l.bringToFront();map.fitBounds(l.getBounds().pad(0.25));l.openPopup();}});}
const tractInput=document.getElementById('tractInput');
tractInput.onchange=e=>selectTract(e.target.value);
tractInput.addEventListener('keydown',e=>{if(e.key==='Enter')selectTract(e.target.value);});

// ---- toggles / reset ----
const chkNb=document.getElementById('chkNb'),chkTract=document.getElementById('chkTract');
chkNb.onchange=()=>{if(chkNb.checked){activeNb.addTo(map);restyleNb();}else map.removeLayer(activeNb);};
chkTract.onchange=()=>chkTract.checked?tractLayer.addTo(map):map.removeLayer(tractLayer);
document.getElementById('resetBtn').onclick=()=>{clearNb();clearTract();nbSelect.value='';tractInput.value='';
  colorBy.value='';setAttr(''); if(map.hasLayer(tractLayer)){map.removeLayer(tractLayer);chkTract.checked=false;}
  map.fitBounds(nbBounds());};

const panel=document.getElementById('panel');
L.DomEvent.disableClickPropagation(panel); L.DomEvent.disableScrollPropagation(panel);

// init
setLevel('n'); map.fitBounds(nbBounds());
</script></body></html>
"""
HTML=(HTML.replace('__TRACTS__',tracts).replace('__NB_M__',nb_m).replace('__NB_N__',nb_n).replace('__NB_B__',nb_b)
      .replace('__ATTRS__',attrs_js).replace('__NTRACT__',str(n_tracts)))
OUT.write_text(HTML)
print('wrote',OUT,f'({OUT.stat().st_size/1024:.0f} KB) — tracts {n_tracts}; levels m/n/b embedded, s lazy; {len(ATTRS)} attrs')
