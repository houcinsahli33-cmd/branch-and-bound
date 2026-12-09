'use strict';
(()=>{
 const fr=document.documentElement.lang==='fr';
 document.addEventListener('click',e=>{
  const button=e.target.closest('[data-study-check],[data-study-reset]');if(!button)return;
  const box=button.closest('[data-study-quiz]');if(!box)return;
  const questions=[...box.querySelectorAll('[data-answer]')];let score=0,answered=0;
  const reset=button.hasAttribute('data-study-reset');
  questions.forEach(q=>{
   const choice=q.querySelector('input:checked'),feedback=q.querySelector('[data-study-feedback]');
   if(reset){q.querySelectorAll('input').forEach(i=>i.checked=false);delete q.dataset.state;feedback.hidden=true;return;}
   if(!choice){delete q.dataset.state;feedback.hidden=true;return;}
   answered++;const correct=choice.value===q.dataset.answer;if(correct)score++;
   q.dataset.state=correct?'correct':'wrong';feedback.hidden=false;
   const original=feedback.dataset.original??feedback.textContent;feedback.dataset.original=original;
   feedback.textContent=(correct?(fr?'Correct. ':'Correct. '):(fr?'À revoir. ':'Review. '))+original;
  });
  box.querySelector('[data-study-score]').textContent=reset?`0 / ${questions.length}`:`${score} / ${questions.length} · ${answered}/${questions.length} ${fr?'répondues':'answered'}`;
 });
 document.addEventListener('change',e=>{
  const q=e.target.closest('[data-answer]');if(q){delete q.dataset.state;q.querySelector('[data-study-feedback]').hidden=true;}
  const checks=e.target.closest('.bb-study-checks');if(checks){const inputs=[...checks.querySelectorAll('input')];checks.parentElement.querySelector('[data-guide-progress]').textContent=`${inputs.filter(x=>x.checked).length} / ${inputs.length}`;}
 });
})();
