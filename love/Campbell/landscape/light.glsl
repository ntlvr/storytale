// Тот же свет, что в этюде. Источник закреплён на столе. Движение
// воды, тумана, облаков и крон не требует перестройки карты.
extern bool paper;
extern Image trees;
extern Image mask;
extern number time;
extern vec4 view;
float glow(vec2 p,vec2 r){p/=r;return exp(-dot(p,p));}
// Длинные полосы низкой дымки дрейфуют вдоль земли, короткие клубы
// медленно меняют их край. Базовый шум общий с волокнами бумаги.
float groundFog(vec2 p,float timeNow){
 vec2 drift=vec2(p.x-timeNow*8.,p.y+3.*sin(p.x*.024-timeNow*.11));
 float bank=blot(drift*vec2(.008,.058));
 float wisps=blot(drift*vec2(.027,.143)+vec2(-timeNow*.14,timeNow*.03));
 return smoothstep(.49,.89,bank*.71+wisps*.29);
}
vec4 effect(vec4 tint,Image land,vec2 uv,vec2 screen){
 vec2 res=vec2(3360.,1890.);
 vec2 pos=uv*res;
 vec2 q=(floor(pos)+.5)/res;
 vec2 p=floor(pos)+.5;
 float t=time;
 vec4 wet=Texel(mask,q);
 vec3 earth=Texel(land,uv).rgb;
 float check=mod(p.x+p.y,2.);
 if(wet.r>0.){
  float a=sin(p.y*.69+sin(.13*p.x+1.2*t)-2.6*t);
  float b=sin(p.x*.16+t*.83+sin(.31*p.y-.9*t)*2.2);
  float breakup=fract(sin(floor(p.x/6.)*1.473+floor(p.y)*1.873)*4711.);
  float glint=smoothstep(1.55,1.90,a+b)*step(.39,breakup);
  float chop=step(1.52,sin(p.y*1.44+sin(.1*p.x)+t*1.57)+cos(p.x*.38+t+p.y*.91));
  vec3 water=Texel(land,uv+vec2(floor(1.12*a+.75*b),0.)/res).rgb;
  water+=glint*vec3(.31,.44,.31)+.027*b+.03*a+.084*chop;
  water+=vec3(.058,.21,.33)*(.28+breakup*.6);
  if(wet.b>.01){
   // Высота волны привязана к изобатам, блики на глубине реже.
   float depth=clamp((wet.b-.06)/.94,0.,1.);
   // Два гребня бегут к мелководью. Гребень ломается на короткие
   // участки вдоль берега, на глубине остаётся слабая рябь.
   float breaker=blot(p*vec2(.025,.04)+vec2(t*.11,-t*.08));
   float line=sin(depth*24.+1.82*t+.41*sin(p.x*.06+p.y*.12));
   float foam=smoothstep(.69,.97,line)*smoothstep(.22,.74,breaker+.14*a)
              *(1.-smoothstep(.13,.65,depth));
   vec3 surf=Texel(land,q).rgb+vec3(.53,.54,.48)*foam*(1.-depth);
   surf+=vec3(.62,.75,.71)*glint*step(.62,breakup)+.015*b+.02*a;
   water=mix(surf,water,.22);
  }
  // У топи нет бегущей речной волны. На чёрной воде изредка
  // видна только короткая серая полоска отражённого неба.
  if(wet.g>0.){
   vec3 still=earth+vec3(.09,.115,.096)*glint+.008*(a+b);
   water=mix(water,still,wet.g);
  }
  earth=mix(earth,water,wet.r*.91);
 }
 float wind=sin(t*1.36+p.x*.039)+.35*sin(t*.86+p.y*.16);
 vec2 wave=vec2(floor(wind*.76+.5),0.)/res;
 vec4 pine=Texel(trees,uv-wave);
 // Крыша, мост и настил причала неподвижны и закрывают волну.
 vec4 built=Texel(houses,q);
 earth=earth*(1.-built.a)+built.rgb;
 wet.rgb*=1.-built.a;
 vec3 scene=earth*(1.-pine.a)+pine.rgb;
 vec2 xy=(p-view.xy)*vec2(640.,550.)/view.zw;
 vec2 beam=xy-vec2(25.,31.);
 float light=glow(xy-vec2(239.,155.),vec2(295.,209.));
 float hot=glow(beam,vec2(168.,130.));
 float dusk=glow(xy-vec2(374.,146.),vec2(311.,263.));
 float cloud=sin(.007*p.x+.003*p.y-t*.19+sin(p.y*.013))+.67*sin(.013*p.y-.009*p.x+t*.2);
 float shade=.12*smoothstep(.36,1.36,cloud)*wet.a;
 float flicker=1.+.019*sin(t*6.7)+.015*sin(t*10.1);
 // Видимый срез макета под водой — слои картона в бумажном режиме.
 if(paper && wet.a>.1 && wet.a<.5 && pine.a<.5){
  return vec4(vec3(.51,.345,.218)*(.47+valueOf(earth)*1.24+.13*check),1.);
 }
 float fog=0.;
 if(wet.g>.01) fog=wet.g*groundFog(p,t)*(1.-.64*pine.a);
 if(paper && (wet.a>.5 || pine.a>.5)){
  vec3 printColor=printMap(land,trees,mask,q,p,1./res,wave,scene,built,wet,pine.a,hot,light,shade);
  return vec4(mix(printColor,vec3(.89,.82,.65),fog*.28),1.);
 }
 vec3 ambient=mix(scene*vec3(.56,.62,.84)+vec3(.008,.018,.055),scene*vec3(.93,.92,.93),dusk);
 vec3 col=ambient*(1.-shade);
 float rim=max(pine.a-Texel(trees,uv-wave-vec2(1.,1.)/res).a,0.);
 col+=vec3(1.,.64,.28)*(.25*light+.66*hot*flicker)*(scene+rim*.64);
 float shine=.19*glow(beam,vec2(63.,52.))+.47*glow(beam,vec2(23.,25.))+.38*glow(beam,vec2(9.,13.));
 col+=vec3(1.,.56,.18)*(shine*.62+floor(shine*13.+check*.39)*.029)*flicker;
 col+=vec3(.04,.12,.24)*glow(xy-vec2(423.,10.),vec2(52.,38.));
 col+=vec3(.06,.08,.13)*glow(xy-vec2(423.,10.),vec2(16.,16.));
 col=mix(col,vec3(.53,.63,.58),fog*.44);
 if(wet.r==0.) col+=vec3(.49,.19,.032)*wet.b*(.85+.15*sin(t*2.6+p.x*.1));
 col=mix(col,col*vec3(1.19,1.14,1.04)+vec3(.025,.016,.008),wet.a*(1.-hot));
 col*=.73+.37*glow(xy-vec2(322.,182.),vec2(408.,314.));
 col-=.71*max(vec3(0.),col-.84);
 return vec4(col+.009*(check-.5),1.);
}
