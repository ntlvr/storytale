extern Image actors;
extern Image outside;
extern vec2 size;
extern vec2 moon;
extern vec4 windows[4];
extern vec4 lights[6];
extern vec4 colors[6];
extern int count;
extern int panes;
extern number ambient, dawn, dusk;
extern vec4 season;
extern vec3 view;
float glow(vec2 d,vec2 r){vec2 a=d/r;return exp(-dot(a,a));}
float hash(float n){return fract(sin(n*12.132)*4125.7);}
vec4 effect(vec4 tint, Image wall, vec2 uv, vec2 screen){
 vec2 p=uv*size;
 vec2 q=floor(p/3.)*3.;
 float check=mod(floor(p.x/3.)+floor(p.y/3.),2.);
 vec4 stone=Texel(wall,uv);
 float glass=1.-stone.a;
 vec3 c=stone.rgb;
 vec3 sky=Texel(outside,uv).rgb;
 float y=0.,pool=0.,wash=0.;
 vec2 sun=vec2(-500.);
 for(int i=0;i<4;i++){
  if(i>=panes)break;
  vec4 w=windows[i];
  vec2 d=p-w.xy;
  wash+=glow(d,w.zw*vec2(.78,1.04));
  if(abs(d.x)<w.z*.5){
   y=clamp(.5+d.y/w.w,0.,1.);
   sun=w.xy+w.zw*vec2(.32,-.09);
   pool=1.;
  }
 }
 float def=smoothstep(.18,.62,sky.b);
 float leaf=clamp(max(sky.g-sky.b,sky.r-sky.b)*3.7,0.,1.);
 vec3 night=sky*vec3(.58,1.01,1.13)+vec3(.036,.072,.112)*y;
 night+=vec3(.1,.21,.32)*glow(p-moon,vec2(104.,86.));
 night+=vec3(.12,.25,.35)*glow(p-moon,vec2(47.,47.));
 night+=vec3(.46,.17,.02)*smoothstep(.05,.48,sky.r-sky.b);
 vec3 sunset=mix(sky*vec3(.91,.51,.79),vec3(.48,.21,.51)+vec3(.82,.42,.037)*smoothstep(.0,.66,y),def*.56);
 vec3 morning=sky*vec3(.98,.88,.78)+vec3(.49,.27,.12)*def;
 morning+=vec3(.59,.31,.09)*glow(p-sun,vec2(189.,122.))*def;
 morning+=vec3(1.,.82,.49)*step(length(q-sun),32.)*def;
 vec3 city=mix(mix(night,sunset+.12*sky,dusk),morning,dawn);
 city=mix(city,sky*vec3(.91,.99,1.03),leaf*.84)+season.x*sky*.12;
 vec3 cool=vec3(.012,.024,.087)+c*vec3(.42,.66,.98);
 vec3 col=mix(cool,c*vec3(1.08,.83,.7),dusk*.8)*(.45+.87*ambient);
 col+=vec3(.018,.056,.10)*wash+wash*(season.x*vec3(.045,.069,.11)+season.w*vec3(.077,.022,.005));
 col+=dawn*(c*vec3(.95,.54,.11)+wash*vec3(.08,.051,.022));
 col=mix(col,city,glass);
 float fy=p.y-814.;
 if(fy>0.){
  float grain=hash(floor(q.y*.3333));
  vec4 refl=Texel(actors,(vec2(q.x+(grain-.5)*21.,814.-fy*1.92))/size);
  col+=mix(vec3(.15,.44,.76),refl.rgb,refl.a)*(.06+.24*grain)*pool*exp(-fy/78.);
 }
 vec4 a=Texel(actors,uv);
 float rim=1.-Texel(actors,uv-vec2(3.,4.)/size).a;
 vec3 person=a.rgb*mix(vec3(.43,.52,.79),vec3(.99,.92,.98),ambient*.72+dusk*.31);
 person+=rim*vec3(.14,.36,.50)*wash;
 person+=dawn*(vec3(.48,.27,.1)*rim+a.rgb*vec3(.38,.17,.05));
 vec3 shine=vec3(0.);
 for(int i=0;i<6;i++){
  if(i>=count)break;
  vec4 source=lights[i], color=colors[i];
  vec2 d=p-source.xy; float r=source.z;
  vec3 light=color.rgb*source.w;
  float spread=glow(d,vec2(r,r*.94));
  float shadow=Texel(actors,(source.xy+d*vec2(.79,.86)-vec2(0.,19.))/size).a*color.a;
  col+=light*(c*vec3(1.08,1.14,1.52)+vec3(.21,.15,.07))*spread*(1.-.7*shadow)*(1.-.94*glass);
  if(fy>0.)col+=light*(.1+.29*hash(q.y))*glow(vec2(d.x,fy-25.),vec2(r*.42,53.));
  float edge=1.-Texel(actors,uv-sign(d)*vec2(4.,3.)/size).a;
  person+=light*(a.rgb*.63+edge*.52)*spread;
  float b=.215*glow(d,vec2(.69,.56)*r)+.46*glow(d,vec2(.21,.24)*r)+.39*glow(d,vec2(.09,.11)*r);
  shine+=light*(b*.62+floor(b*13.+.38*check)*.029);
 }
 col=mix(col,person,a.a)+shine;
 col*=.53+.56*glow((p-view.xy)*view.z,vec2(870.,625.));
 col-=max(col-vec3(.82),vec3(0.))*.69;
 return vec4(col+.009*(check-.5),1.);
}
