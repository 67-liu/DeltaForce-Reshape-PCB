#version 430
#include
in vec2 v;out vec4 frag;
uniform sampler2D imageTex,words;
uniform vec4 dim;
uniform float fill,shine;
uniform int label;
void main(){
    vec3 c=texture(imageTex,v).rgb;
    if(label>0){
        vec2 u=(vec2(v.x,1.-v.y)-dim.xy)/dim.zw;
        if(min(u.x,u.y)>0.&&max(u.x,u.y)<1.){
            vec4 a=texture(words,u);
            c=mix(c,c*.52,fill*a.b);
            vec3 title=mix(vec3(.955,.99,1.),vec3(.627,.762,.861),smoothstep(.02,.7,u.y));
            title+=vec3(.134,.12,.219)*gauss(6.*(u.y-.52+.18*u.x));
            title+=vec3(.22,.175,.101)*gauss((u.x-.22*u.y-shine)*6.);
            c=mix(c,title,a.r*fill);
            c=mix(c,mix(vec3(.697,.78,.841),vec3(.825,.879,.901),float(label==3)),a.g*fill);
            c=mix(c,vec3(.62,.851,.97),a.a*fill);
        }
    }
    float d=(hash(gl_FragCoord.xy+vec2(19.37,8.37)*floor(t*24.))+hash(gl_FragCoord.yx-54.4)-1.)*.011;
    frag=vec4(clamp(c+d,0.,1.),1.);
}