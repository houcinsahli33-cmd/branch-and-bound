'use strict';
(function(root){
function parse(input){
    if(typeof input!=='string'||input.length>20000)throw Error('Invalid input length / Longueur invalide');
    const normalized=input.replace(/[₀₁₂₃₄₅₆₇₈₉]/g,c=>String('₀₁₂₃₄₅₆₇₈₉'.indexOf(c))).replace(/[−–]/g,'-').replace(/≤/g,'<=').replace(/≥/g,'>=').replace(/(\d)\s*[×*]\s*(?=x)/gi,'$1');
    let lines=normalized.split(/\r?\n/).map(x=>x.trim()).filter(Boolean);
    const obj=lines.shift()?.match(/^(MAX|MIN)\s*(?:Z\s*=)?\s*(.+)$/i);
    if(!obj)throw Error('Expected MAX Z = ... or MIN Z = ... / Objectif MAX ou MIN requis');
    const number='(?:\\d+(?:[.,]\\d*)?|[.,]\\d+)';
    let largest=0;
    function coefficients(s){
        s=s.replace(/\s/g,'').toLowerCase();
        if(!s)throw Error('Empty expression / Expression vide');
        let r={},offset=0,re=new RegExp('([+-]?)('+number+')?x([1-9]\\d*)','gy'),m;
        while(offset<s.length){
            re.lastIndex=offset;m=re.exec(s);
            if(!m||offset>0&&!m[1])throw Error('Invalid linear expression / Expression linéaire invalide');
            let j=Number(m[3]);if(j>50)throw Error('Maximum 50 variables');
            let value=(m[1]==='-'?-1:1)*(m[2]?Number(m[2].replace(',','.')):1);
            r[j]=(r[j]||0)+value;largest=Math.max(largest,j);offset=re.lastIndex;
        }
        return r;
    }
    let C=coefficients(obj[2]),A=[],b=[],signes=[],types=null;
    for(let line of lines){
        let tt=line.match(/^types\s*:\s*(.*)$/i);
        if(tt){if(types)throw Error('Duplicate types / Types répétés');types=tt[1].split(/[,;\s]+/).filter(Boolean).map(x=>x.toUpperCase());continue;}
        let match=line.match(new RegExp('^(.+?)(<=|>=|=)\\s*([+-]?'+number+')\\s*$'));
        if(!match)throw Error('Invalid constraint / Contrainte invalide: '+line);
        A.push(coefficients(match[1]));signes.push(match[2]);b.push(Number(match[3].replace(',','.')));
    }
    if(A.length<1||A.length>50)throw Error('1–50 constraints / contraintes');
    let n=types?types.length:largest;
    if(n<largest||n<1||n>50||types&&!types.every(t=>['I','B','C'].includes(t)))throw Error('Invalid variable domains / Types de variables invalides');
    let dense=v=>Array.from({length:n},(_,i)=>v[i+1]||0);
    return {C:dense(C),A:A.map(dense),b,signes,types:types||Array(n).fill('I'),sens:obj[1].toUpperCase()};
}
if(typeof module!=='undefined'&&module.exports)module.exports=parse;else root.parseBBModel=parse;
})(globalThis);
