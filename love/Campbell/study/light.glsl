// Сетка 640x360, шаг крупного плана 3. Источники заданы в координатах
// стола. Синий свет комнаты остаётся на теневой стороне дерева и железа.
extern Image canopy;
extern Image figures;
extern Image ripples;
extern vec2 wick;
extern vec2 door;
extern number moment;
float fall(vec2 d,vec2 radius) { vec2 v=d/radius;return exp(-dot(v,v)); }
float shine(vec2 p,float r,float check){
 float a=.19*fall(p,vec2(.99,.81)*r)+.47*fall(p,vec2(.36,.39)*r)+.38*fall(p,vec2(.14,.21)*r);
 return a*.62+floor(a*13.+check*.39)*.029;
}
vec4 effect(vec4 color,Image ground,vec2 uv,vec2 screen){
 vec2 res=vec2(640.,360.);
 vec2 p=floor(uv*res)+.5;
 vec2 q=p/res;
 float t=moment;
 float check=mod(floor(p.x)+floor(p.y),2.);
 vec3 earth=Texel(ground,q).rgb;
 vec4 wet=Texel(ripples,q);
 float a=sin(p.y*.69+sin(.13*p.x+1.2*t)-2.6*t);
 float b=sin(p.x*.16+t*.83+sin(.31*p.y-.9*t)*2.2);
 float breakup=fract(sin(floor(p.x/6.)*1.473+floor(p.y)*1.873)*4711.);
 float glint=smoothstep(1.55,1.90,a+b)*step(.39,breakup);
 float chop=step(1.52,sin(p.y*1.44+sin(.1*p.x)+t*1.57)+cos(p.x*.38+t+p.y*.91));
 vec2 shift=vec2(floor(1.12*a+.75*b),0.)/res;
 vec3 water=Texel(ground,q+shift*wet.g).rgb;
 water+=glint*vec3(.31,.44,.31)+.027*b+.03*a+.084*chop;
 water+=vec3(.078,.27,.41)*fall(p-vec2(331.,106.),vec2(40.,63.))*(.28+breakup*.71);
 water+=vec3(1.,.54,.1)*(.14+.39*chop+.27*breakup)*fall(p-vec2(300.,220.),vec2(23.,25.));
 earth=mix(earth,water,wet.r);
 // Крона движется на один пиксель за полупериод, корни неподвижны.
 float wind=sin(t*1.36+p.x*.039)+.35*sin(t*.86+p.y*.16);
 vec2 wave=vec2(floor(wind*wet.b+0.5),0.)/res;
 vec4 pine=Texel(canopy,q-wave);
 vec4 actor=Texel(figures,q);
 vec3 scene=earth*(1.-pine.a)+pine.rgb;
 scene=scene*(1.-actor.a)+actor.rgb;
 vec2 beam=p-wick;
 float light=fall(p-vec2(239.,155.),vec2(295.,209.));
 float hot=fall(beam,vec2(168.,130.));
 float dusk=fall(p-vec2(374.,146.),vec2(311.,263.));
 float cloud=sin(.027*p.x+.021*p.y-t*.33+sin(p.y*.03))+.67*sin(.043*p.y-.019*p.x+t*.3);
 float shade=.11*smoothstep(.36,1.36,cloud)*wet.a;
 float flicker=1.+.019*sin(t*6.7)+.015*sin(t*10.1);
 vec3 ambient=mix(scene*vec3(.56,.62,.84)+vec3(.008,.018,.055),scene*vec3(.93,.92,.93),dusk);
 vec3 col=ambient*(1.-shade);
 float rim=max(pine.a-Texel(canopy,q-wave-vec2(1.,1.)/res).a,0.)*(1.-actor.a);
 rim+=max(actor.a-Texel(figures,q-vec2(1.,1.)/res).a,0.);
 col+=vec3(1.,.64,.28)*(.25*light+.66*hot*flicker)*(scene+rim*.64);
 col+=vec3(1.,.56,.18)*shine(beam,64.,check)*flicker;
 // Тёплое пятно на дороге и от двух фонарей на въезде на мост.
 vec3 amber=vec3(1.,.51,.145);
 vec2 d=p-door;
 col+=amber*shine(d,30.,check)*.74;
 col+=amber*(scene+.13)*fall(d-vec2(-23.,27.),vec2(56.,24.))*.65;
 col+=amber*(scene+.2)*fall(d-vec2(-24.,-21.),vec2(67.,33.))*.38;
 col+=amber*shine(d-vec2(-54.,-34.),21.,check)*.45;
 for(int i=0;i<2;i++){
  vec2 lamp=p-vec2(275.+90.*float(i),156.);
  col+=amber*shine(lamp,22.,check)*flicker;
  col+=amber*(scene+.06)*fall(lamp-vec2(2.,31.),vec2(30.,19.))*.45;
 }
 col+=vec3(.06,.24,.51)*fall(p-vec2(423.,10.),vec2(52.,38.));
 col+=vec3(.09,.13,.20)*fall(p-vec2(423.,10.),vec2(16.,16.));
 col*=.61+.48*fall(p-vec2(322.,182.),vec2(373.,270.));
 col-=.71*max(vec3(0.),col-.84);
 return vec4(col+.009*(check-.5),1.);
}
