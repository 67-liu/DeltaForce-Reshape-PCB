#version 430
#include
in vec2 v;out vec4 frag;
uniform sampler2D lens;
uniform float factor,phase;
uniform float soft;
vec3 lobe(float lvl){
    vec2 d=vec2(exp2(lvl))/resolution;
    vec3 sum=textureLod(lens,v,lvl).rgb*2.;
    sum+=textureLod(lens,v+d*vec2(.45,.77),lvl).rgb;
    sum+=textureLod(lens,v+d*vec2(-.77,.45),lvl).rgb;
    sum+=textureLod(lens,v+d*vec2(-.45,-.77),lvl).rgb;
    sum+=textureLod(lens,v+d*vec2(.77,-.45),lvl).rgb;
    return sum/6.;
}
vec3 curve(vec3 c){
    // gentle highlight rolloff; preserve dark blues and violet in the artwork.
    vec3 x=sqrt(max(vec3(0.),c));
    return min(vec3(.78),x)+.22*(1.-exp(-max(x-.78,0.)/.22));
}
void main(){
    float tune=clamp(log2(resolution.x/1080.),-1.8,1.2);
    vec2 q=(v-.5)*vec2(1.,1.7778);
    vec3 plate=textureLod(lens,v,0.).rgb;
    vec3 small=lobe(max(1.,2.45+tune));
    vec3 med=lobe(max(2.,4.42+tune));
    vec3 large=lobe(6.12+tune);
    float act=smoothstep(15.95,16.25,t);
    vec3 spread=(small*.11+med*.09+large*.065)*mix(1.,.57,act);
    vec3 c=plate*.975+spread*vec3(.95,.99,1.);
    float vig=smoothstep(.16,1.06,length(q));
    c*=mix(1.,.31+.42*smoothstep(16.,20.,t),vig);
    c*=1.+.042*impulse();
    c=curve(c);
    c=clamp((c-.086)*1.055+.068,0.,1.);
    c+=vec3(.002,.003,.008);
    frag=vec4(c*factor,1.);
}