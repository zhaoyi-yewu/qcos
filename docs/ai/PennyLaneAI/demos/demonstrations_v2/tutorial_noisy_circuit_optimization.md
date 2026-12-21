<!-- 由 demo2md.py 从 tutorial_noisy_circuit_optimization/demo.py 转换 -->

Optimizing noisy circuits with Cirq

![](../_static/demonstration_assets/noisy_circuit_optimization/noisy_qubit.png)

Until we have fault-tolerant quantum computers,
we will have to learn to live with noise. There are lots of exciting
ideas and algorithms in quantum computing and quantum machine learning,
but how well do they survive the reality of today's noisy devices?

## Background

Quantum pure-state simulators are great and readily available in
a number of quantum software packages.
They allow us to experiment, prototype, test, and validate algorithms
and research ideas—up to a certain number of qubits, at least.

But present-day hardware is not ideal. We're forced to confront
decoherence, bit flips, amplitude damping, and so on. Does the
presence of noise in near-term devices impact their use in,
for example,
[variational quantum algorithms](/glossary/variational_circuit)?
Won't our models, trained so carefully in simulators, fall apart
when we run on noisy devices?

In fact, there is some optimism that variational algorithms may be
the best type of algorithms on near-term devices, and could
have an in-built adaptability to noise that more rigid
textbook algorithms do not possess.
Variational algorithms are somewhat robust against the fact
that the device they are run on may not be ideal. Being variational
in nature, they can be tuned to "work around" noise to some extent.

Quantum machine learning leverages a lot of tools from its
classical counterpart. Fortunately, there is great evidence that
machine learning algorithms can not only be robust to noise, but
can even benefit from it!
Examples include the use of
`reduced-precision arithmetic in deep learning <https://dl.acm.org/doi/abs/10.5555/3045118.3045303>`_,
the strong performance of
`stochastic gradient descent <https://en.wikipedia.org/wiki/Stochastic_gradient_descent>`_,
and the use of "dropout" noise to
`prevent overfitting <https://www.cs.toronto.edu/~hinton/absps/JMLRdropout.pdf>`\_.

With this evidence to motivate us, we can still hope to find,
extract, and work with the underlying quantum "signal"
that is influenced by a device's inherent noise.

## Noisy circuits: creating a Bell state

Let's consider a simple quantum circuit which performs a standard
quantum information task: the creation of an entangled
state and the measurement of a
`Bell inequality <https://en.wikipedia.org/wiki/Bell%27s_theorem>`\_
(also known as the
`CHSH inequality <https://en.wikipedia.org/wiki/CHSH_inequality>`\_).

Since we'll be dealing with noise, we'll need to use a simulator
that supports noise and density-state representations of quantum
states (in contrast to many simulators, which use a pure-state
representation).

Fortunately, `Cirq <https://cirq.readthedocs.io>`\_ provides mixed-state
simulators and noisy operations natively, so we can use the
`PennyLane-Cirq plugin <https://pennylane-cirq.readthedocs.io>`\_
to carry out our noisy simulations.

The output here is $2\\sqrt{2},$ which is the maximal value of the
CHSH inequality. States which have a value
$\\langle CHSH \\rangle \\geq 2$ can safely be considered
"quantum".

Now let's turn up the noise! 📢 📢 📢

Cirq provides a number of noisy channels that are not part of
PennyLane core. This is no issue, as the
`PennyLane-Cirq <https://pennylane-cirq.readthedocs.io>`\_
plugin provides these and allows them to be used directly in PennyLane
circuit declarations.

PennyLane operations and external framework-specific operations can be
interwoven freely in circuits that use that plugin's device
for execution.
In this case, the Cirq-provided channels can be used with
Cirq's mixed-state simulator.

We'll use the `BitFlip` channel, which has the effect of
randomly flipping the qubits in the computational basis.

By adding the bit-flip noise, we have degraded the value of the
CHSH observable. The first two observables
$\\hat{A}\_1\\otimes \\hat{B}\_1$
and $\\hat{A}\_1\\otimes \\hat{B}\_2$ are sensitive to this
noise parameter. Their value is weakened when the noise parameter is not
0 or 1 (note that the the CHSH operator is symmetric with
respect to bit flips).

The latter two observables, on the other hand, are seemingly
unaffected by the noise at all.

We can see that even when noise is present, there may still be subspaces
or observables which are minimally affected or unaffected.
This gives us some hope that variational algorithms can learn
to find and exploit such noise-free substructures on otherwise
noisy devices.

We can also plot the CHSH observable in the noisy case. Remember,
values greater than 2 can safely be considered "quantum".

Too much noise (around 0.2 in this example), and we lose the
quantumness we created in our circuit. But if we only have a little
noise, the quantumness undeniably remains. So there is still hope
that quantum algorithms can do something useful, even on noisy
near-term devices, so long as the noise is not high.

```
In Google's quantum supremacy paper [^arute2019],
```

In this case, the depolarizing channel degrades
the qubit's density matrix $\\rho$ towards the state

```
\rho' = \tfrac{1}{3}\left[X\rho X + Y\rho Y + Z\rho Z\right]
```

(at the value $p=\\frac{3}{4},$ it passes through the
maximally mixed state).
We can see this in our circuit by looking at how the final
:class:`~pennylane.ops.PauliZ` expectation value changes as
a function of the noise strength.

Let's fix the noise parameter and see how the noise affects the
optimization of our circuit. The goal is the same as the
[qubit rotation tutorial](demos/tutorial_qubit_rotation),
i.e., to tune the qubit state until it has a `PauliZ` expectation value
of $-1$ (the lowest possible).

declare the cost functions to be optimized

There are a couple interesting observations here:

i) The noisy circuit isn't able to achieve the same final

Mixed states can't achieve the same extremal expectation values

ii) However, both circuits still converge to

It could have been the case that noisy devices irreparably
damage the optimization of variational circuits, steering us
towards parameter values which are not at all useful.
Luckily, at least for the simple example above, this is not the case.
*Optimizations on noisy devices can still lead to similar parameter
values as when we run on ideal devices.*

By inspecting the two curves, we can see that the parameter-shift rule
gives the correct gradient of the expectation value, even with the presence
of the noisy channel!

In this example, the influence of the channel is to
attenuate the maximal amplitude that the qubit state can achieve
($\\approx 0.4$). But even though the qubit's amplitude is attenuated,
the gradient computed by the parameter-shift rule still "points in the
right direction".

This backs up the observation we made earlier that
the result of the optimization gave the correct values for the angle
parameters, but the value of the final cost function was lower than
the noise-free case.

## References

```
Frank Arute et al. "Quantum supremacy using a programmable

Nature, 574(7779), 505-510.
```

Johannes Jakob Meyer, Johannes Borregaard, and Jens Eisert.
"A variational toolbox for quantum multi-parameter estimation."
`arXiv:2006.06303    <https://arxiv.org/abs/2006.06303>`\_\_, 2020.
