<!-- 由 demo2md.py 从 tutorial_error_mitigation/demo.py 转换 -->

In the above, we load a noise-free device `dev_ideal` and a noisy device `dev_noisy`,
which is constructed from the :func:`qp.add_noise <pennylane.noise.add_noise>`
transform. This transform works by intercepting each circuit executed on the device and
adding the noise to it based on the `noise_model`. For example, in this case, it will
add :class:`PhaseDamping <pennylane.PhaseDamping>` noise channel after every gate in the
circuit acting on wires $[0, 1, 2, 3]$. To get a better understanding of noise
channels like :class:`PhaseDamping <pennylane.PhaseDamping>` and using noise models,
check out the [demos/tutorial_noisy_circuits](demos/tutorial_noisy_circuits) and [demos/tutorial_how_to_use_noise_models](demos/tutorial_how_to_use_noise_models)
tutorials, respectively.

The next step is to define our circuit. Inspired by the mirror circuits concept introduced by
Proctor *et al.* [^proctor2020measuring] let's fix a circuit that applies a unitary $U$
followed by its inverse $U^{\\dagger},$ with $U$ given by the
:class:`SimplifiedTwoDesign <pennylane.SimplifiedTwoDesign>`
template. We also fix a measurement of the :class:`PauliZ <pennylane.PauliZ>` observable on our
first qubit. Importantly, such a circuit performs an identity transformation
$U^{\\dagger} U |\\psi\\rangle = |\\psi\\rangle$ to any input state $|\\psi\\rangle$ and we
can show that the expected value of an ideal circuit execution with an input state
$|0\\rangle$ is

```
\langle 0 | U U^{\dagger} Z U^{\dagger} U | 0 \rangle = 1.
```

Although this circuit seems trivial, it provides an ideal test case for benchmarking noisy
devices where we expect the output to be less than one due to the detrimental effects of noise.
Let's check this out in PennyLane code:

First, we'll visualize the circuit:

As expected, executing the circuit on an ideal noise-free device gives a result of `1`.

On the other hand, we obtain a noisy result when running on `dev_noisy`:

So, we have set ourselves up with a benchmark circuit and seen that executing on a noisy device
gives imperfect results. Can the results be improved? Time for error mitigation! We'll first
show how easy it is to add error mitigation in PennyLane with Mitiq as a backend, before
explaining what is going on behind the scenes.

```
To run the code below you will need to have the Qiskit plugin installed. This plugin can be


The Qiskit plugin is required to convert our PennyLane circuits to OpenQASM 2.0, which is used
```

Amazing! Using PennyLane's :func:`mitigate_with_zne <pennylane.noise.mitigate_with_zne>`
transform, we can create a new `mitigated_qnode` whose result is closer to the ideal noise-free
value of `1`. How does this work?

## Understanding error mitigation

Error mitigation can be realized through a number of techniques, and the Mitiq
`documentation <https://mitiq.readthedocs.io/en/stable/>`\_\_ is a great resource to start learning
more. In this demo, we focus upon the zero-noise extrapolation (ZNE) method originally
introduced by Temme et al. [^temme2017error] and Li et al. [^li2017efficient].

The ZNE method works by assuming that the amount of noise present when a circuit is run on a
noisy device is enumerated by a parameter $\\gamma.$ Suppose we have an input circuit
that experiences an amount of noise $\\gamma = \\gamma\_{0}$ when executed.
Ideally, we would like to evaluate the result of the circuit in the $\\gamma = 0$
noise-free setting.

To do this, we create a family of equivalent circuits whose ideal noise-free value is the
same as our input circuit. However, when run on a noisy device, each circuit experiences
an amount of noise $\\gamma = s \\gamma\_{0}$ for some scale factor $s \\ge 1.$ By
evaluating the noisy outputs of each circuit, we can extrapolate to $s=0$ to estimate
the result of running a noise-free circuit.

A key element of ZNE is the ability to run equivalent circuits for a range of scale factors
$s.$ When the noise present in a circuit scales with the number of gates, $s$
can be varied using unitary folding [^giurgica2020digital].
Unitary folding works by noticing that any unitary $V$ is equivalent to
$V V^{\\dagger} V.$ This type of transform can be applied to individual gates in the
circuit or to the whole circuit.
Let's see how
folding works in code using Mitiq's
`fold_global <https://mitiq.readthedocs.io/en/stable/apidoc.html#mitiq.zne.scaling.folding.fold_global>`\_\_
function, which folds globally by setting $V$ to be the whole circuit.
We begin by making a copy of our above circuit using a
:class:`QuantumTape <pennylane.tape.QuantumTape>`, which provides a low-level approach for circuit
construction in PennyLane.

Don't worry, in most situations you will not need to work with a PennyLane
:class:`QuantumTape <pennylane.tape.QuantumTape>`! We are just dropping down to this
representation to gain a greater understanding of the Mitiq integration. Let's see how folding
works for some typical scale factors:

Although these circuits are a bit deep, if you look carefully, you might be able to convince
yourself that they are all equivalent! In fact, since we have fixed our original circuit to be
of the form $U U^{\\dagger},$ we get:

- When the scale factor is $s=1,$ the resulting circuit is

  ```
  V = U^{\dagger} U = \mathbb{I}.
  ```

  Hence, the $s=1$ setting gives us the original unfolded circuit.

- When $s=3,$ the resulting circuit is

  ```
  V V^{\dagger} V = U^{\dagger} U U U^{\dagger} U^{\dagger} U = \mathbb{I}.
  ```

  In other words, we fold the whole circuit once when $s=3.$ Generally, whenever $s$
  is an odd integer, we fold $(s - 1) / 2$ times.

- The $s=2$ setting is a bit more subtle. Now we apply folding only to the second half of
  the circuit, which is in our case given by $U^{\\dagger}.$ The resulting partially-folded
  circuit is

  ```
  (U^{\dagger} U U^{\dagger}) U = \mathbb{I}.
  ```

  Visit Ref. [^giurgica2020digital] to gain a deeper understanding of unitary folding.

If you're still not convinced, we can evaluate the folded circuits on our noise-free device
`dev_ideal`. To do this, we'll define an `executor` function that adds the
:class:`PauliZ <pennylane.PauliZ>` measurement onto the first qubit of each input circuit and
then runs the circuits on a target device.

We need to do this step as part of the Mitiq integration with the low-level PennyLane
:class:`QuantumTape <pennylane.tape.QuantumTape>`. You will not have to worry about these details
when using the main :func:`mitigate_with_zne <pennylane.noise.mitigate_with_zne>` function we
encountered earlier.

Now, let's execute these circuits:

By construction, these circuits are equivalent to the original and have the same output value of
$1.$ On the other hand, each circuit has a different depth. If we expect each gate in a
circuit to contribute an amount of noise when running on NISQ hardware, we should see the
result of the executed circuit degrade with increased depth. This can be confirmed using the
`dev_noisy` device

Although this degradation may seem undesirable, it is part of the standard recipe for ZNE error
mitigation: we have a family of equivalent circuits that experience a varying amount of noise
when executed on hardware, and we are able to control the amount of noise by varying the folding
scale factor $s$ which determines the circuit depth. The final step is to extrapolate our
results back to $s=0,$ providing us with an estimate of the noise-free result of the
circuit.

Performing extrapolation is a well-studied numeric method in mathematics, and Mitiq provides
access to some of the core approaches. Here we use the
`Richardson extrapolation <https://en.wikipedia.org/wiki/Richardson_extrapolation>`\_\_ method with
the objective of finding a curve $y = f(x)$ with some fixed $(x, y)$ values given by
the scale factors and corresponding circuit execution results, respectively. This can be performed
using:

Evaluate noise-scaled expectation values

Let's make a plot of the data and fitted extrapolation function.

Since we are using the Richardson extrapolation method, the fitted function (dashed line)
corresponds to a polynomial interpolation of the measured data (blue points).

The zero-noise limit corresponds to the value of the extrapolation function evaluated at `x=0`.

## Error mitigation in PennyLane

Now that we understand the ZNE method for error mitigation, we can provide a few more details on
how it can be performed using PennyLane. As we have seen, the
:func:`mitigate_with_zne <pennylane.noise.mitigate_with_zne>` function provides the main
entry point. This function is an example of a :mod:`circuit transform <pennylane.transforms>`, and
it can be applied to pre-constructed QNodes as well as being used as a decorator when constructing
new QNodes. For example, suppose we have a `qnode` already defined. A mitigated QNode can be
created using:

When using `mitigate_with_zne`, we must specify the target scale factors as well as provide
functions for folding and extrapolation. Due to PennyLane's integration with Mitiq, it is possible
to use the folding functions provided in the
`mitiq.zne.scaling.folding <https://mitiq.readthedocs.io/en/stable/apidoc.html#module-mitiq.zne.scaling.folding>`\_\_
module. For extrapolation, one can use the `extrapolate` method of the factories in the
`mitiq.zne.inference <https://mitiq.readthedocs.io/en/stable/apidoc.html#module-mitiq.zne.inference>`\_\_
module.

We now provide an example of how `mitigate_with_zne` can be used when constructing a QNode:

In the above, we can easily add in error mitigation using the `@mitigate_with_zne` decorator. To
keep things interesting, we've swapped out our folding function to instead perform folding on
randomly-selected gates. Whenever the folding function is stochastic, there will not be a unique
folded circuit corresponding to a given scale factor. For example, the following three distinct
circuits are all folded with a scale factor of $s=1.1:$

To accommodate for this randomness, we can perform multiple repetitions of random folding for a
fixed $s$ and average over the execution results to generate the value $f(s)$ used
for extrapolation. As shown above, the number of repetitions is controlled by setting the optional
`reps_per_factor` argument.

We conclude this section by highlighting the possibility of working directly with the core
functionality available in Mitiq. For example, the
`execute_with_zne <https://mitiq.readthedocs.io/en/stable/apidoc.html#mitiq.zne.zne.execute_with_zne>`\_\_
function is one of the central components of ZNE support in Mitiq and is compatible with circuits
constructed using a PennyLane :class:`QuantumTape <pennylane.tape.QuantumTape>`. Working directly
with Mitiq can be preferable when more flexibility is required in specifying the error mitigation
protocol. For example, the code below shows how an adaptive approach can be used to determine a
sequence of scale factors for extrapolation using Mitiq's
`AdaExpFactory <https://mitiq.readthedocs.io/en/stable/apidoc.html#mitiq.zne.inference.AdaExpFactory>`\_\_.

Recall that `circuit` is a PennyLane :class:`QuantumTape <pennylane.tape.QuantumTape>` and that
it should not include measurements. We also use the `executor` function defined earlier that
adds on the target measurement and executes on a noisy device.

## Mitigating noisy circuits in quantum chemistry

We're now ready to apply our knowledge to a more practical problem in quantum chemistry:
calculating the potential energy surface of molecular hydrogen. This is achieved by finding the
ground state energy of $H\_{2}$ as we increase the bond length between the hydrogen atoms. As
shown in [this](demos/tutorial_chemical_reactions) tutorial, one approach to finding the ground
state energy is to calculate the corresponding qubit Hamiltonian and to fix an ansatz variational
quantum circuit that returns its expectation value. We can then vary the parameters of the
circuit to minimize the energy.

To find the potential energy surface of $H\_{2},$ we must choose a range of interatomic
distances and calculate the qubit Hamiltonian corresponding to each distance. We then optimize the
variational circuit with a new set of parameters for each Hamiltonian and plot the resulting
energies for each distance. In this demo, we compare the potential energy surface reconstructed
when the optimized variational circuits are run on ideal, noisy, and noise-mitigated devices.

Instead of modifying the :mod:`default.mixed <pennylane.devices.default_mixed>` device to add
simple noise as we do above, let's choose a noise model that is a little closer to physical
hardware. Suppose we want to simulate the `ibmq_lima` hardware device available on IBMQ. We
can load a noise model that represents this device using:

We can then set up our ideal device and the noisy simulator of `ibmq_lima`.

Note the use of the `optimization_level=0` argument when loading the noisy device. This prevents
the `qiskit.aer` transpiler from performing a pre-execution circuit optimization.

To simplify this demo, we will load pre-trained parameters for our variational circuit.

These parameters can be downloaded by clicking
:download:`here <../_static/demonstration_assets/error_mitigation/params.npy>`. We are now ready to set up the
variational circuit and run on the ideal and noisy devices.

An error-mitigated version of the potential energy surface can also be calculated using the
following:

Finally, we can plot the three surfaces and compare:

Great, error mitigation has allowed us to more closely approximate the ideal noise-free curve!

We have seen in this demo how easy error mitigation can be in PennyLane when using Mitiq as a
backend. As well as understanding the basics of the ZNE method, we have also seen how mitigation
can be used to uplift the performance of noisy devices for practical tasks like quantum chemistry.
On the other hand, we've only just started to scratch the surface of what can be done with error
mitigation. We can explore applying the ZNE method to other use cases, or even try out other
mitigation methods like
`probabilistic error cancellation <https://mitiq.readthedocs.io/en/stable/examples/pec-tutorial.html>`\_\_.
Let us know where your adventures take you, and the Mitiq and PennyLane teams will keep working to
help make error mitigation as easy as possible!

## References
