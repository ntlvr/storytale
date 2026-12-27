// Бумажный оттиск. Координаты в пикселях самого макета: при движении
// камеры волокна не ползут по земле. Пигмент зависит от цвета материала
// до освещения, так что сумерки не превращают нижний берег в пятно.
extern Image houses;
extern Image roadInk;
float grainAt(vec2 p){
 vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
 q+=dot(q,q.yzx+33.33);
 return fract((q.x+q.y)*q.z);
}
float blot(vec2 p){
 vec2 a=floor(p),f=fract(p);
 f=f*f*(3.-2.*f);
 return mix(mix(grainAt(a),grainAt(a+vec2(1,0)),f.x),
            mix(grainAt(a+vec2(0,1)),grainAt(a+vec2(1,1)),f.x),f.y);
}
float valueOf(vec3 c){return dot(c,vec3(.28,.56,.16));}
float printValue(Image land,Image crowns,vec2 pos,vec2 sway){
 vec4 tree=Texel(crowns,pos-sway);
 vec4 wall=Texel(houses,pos);
 vec3 base=Texel(land,pos).rgb*(1.-wall.a)+wall.rgb;
 return valueOf(base*(1.-tree.a)+tree.rgb);
}
vec3 printMap(Image land,Image crowns,Image marks,vec2 q,vec2 p,vec2 pixel,vec2 sway,
              vec3 scene,vec4 built,vec4 wet,float pine,float lamp,float sun,float shade){
 float grain=grainAt(p)-.5;
 float fibre=blot(p*vec2(.14,.68))-.5;
 float stain=blot(p*.009)-.5;
 float wash=blot(p*.053)-.5;
 float textureTone=.105*grain+.07*fibre+.072*stain+.042*wash;
 vec3 sheet=vec3(.947,.829,.606)+vec3(.42,.81,1.)*textureTone;
 vec3 ink=vec3(.145,.095,.087);
 // Разная ширина пера на освещённой и на теневой стороне предмета.
 vec2 dx=vec2(pixel.x,0.),dy=vec2(0.,pixel.y);
 float c=valueOf(scene);
 float l=printValue(land,crowns,q-dx,sway);
 float r=printValue(land,crowns,q+dx,sway);
 float u=printValue(land,crowns,q-dy,sway);
 float d=printValue(land,crowns,q+dy,sway);
 float localTone=(c*2.+l+r+u+d)/6.;
 float edge=length(vec2(r-l,u-d));
 float line=smoothstep(.12,.41,edge+max(0.,localTone-c)*1.5);
 // Сухая штриховка на склонах. Второе направление возникает лишь
 // в глубокой тени. Короткие обрывы имитируют нажим на грубой бумаге.
 float dark=1.-smoothstep(.115,.595,localTone+.05*wash);
 // На снегу оставляем белый лист в свету и холодные тени в складках.
 float snow=smoothstep(.50,.7,localTone)*smoothstep(-.1,.02,scene.b-scene.r);
 float facet=snow*(1.-smoothstep(.54,.96,localTone));
 float cut=sin(1.31*p.x+.89*p.y+wash*2.+fibre*.54);
 float crossCut=sin(.81*p.x-1.2*p.y+stain*3.+wash*1.3);
 float hatch=step(.74+grain*.32,cut)*(dark+.58*facet)+.68*step(.78,crossCut)*dark*dark;
 float woods=smoothstep(.035,.185,scene.g-scene.r+.06*pine);
 float brick=smoothstep(.045,.21,scene.r-scene.g);
 vec3 dye=mix(vec3(.49,.32,.20),vec3(.24,.335,.21),woods);
 dye=mix(dye,vec3(.63,.215,.105),brick);
 float density=clamp(.035+.71*dark+.22*brick+.09*woods+.08*wash,0.,.96);
 vec3 col=mix(sheet,dye,density);
 // Киноварь на черепице. Берём цвет только с неподвижного слоя
 // построек, иначе краска попала бы на осенние кроны и остывшую лаву.
 float tile=smoothstep(.24,.42,built.r-built.g)*smoothstep(.34,.53,built.r)
            *(1.-smoothstep(.53,.72,built.g))*built.a*(1.-pine);
 vec3 cinnabar=mix(vec3(.49,.105,.084),vec3(.92,.333,.14),smoothstep(.15,.56,c));
 col=mix(col,cinnabar,.88*tile);
 col+=vec3(.058,.105,.194)*snow-vec3(.26,.185,.112)*facet;
 float pen=clamp(.85*line+.44*hatch+.28*dark*dark,0.,.96);
 col=mix(col,ink,pen);
 // Две линии пера по обочинам. Внутри остаётся светлая протёртая
 // бумага с неровностями исходного рисунка. Крыши, мосты, обочинные
 // деревья и вывески должны заслонять даже самый светлый тракт.
 float road=Texel(roadInk,q).r;
 if(road>.05){
  vec3 printInk=ink+vec3(.115,.054,.026);
  vec3 stroke=road<.25?printInk:road<.50?ink:
    road<.84?mix(sheet,vec3(.42,.25,.14),.23+.42*dark):sheet;
  float strength=road<.50?.88:road<.84?.60:.78;
  col=mix(col,stroke+textureTone*.5,strength*(1.-built.a)*(1.-pine));
 }
 // Контур воды берём по маске. В море чертятся всё более тонкие линии
 // вдоль берега, в реке остаётся насыщенная разбавленная синяя тушь.
 if(wet.r>0.&&pine<.5){
  float sea=step(.01,wet.b);
  float depth=clamp((wet.b-.06)/.94,0.,1.);
  float contour=sin(sqrt(depth)*28.+wash*.6);
  float stroke=step(.87+.12*depth,contour)*(1.-depth)*sea;
  float coast=1.-min(min(Texel(marks,q+dx).r,Texel(marks,q-dx).r),
                     min(Texel(marks,q+dy).r,Texel(marks,q-dy).r));
  float tide=sin(.72*p.y+1.7*wash+.026*p.x);
  float ripple=step(.91,tide)*step(.23,fibre)*.48;
  vec3 blue=mix(vec3(.18,.32,.37),vec3(.23,.38,.43),sea);
  float amount=mix(.86-localTone*.47,.27+.34*depth,sea);
  // В пойме холодная заливка постепенно сменяется оливковой тушью.
  blue=mix(blue,vec3(.175,.245,.19),wet.g);
  vec3 water=mix(sheet,blue,amount+.12*stain+.09*wash);
  water+=vec3(.44,.47,.39)*(c-localTone)+.09*(c-.3);
  water=mix(water,vec3(.09,.17,.19),min(.94,max(coast*.94,.57*stroke+ripple)));
  col=mix(col,water,smoothstep(0.,.39,wet.r));
 }
 col+=textureTone*.65;
 col*=1.-.26*shade;
 col*=vec3(.924,.908,.884)+.08*sun+vec3(.16,.105,.038)*lamp;
 return col;
}
