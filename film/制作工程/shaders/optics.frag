#version 430
#include
in vec2 v;out vec4 frag;
uniform sampler2D plate;
uniform vec4 motes[8];
uniform int count;
uniform int taps;
uniform float field;
uniform float phase;
void main(){
    vec4 smp=textureLod(plate,v,0.);
    vec3 color=smp.rgb;
    float coc=abs(smp.a);
    float radius=coc*resolution.x;
    float R=(hash(floor(gl_FragCoord.xy/2.))+phase)*6.283185;
    vec2 a=vec2(cos(R),sin(R));
    if(radius>.43){
        vec3 acc=vec3(0);
        float sum=0.;
        float rot=hash(gl_FragCoord.xy+41.921);
        float it=1./float(taps);
        for(int i=0;i<taps;++i){
            float m=sqrt((float(i)+rot)*it);
            vec2 loc=v+a*coc*m*vec2(1.,.5625);
            float lod=clamp(log2(radius*.352),0.,3.45);
            vec4 o=textureLod(plate,loc,lod);
            float weight=mix(.095,1.,smoothstep(-.05,.20,abs(o.a)/coc-m+.23));
            weight*=1.-.3*max(0.,m-.8);
            acc+=o.rgb*weight;
            sum+=weight;
            a=mat2(-.7373689,.6754903,-.6754903,-.7373689)*a;
        }
        color=mix(color,acc/max(sum,.01),smoothstep(.43,1.42,radius));
    }
    float dots=0.;
    float warm=(t<2.||t>=12.)?1.:0.;
    vec3 core=mix(vec3(.69,1.,1.36),vec3(1.,.92,.76),warm);
    vec3 fringe=mix(vec3(.105,.48,1.),vec3(1.,.51,.118),warm);
    for(int i=0;i<count;i++){
        vec2 dp=(v-motes[i].xy)*vec2(1.,1.777778);
        float power=motes[i].z;
        float s=clamp(.255/field,.004,.0145)*(1.+.11*sin(t*17.));
        if(warm>.5)s*=.62;
        float d=length(dp)/s;
        float c=gauss(d);
        float u=gauss(.49*d);
        float sheen=gauss(dp.x*13.)*gauss(dp.y*668.);
        float crossray=gauss((dp.x-.29*dp.y)*700.)*gauss(dp.y*45.);
        color+=(core*(c*7.+1.24*u+.56*sheen+.19*crossray)+fringe*(.39*gauss(d*.27)+.085*gauss(d*.095)+.085*gauss(dp.x*6.)*gauss(dp.y*221.)))*power;
    }
    frag=vec4(color,1.);
}