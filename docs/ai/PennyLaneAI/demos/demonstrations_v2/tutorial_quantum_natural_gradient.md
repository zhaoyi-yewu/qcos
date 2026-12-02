<!-- 由 demo2md.py 从 tutorial_quantum_natural_gradient/demo.py 转换 -->

Quantum natural gradient

This example demonstrates the quantum natural gradient optimization technique
for variational quantum circuits, originally proposed in
`Stokes et al. (2019) <https://arxiv.org/abs/1909.02108>`\_\_.

## Background

The most successful class of quantum algorithms for use on near-term noisy quantum hardware
is the so-called variational quantum algorithm. As laid out in the
`Concepts section <https://pennylane.ai/glossary/#variational-circuits>`__, in variational quantum algorithms
a low-depth parametrized quantum circuit ansatz is chosen, and a problem-specific
observable measured. A classical optimization loop is then used to find
the set of quantum parameters that *minimize* a particular measurement expectation value
of the quantum device. Examples of such algorithms include the :doc:`variational quantum eigensolver (VQE) <demos/tutorial_vqe>`, the
`quantum approximate optimization algorithm (QAOA) <https://arxiv.org/abs/1411.4028>`__,
and [quantum neural networks (QNN)](demos/quantum_neural_net).

Most recent demonstrations
of variational quantum algorithms have used gradient-free classical optimization
methods, such as the Nelder-Mead algorithm. However, the parameter-shift rule
(as implemented in PennyLane) allows the user to automatically compute
analytic gradients of quantum circuits. This opens up the possibility to train
quantum computing hardware using gradient descent—the same method used to train
deep learning models.
Though one caveat has surfaced with gradient descent — how do we choose the optimal
step size for our variational quantum algorithms, to ensure successful and
efficient optimization?

The natural gradient
^^^^^^^^^^^^^^^^^^^^

In standard gradient descent, each optimization step is given by

where $\\mathcal{L}(\\theta)$ is the cost as a function of
the parameters $\\theta,$ and $\\eta$ is the learning rate
or step size. In essence, each optimization step calculates the
steepest descent direction around the local value of $\\theta_t$
in the parameter space, and updates $\\theta_t\\rightarrow \\theta\_{t+1}$
by this vector.

The problem with the above approach is that each optimization step
is strongly connected to a *Euclidean geometry* on the parameter space.
The parametrization is not unique, and different parametrizations can distort
distances within the optimization landscape.

For example, consider the following cost function $\\mathcal{L},$ parametrized
using two different coordinate systems, $(\\theta_0, \\theta_1),$ and
$(\\phi_0, \\phi_1):$

|

![](../_static/demonstration_assets/quantum_natural_gradient/qng7.png)

|

Performing gradient descent in the $(\\theta_0, \\theta_1)$ parameter
space, we are updating each parameter by the same Euclidean distance,
and not taking into account the fact that the cost function might vary at a different
rate with respect to each parameter.

Instead, if we perform a change of coordinate system (re-parametrization)
of the cost function, we might find a parameter space where variations in $\\mathcal{L}$
are similar across different parameters. This is the case with the new parametrization
$(\\phi_0, \\phi_1);$ the cost function is unchanged,
but we now have a nicer geometry in which to perform gradient descent, and a more
informative stepsize. This leads to faster convergence, and can help avoid optimization
becoming stuck in local minima. For a more in-depth explanation,
including why the parameter space might not be best represented by a Euclidean space,
see `Yamamoto (2019) <https://arxiv.org/abs/1909.05074>`\_\_.

However, what if we avoid gradient descent in the parameter space altogether?
If we instead consider the optimization problem as a
probability distribution of possible output values given an input
(i.e., `maximum likelihood estimation <https://en.wikipedia.org/wiki/Likelihood_function>`\_),
a better approach is to perform the gradient descent in the *distribution space*, which is
dimensionless and invariant with respect to the parametrization. As a result,
each optimization step will always choose the optimum step-size for every
parameter, regardless of the parametrization.

In classical neural networks, the above process is known as
*natural gradient descent*, and was first introduced by
`Amari (1998) <https://www.mitpressjournals.org/doi/abs/10.1162/089976698300017746>`\_\_.
The standard gradient descent is modified as follows:

where $F$ is the `Fisher information matrix <https://en.wikipedia.org/wiki/Fisher_information#Matrix_form>`\_\_.
The Fisher information matrix acts as a metric tensor, transforming the
steepest descent in the Euclidean parameter space to the steepest descent in the
distribution space.

The quantum analog
^^^^^^^^^^^^^^^^^^

In a similar vein, it has been shown that the standard Euclidean geometry
is sub-optimal for optimization of quantum variational algorithms
`(Harrow and Napp, 2019) <https://arxiv.org/abs/1901.05374>`\_\_.
The space of quantum states instead possesses a unique invariant metric
tensor known as the Fubini-Study metric tensor $g\_{ij},$ which can be used to
construct a quantum analog to natural gradient descent:

where $g^{+}$ refers to the pseudo-inverse.

```
It can be shown that the Fubini-Study metric tensor reduces


Furthermore, in the limit where $\eta\rightarrow 0,$


`McArdle et al. (2018) <https://arxiv.org/abs/1804.03023>`__.
```

## Block-diagonal metric tensor

A block-diagonal approximation to the Fubini-Study metric tensor
of a variational quantum circuit can be evaluated on quantum hardware.

Consider a variational quantum circuit

```
U(\mathbf{\theta})|\psi_0\rangle = V_L(\theta_L) W_L V_{L-1}(\theta_{L-1}) W_{L-1}
  \cdots V_{\ell}(\theta_{\ell}) W_{\ell} \cdots V_{0}(\theta_{0}) W_{0} |\psi_0\rangle
```

where

- $|\\psi_0\\rangle$ is the initial state,
- $W\_\\ell$ are layers of non-parametrized quantum gates,
- $V\_\\ell(\\theta\_\\ell)$ are layers of parametrized quantum gates
  with $n\_\\ell$ parameters $\\theta\_\\ell = {\\theta^{(\\ell)}\_0, \\dots, \\theta^{(\\ell)}\_n}.$

Further, assume all parametrized gates can be written in the form
$X(\\theta^{(\\ell)}_{i}) = e^{i\\theta^{(\\ell)}_{i} K^{(\\ell)}\_i},$
where $K^{(\\ell)}\_i$ is the *generator* of the parametrized operation.

For each parametric layer $\\ell$ in the variational quantum circuit
the $n\_\\ell\\times n\_\\ell$ block-diagonal submatrix
of the Fubini-Study tensor $g\_{ij}^{(\\ell)}$ is calculated by:

```
g_{ij}^{(\ell)} = \langle \psi_{\ell-1} | K_i K_j | \psi_{\ell-1} \rangle
- \langle \psi_{\ell-1} | K_i | \psi_{\ell-1}\rangle
\langle \psi_{\ell-1} |K_j | \psi_{\ell-1}\rangle
```

where

```
| \psi_{\ell-1}\rangle = V_{\ell-1}(\theta_{\ell-1}) W_{\ell-1} \cdots V_{0}(\theta_{0}) W_{0} |\psi_0\rangle.
```

(that is, $|\\psi\_{\\ell-1}\\rangle$ is the quantum state prior to the application
of parameterized layer $\\ell$), and we have $K_i \\equiv K_i^{(\\ell)}$ for brevity.

Let's consider a small variational quantum circuit example coded in PennyLane:

The above circuit consists of 4 parameters, with two distinct parametrized
layers of 2 parameters each.

![](../_static/demonstration_assets/quantum_natural_gradient/qng1.png)

|

(Note that in this example, the first non-parametrized layer $W_0$
is simply the identity.) Since there are two layers, each with two parameters,
the block-diagonal approximation consists of two
$2\\times 2$ matrices, $g^{(0)}$ and $g^{(1)}.$

![](../_static/demonstration_assets/quantum_natural_gradient/qng2.png)

To compute the first block-diagonal $g^{(0)},$ we create subcircuits consisting
of all gates prior to the layer, and observables corresponding to
the *generators* of the gates in the layer:

![](../_static/demonstration_assets/quantum_natural_gradient/qng3.png)

We then post-process the measurement results in order to determine $g^{(0)},$
as follows.

![](../_static/demonstration_assets/quantum_natural_gradient/qng4.png)

We can see that the diagonal terms are simply given by the variance:

The following two subcircuits are then used to calculate the
off-diagonal covariance terms of $g^{(0)}:$

Note that, by definition, the block-diagonal matrices must be real and
symmetric.

We can repeat the above process to compute $g^{(1)}.$ The subcircuit
required is given by

![](../_static/demonstration_assets/quantum_natural_gradient/qng8.png)

Using this subcircuit, we can now generate the submatrix $g^{(1)}.$

![](../_static/demonstration_assets/quantum_natural_gradient/qng5.png)

As previously, the diagonal terms are simply given by the variance,

while the off-diagonal terms require covariance between the two
observables to be computed.

Putting this altogether, the block-diagonal approximation to the Fubini-Study
metric tensor for this variational quantum circuit is

PennyLane contains a built-in function for computing the Fubini-Study metric
tensor, :func:`~.pennylane.metric_tensor`, which
we can use to verify this result:

As opposed to our manual computation, which required 6 different quantum
evaluations, the PennyLane Fubini-Study metric tensor implementation
requires only 2 quantum evaluations, one per layer. This is done by
automatically detecting the layer structure, and noting that every
observable that must be measured commutes, allowing for simultaneous measurement.

Therefore, by combining the quantum natural gradient optimizer with the analytic
parameter-shift rule to optimize a variational circuit with $d$ parameters
and $L$ parametrized layers, a total of $2d+L$ quantum evaluations
are required per optimization step.

Note that the :func:`~.pennylane.metric_tensor` function also supports computing the diagonal
approximation to the metric tensor:

Furthermore, the returned metric tensor is **full differentiable**; include it
in your cost function, and train or optimize its value!

Performing vanilla gradient descent:

Performing quantum natural gradient descent:

Plotting the cost vs optimization step for both optimization strategies:

## References

1. Shun-Ichi Amari. "Natural gradient works efficiently in learning."
   `Neural computation 10.2,  251-276 <https://www.mitpressjournals.org/doi/abs/10.1162/089976698300017746>`\_\_, 1998.

1. James Stokes, Josh Izaac, Nathan Killoran, Giuseppe Carleo.
   "Quantum Natural Gradient." `arXiv:1909.02108 <https://arxiv.org/abs/1909.02108>`\_\_, 2019.

1. Aram Harrow and John Napp. "Low-depth gradient measurements can improve

   `arXiv:1901.05374 <https://arxiv.org/abs/1901.05374>`\_\_, 2019.

1. Naoki Yamamoto. "On the natural gradient for variational quantum eigensolver."
   `arXiv:1909.05074 <https://arxiv.org/abs/1909.05074>`\_\_, 2019.
