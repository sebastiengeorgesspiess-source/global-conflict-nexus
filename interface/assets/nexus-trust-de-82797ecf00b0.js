(()=>{
  const key=document.body.dataset.observatory;
  if(!key)return;
  const configs={
    osint:{page:'01 · Live hazards',evidence:'Near-real-time observations',coverage:'Global',source:'NASA EONET · USGS · FIRMS',citation:'Sebastien Spiess. OSINT Global Command & Disaster Monitor. Live web observatory.',status:'/monitor/api/anomalies?continent=Global',data:'/monitor/api/anomalies?continent=Global'},
    nexus:{page:'02 · Konfliktdaten',evidence:'Zusammengefasste Meldungen',coverage:'Je nach Abfrage ab 2019',source:'ACLED',citation:'Sebastien Spiess. Global Conflict Nexus. Version 2.1.0. Auswertung von ACLED-Daten.',status:'/nexus/api/status',data:'/nexus/api/export.csv',methods:'/nexus/methods/?read=de'},
    futures:{page:'03 · Human futures',evidence:'Observed + scenario-conditioned',coverage:'1950–2100',source:'UN · CMIP6 · WDI',citation:'Sebastien Spiess. Humanity Futures Observatory. Evidence and scenario dashboard.',status:'/hfo/api/health',data:'/hfo/api/export/hfo-evidence.json'},
    climate:{page:'04 · Physical climate',evidence:'Observed + scenario-conditioned',coverage:'Global · 1880–2100',source:'NASA · NOAA · NSIDC · CMIP6',citation:'Sebastien Spiess. Climate Extremes & Earth System Observatory. Physical climate evidence view.',status:'/climate/api/health',data:'/climate/api/export.json'},
    health:{page:'05 · Health security',evidence:'Official reported observations',coverage:'Global · latest available',source:'WHO DON · World Bank',citation:'Sebastien Spiess. Global Pathogen & Health Security Observatory. Official outbreak and health-system evidence view.',status:'/health/api/health',data:'/health/api/export.json'},
    machine:{page:'06 · Internet infrastructure',evidence:'Reported + measured infrastructure',coverage:'Global · source dependent',source:'RIPE Atlas · RIPE RIS · public registries',citation:'Sebastien Spiess. Fragile Internet Earth. Infrastructure and routing evidence observatory.',status:'/internet/api/health',data:'/internet/api/export.json'}
  };
  const c=configs[key];if(!c)return;
  const identity=document.querySelector('.ss-id span');if(identity)identity.textContent='Unabhängige Datenprojekte';
  const pagecode=document.querySelector('.ss-pagecode');if(pagecode)pagecode.textContent=c.page;
  const selectors='.kpi,.metric,.fact,.quality-grid,.amr-grid,.stat,.value';
  const pending=[...new Set([...document.querySelectorAll(selectors)].flatMap(root=>[root,...root.querySelectorAll('*')]))].filter(el=>el.children.length===0&&el.textContent.trim()==='—');
  pending.forEach(el=>{el.textContent='Wird geladen …';el.classList.add('ss-data-pending')});
  const settle=(label,klass)=>pending.filter(el=>el.textContent.trim()==='Wird geladen …').forEach(el=>{el.textContent=label;el.classList.remove('ss-data-pending');el.classList.add(klass)});
  const bar=document.createElement('div');bar.className='ss-trustbar';bar.setAttribute('aria-label','Datenquellen und Stand');
  bar.innerHTML=`<span class="ss-live">● <b id="ssSourceState">Quelle wird geprüft</b></span><span>Grundlage <b>${c.evidence}</b></span><span>Zeitraum <b>${c.coverage}</b></span><span>Quelle <b>${c.source}</b></span><span id="ssUpdated">Letzter Abruf <b>wird geprüft …</b></span><span class="ss-trust-actions"><button type="button" id="ssCopyView">Link kopieren</button><button type="button" id="ssCopyCitation">Quellenangabe kopieren</button><a href="${c.data}">Daten herunterladen</a><a href="${c.methods||'/about/'}">Methodik</a></span>`;
  const ribbon=document.querySelector('.ss-ribbon');ribbon?.insertAdjacentElement('afterend',bar);
  window.dispatchEvent(new Event('observatory:trust-ready'));
  const flash=(el,label)=>{const old=el.textContent;el.textContent=label;setTimeout(()=>el.textContent=old,1400)};
  document.getElementById('ssCopyView').addEventListener('click',async e=>{try{await navigator.clipboard.writeText(location.href);flash(e.currentTarget,'Kopiert')}catch{flash(e.currentTarget,'Kopieren fehlgeschlagen')}});
  document.getElementById('ssCopyCitation').addEventListener('click',async e=>{try{await navigator.clipboard.writeText(`${c.citation} ${location.href} (abgerufen am ${new Date().toISOString().slice(0,10)}).`);flash(e.currentTarget,'Kopiert')}catch{flash(e.currentTarget,'Kopieren fehlgeschlagen')}});
  const updated=document.getElementById('ssUpdated'),state=document.getElementById('ssSourceState');
  fetch(`${c.status}${c.status.includes('?')?'&':'?'}_=${Date.now()}`,{cache:'no-store'}).then(r=>{if(!r.ok)throw Error(r.status);return r.json()}).then(d=>{state.textContent='Quelle erreichbar';const raw=d.last_update||d.updated_at||d.database_updated||d.timestamp;updated.innerHTML=raw?`Letzter Abruf <b>${new Date(typeof raw==='number'?raw*1000:raw).toISOString().replace('T',' ').slice(0,16)} UTC</b>`:'Status <b>Abruf geprüft</b>';setTimeout(()=>settle('Keine Angabe','ss-data-unavailable'),5000)}).catch(()=>{state.textContent='Quelle nicht erreichbar';updated.innerHTML='Status <b>Abruf fehlgeschlagen</b>';settle('Quelle nicht erreichbar','ss-data-unavailable')});
})();
