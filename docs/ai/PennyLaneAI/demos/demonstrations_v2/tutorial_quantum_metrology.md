<!-- 由 demo2md.py 从 tutorial_quantum_metrology/demo.py 转换 -->

Variationally optimizing measurement protocols

In this tutorial we use the variational quantum algorithm from
Ref. [^meyer2020] to optimize a quantum
sensing protocol.

## Background

Quantum technologies are a rapidly expanding field with applications ranging from quantum computers
to quantum communication lines. In this tutorial, we study a particular application of quantum technologies,
namely *Quantum Metrology*. It exploits quantum effects to enhance the precision of measurements. One of the
most impressive examples of a successful application of quantum metrology is gravitational wave interferometers
like `LIGO <https://en.wikipedia.org/wiki/LIGO>`\_ that harness non-classical light to increase the sensitivity
to passing gravitational waves.

A quantum metrological experiment, which we call a *protocol*, can be modelled in the following way.
As a first step, a quantum state $\\rho_0$ is prepared. This state then undergoes a possibly noisy quantum
evolution that depends on a vector of parameters $\\boldsymbol{\\phi}$ we are interested in—we say the quantum
evolution *encodes* the parameters. The values $\\boldsymbol{\\phi}$ can for example be a set of phases that are
picked up in an interferometer. As we use the quantum state to *probe* the encoding evolution, we will call it the *probe state*.

After the parameters are encoded, we have a new state $\\rho(\\boldsymbol{\\phi})$ which we then need to measure.
We can describe any possible measurement in quantum mechanics using a `positive operator-valued measurement <https://en.wikipedia.org/wiki/POVM>`\_ consisting of a set of operators ${ \\Pi_l }.$
Measuring those operators gives us the output probabilities

As the last step of our protocol, we have to estimate the parameters $\\boldsymbol{\\phi}$ from these probabilities,
e.g., through `maximum likelihood estimation <https://en.wikipedia.org/wiki/Maximum_likelihood_estimation>`\_.
Intuitively, we will get the best precision in doing so if the probe state is most "susceptible" to the
encoding evolution and the corresponding measurement can distinguish the states for different values of $\\boldsymbol{\\phi}$ well.

## The variational algorithm

We now introduce a variational algorithm to optimize such a sensing protocol. As a first step, we parametrize
both the probe state $\\rho_0 = \\rho_0(\\boldsymbol{\\theta})$ and the POVM $\\Pi_l = \\Pi_l(\\boldsymbol{\\mu})$
using suitable quantum circuits with parameters $\\boldsymbol{\\theta}$ and $\\boldsymbol{\\mu}$ respectively.
The parameters should now be adjusted in a way that improves the sensing protocol, and to quantify this, we need a
suitable *cost function*.

Luckily, there exists a mathematical tool to quantify the best achievable estimation precision, the *Cramér-Rao bound*.
Any estimator $\\mathbb{E}(\\hat{\\boldsymbol{\\varphi}}) = \\boldsymbol{\\phi}$ we could construct fulfills the following
condition on its covariance matrix which gives a measure of the precision of the estimation:

where $n$ is the number of samples and $I\_{\\boldsymbol{\\phi}}$ is the *Classical Fisher Information Matrix*
with respect to the entries of $\\boldsymbol{\\phi}.$ It is defined as

where we used $\\partial_j$ as a shorthand notation for $\\frac{\\partial}{\\partial \\phi_j}.$ The Cramér-Rao
bound has the very powerful property that it can always be saturated in the limit of many samples! This means we are
guaranteed that we can construct a "best estimator" for the vector of parameters.

This in turn means that the right hand side of the Cramér-Rao bound would make for a great cost function. There is only
one remaining problem, namely that it is matrix-valued, but we need a scalar cost function. To obtain such a scalar
quantity, we multiply both sides of the inequality with a positive-semidefinite weighting matrix $W$ and then perform
a trace,

As its name suggests, $W$ can be used to weight the importance of the different entries of $\\boldsymbol{\\phi}.$
The right-hand side is now a scalar quantifying the best attainable weighted precision and can be readily used as a cost function:

With the cost function in place, we can use Pennylane to optimize the variational parameters $\\boldsymbol{\\theta}$ and
$\\boldsymbol{\\mu}$ to obtain a good sensing protocol. The whole pipeline is depicted below:

![](../_static/demonstration_assets/quantum_metrology/illustration.png)

Here, the encoding process is modeled as a unitary evolution $U(\\boldsymbol{\\phi})$ followed by
a parameter-independent noise channel $\\mathcal{N}.$

## Ramsey spectroscopy

In this demonstration, we will study Ramsey spectroscopy, a widely used technique for quantum metrology with atoms and ions.
The encoded parameters are phase shifts $\\boldsymbol{\\phi}$ arising from the interaction of probe ions
modeled as two-level systems with an external driving force. We represent the noise in the parameter encoding using a phase damping
channel (also known as dephasing channel) with damping constant $\\gamma.$
We consider a pure probe state on three qubits and a projective measurement, where
the computational basis is parametrized by local unitaries.

The above method is actually not limited to the estimation of the parameters $\\boldsymbol{\\phi},$ but
can also be used to optimize estimators for functions of those parameters! To add this interesting aspect
to the tutorial, we will seek an optimal protocol for the estimation of the *Fourier amplitudes* of the phases:

For three phases, there are two independent amplitudes $f_0$ and $f_1.$ To include the effect of the function,
we need to replace the classical Fisher information matrix with respect to $\\boldsymbol{\\phi}$ with the Fisher information
matrix with respect to the entries $f_0$ and $f_1.$
To this end we can make use of the following identity which relates the two matrices:

where $J\_{kl} = \\frac{\\partial f_k}{\\partial \\phi_l}$ is the Jacobian of $\\boldsymbol{f}.$

We now turn to the actual implementation of the scheme.

Modeling the sensing process

```

We will first specify the device to carry out the simulations. As we want to
model a noisy system, it needs to be capable of mixed-state simulations.
We will choose the ``cirq.mixedsimulator`` device from the
`Pennylane-Cirq <https://pennylane-cirq.readthedocs.io/en/latest/>`_
plugin for this tutorial.

Next, we model the parameter encoding. The phase shifts are recreated using
the Pauli Z rotation gate. The phase-damping noise channel is available as
a custom Cirq gate.

We now choose a parametrization for both the probe state and the POVM.
To be able to parametrize all possible probe states and all local measurements,
we make use of the
`ArbitraryStatePreparation <https://docs.pennylane.ai/en/stable/code/api/pennylane.ArbitraryStatePreparation.html>`_
template from PennyLane.

We now have everything at hand to model the quantum part of our experiment
as a QNode. We will return the output probabilities necessary to compute the
Classical Fisher Information Matrix.

Evaluating the cost function
```

Now, let's turn to the cost function itself. The most important ingredient
is the Classical Fisher Information Matrix, which we compute using a separate
function that uses the explicit `parameter-shift rule <https://pennylane.ai/glossary/parameter_shift>`\_
to enable differentiation.

As the cost function contains an inversion, we add a small regularization
to it to avoid inverting a singular matrix. As additional parameters, we add
the weighting matrix $W$ and the Jacobian $J.$

To compute the Jacobian, we make use of `sympy <https://docs.sympy.org/latest/index.html>`_.
The two independent Fourier amplitudes are computed using the `discrete Fourier transform matrix <https://en.wikipedia.org/wiki/DFT_matrix>`_
$\\Omega\_{jk} = \\frac{\\omega^{jk}}{\\sqrt{N}}$ with $\\omega = \\exp(-i \\frac{2\\pi}{N}).$

Optimizing the protocol

```

We can now turn to the optimization of the protocol. We will fix the dephasing
constant at $\gamma=0.2$ and the ground truth of the sensing parameters at
$\boldsymbol{\phi} = (1.1, 0.7, -0.6)$ and use an equal weighting of the
two Fourier amplitudes, corresponding to $W = \mathbb{I}_2.$

We are now ready to perform the optimization. We will initialize the weights
at random. Then we make use of the `Adagrad <https://docs.pennylane.ai/en/stable/code/api/pennylane.AdagradOptimizer.html>`_
optimizer. Adaptive gradient descent methods are advantageous as the optimization
of quantum sensing protocols is very sensitive to the step size.

Comparison with the standard protocol
```

Now we want to see how our protocol compares to the standard Ramsey interferometry protocol.
The probe state in this case is a tensor product of three separate $|+\\rangle$ states
while the encoded state is measured in the $|+\\rangle / |-\\rangle$ basis.
We can recreate the standard schemes with specific weights for our setup.

We can now make a plot to compare the noise scaling of the above probes.

We see that after only 20 gradient steps, we already found a sensing protocol
that has a better noise resilience than standard Ramsey spectroscopy!

This tutorial shows that variational methods are useful for quantum metrology.
There are numerous avenues open for further research: one could study more intricate
sensing problems, different noise models, and other platforms like optical systems.

For more intricate noise models that can't be realized on quantum hardware, Ref. [^meyer2020]
offers a way to move certain parts of the algorithm to the classical side.
It also provides extensions of the method to include prior knowledge
about the distribution of the underlying parameters or to factor in mutual time-dependence
of parameters and encoding noise.
