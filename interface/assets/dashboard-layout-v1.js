/* Measure actual rendered heights, including browser zoom and source updates. */
(() => {
  const story=document.querySelector('.ss-project-story');
  const details=story?.querySelector('.ss-project-details');
  const more=story?.querySelector('details');
  const source=document.getElementById('sourceBar');
  const sync=()=>{
    if(details && more?.open) document.documentElement.style.setProperty('--context-room',`${Math.max(100,innerHeight-details.getBoundingClientRect().top-16)}px`);
    if(source) document.documentElement.style.setProperty('--source-room',`${Math.ceil(source.getBoundingClientRect().height)+12}px`);
  };
  const observer=new ResizeObserver(sync);
  if(source)observer.observe(source);
  if(story)observer.observe(story);
  more?.addEventListener('toggle',sync);
  addEventListener('resize',sync);
  document.addEventListener('keydown',event=>{if(event.key==='Escape' && more?.open){more.open=false;more.querySelector('summary').focus();}});
  sync();
})();
