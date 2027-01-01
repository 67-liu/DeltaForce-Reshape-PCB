#version 430
#include
in vec2 uv;
in vec3 view,normal,loc;
out vec4 frag;
uniform float focus,aperture,field;
uniform int matid;
uniform sampler2D topTex,botTex,netTex,edgeTex;
uniform mat4 modelview;
const vec3 gold=vec3(1.,.713,.295);
const vec3 ice=vec3(.37,.77,1.0);
const vec2 origin=vec2(260.5,38.5);
const float PI=3.14159265;
float wipe(vec2 p){
    // Two fronts measured from the actual finger aperture. Accelerate across the handle.
    float progress=max(0.,t-16.);
    // Camera clock continues as before. First persistent cyan colour at frame 975.
    progress-=.113*smoothstep(0.,.18,progress)*(1.-smoothstep(.20,.93,progress));
    float off=p.x-origin.x;
    float left=pow(progress,1.18)*55.;
    float right=pow(progress,1.12)*100.;
    float r=mix(left,right,smoothstep(-1.,1.,off));
    float w=abs(off)+abs(p.y-38.5)*.41+.72*sin(p.y*.82+.69*p.x)+1.5*cos(p.y*.51)-r;
    return (t<15.89)?99.:((t>=19.96)?-99.:w-min(28.,progress*60.));
}
void main(){
    vec3 N=normalize(normal);vec3 V=normalize(-view);
    vec2 p=uv*vec2(540,84);
    vec2 scr=gl_FragCoord.xy/resolution;
    vec2 rel=p-origin;
    float rad=length(rel),a=atan(rel.y,rel.x);
    float angle=(t<14.)?PI*(.46+.27*(t-12.)):PI*(1.00+.94*(t-14.));
    float ringFlash=power(cos(a-angle),98.)*(1.-smoothstep(16.,16.2,t))*smoothstep(11.8,12.,t);
    float ring=1.-smoothstep(29.9,36.,rad);
    float rimCoord=dot(vec2(.67,.743),scr-.5);
    float drift=sin(t*2.12+.13);
    float sweep=gauss(6.6*(rimCoord-.48*sin(t*1.85-.7)));
    vec3 grainV=texture(grain,p*.0875).xyz-.5;
    vec3 grainW=texture(grain,p*vec2(.009,.19)+.17).xyz-.5;
    float n=grainV.x+.24*grainW.y;
    float n2=texture(grain,p*.0187).y-.5;
    vec3 Nm=normalize(N+.037*grainV+.013*grainW);
    vec3 R=reflect(-V,Nm);
    float facing=sat(dot(N,V));
    float fres=power(1.-facing,3.);
    float fres2=power(1.-facing,1.5);
    float nd=.5+.5*dot(N,normalize(vec3(-.5,.44,.81)));
    // Graded environment lamps reflected about the true surface normal.
    float strip=gauss((R.x+.54*R.y-.58*sin(t*1.77-.6))*7.);
    float broad=gauss((R.y-.2*R.x-.5*cos(.86*t))*2.4);
    float panel=gauss((R.x*.75-R.y*.64+.49*cos(t*.93))*3.3);
    float hero=smoothstep(19.93,20.,t);
    float beatAmp=impulse();
    float white=strip*.6+panel*.26+sweep*.46;
    vec3 under=vec3(.007,.03,.065);
    float co=clamp((1.-focus/max(-view.z,.01))*aperture,-.032,.032);
    float matte=0.;
    vec3 col;
    if(matid==2 || matid==3){
        // Bare milled FR4 core, solder mask lips and aperture walls.
        float depth=abs(loc.z)/.8;
        float lam=.54+.46*cos(loc.z*54.+n2*.54);
        vec2 yarn=vec2(atan(rel.y,rel.x)*30.,loc.z);
        float fibre=.63+.18*sin(loc.z*64.+grainV.z*.3+sin(p.x*4.)*.5)+.15*n+.19*n2+.12*sin(61.*p.x+loc.z*11.);
        float edge=smoothstep(.81,.988,depth);
        vec3 warm=vec3(.77,.65,.468);
        vec3 surface=warm*(.48+.43*fibre);
        surface*=.76+.24*lam;
        if(matid==3)surface=vec3(.88,.94,1.);
        float sideKey=sat(dot(N,normalize(vec3(-.68,.25,.21))));
        vec3 lighting=(vec3(.28,.32,.44)+vec3(.55,.69,.83)*sideKey+.2*panel+.17*sweep);
        float oc=mix(1.,.7,1.-smoothstep(23.,24.,rad));
        col=linearize(surface*lighting*(1.+.17*edge)*oc);
        col+=linearize(vec3(.10,.19,.31))*(.4+.7*broad)*(.32+edge);
        col+=vec3(.22,.42,.65)*sq(edge)*(.11+.35*strip+.18*panel+.2*sweep);
        col*=.72+hero*.16+.5*ringFlash;
    }else if(matid==4){
        // True 46 mask openings per face. Enig contacts catch a narrow moving softbox.
        float w=smoothstep(11.85,12.,t)*(1.-smoothstep(16.,17.,t));
        float halo=gauss((rad-29.8)*.95);
        float flash=ringFlash*halo;
        float high=.54*gauss((p.x-83.-(t-.09)*8.38)*1.18)*(1.-step(2.,t));
        float scat=.12*n+.11*grainW.x+.09*n2;
        vec2 inset=vec2(rad-29.8,fract((a+PI*.5)*6.36619772+.5)*4.681-.5*4.681);
        float edgeContact=length(inset);
        float bevel=smoothstep(.68,.985,edgeContact)*ring;
        float glitter=gauss(7.*(dot(inset,vec2(.82,.34))+.64*sin(t*5.2)));
        float key=.164+.34*panel+.24*broad+.195*sweep+.77*strip+1.11*flash+high;
        key*=1.+ring*.26*sin(5.*a+t*3.)+.18*glitter*ring;
        key*=1.-.30*bevel;
        col=vec3(1.,.57,.14)*key*(.98+scat);
        col+=vec3(.88,.76,.55)*power(strip,3.)*.38+vec3(.68,.49,.25)*flash*1.10;
        col+=vec3(1.,.65,.29)*bevel*sat(dot(inset,vec2(.56,.84)))*.6;
        col+=vec3(.52,.59,.61)*power(sat(.5*key),2.);
        col*=.93+.3*beatAmp;
    }else{
        vec3 art;
        if(matid==0)art=texture(topTex,uv).rgb;
        else art=texture(botTex,uv).rgb;
        vec2 edge=texture(edgeTex,uv).rg*2.428571;
        float pix=max(.022, max(length(dFdx(p)),length(dFdy(p))));
        float sideMask=1.-smoothstep(0.,.14+pix*.78,edge.x);
        float padMask=1.-smoothstep(0.,.115+pix*.45,edge.y);
        float shade=1.-smoothstep(0.,.32,edge.y);
        vec2 info=texture(netTex,uv).rg;
        float sd=info.x;
        float line=1.-smoothstep(-.65*pix,.65*pix,sd);
        float lineShadow=1.-smoothstep(-pix,.094+pix,sd);
        float dtime=t-info.y;
        float etched=smoothstep(-.003,.005,dtime)*line;
        float wc=wipe(p);
        float ink=1.-smoothstep(-7.,2.,wc);
        // Initial desaturated metallised drawing uses the PCB art itself as a relief map.
        float y=dot(art,vec3(.24,.61,.15));
        float gMark=smoothstep(.04,.25,art.r-art.b)*smoothstep(.38,.71,art.g)*smoothstep(.5,.79,art.r);
        float glyph=smoothstep(.73,.91,art.g)*smoothstep(.69,.86,art.r);
        float detail=(1.-glyph*.87)*(1.-lineShadow)*smoothstep(.08,.36,y);
        float baseLight=.61+.20*drift+.28*sweep+.3*panel;
        vec3 base=vec3(.038,.056,.083)*(.82+baseLight*.35);
        base+=vec3(.023,.042,.071)*detail+vec3(.016,.027,.046)*y;
        base+=vec3(.013,.023,.031)*smoothstep(.07,.16,art.b);
        float scale=pow(sat(field/160.),.5);
        base*=1.+.23*n+.112*n2;
        base+=vec3(.014,.022,.029)*(.42*grainW.x+.2*sin(p.x*8.)*sin(p.y*8.))*(1.-hero);
        base*=1.-.32*lineShadow;
        vec3 specBase=vec3(.094,.165,.26)*(.1+.90*panel)*(.35+.38*detail);
        float g= .74+.35*white+.20*broad+.14*n+.08*n2;
        base+=specBase;
        base=mix(base,vec3(.71,.455,.174)*g,gMark*.96);
        float zone=gauss((rad-26.1)*.8)+.46*gauss((rad-33.4)*2.8);
        base+=vec3(.095,.17,.225)*zone*smoothstep(11.99,12.17,t)*(.64+.65*ringFlash);
        col=linearize(base)*(.78+.35*beatAmp+.16*broad);
        // Precise tracing over the 25 original vectors; the color returns with the real print.
        vec2 ngrad=vec2(dFdx(sd),dFdy(sd))/(pix+.005);
        float foilEdge=dot(ngrad,vec2(-.79,.6))*gauss((sd+.064)/(.046+pix*.5));
        float engraving=gauss((sd-.067)/(.07+pix*.33));
        col*=1.-.47*engraving;
        vec3 foil=vec3(1.,.51,.098)*(.64+.48*strip+.44*sweep+.21*n+.29*panel+.72*foilEdge+.13*sin(1.47*p.x+.15*p.y+2.*t));
        col=mix(col,foil+vec3(.73,.77,.57)*pow(max(0.,foilEdge),2.),etched);
        col+=vec3(.3,.13,.022)*etched*sat(1.-abs(dtime)*6.)*exp(-max(0.,sd)*8.);
        col+=vec3(.06,.032,.005)*lineShadow*etched*(1.+beatAmp);
        // Mirror ink and grazing highlights on the final artwork. No fake thickness or luminous LEDs.
        vec3 baked=linearize(art)*(.89+.16*nd+.11*sweep+.07*beatAmp+.065*n-.26*fres2);
        baked+=vec3(.014,.036,.057)*(.31+.36*broad+.96*panel)*(.32+.68*gMark);
        baked+=vec3(.15,.18,.22)*sq(white)*(.084+.15*fres2+.05*gMark);
        baked+=vec3(.004,.012,.025)*(n+.26*n2);
        col=mix(col,baked,ink);
        // Chromatic ink meniscus and wavefront.
        float band=gauss((wc+1.)*.55);
        col+=vec3(.09,.5,.66)*band*(.6+.7*y);
        col+=vec3(.04,.09,.18)*gauss((wc+3.)*.17);
        float shell=gauss((wc-1.3)/.43);
        col+=vec3(.36,.62,.84)*shell;
        // Clear coat specular and clipped white photoresist at the actual board boundary.
        float sky=gauss(5.*(R.x-.58*R.y+.3*sin(t*1.67)));
        float specular=gauss((R.x-.34*R.y-.62*sin(t*2.25))*11.);
        float rep=dot(vec2(dFdx(y),dFdy(y)),vec2(-.54,.82));
        float relief=clamp(rep/max(.075,pix),-.70,.70)*(1.-line);
        col+=mix(vec3(.043,.069,.103),vec3(.085,.135,.169),ink)*relief*(.7+.26*sky);
        col+=vec3(.09,.17,.32)*(.09*specular+.023*(.55+n2)+.23*fres)*(.59+.36*sky+.31*sweep);
        col+=vec3(.019,.028,.049)*(n*.32+n2*.13)*(1.-.90*ink);
        col+=vec3(.013,.024,.048)*(.49+strip)*gauss((R.y+R.x*.53-.43*cos(t*1.65))*11.);
        col+=vec3(.135,.32,.56)*fres*(.11+.18*panel+.25*strip);
        col+=vec3(.065,.182,.34)*(.22*strip+.10*panel+.145*sweep)*(.26+.55*fres)*(1.-ink);
        col*=1.-.4*shade;
        col+=vec3(.09,.14,.19)*padMask*(panel+.12+strip+.72*ringFlash);
        col+=vec3(.16,.47,.71)*sideMask*(.35+.68*sweep+.4*strip+.14*panel+.34*ink);
        col+=vec3(.04,.095,.165)*(1.-smoothstep(0.,.75,edge.x))*(.17+.24*sweep+.54*strip);
        float light=.92+.085*cos(.22*p.y+.054*p.x+t*1.7)+.14*panel;
        col*=mix(light,1.,ink);
        float swipe=gauss((p.x-(t-19.88)*535.+.25*p.y)/24.)*hero;
        col+=vec3(.041,.069,.109)*swipe*(.65+y);
        float gleam=gauss((t-24.94)*3.1)*gauss((dot(scr,vec2(.59,.81))-.67)*8.5);
        col+=vec3(.026,.045,.064)*gleam;
    }
    frag=vec4(max(col,vec3(0.)),co);
}