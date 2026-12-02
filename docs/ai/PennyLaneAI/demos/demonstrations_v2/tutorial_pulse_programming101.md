<!-- 由 demo2md.py 从 tutorial_pulse_programming101/demo.py 转换 -->

This constructs a :class:`~pennylane.pulse.ParametrizedHamiltonian`. Note that the `callable` functions `f1` and `f2`
are expected to have the fixed signature `(p, t)`. When calling the :class:`~pennylane.pulse.ParametrizedHamiltonian`,
a `tuple` or `list` of the parameters for each of the functions is passed in the same
order the Hamiltonian was constructed.

We can construct general Hamiltonians of the form $\\sum_i H_i^d + \\sum_i f_i(p_i, t) H_i$
using :func:`qp.dot <pennylane.dot>`. Such a time-dependent Hamiltonian consists of time-independent drift terms $H_i^d$
and time-dependent control terms $f_i(p_i, t) H_i$ with scalar complex-valued functions $f_i(p, t).$
In the following we are going to construct $\\sum_i X_i X\_{i+1} + \\sum_i f_i(p_i, t) Z_i$ with $f_i(p_i, t) = \\sin(p_i^0 t) + \\sin(p_i^1 t) \\forall i$ as an example:

We can visualize the Hamiltonian interaction by plotting the time-dependent envelopes. We refer to the drift term as all constant terms in time, i.e. $\\sum_i X_i X\_{i+1},$
and plot the envelopes $f_i(p_i, t)$ of the time-dependent terms $f_i(p_i, t) Z_i.$

A pulse program is then executed by using the :func:`~.pennylane.evolve` transform to create the evolution
gate $U(t_0, t_1),$ which implicitly depends on the parameters `` p`.` The objective of the program is then to compute the expectation value of some objective Hamiltonian  ``H_obj\`\` (here $\\sum_i Z_i$ as a simple example).

We used the decorator `jax.jit` to compile this execution just-in-time. This means the first execution will typically take a little longer with the
benefit that all following executions will be significantly faster, see the `jax docs on jitting <https://jax.readthedocs.io/en/latest/jax-101/02-jitting.html>`_.
Note that when removing the `jax.jit` decorator, the numerical solver `odeint <https://github.com/google/jax/blob/main/jax/experimental/ode.py>`_ for the time evolution
inside :func:`~.pennylane.evolve` is still jit-compiled by default.

Researchers interested in more specific hardware systems can simulate them using the specific Hamiltonian interactions.
For example, we will simulate a transmon qubit system in the ctrl-VQE example in the last section of this demo.

## Gradients of pulse programs

Internally, pulse programs in PennyLane solve the time-dependent Schrödinger equation using the `Dopri5 <https://en.wikipedia.org/wiki/Dormand%E2%80%93Prince_method>`\_ solver for
ordinary differential equations (ODEs). In particular, the step sizes between $t_0$ and $t_1$ are chosen adaptively to stay within a given error tolerance.
We can backpropagate through this ODE solver and obtain the gradient via `jax.grad`.

Alternatively, one could consider computing the gradient with the parameter shift rule [^Leng2022], which is particularly interesting for
real hardware execution. In classical simulations, however, backpropagation is recommended.

This creates a callable with signature `(p, t)` that returns `p[int(len(p)*t/duration)]`, such that the passed parameters are the function values
for different time bins.
Note how the number of time bins is implicitly defined through the length of the parameters. In the following example, we are going to use
`4` and `10` time bins defined through the length of parameters, respectively. Let us create uniformly random parameters between 0 and 5 and plot
the corresponding piece-wise-constant function sampled at `100` different points in time.

We can use these callables as before to construct a :func:`~.pennylane.pulse.ParametrizedHamiltonian`.

Note that this construction is equivalent to using :func:`qp.dot <pennylane.dot>`.

## Variational quantum eigensolver with pulse programming

We can now use the ability to access gradients to perform the variational quantum eigensolver on the pulse level (ctrl-VQE) as is done in [^Mitei].
For a more general introduction to VQE, see [demos/tutorial_vqe](demos/tutorial_vqe).
First, we define the molecular Hamiltonian whose energy expectation value we want to minimize. This serves as our objective Hamiltonian.
We are using $\\text{HeH}^+$ as a simple example and load it from the `PennyLane quantum datasets <https://pennylane.ai/datasets>`\_ website.
We are going to use the tapered Hamiltonian, which makes use of symmetries to reduce the number of qubits, see [demos/tutorial_qubit_tapering](demos/tutorial_qubit_tapering) for details.

As a realistic physical system with pulse level control, we are considering a coupled transmon qubit system with the constant drift term Hamiltonian

with bosonic creation and annihilation operators. The anharmonicity $\\delta_q$ is describing the contribution to higher energy levels.
We are only going to consider the qubit subspace and hence set this term to zero.
The order of magnitude of the resonance frequencies $\\omega_q$ and coupling strength $g\_{pq}$ are taken from [^Mitei] (in GHz).
Let us construct the Hamiltonian in PennyLane:

The system is driven under the control term

with the (real) time-dependent amplitudes $\\Omega_q(t)$ and frequencies $\\nu_q$ of the drive.
We let $\\Omega(t)$ be a real piecewise-constant function whose values are optimized.
In a transmon qubit systems, entangling gates such as `CNOT` are realized by driving a target qubit with the resonance frequency of the control qubit.
This is referred to as cross resonance and is described in [^Sheldon2016].
Here, we allow for more general two-qubit interactions by training the drive frequency $\\nu_q$ on each qubit.

For this drive, there are certain restrictions by the hardware that we want to already account for to make our simulation as realistic as possible.
We therefore restrict the amplitude to $\\pm 20 \\text{MHz}$ and the frequency deviation $\\Delta \\nu_q = \\omega_q - \\nu_q$ to $\\pm 1 \\text{GHz}$
(as is done in [^Mitei]). We achieve this by normalizing the respective quantities with a shifted sigmoid $\\mathcal{N}(x) = \\frac{1 - e^{-x}}{1 + e^{-x}},$
which ensures differentiability.

Overall, we end up with the time-dependent parametrized Hamiltonian $H(p, t) = H_D + H_C(p, t)$
under which the system is evolved for the given time window of `15ns`. Note that we are expressing time
in nanoseconds ($10^{-9}$ s) and frequencies (and energies) in gigahertz ($10^{9}$ Hz), such that both
exponents cancel.

Now we define the `qnode` that computes the expectation value of the molecular Hamiltonian.
We need to wrap the `qnode` in a function so that we can convert the expectation value to a real number.
This will enable use to make use of gradient descent methods that require real-valued loss functions.

We now have all the ingredients to run our ctrl-VQE program. We use the `adam` implementation in `optax <https://optax.readthedocs.io/en/latest/>`\_,
a package for optimizations in `jax`.

It has been shown that the loss landscapes of pulse programs are trap-free for a variety of conditions and loss functions, including ours [^Russell2016].
In practice however, we see that the optimization is sensitive to the initial values of the parameters and the optimization strategy.
In particular, we often find ourselves with very slow progress during optimization, indicating wide flat regions in the loss landscape.
This can be salvaged by increasing the learning rate. Sometimes, it proved advantageous to increase the learning rate after an
initial finer search for a better starting point. Further, we note that with the increase in the number of parameters due to the continuous evolution,
the optimization becomes harder.

Whether or not that is due to the increased parameter search space or an inherent effect of pulse programs like barren plateaus in variational quantum circuits
is to be determined in future work.

We systematically tried a variety of combinations of learning rate schedule, optimizer, and initial values. Here, we provide one possible choice leading to good results.

We choose `t_bins = 100` segments for the piece-wise-constant parametrization of the pulses.

We see that we have converged to chemical accuracy after half the number of epochs.

We can also visualize the envelopes for each qubit in time.
We only plot the real amplitude $\\Omega(t)$ and indicate the deviation
$\\Delta \\nu_q = \\omega_q - \\nu_q$ of the drive frequency $\\nu_q$ from the qubit frequency $\\omega_q$
in the labels.

Note that we obtain bang-bang like solutions as indicated in [^Asthana2022], making it
likely we are close to the minimal evolution time with `15ns`.

## Conclusion

Pulse programming is an exciting new field within noisy quantum computing. By skipping the digital abstraction, one can
write variational programs on the hardware level, potentially minimizing the computation time. Ideally, this allows for effectively deeper
circuits on noisy hardware.
On the other hand, the possibility to continuously vary the Hamiltonian interaction in time significantly increases
the parameter space. A good parametrization trading off flexibility and the number of parameters is therefore necessary as systems scale up.
Further, the increased flexibility also affects the search space in Hilbert space that pulse gates can reach.
Barren plateaus in variational quantum algorithms are typically due to a lack of a good inductive bias in the ansatz, i.e. having a search space that is too large.
It is therefore crucial to find physically motivated ansätze for pulse programs.

## References

```
Oinam Romesh Meitei, Bryan T. Gard, George S. Barron, David P. Pappas, Sophia E. Economou, Edwin Barnes, Nicholas J. Mayhall
"Gate-free state preparation for fast variational quantum eigensolver simulations: ctrl-VQE"
`arXiv:2008.04302 <https://arxiv.org/abs/2008.04302>`__, 2020


Sarah Sheldon, Easwar Magesan, Jerry M. Chow, Jay M. Gambetta
"Procedure for systematically tuning up crosstalk in the cross resonance gate"
`arXiv:1603.04821 <https://arxiv.org/abs/1603.04821>`__, 2016.


Jiaqi Leng, Yuxiang Peng, Yi-Ling Qiao, Ming Lin, Xiaodi Wu
"Differentiable Analog Quantum Computing for Optimization and Control"
`arXiv:2210.15812 <https://arxiv.org/abs/2210.15812>`__, 2022


Ayush Asthana, Chenxu Liu, Oinam Romesh Meitei, Sophia E. Economou, Edwin Barnes, Nicholas J. Mayhall
"Minimizing state preparation times in pulse-level variational molecular simulations"
`arXiv:2203.06818 <https://arxiv.org/abs/2203.06818>`__, 2022.


Benjamin Russell, Herschel Rabitz, Rebing Wu
"Quantum Control Landscapes Are Almost Always Trap Free"
`arXiv:1608.06198 <https://arxiv.org/abs/1608.06198>`__, 2016.
```
