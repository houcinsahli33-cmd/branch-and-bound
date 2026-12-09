'use strict';
(()=>{
 const help=document.getElementById('bb-help-dialog'), contact=document.getElementById('bb-contact-dialog');
 if(!help||!contact)return;
 const form=document.getElementById('bb-contact-form'), category=document.getElementById('bbc-category'), status=document.getElementById('bbc-status'), send=document.getElementById('bbc-send'), file=document.getElementById('bbc-file'), info=document.getElementById('bbc-file-info');
 const fr=document.documentElement.lang==='fr', t=(a,b)=>fr?a:b;
 let opener=null, busy=false, switching=false;
 const quick=document.getElementById('bbc-quick-message'), counter=document.getElementById('bbc-quick-count'), mainMessage=document.getElementById('bbc-message'), subject=document.getElementById('bbc-subject');
 const fileName=document.getElementById('bbc-file-name');
 const updateFile=()=>{fileName.textContent=file.files[0]?.name||t('Aucun fichier sélectionné','No file selected');};
 file.addEventListener('change',updateFile);
 quick.addEventListener('input',()=>{counter.textContent=quick.value.length+' / 1000';});
 const close=(d)=>{if(!busy&&d.open)d.close();};
 function open(d){if(!d.open)d.showModal();}
 function showContact(value){if(value)category.value=value; open(contact);}
 document.querySelectorAll('[data-bbc-open]').forEach(a=>a.addEventListener('click',e=>{if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;e.preventDefault();opener=a; if(a.dataset.bbcOpen==='help')open(help);else showContact();}));
 [help,contact].forEach(d=>{
 d.querySelectorAll('[data-bbc-close]').forEach(b=>b.addEventListener('click',()=>close(d)));
 d.addEventListener('cancel',e=>{if(busy)e.preventDefault();});
 d.addEventListener('click',e=>{if(e.target===d){const r=d.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)close(d);}});
 d.addEventListener('close',()=>{if(!switching&&!help.open&&!contact.open&&opener)opener.focus({preventScroll:true});});
 });
 function forward(reason){
   switching=true;
   if(quick.value.trim())mainMessage.value=quick.value;
   if(!subject.value.trim())subject.value=reason==='issue'?t('Signalement d’un problème','Issue report'):t('Demande d’aide','Help request');
   help.close();showContact(reason);switching=false;
 }
 document.getElementById('bb-help-form').addEventListener('submit',e=>{e.preventDefault();if(quick.reportValidity())forward('technical');});
 document.getElementById('bb-help-report').addEventListener('click',()=>forward('issue'));
 function message(text,error){status.hidden=false;status.dataset.error=String(error);status.textContent=text;}
 form.addEventListener('submit',async e=>{
 e.preventDefault();if(busy||!form.reportValidity())return;
 if(file.files[0]?.size>524288){message(t('Le fichier dépasse 512 Kio.','The file exceeds 512 KiB.'),true);return;}
 busy=true;send.disabled=true;status.hidden=true;
 try{const data=new FormData(form);data.set('lang',fr?'fr':'en');const res=await fetch(form.action,{method:'POST',body:data,headers:{'X-BB-Contact':'1'},credentials:'same-origin'});const result=await res.json();if(!res.ok||!result.ok){message(result.message||t('Impossible d’enregistrer le message.','Unable to save the message.'),true);return;}form.reset();updateFile();quick.value='';counter.textContent='0 / 1000';message(t('Message enregistré. Référence : ','Message saved. Reference: ')+result.reference,false);}
 catch(_){message(t('Connexion au serveur impossible. Votre message n’a pas été confirmé.','Unable to reach the server. Your message has not been confirmed.'),true);}
 finally{busy=false;send.disabled=false;}
 });
})();
