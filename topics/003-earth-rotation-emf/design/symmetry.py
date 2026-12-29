"""Planning check: which offsets an uneven Seebeck coefficient s(z) gives when both ends are at
the same temperature. V = integral of s dT/dz between the clips. z runs along the shell, -1 to 1.
turn: shell, clips and meter turn by 180 deg in fixed surroundings. swap: only the shell is reversed."""
import numpy as np

z = np.linspace(-1, 1, 20001)
s = {"even s (middle differs)": 1.0 * (abs(z) < 0.5), "odd s (one half differs)": np.tanh(5 * z)}
T = {"even T (middle warm)": 1 - z**2, "odd T (one half warm, other cold)": np.sin(np.pi * z)}


def volt(s_, T_):
    return np.sum(0.5 * (s_[1:] + s_[:-1]) * np.diff(T_))


for a, s_ in s.items():
    for b, T_ in T.items():
        print(f"{a:26s}{b:36s} start {volt(s_, T_):+.2f}  turn {volt(s_, T_[::-1]):+.2f}  swap {volt(s_[::-1], T_):+.2f}")
