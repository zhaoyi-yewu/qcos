<!-- 由 demo2md.py 从 oqc_pulse/demo.py 转换 -->

![](../_static/demonstration_assets/oqc_pulse/qubit_rotation.png)

```
Driving a transmon qubits leads to a spiral movement on the Bloch sphere in the lab frame. It results from a constant Z-axis precession together with the Rabi oscillation from the drive on resonance.
```

We can see that for a fixed time, we land on different longitudes on the Bloch sphere for different phases $\\phi.$
This means that we can control the rotation axis of the logical gate by setting the phase $\\phi$
of the drive. Another way of seeing this is by fixing the pulse duration and looking at the
final state for different amplitudes and two phases shifted by $\\pi/2.$

We change the `callable` of the time-dependent Hamiltonian and
now can control both amplitude (p[0]) and phase (p[1]).

![](../_static/demonstration_assets/oqc_pulse/qubit_rotation2.png)

```
Results on the Bloch sphere after driving with different amplitudes and phases. Setting the phase $\phi$ leads to different rotation axes.
```

So far, we have looked at transmon physics in the so-called lab frame. Another common way of understanding transmon physics
is via the Hamiltonian expressed in the `qubit frame,` which rotates at the qubit frequency.
We can change frames via the unitary transformation
$R = e^{-i \\frac{\\omega}{2}Z}$ that leads to the transformed Hamiltonian $\\tilde{H}(t) = i R R^\\dagger + R H R^\\dagger.$
In the rotating wave approximation (RWA) and on resonance ($\\omega = \\nu$), this yields

This is another way of seeing how setting the phase $\\phi$ controls the rotation axis of the qubit.
In particular, we see how $\\phi = 0$ ($\\pi/2$) leads to a $X$ ($Y$) rotation.
For a detailed derivation of the qubit frame Hamiltonian above, see reference [^Krantz], section IV, D1 (eq. (79) onwards).

## Rabi Oscillation Calibration

We now want to drive a qubit on OQC's Lucy by sending custom pulses via PennyLane.
For better comparability with classical simulations, we calibrate the attenuation $\\xi$ between the device voltage output $V_0$
and the actual voltage $V\_\\text{device} = \\xi V_0$ that the the superconducting qubit receives.
The attenuation $\\xi$ accounts for all losses between the arbitrary waveform generator (AWG) that outputs the signal in
the lab at room temperature and all wires that lead to the cooled down chip in a cryostat.

We start by setting up the real device and a simulation device and perform all measurements on qubit 5.

We again define the drive Hamiltonian in PennyLane, where we control the constant amplitude and phase, set by the callable
constant function :func:`~.pennylane.pulse.constant`.
For execution on the device, we need specific Hamiltonian objects for transmon qubit devices. In particular, we use
:func:`~.pennylane.pulse.transmon_interaction` and :func:`~.pennylane.pulse.transmon_drive`.

This corresponds to the Z term for a single qubit with no interactions.

We are going to fit the resulting Rabi oscillations to a sinusoid. For this we use
a little helper function.

We can now execute the same constant pulse for different evolution times and see Rabi oscillation
in the evolution of $\\langle Z \\rangle.$

And we compare that to the same pulses in simulation.

![](../_static/demonstration_assets/oqc_pulse/calibration0.png)

```
Calibrating the attenuation of the amplitude on the real device. We see much slower Rabi oscillations compared to simulation because on the real device, the amplitude that arrives at the qubit is attenuated.
```

We see that the oscillation on the real device is significantly slower due to the attenuation.
We can estimate this attenuation by the ratio of the measured Rabi frequency for the simulation and device execution.

0.14315176924173267

![](../_static/demonstration_assets/oqc_pulse/calibration1.png)

```
Taking into account the attenuation, we get a much better match between simulation and hardware execution.
```

## X-Y Rotations

We now want to experiment with performing X- and Y-rotations by setting the phase.
For that, we compute expectation values of $\\langle X \\rangle$, $\\langle Y \\rangle,$ and $\\langle Z \\rangle$
while changing the phase $\\phi$ at a fixed duration of $15 \\text{ ns}$ and output amplitude of $0.3$ (arbitrary unit $\\in [0, 1]$).

For more realistic simulations, we attenuate the (constant) amplitude

With the attenuation explicitly taken into account, we can now achieve a good comparison
between simulation and device execution.

![](../_static/demonstration_assets/oqc_pulse/calibration2.png)

```
By changing the phase of our constant drive, we arrive on different longitudes on the Bloch sphere. The rotation angle, given by the constant amplitude and pulse duration, is constant as indicated by the Z component.
```
