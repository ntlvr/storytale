const PET_TERM=104;
const petLeft=p=>PET_TERM-(S.w-p.awayWeek);
function petNotice(text){
 log(text,1);
 mail({kind:'info',text});
}
function stayWithZoya(p){
 p.home=false;
 p.awayWeek=S.w;
 petNotice(esc(p.name)+' теперь у тёти Зои. Забрать домой можно в течение двух лет.');
}
function petWeek(loading=false){
 for(const p of S.pets||[]){
  if(p.home)continue;
  const left=petLeft(p),name=esc(p.name);
  if(left<0){
   const line={
    cat:'На ваше «кис-кис» вышла только тётя Зоя.',
    p_dog:'Вас всё ещё узнаёт. Даже разрешает принести палку.',
    p_parrot:'Теперь вы для него «КТО ТАМ ОПЯТЬ».',
    p_turtle:'На принятие решения ушло всего два года.'
   }[p.type];
   petNotice(name+' теперь считает своей хозяйкой тётю Зою. '+line);
  }else if(!loading && [26,4,0].includes(left)){
   petNotice(name+' у тёти Зои. '+(left?'До конца передержки осталось '+left+' нед.':'Последняя неделя, чтобы забрать питомца домой!'));
   if(S.autoPause&&left<=4)setSpeed(0);
  }
 }
 S.pets=(S.pets||[]).filter(p=>p.home||petLeft(p)>=0);
}
