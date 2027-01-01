#version 430
#include
in vec2 v;
out vec4 frag;
void main(){
    // Soft backlit atmospheric backdrop. No independent pictures in the scene.
    vec2 p=(v-.5)*vec2(1.,1.777778);
    vec2 q=p+vec2(.05*sin(t*.68),.06*cos(t*.57));
    vec2 d=vec2(.855,-.518);
    float co=cos(t*.22),si=sin(t*.22);
    float n=fb(q*.008+vec2(.00054*t,.00024*t));
    float n2=fb(q*.019+vec2(.00044*t,-.00052*t));
    float smog=.74+.4*n+.12*n2;
    float s=dot(q,d),k=dot(q,vec2(d.y,-d.x));
    float stripe=gauss((s+.06)*2.2)*gauss((k-.13)*1.25);
    vec3 col=vec3(.004,.010,.027);
    col+=vec3(.028,.083,.156)*stripe*smog;
    col+=vec3(.023,.043,.081)*(1.+.45*co)*gauss((s+.42)*3.7)*gauss(1.3*(k-.38))*smog;
    col+=vec3(.055,.04,.103)*gauss(3.*(s-.41))*gauss((k-.1)*1.66)*smog;
    col+=vec3(.05,.064,.115)*gauss((q.x+.1)*2.)*gauss((q.y-.13)*1.49);
    col+=vec3(.095,.145,.24)*gauss(4.7*(s-.27))*gauss((k+.33)*1.84)*(.42+.19*si);
    float fog=fb(q*vec2(.012,.018)+vec2(.00027*t,-.00013*t));
    float halo=(.48+.72*fog)*gauss((q.x+.12)*1.75)*gauss((q.y+.016)*1.05);
    float beam=dot(p,vec2(.807,.59))-.041*sin(t*.6);
    float blade=gauss((beam+.39)*8.)*gauss((q.y-.33)*2.31);
    float trail=gauss((beam-.36)*9.)*gauss((q.y+.22)*2.17);
    col=col*vec3(.65,.76,.85)+vec3(.011,.052,.069)*halo;
    col+=vec3(.052,.133,.143)*blade*(.67+.65*fog)+vec3(.056,.05,.125)*trail*(.36+.65*smog);
    col*=.85+.43*impulse();
    float spin=gauss((t-21.88)*5.41)+gauss((t-24.135)*5.62);
    float drop=beat(20.,5.3);
    col+=vec3(.087,.187,.29)*(spin+.66*drop)*gauss(4.32*p.x)*gauss(p.y*1.61);
    col+=vec3(.082,.13,.185)*drop*gauss((s+.18)*5.)*gauss(k*.96);
    col*=mix(.78,1.06,smoothstep(15.,20.,t));
    col*=1.-.58*smoothstep(.09,1.09,length(p));
    // Tiny defocused specks, each layer drifting at its own speed.
    for(int i=0;i<3;i++){
        float pl=float(i);
        vec2 st=p*(8.+pl*9.2)+vec2(t*(.075+.021*pl),-t*.116+pl*17.);
        vec2 ip=floor(st);
        vec3 rng=textureLod(grain,(ip+.5)*vec2(1./512.),0.).xyz;
        vec2 dp=fract(st)-.1-.8*rng.xy;
        float spot=dot(dp,dp);
        float r= (.033-pl*.009)*(.61+.84*hash(ip+17.4));
        float lum=exp2(-spot/(r*r))*smoothstep(.64,1.,rng.z)*(.24+.76*sq(sin(t*.53+rng.x*23.)));
        col+=vec3(.32,.67,.89)*lum*(.29+pl*.24);
    }
    frag=vec4(linearize(col),0.);
}