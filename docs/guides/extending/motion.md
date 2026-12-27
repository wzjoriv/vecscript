# Animations, events and interpolators

What moves, what starts it, and how values blend between keyframes. {doc}`../animation` and
{doc}`../scenes-and-video` cover using them.

## Animations and events

Animations and events are taught beside the built-in ones:

- Keyframe animations (`@vs.registry.animation`, reached as `el.animate.<name>()`):
  [Presets of your own](../animation.md#presets-of-your-own).
- Per-frame animations (`@vs.registry.animation(per_frame=True)`, Python a scene runs every frame):
  [Per-frame animations](../scenes-and-video.md#per-frame-animations).
- Events (`vs.registry.event("longpress", svg_event="mousedown")`):
  [Started by a click or hover](../animation.md#started-by-a-click-or-hover).

A package that ships a per-frame animation through the `vecscript.animation` entry-point group marks the
function with `per_frame = True` itself, which is what the decorator does.

## Interpolators

Tweens, morphs, `vs.ops.interpolate` and baked scenes blend two values with an interpolator. vecscript knows
numbers, points, colors, matrices and path data; register one for a value type of your own with `kind=`
(a class, whose instances match), or for one attribute with `attribute=`. Yours are tried before the
built-in ones:

```python
import vecscript as vs


class Temperature:
    def __init__(self, celsius: float) -> None:
        self.celsius = celsius

    def __repr__(self) -> str:
        return f"Temperature({self.celsius})"


@vs.registry.interpolator(kind=Temperature)
def temperature(a: Temperature, b: Temperature, t: float) -> Temperature:
    return Temperature(a.celsius + (b.celsius - a.celsius) * t)


print(vs.ops.interpolate(Temperature(10), Temperature(30), 0.25))


@vs.registry.interpolator(attribute="opacity")
def stepped_opacity(a: float, b: float, t: float) -> float:
    return round(a + (b - a) * t, 1)


faint = vs.circle(10, 10, 5, opacity=0.1)
solid = vs.circle(10, 10, 5, opacity=0.9)
between = vs.ops.interpolate(faint, solid, 0.33)
print(between.get("opacity"))   # blended with stepped_opacity
vs.registry.interpolator.unregister("temperature")
vs.registry.interpolator.unregister("stepped_opacity")
vs.show(faint, between, solid)
```

