shader_type canvas_item;
// 색 단계 축소 + 4x4 디더링 + 비네트 + 필름 잡음
uniform vec2 res = vec2(480.0, 300.0);
uniform float red = 0.0;
uniform float sat = 1.0;
uniform float gain = 1.0;
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.98, 78.23))) * 43758.54); }
float b2(vec2 a) { a = floor(a); return fract(a.x / 2.0 + a.y * a.y * 0.75); }
void fragment() {
	vec2 p = floor(UV * res), q = UV - 0.5;
	vec3 c = texture(TEXTURE, (p + 0.5) / res).rgb * gain;
	c = mix(vec3(dot(c, vec3(0.3, 0.59, 0.11))), c, sat);
	c *= 1.0 - dot(q, q) * 1.0;
	c += (hash(p + floor(mod(TIME, 60.0) * 18.0)) - 0.5) * 0.028;
	c = mix(c, vec3(c.r * 1.6 + 0.12, c.g * 0.25, c.b * 0.25), red);
	c = floor(c * 31.0 + b2(p * 0.5) * 0.25 + b2(p)) / 31.0;
	COLOR = vec4(c, 1.0);
}
