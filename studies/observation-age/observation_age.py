"""Standalone timing calculation. Prints CSV, uses no hardware or network."""
import csv
import math
import sys

# Rumi's deterministic fixture. Entries give x in mm, v in mm/s,
# a in mm/s² and coefficient of restitution. Reflect the final 20 rows.
INPUTS = [
    ('center', 0, 0, 0, 0.2),
    ('rim', 3, 0, 0, 0.2),
    ('near_edge', -1.5, 0, 0, 0.2),
    ('offset', 3.75, 0, 0, 0.2),
    ('approaching', -4, 8, 0, 0.2),
    ('leftward', -1, -8, 0, 0.2),
    ('rightward', 0, 8, 0, 0.2),
    ('slowing', 1, -10, 22, 0.2),
    ('springy', 0, 0, 0, 0.6),
    ('recovered_window', 1, 6, 0, 0.2),
    ('probe_a', -3.83, 1.3, -19.1, 0),
    ('probe_b', 2.14, 2.1, -20.0, 0.12),
    ('probe_c', -2.97, 3.4, -21.6, 0.21),
    ('probe_d', 0.57, 3.9, -17.7, 0.29),
    ('probe_e', -1.41, 5.7, -21.1, 0.33),
    ('probe_f', 1.88, 5.1, -15.8, 0.4),
    ('probe_g', -0.33, 8.4, -22, 0.44),
    ('probe_h', 3.79, 7.3, -16.4, 0.5),
    ('probe_i', -3.26, 9.8, -18.7, 0.56),
    ('probe_j', 0.62, 8.9, -14.9, 0.6),
    ('probe_k', 4, 10, 22, 0.08),
    ('probe_l', -4, 10, 0, 0.25),
    ('probe_m', 3.22, 1.9, 4.6, 0.37),
    ('probe_n', -3.49, 7.8, 12.5, 0.43),
    ('probe_o', -1.94, 2.4, 16.9, 0.51),
    ('probe_p', 0.14, 0.6, 0.4, 0.58),
    ('probe_q', 2.01, 0, 0, 0.14),
    ('probe_r', -2.87, 0, 19.5, 0.36),
    ('probe_s', 0.03, 9.4, -14.7, 0.53),
    ('probe_t', -0.04, 0.11, -0.02, 0.59),
]
SCENES = INPUTS[:10]
for name, x, v, a, e in INPUTS[10:]:
    SCENES.extend([(name, x, v, a, e), (name + "_mirror", -x, -v, -a, e)])

OPEN = .540
DROP = OPEN + .12355
G = 9810.
SCALE = 200.
COUNT = math.pi / 2048
ACC = COUNT * 25400
SPEED = math.radians(60) / .192
LAG = .070


def path(samples, lead):
    """Three successively refined cubic Bezier curves, each aimed at OPEN."""
    position, velocity, peak = -25., 0., 0.
    curves = []
    horizon = OPEN + lead
    for i, value in enumerate(samples):
        start = i * .2
        length = OPEN - start
        used = min(.2, length)
        # Fit a constant, then a line, then a parabola using past readings.
        slope = (samples[1] - samples[0]) / .2 if i >= 1 else 0.
        bend = (value - 2*samples[1] + samples[0]) / .08 if i == 2 else 0.
        aim = samples[0] + horizon*(slope + bend*(horizon-.2))
        end_speed = slope + bend*(2*horizon-.2)
        p = position
        q = p + length*velocity/3
        r = aim - length*end_speed/3
        curves.append((start, length, p, q, r, aim))
        # A cubic's acceleration is linear over the executed interval.
        for u in (0., used / length):
            acc = 6*((1-u)*(p-2*q+r) + u*(q-2*r+aim)) / length**2
            peak = max(peak, abs(acc))
        w = 1-u
        position = w**3*p + 3*w*u*(w*q+u*r) + u**3*aim
        velocity = 3*(w*w*(q-p) + 2*w*u*(r-q) + u*u*(aim-r))/length

    def reference(t):
        if t >= OPEN:
            return aim + end_speed*(t-OPEN)
        s, duration, b0, b1, b2, b3 = curves[int(t >= .2) + int(t >= .4)]
        z = (t-s) / duration
        h = 1-z
        return b0*h**3 + 3*h*z*(h*b1 + z*b2) + b3*z**3

    return reference, aim, end_speed, peak


def pan_at_release(reference):
    """Rate-limited angular reference with first-order position response."""
    angle = tracked = math.asin(reference(0.) / SCALE)
    speed = 0.
    for ms in range(math.ceil(1000*DROP)):
        if ms % 6 == 0:
            want = round(math.asin(reference(ms/1000) / SCALE)/COUNT) * COUNT
        dt = min(.001, DROP-ms/1000)
        # Permit enough room to brake at ACC after this trapezoidal step.
        delta = want - (angle + speed*dt/2)
        dv = ACC * dt
        u = math.sqrt(dv*dv/4 + 2*ACC*abs(delta)) - dv/2
        v = math.copysign(min(u, SPEED), delta)
        v = min(speed+dv, max(speed-dv, v))
        rate = (v + speed)/2
        # Exact first-order response to a linear reference in this step.
        tracked += rate*dt + math.expm1(-dt/LAG)*(tracked-angle+rate*LAG)
        angle += rate*dt
        speed = v
    return SCALE*math.sin(tracked), SCALE*math.cos(tracked)*(angle-tracked)/LAG


def settles(release, bounce):
    """Check vertical position and speed at all nine hold times."""
    duration = math.sqrt(30/G)  # 3 mm above rim plus 12 mm socket
    start = release + duration
    launch = bounce * G * duration
    for tick in range(800, 961, 20):
        t = tick / 1000
        while launch**2 >= .002*G and start + 2*launch/G <= t:
            start += 2*launch/G
            launch *= bounce
        if launch**2 < .002*G:
            return True
        elapsed = t - start
        if elapsed*(launch-G*elapsed/2) > .2 or abs(launch-G*elapsed) > 10:
            return False
    return True


def trial(scene, delay_ms, treatment, model):
    name, x, v, a, bounce = scene
    shift = 0. if treatment == 'frozen' else delay_ms/1000
    # Actual initial scene advances once, with the same trajectory thereafter.
    ax = x + v*shift + a*shift*shift/2
    av = v + a*shift
    ox, ov = (ax, av) if treatment == 'fresh' else (x, v)
    samples = [round(ox+ov*t+a*t*t/2, 1) for t in (0., .2, .4)]
    command, at_open, speed, peak = path(samples, shift if treatment == 'predict' else 0.)
    release = OPEN
    if model == 'fitted':
        at_open, speed = pan_at_release(command)
        release = DROP
    fall = math.sqrt(6/G)
    hit = release + fall
    error = abs(at_open + fall*speed - (ax + av*hit + a*hit*hit/2))
    result = 'entry' if error > 2 else 'pass' if settles(release, bounce) else 'settling'
    return name, result, round(error, 6), round(peak, 6)


def report(detail):
    out = csv.writer(sys.stdout, lineterminator='\n')
    shared = ['model', 'age_ms', 'treatment']
    out.writerow(shared + (['scene','result','rim_error_mm','peak_mm_s2'] if detail else
                           ['pass','entry_miss','failed_to_settle','peak_mm_s2']))
    for model in ('ideal', 'fitted'):
        for age in (0,100,200):
            for kind in ('frozen','stale','predict','fresh'):
                rows = [trial(s, age, kind, model) for s in SCENES]
                if detail:
                    for row in rows:
                        out.writerow([model, age, kind, *row])
                else:
                    labels = [r[1] for r in rows]
                    out.writerow([model, age, kind, labels.count('pass'), labels.count('entry'),
                                  labels.count('settling'), max(r[3] for r in rows)])


if __name__ == '__main__':
    report('--detail' in sys.argv)
