(()=>{
const language = document.querySelector('.language');
if (language) {
 document.addEventListener('click', e => { if (!language.contains(e.target)) language.open = false; });
 document.addEventListener('keydown', e => { if(e.key === 'Escape' && language.open) { language.open=false; language.querySelector('summary').focus(); } });
}

})();
