window.ORBITNexus=function({map,markers,labelsNX,L,legend,t,esc,fmt,label}){
 const trend=document.createElement('div');trend.className='nx-recent';
 const chart=document.getElementById('chart');chart.before(trend);
 const uf=new Intl.DateTimeFormat(t('de-CH','en-GB'),{day:'numeric',month:'short',timeZone:'UTC'}),num=new Intl.NumberFormat(t('de-CH','en-GB'),{maximumFractionDigits:1});
 let points=[],field,unit,drawOne,job;
 function declutter(){
   if(!map.hasLayer(labelsNX))return;
   const occupied=[];markers.eachLayer(m=>{const p=map.latLngToLayerPoint(m.getLatLng()),r=m.options.icon?22:(m.getRadius()||9)+2;occupied.push([p.x-r,p.x+r,p.y-r,p.y+r])});
   labelsNX.eachLayer(tag=>{
    const el=tag.getElement();if(!el)return;
    const p=map.latLngToLayerPoint(tag.getLatLng()),h=el.offsetHeight/2+3,w=el.offsetWidth/2+5;
    const box=[p.x-w,p.x+w,p.y-h,p.y+h],clear=!occupied.some(r=>r[0]<box[1]&&r[1]>box[0]&&r[2]<box[3]&&r[3]>box[2]);
    el.style.visibility=clear?'visible':'hidden';if(clear)occupied.push(box)
   })
 }
 let labelJob;
 function scheduleLabels(){cancelAnimationFrame(labelJob);labelJob=requestAnimationFrame(declutter)}
 map.on('layeradd',e=>{if(e.layer===labelsNX)scheduleLabels()});
 function paint(){scheduleLabels();
  markers.clearLayers();if(!points.length)return;
  const z=map.getZoom(),size=46,index=new Map(),groups=[];
  // An anchor stays at a real location. Neighbours in adjoining cells are checked too.
  for(const point of points){
   const pos=map.project([+point.row.lat,+point.row.lon],z),x=Math.floor(pos.x/size),y=Math.floor(pos.y/size);
   let nearest=null,dist=size;
   for(let i=x-1;i<=x+1;i++)for(let j=y-1;j<=y+1;j++)for(const c of index.get(i+':'+j)||[]){
    const d=c.pos.distanceTo(pos);if(d<dist){dist=d;nearest=c}
   }
   if(nearest){nearest.items.push(point);nearest.sum+=point.total}
   else{const c={pos,items:[point],sum:point.total},key=x+':'+y;groups.push(c);if(!index.has(key))index.set(key,[]);index.get(key).push(c)}
  }

  for(const c of groups){
   const {row}=c.items[0],ll=[+row.lat,+row.lon];
   if(c.items.length===1){drawOne(c.items[0]);continue}
   const count=c.items.length,caption=fmt(count)+t(' Gebiete',' areas')+' · '+fmt(c.sum)+' '+unit;
   const rad=count>=100?42:count>=10?38:34;
   const marker=L.marker(ll,{keyboard:true,alt:caption,icon:L.divIcon({className:'nx-bundle',iconSize:[rad,rad],html:'<span>'+count+'</span>'})}).addTo(markers);
   marker.getElement().setAttribute('aria-label',caption);
   marker.bindTooltip(()=>esc(caption),{direction:'top',opacity:1,offset:[0,-14]});
   marker.bindPopup(()=>{
    const wrap=document.createElement('div'),zoom=document.createElement('button');
    wrap.className='nx-pop';const title=document.createElement('strong');title.textContent=caption;wrap.append(title);
    const box=L.latLngBounds(c.items.map(({row:r})=>[+r.lat,+r.lon]));
    if(z<map.getMaxZoom()&&!box.getNorthEast().equals(box.getSouthWest())){
      zoom.textContent=t('Gebiete vergrössern','Zoom to areas')+' ↗';
      zoom.onclick=()=>{map.closePopup();map.fitBounds(box,{maxZoom:Math.min(map.getMaxZoom(),z+4),padding:[24,24],animate:false})};wrap.append(zoom)
    }
    let first=0;
    function more(){
     const list=document.createDocumentFragment();
     for(const {row:r,total,rows} of c.items.slice(first,first+20)){
       const el=document.createElement('details');
       el.innerHTML='<summary>'+esc(r.admin1||label(r.country))+' · '+fmt(total)+'</summary><b>'+esc(label(r.country))+'</b>'+rows.map(a=>'<div>'+esc(label(a.event_type))+' · '+fmt(a[field])+'</div>').join('');
       list.append(el)
     }
     first+=20;wrap.append(list);
     if(first<count){const next=document.createElement('button');next.textContent=t('Weitere Gebiete','More areas');next.onclick=()=>{next.remove();more()};wrap.append(next)}
    }
    more();return wrap
   },{maxWidth:242,maxHeight:246})
  }
 }
 map.on('zoomend',()=>{cancelAnimationFrame(job);job=requestAnimationFrame(paint)});
 function group(items,key,name,one){
  points=items;field=key;unit=name;drawOne=one;
  if(items.length){const help=document.createElement('span');help.className='nx-explain';help.textContent=t('Zahl im Kreis = Anzahl Gebiete. Anklicken für Details und Zoom.','Numbers show grouped areas. Select one for details and zoom.');legend.prepend(help)}
  cancelAnimationFrame(job);paint()
 }
 function compare(series,metric){
  const tail=series.slice(-8),heading=t('Vier Wochen im Vergleich','Four-week comparison')+' · '+(metric==='reported_events'?t('Ereignisse','Events'):t('Todesfälle','Fatalities'));
  const day=86400000;
  const valid=tail.length===8&&tail.every((d,i)=>Number.isFinite(d[metric])&&d[metric]>=0&&Number.isFinite(Date.parse(d.week))&&(!i||Date.parse(d.week)-Date.parse(tail[i-1].week)===7*day));
  trend.innerHTML='<b>'+heading+'</b>';
  if(!valid){trend.append(document.createElement('br'),t('Für den Vergleich fehlen acht lückenlose Wochen.','Eight consecutive weeks of data are required.'));return}
  const a=tail.slice(0,4),b=tail.slice(4),sum=arr=>arr.reduce((s,r)=>s+r[metric],0),v=sum(a),w=sum(b),diff=w-v;
  const tag=diff>0?'↑ ':diff<0?'↓ ':'→ ',delta=v===0?(diff>0?'+'+fmt(diff):'0'):num.format(Math.abs(100*diff/v))+' %';
  const max=Math.max(1,...tail.map(r=>r[metric])),span=r=>uf.format(Date.parse(r[0].week))+' – '+uf.format(Date.parse(r[3].week)+day*6);
  trend.innerHTML+='<div class="nx-slope"><strong style="color:'+(diff>0?'#ffc898':'#a1efdf')+'">'+tag+delta+'</strong><div class="nx-spark">'+tail.map((r,i)=>'<i style="height:'+100*r[metric]/max+'%;background:'+(i<4?'#81a9ce':'#94f0db')+'" title="'+esc(r.week)+' · '+fmt(r[metric])+'"></i>').join('')+'</div></div><div class="nx-dates"><span>'+span(a)+'<b>'+fmt(v)+'</b></span><span>'+span(b)+'<b>'+fmt(w)+'</b></span></div><small>'+t('Erfasste Wochen der Auswahl. Änderungen können auch an der Berichterstattung liegen.','Weeks in this selection. Reporting changes may also affect the trend.')+'</small>'
 }
 return {group,compare}
};