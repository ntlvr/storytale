// ===================== ЛОГ ЗАБЕГА (v38, для отчётов PV) =====================
// Каждую неделю — короткая строка состояния (S.trace), каждое нажатие — решение (S.acts).
// Кнопка в «Журнале» собирает всё в текст: шапка, книги, помесячно за весь забег, последние 26 недель, решения, журнал.
const VER='v73';
const TR_MAX=3000,ACT_MAX=1500,ACT_SKIP=/^(tab|sect|spd|help|mclose|runlog|copylog)$/;
const plain=s=>String(s).replace(/<[^>]+>/g,'').replace(/&nbsp;/g,' ').replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&quot;/g,'"').replace(/&#39;/g,"'").replace(/&amp;/g,'&');
const sumLv=()=>SK.reduce((a,k)=>a+skI(k),0);
function traceWeek(){if(!S.trace)S.trace=[];const B=S.book;
 const bp=B?Math.round(B.cards.reduce((a,c)=>a+(c.done?1:c.prog||0),0)/B.cards.length*100):-1;
 const job=S.job.on&&S.job.p?S.job.p+(PROF[S.job.p].t.length>1?S.job.lvl+1:''):'-';
 S.trace.push([S.w,Math.floor(age()),Math.round(S.money),Math.round(netWeek()),inspShow(),job,effFocus(),bp,S.ideas.length,S.mss.length,S.books.length,Math.round(S.fame),sumLv()].join(';'));
 if(S.trace.length>TR_MAX)S.trace.splice(0,S.trace.length-TR_MAX)}
function traceAct(act,d){if(!S||ACT_SKIP.test(act))return;if(!S.acts)S.acts=[];S.acts.push(`${S.w}:${act}${d.v!=null?'='+d.v:''}`);if(S.acts.length>ACT_MAX)S.acts.splice(0,S.acts.length-ACT_MAX)}
function runLogText(){const L=[];const job=S.job.on&&S.job.p?`${PROF[S.job.p].n}, ${PROF[S.job.p].t[Math.min(S.job.lvl,PROF[S.job.p].t.length-1)]}`:'без работы';
 L.push(`ЧЕРНИЛА: экономика ${VER} · лог забега · ${new Date().toLocaleString('ru-RU')}`);
 L.push(`Автор: ${S.name} · старт ${S.startG}${S.crown?' · коронный '+SKN[S.crown]:''} · ${fullDate()} · ${Math.floor(age())} лет · ${STAGES[S.stage]}`);
 L.push(`Деньги ${kr(S.money)} (${kr(netWeek())}/нед) · вдохн. ${inspFmt(S.insp)}/${inspFmt(inspCap())} · известность ${S.fame.toFixed(0)} · работа: ${job} · жильё ${HOUSE[S.house].n}, еда ${FOOD[S.food].n}`);
 L.push(`Навыки: ${SK.map(k=>SKS[k]+' '+sk(k).toFixed(1)).join(', ')} · образование: ${EDU.filter(e=>eduDone(e.id)).map(e=>e.n).join(', ')||'нет'} · перков ${(S.perks||[]).filter(p=>p.on).length} · карточек автора ${S.acards.length} · прочитано книг ${readN()}`);
 L.push(`Рассказов принято ${S.stories} · рукописей ${S.mss.length} · идей ${S.ideas.length}${S.book?` · пишу «${S.book.title||S.book.g}» (${S.book.g}, усердие ${dilV()})`:''}`);
 L.push('','КНИГИ: название | жанр | редкость | крит/чит | издатель | вышла | продано | роялти');
 for(const b of S.books)L.push(`${b.title} | ${b.g} | ${RAR[b.r][0]} | ${b.lit}/${b.read} | ${b.pub.pi>=0?PUBS[b.pub.pi].n:'сам'} | ${dateStr(b.sale.relW)} | ${b.sale.total}${b.sale.done?' (снята)':b.sale.tail?' (бэклист)':''} | ${Math.round(b.sale.paidRoy)}`);
 const T=S.trace||[];const H='неделя;возраст;деньги;±/нед;вдохн;работа;дело;книга%;идей;рукоп;книг;известн;сумма навыков';
 L.push('','ПОМЕСЯЧНО: '+H);T.filter((x,i)=>i%4===0).forEach(x=>L.push(x));
 L.push('','ПОСЛЕДНИЕ 26 НЕДЕЛЬ: '+H);T.slice(-26).forEach(x=>L.push(x));
 L.push('','РЕШЕНИЯ (неделя:действие=значение), последние 300:');L.push((S.acts||[]).slice(-300).join(' '));
 L.push('','ЖУРНАЛ (новые сверху):');S.log.slice(0,150).forEach(l=>L.push(`${dateStr(l.w)} ${plain(l.t)}`));
 return L.join('\n')}
