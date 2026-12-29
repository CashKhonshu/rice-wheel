#version 440
// The frozen old look with a round hole. Built with: qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 -o hole.frag.qsb hole.frag
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float radius;
    float px;
    vec2 size;
    vec2 centre;
};
layout(binding = 1) uniform sampler2D source;

void main() {
    float d = distance(qt_TexCoord0 * size, centre) - radius;
    float a = radius > 0. ? smoothstep(-px, px, d) : 1.;
    float shadow = .26 * exp(min(d, 0.) / 26.); // the old sheet lies on top of the new one
    fragColor = (texture(source, qt_TexCoord0) * a + vec4(0., 0., 0., shadow) * (1. - a)) * qt_Opacity;
}
