#version 440
// One block of the wheel with its shadow. Built with: qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 -o block.frag.qsb block.frag
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float size;       // side of the item
    float inner;      // radii
    float outer;
    float mid;        // direction the block points in
    float span;       // half its angle
    float gap;        // between two blocks
    float crop;       // side of the part of the picture that is shown
    float aspect;     // picture width / height, 0: plain colour
    float px;         // one screen pixel
    vec4 fill;
};
layout(binding = 1) uniform sampler2D source;

float shape(vec2 p) { // distance to the edge, negative inside
    vec2 dir = vec2(cos(mid), sin(mid));
    vec2 q = vec2(dot(p, dir), abs(dot(p, vec2(-dir.y, dir.x))));
    return max(max(length(p) - outer, inner - length(p)), dot(q, vec2(-sin(span), cos(span))) + gap * .5);
}
float soft(float d, float s) { return 1. - smoothstep(-2. * s, 2. * s, d); }

void main() {
    vec2 p = (qt_TexCoord0 - .5) * size;
    float d = shape(p), a = clamp(.5 - d / px, 0., 1.);
    vec3 c = mix(fill.rgb, vec3(.9, .9, .918), aspect > 0. ? 0. : clamp(1.5 + d / px, 0., 1.)); // hairline on plain blocks
    if (aspect > 0.) {
        vec2 from = p - (inner + outer) * .5 * vec2(cos(mid), sin(mid));
        c = texture(source, .5 + from / crop * (aspect > 1. ? vec2(1. / aspect, 1.) : vec2(1., aspect))).rgb * .88;
    }
    float shadow = 1. - (1. - .16 * soft(shape(p - vec2(0., 16.)), 16.)) * (1. - .14 * soft(shape(p - vec2(0., 3.)), 4.));
    fragColor = (vec4(c, 1.) * a + vec4(.1, .1, .133, 1.) * shadow * (1. - a)) * qt_Opacity;
}
