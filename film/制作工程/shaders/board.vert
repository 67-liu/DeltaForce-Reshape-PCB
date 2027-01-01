#version 430
in vec3 pos,nor;
in vec2 tex;
out vec2 uv;
out vec3 view,normal,loc;
uniform mat4 modelview,projection;
void main(){
    uv=tex; loc=pos;
    view=(modelview*vec4(pos,1.)).xyz;
    normal=mat3(modelview)*nor;
    gl_Position=projection*vec4(view,1.);
}