<!-- 由 demo2md.py 从 tutorial_doubly_stochastic/demo.py 转换 -->

Doubly stochastic gradient descent

In this tutorial we investigate and implement the doubly stochastic gradient descent
paper from `Ryan Sweke et al. (2019) <https://arxiv.org/abs/1910.01155>`\_\_. In this paper,
it is shown that quantum gradient descent, where a finite number of measurement samples
(or *shots*) are used to estimate the gradient, is a form of stochastic gradient descent.
Furthermore, if the optimization involves a linear combination of expectation values
(such as VQE), sampling from the terms in this linear combination can further reduce required
resources, allowing for "doubly stochastic gradient descent".

Note that based on very similar observations, `Jonas Kuebler et al. (2019) <https://arxiv.org/abs/1909.09083>`\_
recently proposed an optimizer (which they call the *individual Coupled Adaptive
Number of Shots (iCANS)* optimizer) that adapts the shot number of
measurements during training.

## Background

In classical machine learning, `stochastic gradient descent <https://en.wikipedia.org/wiki/Stochastic_gradient_descent>`\_ is a common optimization strategy
where the standard gradient descent parameter update rule,

is modified such that

where $\\eta$ is the step-size, and ${g^{(t)}(\\theta)}$ is a sequence of random
variables such that

In general, stochastic gradient descent is preferred over standard gradient
descent for several reasons:

1. Samples of the gradient estimator $g^{(t)}(\\theta)$ can typically

1. Stochasticity can help to avoid local minima and saddle points,

1. Numerical evidence shows that convergence properties are superior to regular gradient descent.

In variational quantum algorithms, a parametrized quantum circuit $U(\\theta)$
is optimized by a classical optimization loop in order to minimize a function of the expectation
values. For example, consider the expectation values

for a set of observables ${A_i},$ and loss function

While the expectation values can be calculated analytically in classical simulations,
on quantum hardware we are limited to *sampling* from the expectation values; as the
number of samples (or shots) increase, we converge on the analytic expectation value, but can
never recover the exact expression. Furthermore, the parameter-shift rule
(`Schuld et al., 2018 <https://arxiv.org/abs/1811.11184>`\_\_) allows for analytic
quantum gradients to be computed from a linear combination of the variational circuits'
expectation values.

Putting these two results together, `Sweke et al. (2019) <https://arxiv.org/abs/1910.01155>`\_\_
show that samples of the expectation value fed into the parameter-shift rule provide
unbiased estimators of the quantum gradient—resulting in a form of stochastic gradient descent
(referred to as QSGD). Moreover, they show that convergence of the stochastic gradient
descent is guaranteed in sufficiently simplified settings, even in the case where the number
of shots is 1!

```
It is worth noting that the smaller the number of shots used, the larger the


At the same time, a reduced number of shots may significantly reduce the
```

Let's consider a simple example in PennyLane, comparing analytic gradient
descent (with exact expectation values) to stochastic gradient descent
using a finite number of shots.

## A single-shot stochastic gradient descent

Consider the Hamiltonian

```
H = \begin{bmatrix}
      8 & 4 & 0 & -6\\
      4 & 0 & 4 & 0\\
      0 & 4 & 8 & 0\\
      -6 & 0 & 0 & 0
    \end{bmatrix}.
```

We can solve for the ground state energy using
the variational quantum eigensolver (VQE) algorithm.

Let's use the `lightning.qubit` simulator for both the analytic gradient,
as well as the estimated gradient using number of shots $N\\in{1, 100}.$

We can use `qp.Hermitian` to directly specify that we want to measure
the expectation value of the matrix $H:$

Now, we create three QNodes, each corresponding to a device above,
and optimize them using gradient descent via the parameter-shift rule.

Note that in the latter two cases we are sampling from an unbiased
estimator of the cost function, not the analytic cost function.

To track optimization convergence, approaches could include:

- Evaluating the cost function with a larger number of samples at specified
  intervals,

- Keeping track of the *moving average* of the low-shot cost evaluations.

We can now plot the cost against optimization step for the three cases above.

Using the trained parameters from each optimization strategy, we can
evaluate the analytic quantum device:

Amazingly, we see that even the `shots=1` optimization converged
to a reasonably close approximation of the ground-state energy!

Optimizing the circuit using gradient descent via the parameter-shift rule:

During doubly stochastic gradient descent, we are sampling from terms of the
analytic cost function, so it is not entirely instructive to plot the cost
versus optimization step—partial sums of the terms in the Hamiltonian
may have minimum energy below the ground state energy of the total Hamiltonian.
Nevertheless, we can keep track of the cost value moving average during doubly
stochastic gradient descent as an indicator of convergence.

Finally, verifying that the doubly stochastic gradient descent optimization
correctly provides the ground state energy when evaluated for a larger
number of shots:

While stochastic gradient descent requires more optimization steps to achieve
convergence, it is worth noting that it requires significantly fewer quantum
device evaluations, and thus may as a result take less time overall.

## References

1. Ryan Sweke, Frederik Wilde, Johannes Jakob Meyer, Maria Schuld, Paul K. Fährmann,
   Barthélémy Meynard-Piganeau, Jens Eisert. "Stochastic gradient descent for

   <https://arxiv.org/abs/1910.01155>\`\_\_, 2019.
