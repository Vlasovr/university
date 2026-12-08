"""Utility functions for LK01 DSP notebook.

This module contains helper functions to generate signals and plot
common DSP illustrations used in the lecture notebook. Functions are
typed and documented to follow Python norms and make the notebook
cells small and easy to read.
"""
from __future__ import annotations

from typing import Dict, Iterable, List, Sequence, Tuple

import numpy as np
import matplotlib.pyplot as plt
from scipy import signal

Array = np.ndarray


def time_array(fs: int, duration: float) -> np.ndarray:
    """Return a time array for given sampling frequency and duration."""
    return np.linspace(0, duration, int(fs * duration), endpoint=False)


def generate_waveforms(fs: int = 1000, duration: float = 1.0, freq: float = 5.0) -> Tuple[np.ndarray, Dict[str, Array]]:
    """Generate common test waveforms.

    Returns
    -------
    t
        Time vector.
    signals
        Dict with keys 'sine', 'square', 'sawtooth', 'triangle'.
    """
    t = time_array(fs, duration)
    sine = np.sin(2 * np.pi * freq * t)
    square = signal.square(2 * np.pi * freq * t)
    sawtooth = signal.sawtooth(2 * np.pi * freq * t)
    triangle = signal.sawtooth(2 * np.pi * freq * t, width=0.5)
    return t, {"sine": sine, "square": square, "sawtooth": sawtooth, "triangle": triangle}


def plot_signals(t: Sequence[float], signals: Sequence[Array], titles: Sequence[str], colors: Sequence[str], figsize: Tuple[int, int] = (10, 10)) -> None:
    """Plot multiple signals in a single column figure.

    Parameters
    ----------
    t
        Time vector.
    signals
        Sequence of arrays to plot.
    titles
        Titles for each subplot.
    colors
        Colors for each plot.
    """
    plt.figure(figsize=figsize)
    n = len(signals)
    for i, (sig, title, color) in enumerate(zip(signals, titles, colors)):
        ax = plt.subplot(n, 1, i + 1)
        ax.plot(t, sig, color, lw=2)
        ax.set_title(title)
        ax.grid(True)
        ax.set_ylabel("Амплитуда")
    plt.tight_layout()
    plt.show()


# Circle / phasor + sine

def phasor_and_sine(A: float = 1.0, omega: float = 1.0, theta: float = np.pi / 4, t_current: float = 0.0, t_factor: int = 2) -> None:
    """Draw a phasor (circular motion) and corresponding sine wave.

    Parameters are small and documented; this function is intended for
    use inside a notebook cell.
    """
    T = 2 * np.pi / omega
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 5))

    # Circle / phasor
    circle = plt.Circle((0, 0), A, color="blue", fill=False)
    ax1.add_artist(circle)
    ax1.set_xlim([-1.5 * A, 1.5 * A])
    ax1.set_ylim([-1.5 * A, 1.5 * A])
    ax1.set_aspect("equal", adjustable="box")
    ax1.set_title("Круговое движение")
    ax1.set_xlabel("X")
    ax1.set_ylabel("Y")
    ax1.grid(True, linestyle="--", alpha=0.6)

    x_p = A * np.cos(omega * t_current + theta)
    y_p = A * np.sin(omega * t_current + theta)
    ax1.plot(x_p, y_p, "ro")
    ax1.plot([0, x_p], [0, y_p], "k-")
    arc_angle = np.linspace(0, theta, 100)
    ax1.plot(0.5 * np.cos(arc_angle), 0.5 * np.sin(arc_angle), "k-")
    ax1.text(0.6, 0.1, r"$\theta$", fontsize=12)
    ax1.plot([-1.5 * A, x_p], [y_p, y_p], "k--", alpha=0.5)

    # Sine wave
    t_values = np.linspace(0, t_factor * T, 500)
    f_t = A * np.sin(omega * t_values + theta)
    ax2.plot(t_values, f_t, "r-")
    ax2.set_xlim([0, t_factor * T])
    ax2.set_ylim([-1.5 * A, 1.5 * A])
    ax2.set_title(r"Гармоническое колебание $f(t) = A \sin(\omega t + \theta)$")
    ax2.set_xlabel("Время (t)")
    ax2.set_ylabel("f(t)")
    ax2.grid(True, linestyle="--", alpha=0.6)

    ax2.plot([t_current, t_current], [y_p, y_p], "ko")
    ax2.plot([-0.5, t_current], [y_p, y_p], "k--", alpha=0.5)

    plt.tight_layout()
    plt.show()


# Pulse and damped sine

def rect_pulse(t: Array, center: float = 0.5, width: float = 0.1) -> Array:
    """Create a rectangular pulse centered at `center` with duration `width`."""
    return np.where(np.abs(t - center) < width / 2, 1.0, 0.0)


def damped_sine(t: Array, alpha: float = 5.0, freq: float = 5.0) -> Array:
    """Return a damped sine wave e^{-alpha t} sin(2 pi freq t)."""
    return np.exp(-alpha * t) * np.sin(2 * np.pi * freq * t)


def plot_pulse_and_damped(fs: int = 1000, duration: float = 1.0) -> None:
    """Plot a rectangular pulse and a damped sine for demonstration."""
    t = time_array(fs, duration)
    pulse = rect_pulse(t)
    damp = damped_sine(t)

    plt.figure(figsize=(10, 6))
    plt.subplot(2, 1, 1)
    plt.plot(t, pulse, "darkcyan", lw=3)
    plt.ylim(-0.2, 1.2)
    plt.title("Одиночный прямоугольный импульс (Rectangular Pulse)")
    plt.grid(True)

    plt.subplot(2, 1, 2)
    plt.plot(t, damp, "darkorange", lw=2)
    plt.title("Затухающий сигнал (Damped Sine)")
    plt.grid(True)

    plt.tight_layout()
    plt.show()


# Aliasing demonstrations

def aliasing_demo(f_signal: float = 10.0, f_sampling: float = 12.0, t_max: float = 1.0) -> None:
    """Show aliasing by sampling a continuous-time sine wave."""
    t_fine = np.linspace(0, t_max, 1000)
    y_fine = np.sin(2 * np.pi * f_signal * t_fine)

    t_samples = np.arange(0, t_max, 1 / f_sampling)
    y_samples = np.sin(2 * np.pi * f_signal * t_samples)

    plt.figure(figsize=(12, 6))
    plt.plot(t_fine, y_fine, label=f'Исходный сигнал ({f_signal} Гц)', alpha=0.3, color='gray')
    plt.scatter(t_samples, y_samples, color='red', label='Точки замера (Sampling)')
    plt.plot(t_samples, y_samples, '--', label='Восстановленный (алиасный) сигнал', color='blue')
    plt.title(f'Демонстрация алиасинга: $f_{{signal}}$={f_signal}Гц, $f_{{sampling}}$={f_sampling}Гц')
    plt.xlabel('Время (сек)')
    plt.ylabel('Амплитуда')
    plt.legend()
    plt.grid(True)
    plt.show()


def aliasing_examples(fs: float = 100.0, t_end: float = 0.5, f_low: float = 10.0, f_high: float = 90.0) -> None:
    """Plot sampling examples showing correct sampling and aliasing."""
    t_fine = np.linspace(0, t_end, 1000)
    t_samp = np.arange(0, t_end, 1 / fs)

    y_low_fine = np.sin(2 * np.pi * f_low * t_fine)
    y_high_fine = np.sin(2 * np.pi * f_high * t_fine)

    y_low_samp = np.sin(2 * np.pi * f_low * t_samp)
    y_high_samp = np.sin(2 * np.pi * f_high * t_samp)

    plt.figure(figsize=(12, 6))
    plt.plot(t_fine, y_low_fine, label=f'Исходный сигнал ({f_low} Гц)', alpha=0.3, color='gray')
    plt.scatter(t_samp, y_low_samp, color='darkgreen', s=15, label='Замеры (Samples)')
    plt.title('Корректная оцифровка (f < f_s/2)')
    plt.legend()
    plt.grid(True)

    plt.figure(figsize=(12, 6))
    plt.plot(t_fine, y_high_fine, label=f'Исходный сигнал ({f_high} Гц)', alpha=0.3, color='gray')
    plt.scatter(t_samp, y_high_samp, color='red', s=20, label='Замеры (Samples)')
    y_alias = np.sin(2 * np.pi * abs(f_high - fs) * t_fine)
    plt.plot(t_fine, -y_alias, '--', label='Восстановленный фантом (10 Гц)', color='blue')
    plt.title('Алиасинг')
    plt.legend()
    plt.grid(True)
    plt.show()


# Discrete-time examples and spectra

def discrete_signal_plots() -> None:
    """Plot example discrete signals and their simple spectral sticks."""
    n = np.arange(0, 32)
    a1 = 1.0
    x1 = a1 * np.sin(2 * np.pi * 1 / 32 * n)

    a2 = 0.4
    x2 = a2 * np.sin(2 * np.pi * 2 / 32 * n)

    x_sum = x1 + x2

    signals = [
        (x1, "$x_1(n)$", a1, 1, "a"),
        (x2, "$x_2(n)$", a2, 2, "b"),
        (x_sum, "$x_{sum}(n)$", [a1, a2], [1, 2], "c"),
    ]

    fig, axes = plt.subplots(3, 2, figsize=(12, 10))
    plt.subplots_adjust(hspace=0.5, wspace=0.3)

    for i, (data, name, amp, freq, label) in enumerate(signals):
        axes[i, 0].stem(n, data, basefmt="k-", linefmt="k--", markerfmt="ks")
        axes[i, 0].set_title(f"({label}) {name} во временной области")
        axes[i, 0].set_xlabel("Время (n)")
        axes[i, 0].set_ylim(-1.6, 1.6)
        axes[i, 0].grid(True, alpha=0.3)

        freq_axis = np.arange(0, 6)
        amps = np.zeros(6)

        if isinstance(freq, list):
            for f_i, a_i in zip(freq, amp):
                idx = int(round(f_i))
                if 0 <= idx < len(amps):
                    amps[idx] = a_i
        else:
            idx = int(round(freq))
            if 0 <= idx < len(amps):
                amps[idx] = amp

        axes[i, 1].stem(freq_axis, amps, basefmt="k-", linefmt="k-", markerfmt="ks")
        axes[i, 1].set_title(f"$X_{label}$(m) в частотной области")
        axes[i, 1].set_xticks(freq_axis)
        axes[i, 1].set_xticklabels(['0', 'f0', '2f0', '3f0', '4f0', '5f0'])
        axes[i, 1].set_xlabel("Частота")
        axes[i, 1].set_ylim(0, 1.2)
        axes[i, 1].grid(True, alpha=0.3)

    plt.show()


__all__ = [
    "time_array",
    "generate_waveforms",
    "plot_signals",
    "phasor_and_sine",
    "plot_pulse_and_damped",
    "aliasing_demo",
    "aliasing_examples",
    "discrete_signal_plots",
    "rect_pulse",
    "damped_sine",
]
