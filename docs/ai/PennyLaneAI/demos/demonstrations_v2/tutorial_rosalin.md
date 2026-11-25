<!-- 由 demo2md.py 从 tutorial_rosalin/demo.py 转换 -->

Frugal shot optimization with Rosalin

In this tutorial we investigate and implement the Rosalin (Random Operator Sampling for
Adaptive Learning with Individual Number of shots) from
Arrasmith et al. [^arrasmith2020]. In this paper, a strategy
is introduced for reducing the number of shots required when optimizing variational quantum
algorithms, by both:

- Frugally adapting the number of shots used per parameter update, and

- Performing a weighted sampling of operators from the cost Hamiltonian.

  The Rosalin optimizer is available in PennyLane via the
  :class:`~.pennylane.ShotAdaptiveOptimizer`.

## Background

While a large number of papers in variational quantum algorithms focus on the
choice of circuit ansatz, cost function, gradient computation, or initialization method,
the optimization strategy—an important component affecting both convergence time and
quantum resource dependence—is not as frequently considered. Instead, common
'out-of-the-box' classical optimization techniques, such as gradient-free
methods (COBLYA, Nelder-Mead), gradient-descent, and Hessian-free methods (L-BFGS) tend to be used.

However, for variational algorithms such as [VQE](demos/tutorial_vqe), which involve evaluating
a large number of non-commuting operators in the cost function, decreasing the number of
quantum evaluations required for convergence, while still minimizing statistical noise, can
be a delicate balance.

Recent work has highlighted that 'quantum-aware' optimization techniques
can lead to marked improvements when training variational quantum algorithms:

- [demos/tutorial_quantum_natural_gradient](demos/tutorial_quantum_natural_gradient) descent by Stokes et al. [^stokes2019], which

- The work of Sweke et al. [^sweke2019], which shows
  that quantum gradient descent with a finite number of shots is equivalent to
  `stochastic gradient descent <https://en.wikipedia.org/wiki/Stochastic_gradient_descent>`\_,
  and has guaranteed convergence. Furthermore, combining a finite number of shots with
  weighted sampling of the cost function terms leads to [demos/tutorial_doubly_stochastic](demos/tutorial_doubly_stochastic).

- The iCANS (individual Coupled Adaptive Number of Shots) optimization technique by
  Jonas Kuebler et al. [^kubler2020] adapts the number
  of shots measurements during training, by maximizing the expected gain per shot.

In this latest result by Arrasmith et al. [^arrasmith2020], the
idea of doubly stochastic gradient descent has been used to extend the iCANS optimizer,
resulting in faster convergence.

Over the course of this tutorial, we will explore their results; beginning first with a
demonstration of *weighted random sampling* of the cost Hamiltonian operators, before
combining this with the shot-frugal iCANS optimizer to perform doubly stochastic
Rosalin optimization.

## Weighted random sampling

Consider a Hamiltonian $H$ expanded as a weighted sum of operators $h_i$ that can
be directly measured:

Due to the linearity of expectation values, the expectation value of this Hamiltonian
can be expressed as the weighted sum of each individual term:

In the [doubly stochastic gradient descent demonstration](demos/tutorial_doubly_stochastic),
we estimated this expectation value by **uniformly sampling** a subset of the terms
at each optimization step, and evaluating each term by using the same finite number of shots
$N.$

However, what happens if we use a weighted approach to determine how to distribute
our samples across the terms of the Hamiltonian? In **weighted random sampling** (WRS),
the number of shots used to determine the expectation value $\\langle h_i\\rangle$
is a discrete random variable distributed according to a
`multinomial distribution <https://en.wikipedia.org/wiki/Multinomial_distribution>`\_\_,

with event probabilities

That is, the number of shots assigned to the measurement of the expectation value of the
$i\\text{th}$ term of the Hamiltonian is drawn from a probability distribution
*proportional to the magnitude of its coefficient* $c_i.$

To see this strategy in action, consider the Hamiltonian

We can solve for the ground state energy using the variational quantum eigensolver (VQE) algorithm.

First, let's import NumPy and PennyLane, and define our Hamiltonian.

We can now create our quantum device (let's use the `default.qubit` simulator).

Now, let's set the total number of shots, and determine the probability
for sampling each Hamiltonian term.

We can now use SciPy to create our multinomial distributed random variable
$S,$ using the number of trials (total shot number) and probability values:

Sampling from this distribution will provide the number of shots used to
sample each term in the Hamiltonian:

As expected, if we sum the sampled shots per term, we recover the total number of shots.

Let's now create our cost function. Recall that the cost function must do the
following:

1. It must sample from the multinomial distribution we created above,

1. It then must estimate the expectation value $\\langle h_i\\rangle$

   :class:`~.pennylane.templates.layers.StronglyEntanglingLayers`.

1. And, last but not least, estimate the expectation value
   $\\langle H\\rangle = \\sum_i c_i\\langle h_i\\rangle.$

Evaluating our cost function with some initial parameters, we can test out
that our cost function evaluates correctly.

Performing the optimization, with the number of shots randomly
determined at each optimization step:

Let's compare this against an optimization not using weighted random sampling.
Here, we will split the 8000 total shots evenly across all Hamiltonian terms,
also known as *uniform deterministic sampling*.

Comparing these two techniques:

We can see that weighted random sampling performs just as well as the uniform
deterministic sampling. However, weighted random sampling begins to show a
non-negligible improvement over deterministic sampling for large Hamiltonians
with highly non-uniform coefficients. For example, see Fig (3) and (4) of
Arrasmith et al. [^arrasmith2020], comparing weighted random sampling VQE optimization
for both $\\text{H}\_2$ and $\\text{LiH}$ molecules.

```
While not covered here, another approach that could be taken is
*weighted deterministic sampling*. Here, the number of shots is distributed
```

Rosalin optimization

```

We are now ready to use our Rosalin optimizer to optimize the initial VQE problem. But first let's
also create a separate cost function using an 'exact' quantum device, so that we can keep track of the
*exact* cost function value at each iteration.

Creating the optimizer and beginning the optimization:

Let's compare this to a standard Adam optimization. Using 100 shots per quantum
evaluation, for each update step there are 2 quantum evaluations per parameter.

Thus, Adam is using 2400 shots per update step.

Plotting both experiments:

The Rosalin optimizer performs significantly better than the Adam optimizer,
approaching the ground state energy of the Hamiltonian with strikingly
fewer shots.

While beyond the scope of this demonstration, the Rosalin optimizer can be
modified in various other ways; for instance, by incorporating *weighted hybrid
sampling* (which distributes some shots deterministically, with the remainder
done randomly), or by adapting the variant iCANS2 optimizer. Download
this demonstration from the sidebar 👉 and give it a go! ⚛️
```
