#version 330
// Two globes rendered from spherical coordinates. All movement belongs to a
// virtual camera. The image is an illustration, not a reconstruction of phase.
uniform vec2 pixels;
uniform float time;
uniform float seed;
uniform float air;
uniform vec3 camera;   // centre x, top-down y and radius in 1080 x 1920 design units
uniform vec3 orbit;    // yaw, pitch and roll in radians
uniform vec3 key;
uniform float radio;
uniform float lead;
uniform sampler2D lunar, terrain, earth, clouds, trace, ink, translation;
layout(location=0) out vec4 plate;
layout(location=1) out vec4 titled;

float PI=3.1415926536;
float sat(float a){return clamp(a,0.,1.);}
float hash(vec2 p){
    vec3 p3=fract(p.xyx*vec3(.1031,.1030,.0973));
    p3+=dot(p3,p3.yzx+33.33);
    return fract((p3.x+p3.y)*p3.z);
}
float value(vec2 p){
    vec2 a=floor(p), b=fract(p);
    b=b*b*(3.-2.*b);
    return mix(mix(hash(a),hash(a+vec2(1,0)),b.x),
               mix(hash(a+vec2(0,1)),hash(a+vec2(1,1)),b.x),b.y);
}
mat2 rot(float angle){
    float s=sin(angle), c=cos(angle);
    return mat2(c,s,-s,c);
}
vec3 geography(vec3 n){
    n.xy=rot(orbit.z)*n.xy;
    n.yz=rot(orbit.y)*n.yz;
    n.zx=rot(orbit.x)*n.zx;
    return n;
}
float vapour(vec2 p){
    float a=0.55, result=0.;
    for(int i=0;i<6;i++){
        result+=a*value(p);
        p=mat2(1.56,1.42,-1.42,1.56)*p+vec2(43.8,1.);
        a*=.50;
    }
    return result;
}
float pointLight(vec2 p, float cell, float density){
    vec2 c=floor(p/cell);
    if(hash(c+110.)>density)return 0.;
    vec2 center=(c+vec2(hash(c+622.),hash(c+71.)))*cell;
    float d=length(p-center);
    return (.05+.30*pow(hash(c+17.),3.))*exp(-d*d*.77);
}
vec3 body(vec3 n,vec3 sun,float isAir){
    vec3 w=geography(n);
    float lat=asin(clamp(w.y,-1.,1.)), lon=atan(w.x,w.z);
    vec2 uv=vec2(lon/(2.*PI)+.5,.5-lat/PI);
    float cosine=max(.005,n.z);
    float sunlit=dot(n,sun);
    vec3 fog=vec3(.015,.024,.036);
    if(isAir<.5){
        vec2 off=vec2(1./5760.,1./2880.);
        vec3 albedo=texture(lunar,uv).rgb;
        float pitch=1737.4*PI/2880.;
        float dx=texture(terrain,uv+vec2(off.x,0)).r-texture(terrain,uv-vec2(off.x,0)).r;
        float dy=texture(terrain,uv+vec2(0,off.y)).r-texture(terrain,uv-vec2(0,off.y)).r;
        vec3 east=vec3(cos(lon),0.,-sin(lon));
        vec3 north=cross(w,east);
        vec3 N=normalize(w - 1.6*(east*dx/max(.18,cos(lat))-north*dy)/(2.*pitch));
        vec3 L=geography(sun);
        float mu=max(0.,dot(N,L));
        float scattering=mix(mu,mu/(mu+max(cosine,.04)),.50);
        float day=smoothstep(-.06,.14,sunlit);
        float light=pow(scattering,.67)*day;
        vec3 rock=clamp((albedo-.21)*1.38,0.,1.3);
        vec3 fill=rock*vec3(.064,.099,.162)*(.7+.3*cosine);
        vec3 lit=rock*vec3(1.32,1.25,1.15)*light;
        return fill+lit+fog*.12;
    }
    vec3 base=texture(earth,uv).rgb;
    float water=smoothstep(.006,.07,base.b-base.r);
    float density=texture(clouds,uv).r;
    float cloud=pow(density,1.14)*(.82+.30*vapour(uv*vec2(348.,174.)));
    float spec=water*pow(max(0.,dot(n,normalize(sun+vec3(0.,0.,1.)))),84.);
    vec3 waterColor=vec3(.018,.215,.363)+base*vec3(.12,.6,.84);
    vec3 land=mix(base*vec3(.77,.87,.81),waterColor,water);
    vec3 planet=mix(land+spec*vec3(.92,.77,.57),vec3(.89,.925,.975),cloud);
    vec3 rad=planet*sqrt(max(.0,sunlit))+base*vec3(.04,.076,.13)+fog*.46;
    float rim=pow(1.-cosine,3.)*(.10+1.17*smoothstep(-.42,.68,sunlit));
    return rad+rim*vec3(.38,.71,1.);
}
void main(){
    vec2 uv=gl_FragCoord.xy/pixels;
    vec2 p=vec2(1080.,1920.)*uv;
    vec2 q=(p-camera.xy)/camera.z;
    q.y=-q.y;
    float lenQ=length(q);
    float edge=(lenQ-1.)*camera.z;
    vec3 n=vec3(q,sqrt(max(0.,1.-lenQ*lenQ)));
    vec3 sun=normalize(key);
    float side=max(.0,dot(sun,normalize(n)));
    vec3 base=vec3(.013,.023,.036)+vec3(.005,.014,.021)*(1.-uv.y);
    float stars=pointLight(p+vec2(time*1.5,0),18.,.085)+pointLight(p,63.,.25);
    vec3 night=base+stars*vec3(.87,.96,1.);
    vec3 glowAir=vec3(.18,.50,.94);
    vec3 glowMoon=vec3(.67,.55,.47);
    night+=mix(glowMoon,glowAir,air)*(.025+.94*side)*
        (exp(-abs(edge)*.09)*(.03+air*.52)+exp(-abs(edge)*.011)*(.05+air*.08));
    vec3 color=night;
    if(edge<1.){
        float feather=mix(.55,1.45,air);
        vec3 object=body(normalize(n),sun,air);
        color=mix(object,night,smoothstep(-feather,feather,edge));
    }
    color*=1.-.24*dot(uv-.5,uv-.5);
    color*=1.-.52*(1.-smoothstep(70.,340.,p.y));
    color*=1.-mix(.77,.93,radio)*smoothstep(675.,1150.,p.y);
    color*=1.-.4*smoothstep(1360.,1920.,p.y);
    float dust=(hash(p+seed*278.1)-.5);
    color+=dust*(.013+.020*sat(color.r));
    vec3 copper=vec3(1.,.60,.34);
    if(radio>0.){
        vec2 v=p-vec2(104.,1153.);
        if(v.x>=0. && v.x<864. && abs(v.y)<93.){
            float index=floor(v.x/6.);
            float tau=(time-lead)-(143.-index)/88.;
            float pulse=texture(trace,vec2(sat(tau/15.),.5)).r;
            float h=1.+pulse*82.;
            float inside=(1.-smoothstep(1.,1.8,abs(mod(v.x,6.)-3.)));
            float bar=(1.-smoothstep(h-1.,h+.15,abs(v.y)))*inside;
            float level=smoothstep(0.,.018,tau)*(1.-smoothstep(14.82,14.91,tau));
            color=mix(color,mix(copper,vec3(.76,.88,.93),air),bar*radio*(.22+level*.72));
        }
    }
    vec4 title=texture(ink,uv);
    vec4 sub=texture(translation,uv);
    color=mix(color,title.rgb,title.a);
    plate=vec4(color,1.);
    titled=vec4(mix(color,sub.rgb,sub.a),1.);
}
