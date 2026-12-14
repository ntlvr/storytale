extern number lampX;
extern number lamp;
extern number fire;
extern number dusk;
extern number ambient;
float halo(vec2 p,vec2 radius) {
 vec2 d=p/radius;
 float dith=mod(floor(gl_FragCoord.x/3.)+floor(gl_FragCoord.y/3.),2.); return floor(exp(-dot(d,d))*12.+dith*.27)/12.;
}
vec4 effect(vec4 tint,Image img,vec2 uv,vec2 coord){
 vec2 p=uv*vec2(1672.,941.);
 vec3 c=Texel(img,uv).rgb;
 vec2 l=p-vec2(lampX,526.);
 vec2 f=p-vec2(1535.,680.);
 float glass=step(490.,p.x)*step(p.x,1174.)*step(137.,p.y)*step(p.y,461.);
 float sky=glass*smoothstep(.25,.68,c.b-c.r*.3);
 vec3 night=c*mix(vec3(.39,.48,.72),vec3(1.11,1.08,1.11),ambient);
 night+=vec3(.035,.09,.22)*sky;
 vec3 evening=c*vec3(1.12,.95,.88)+vec3(.85,.31,.015)*sky*smoothstep(40.,390.,p.y);
 vec3 col=mix(night,evening,dusk);
 col+=vec3(.12,.19,.29)*halo(p-vec2(836.,460.),vec2(570.,430.))*c;
 col+=fire*vec3(1.,.32,.065)*(.42*halo(f,vec2(148.,182.))+.62*halo(f,vec2(58.,47.))+.24*halo(f-vec2(-45.,145.),vec2(245.,32.)));
 col+=lamp*vec3(1.,.54,.16)*(.30*halo(l,vec2(265.,260.))+.61*halo(l,vec2(98.,110.))+.15*halo(l-vec2(-60.,340.),vec2(280.,35.)));
 col+=lamp*c*vec3(.29,.18,.06)*halo(l,vec2(450.,320.));
 float ray=mod(floor((p.x+p.y*0.88)/3.),79.); col+=vec3(.005,.007,.012)*step(ray,19.)*halo(p-vec2(735.,484.),vec2(387.,307.)); col-=max(col-vec3(.74),vec3(0.))*.56; col*=.63+.37*halo(p-vec2(840.,475.),vec2(875.,570.));
 return vec4(col,1.);
}

