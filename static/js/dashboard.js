'use strict';
(()=>{
 const fr=document.body.dataset.lang==='fr', t=(a,b)=>fr?a:b;
 const $=s=>document.querySelector(s);
 const read=(key)=>{try{const data=JSON.parse(localStorage.getItem(key)||'[]');return Array.isArray(data)?data:[];}catch(_){return [];}};
 const total=20; // V18 exercise bank
 function refresh(){
   const history=read('bb-history-v1').filter(v=>v&&v.d&&Array.isArray(v.d.C));
   const solved=history.filter(v=>typeof v.z==='number'&&Number.isFinite(v.z)).length;
   const completed=new Set(read('bb-exercises-v7').filter(x=>Number.isInteger(x)&&x>=1&&x<=total)).size;
   const progress=Math.round(100*completed/total);
   if ($('#stat-solved')) {
   $('#stat-solved').textContent=solved;
   $('#stat-completed').textContent=completed;
   $('#stat-total').textContent=total;
   $('#stat-progress').textContent=progress+' %';
   $('#progress-fill').style.width=progress+'%';
   $('.progress-track').setAttribute('aria-valuenow',String(progress));
   }
   if ($('#activity-dot')) $('#activity-dot').hidden=!history.length;
   if ($('#recent-activity')) $('#recent-activity').textContent=history.length?t('Dernière résolution : ','Last computation: ')+String(history[0].date||'—'):t('Aucune activité enregistrée.','No recorded activity.');
 }
 refresh();window.addEventListener('storage',refresh);window.addEventListener('pageshow',refresh);
 const menus=[...document.querySelectorAll('.dash-controls details')];
 menus.forEach(m=>m.addEventListener('toggle',()=>{if(m.open)menus.filter(n=>n!==m).forEach(n=>n.open=false);}));
 document.addEventListener('click',e=>menus.forEach(m=>{if(!m.contains(e.target))m.open=false;}));
 const toggle=$('.mobile-toggle'),nav=$('#dash-navigation');
 if(!toggle||!nav)return;
 const mobile=(open)=>{nav.classList.toggle('open',open);toggle.setAttribute('aria-expanded',String(open));};
 toggle.addEventListener('click',()=>mobile(!nav.classList.contains('open')));
 nav.addEventListener('click',e=>{if(e.target.closest('a'))mobile(false);});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'){menus.forEach(m=>{if(m.open){m.open=false;m.querySelector('summary').focus();}});if(nav.classList.contains('open')){mobile(false);toggle.focus();}}});
 document.addEventListener('click',e=>{if(nav.classList.contains('open')&&!nav.contains(e.target)&&!toggle.contains(e.target))mobile(false);});
})();
