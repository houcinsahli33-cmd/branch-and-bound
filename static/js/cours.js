(() => {
 const dialog=document.getElementById('deep-dialog'), opener=document.getElementById('deep-open');
 if(!dialog||!opener) return;
 const grid=document.querySelector('.learn-grid'), fr=document.documentElement.lang==='fr', chapter=Number(grid?.dataset.chapter||1), key='bb-course-progress-v1';
 let origin=opener;const scroll=dialog.querySelector('.deep-scroll');
 const completed=()=>{try{const a=JSON.parse(localStorage.getItem(key)||'[]');return new Set(Array.isArray(a)?a.filter(x=>Number.isInteger(x)&&x>=1&&x<=9):[]);}catch{return new Set();}};
 let seen=completed();
 const refresh=()=>{const percent=Math.round(seen.size/9*100);const p=document.getElementById('course-percent');if(p)p.textContent=percent+' %';const f=document.getElementById('course-progress-fill');if(f)f.style.width=percent+'%';document.querySelector('.learn-progress-track')?.setAttribute('aria-valuenow',String(percent));document.querySelectorAll('[data-chapter-link]').forEach(a=>{const done=seen.has(Number(a.dataset.chapterLink)),active=a.classList.contains('selected'),status=a.querySelector('.learn-status');status.textContent=active?'▶':done?'✓':'';status.classList.toggle('done',done&&!active);a.setAttribute('aria-label',a.title+(done?(fr?' — terminé':' — completed'):''));});const mark=document.getElementById('course-mark');if(mark){mark.textContent=seen.has(chapter)?(fr?'✓ Chapitre terminé · Annuler':'✓ Completed · Undo'):(fr?'Marquer comme terminé':'Mark as complete');mark.setAttribute('aria-pressed',String(seen.has(chapter)));}};
 refresh();window.addEventListener('storage',()=>{seen=completed();refresh();});document.getElementById('course-mark')?.addEventListener('click',()=>{if(seen.has(chapter))seen.delete(chapter);else seen.add(chapter);try{localStorage.setItem(key,JSON.stringify([...seen]));}catch{}refresh();});
 function tab(id){dialog.querySelectorAll('[data-deep-tab]').forEach(b=>b.setAttribute('aria-selected',String(b.dataset.deepTab===id)));dialog.querySelectorAll('.deep-pane').forEach(p=>p.hidden=p.id!=='deep-pane-'+id);scroll.scrollTop=0;}
 let step=0;const stepButtons=[...dialog.querySelectorAll('[data-solution-step]')];
 const maxStep=Math.max(0,...stepButtons.map(b=>Number(b.dataset.solutionStep)));
 function selectStep(n){step=Math.max(0,Math.min(maxStep,n));stepButtons.forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.solutionStep)===step)));dialog.querySelectorAll('[data-step-panel]').forEach(p=>p.hidden=Number(p.dataset.stepPanel)!==step);dialog.querySelectorAll('[data-step-prev]').forEach(b=>b.disabled=step===0);dialog.querySelectorAll('[data-step-next]').forEach(b=>b.disabled=step===maxStep);}
 selectStep(0);stepButtons.forEach(b=>b.addEventListener('click',()=>selectStep(Number(b.dataset.solutionStep))));dialog.querySelectorAll('[data-step-prev]').forEach(b=>b.addEventListener('click',()=>selectStep(step-1)));dialog.querySelectorAll('[data-step-next]').forEach(b=>b.addEventListener('click',()=>selectStep(step+1)));
 dialog.querySelectorAll('[data-deep-tab],[data-deep-switch]').forEach(b=>b.addEventListener('click',()=>tab(b.dataset.deepTab||b.dataset.deepSwitch)));
 function jump(id){const el=id&&document.getElementById(id);if(el&&dialog.contains(el)){const theory=el.closest('details.deep-theory');if(theory)theory.open=true;const pane=el.closest('.deep-pane');if(pane&&pane.hidden)tab(pane.id.replace('deep-pane-',''));scroll.scrollTop=el.getBoundingClientRect().top-scroll.getBoundingClientRect().top+scroll.scrollTop-12;}}
 function open(button){origin=button;dialog.showModal();document.body.classList.add('deep-modal-open');tab('content');selectStep(0);dialog.querySelectorAll('details').forEach(d=>d.open=false);dialog.querySelector('.deep-x').focus({preventScroll:true});jump(button.dataset.openCourse);}
 document.querySelectorAll('[data-open-course]').forEach(b=>b.addEventListener('click',()=>open(b)));
 if(!opener.hasAttribute('data-open-course'))opener.addEventListener('click',()=>open(opener));
 document.querySelector('[data-outline]')?.addEventListener('click',()=>{const el=document.getElementById('course-outline');el.focus({preventScroll:true});el.scrollIntoView({block:'nearest'});});
 dialog.querySelectorAll('[data-close-deep]').forEach(b=>b.addEventListener('click',()=>dialog.close()));
 dialog.addEventListener('close',()=>{document.body.classList.remove('deep-modal-open');origin.focus({preventScroll:true});});
 dialog.addEventListener('click',e=>{if(e.target===dialog){const r=dialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dialog.close();}});
 dialog.querySelectorAll('[data-deep-jump]').forEach(b=>b.addEventListener('click',()=>jump(b.dataset.deepJump)));
 dialog.querySelectorAll('.deep-index a').forEach(a=>a.addEventListener('click',e=>{e.preventDefault();jump(a.getAttribute('href').slice(1));}));
})();
