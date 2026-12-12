// ===================== НОВАЯ ИГРА =====================
function newGame(name,prof,g,crown){
 S={v:1,name,w:0,money:120,str:80,insp:60,fame:0,stage:1,startG:g,uid:0,
  sk:{cre:0,plot:0,char:0,dia:0,sty:0},
  job:{p:null,on:false,part:false,effort:false,lvl:0,wk:0,prog:0},search:null,
  sch:{write:10,ord:5,read:3},house:0,food:1,
  ideas:[],book:null,mss:[],books:[],
  board:[],order:null,column:null,colOffered:-999,
  stories:0,bestStory:0,gxp:{},fans:{},fan:0,sat:{},lastG:{},lastIdeaG:null,
  eq:{'Оружие':'pen'},own:['pen'],cab:['f_crate'],store:[],hown:[],hab:[],courses:{},edu:{cur:null,done:{},exam:false,spec:null},
  mail:[],log:[],sick:0,cli:{},test:null,read:null,readDone:{},an:null,anDone:{},acards:AC.cards.filter(c=>c.src.start).map(c=>c.id),acKnown:{},combos:{},hist:[],ordN:0,shelfB:[],libB:[],perks:[],staff:[],veh:null,late:[],leis:'rest',note:0,rare:[],rel:{},pord:null,buffs:{},debtW:0,wInc:[],realMs:0,prize:0,ended:false,tab:'desk',autoPause:true,spd:0,
  totalEarnedWrite:0};
 S.sk[crown]=LV[2];S.crown=crown;S.sv={};for(const k of SK)S.sv[k]=k===crown?20:10;S.fxp=0;checkSkillAC();S.log=[];S.mail=[];
 for(const x of GL){S.fans[x]=0;S.sat[x]=0;S.gxp[x]=0;S.lastG[x]=-999}
 refreshBoard();refreshLib();
 log(`${esc(name)}, 20 лет, только что приехал в город. В кармане 120 кр (месяца на два с половиной), работы нет, в голове ни одной законченной истории.`,1);
 mail({kind:'info',text:'Как играть: нажми «Новая идея» (это заглушка битвы), положи идею в папку, возьми её в работу и распредели вечерние часы на письмо. Время идёт по кнопкам скорости сверху.'});
 save();render()}

