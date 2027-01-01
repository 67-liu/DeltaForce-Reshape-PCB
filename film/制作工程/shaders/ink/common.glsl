uniform float t;
uniform vec2 resolution;
uniform sampler2D grain;
float sat(float x){return clamp(x,0.,1.);}
float sq(float a){return a*a;}
float gauss(float a){return exp2(-a*a);}
float power(float x,float y){return pow(max(0.,x),y);}
float hash(vec2 p){
    vec3 p3=fract(p.xyx*vec3(.1031,.1030,.0973));
    p3+=dot(p3,p3.yzx+33.33);
    return fract((p3.x+p3.y)*p3.z);
}
float fb(vec2 uv){
    float f=textureLod(grain,uv,0.).x*.55;
    f+=textureLod(grain,uv*2.37+.31,0.).y*.28;
    f+=textureLod(grain,uv*5.08+.63,0.).z*.17;
    return f;
}
float beat(float start,float sharp){return step(start,t)*exp(-max(t-start,0.)*sharp);}
float impulse(){return beat(.01,5.)+beat(4.,5.)+beat(8.,5.)+beat(12.,7.)+beat(16.196,6.)+beat(20.,5.)+beat(24.,5.)+.38*beat(26.,4.);}
vec3 linearize(vec3 c){return c*c;}
