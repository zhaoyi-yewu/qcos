<!-- 由 demo2md.py 从 tutorial_iqp_circuit_optimization_jax/demo.py 转换 -->

<center>

`gates = [gen1, gen2, ...]`

</center>

that specifies the generators of the gates (each generator with an independent trainable parameter).
Each element of `gates` is associated with a different parameter, and is a list of lists of integers
that specifies the generator for that parameter. For example,

<center>

`gen1 = [[0,1]]`

</center>

specifies that the generator of the first gate is $X\\otimes X$ acting on
the first two qubits of the circuit, i.e. `wires` `0` and `1`. We can also define generators that are sums
of tensor products of Pauli X operators by including more elements. For example,

<center>

`gen1 = [[0,1], [0]]`

</center>

would correspond to a gate with a single parameter with generator $X\\otimes X$ +
$X\\otimes I$.

Here we will work with the following set of gates

i.e. one and two body generators acting on three qubits, each with an independent parameter.

## Expectation values

IQPopt can be applied to problems that involve measuring expectation values of tensor products of Pauli Z observables of
parameterized IQP circuits.

We will represent these observables with binary lists, where a nonzero element denotes the
presence of a Pauli Z operator on that qubit. For example, in a three-qubit circuit, the operator

will be represented as

<center>

`op = [1,0,1]`

</center>

Let's now put this into practice and build a PennyLane circuit out of a `gates` list.

## Creating an IQP circuit with PennyLane

To build a parameterized IQP circuit in PennyLane (with input state
$\\vert 0 \\rangle$), we can use the :class:`~pennylane.IQP` template, which
takes the gate parameters, the number of qubits in the circuit and the generators of the gates.
Additionally, we can evaluate expectation values of tensor products of Pauli Z operators
specified by lists of the form `op` above with the following

Now we have our circuit as

With this, we can now calculate all expectation values of Pauli Z tensors of any parameterized IQP
circuit we can think of. Let's see an example using our `gates` list from above.

## Estimating expectation values with IQPopt

We can perform the same operations as our PennyLane circuit above, although using approximations instead of exact values. The benefit is that we can work with very
large circuits.

Starting from a paper on simulating quantum computers with probabilistic methods [^nest] from Van den Nest (Theorem 3), one can arrive at the following expression
for expectation values of Pauli Z operators

where:

- $\\boldsymbol{a}$ is the bitstring representation of the operator whose expectation value we want to compute.
- $\\boldsymbol{z}$ represents bitstring samples drawn from the uniform distribution $U$.
- $\\theta\_{j}$ are the trainable parameters.
- $\\boldsymbol{g}\_{j}$ are the different generators, also represented as bitstrings.

Although this expression is exact, computing the expectation exactly requires an exponential number of samples $\\boldsymbol{z}$. Instead, we can
replace the expectation with an empirical mean and compute an unbiased estimate of
$\\langle Z\_{\\boldsymbol{a}} \\rangle$ efficiently. That is, if we sample a batch of $s$
bitstrings ${\\boldsymbol{z}\_i}$ from the uniform distribution and compute the sample mean

we obtain an unbiased estimate $\\hat{\\langle Z\_{\\boldsymbol{a}}\\rangle}$ of
$\\langle Z\_{\\boldsymbol{a}}\\rangle$, meaning that

The error of this approximation is well known since, by the central limit theorem, the standard
deviation of the sample mean of a bounded random variable decreases as

where $s$ is the number of samples.

Let's see now how to use the :func:`~pennylane.qnn.iqp_expval` function to calculate expectation values, based on the same
arguments in the previous example. First, we create the circuit object with `IqpSimulator`,
which takes in the number of qubits `n_qubits` and the `gates` in our usual format:

Here we are using the estimator method added in PennyLane v0.44 but note that this functionality is also available in
IQPopt via the class method `IqpSimulator.op_expval`)

The :func:`~pennylane.qnn.iqp_expval` function requires a PauliZ operator specified by its binary
representation `op`, a parameter array `params`, the circuit `gates`, the number of qubits `n_qubits`,
a new parameter `n_samples` (the number of samples $s$) that controls
the precision of the approximation (the more the better), and a JAX pseudo random number generator
key to seed the randomness of the sampling. It returns the expectation value estimate as well as its
standard error.

Using the same `params` and `op` as before:

Since the calculation is stochastic, the result is not exactly the same as
the one obtained with PennyLane's `qp.expval` method. However, as we can see, they are within the standard error `std`. You can try
increasing `n_samples` in order to obtain a more accurate approximation.

Additionally, this function supports fast batch evaluation of expectation values. By specifying a batch of operators `ops` as an array, we can compute expectation values and errors in parallel using the same syntax.

With PennyLane's simulator method, surpassing 30 qubits would be extremely time-consuming. However, with :func:`~pennylane.qnn.iqp_expval`, we can scale far beyond that with ease.

## Sampling and probabilities

If we measure the output qubits of an IQP circuit, we generate samples of binary vectors according to
the distribution

where $U(\\boldsymbol{\\theta})$ is the parametrized IQP circuit. For a low number of qubits, we
can use PennyLane to obtain the output probabilities of the circuit as well as sample from it. Note
that there is not an efficient algorithm to do this for large numbers of qubits, so PennyLane
returns an error in this case.

These functions are already implemented in the `IqpSimulator` object. The `.probs()` method
works as it does in PennyLane, where the returned array of probabilities is in lexicographic order.

As we can see, we can't sample or know the probabilities of the circuit for the large one. The only
efficient approximation algorithm we have is for the calculation of expectation values. Let's see
how time scales for each of the methods using a logarithmic plot.

In the previous figure, you can see that the time to sample or compute probabilities scales
exponentially, however expectation values are very efficient (the scaling can be shown to be
linear).

## Optimizing an IQPopt circuit

Circuits can be optimized via a separate `Trainer` class. To instantiate a trainer object, we first
define a `loss function` (also called an objective function), an `optimizer`, and an initial `stepsize` for
the gradient descent. Continuing our `small_circuit` example from before, below we define a simple
loss function that is a sum of expectation values returned by `op_expval()` .

Any differentiable loss function expressible in [JAX](demos/tutorial_jax_transformations) can be defined, but must have a first argument
`params` that corresponds to the optimization parameters of the circuit. To minimize the loss
function, we call the method `train()` , which requires the number of iterations `n_iters` and
the initial arguments of the loss function `loss_kwargs` given as a dictionary object. This
dictionary must contain a key `params` whose corresponding value specifies the initial parameters.

This training process finds its global minimum at loss = -3.0, which is the minimum possible with
the defined loss function.

## Generative machine learning tools

The IQPopt package contains a dedicated module `gen_qml` with functionality to train and evaluate
generative models expressed as `IqpSimulator` circuits. Note that, since sampling from IQP circuits
is hard, these circuits may lead to advantages for generative machine learning tasks relative to
classical models!

Training via the maximum mean discrepancy loss

```

The Maximum Mean Discrepancy (MMD) [^gretton] is an integral probability metric that measures the
similarity between two probability distributions and can serve as a loss function to train
generative models. We will focus on the square of the MMD, which can be written as


Using a Gaussian kernel,


it has one parameter called ``sigma``, the bandwidth of this kernel. The
squared MMD is typically calculated using samples from both probability distributions, and we have an implementation available for this in the ``gen_qml`` module.

This metric can also be estimated efficiently with expectation values of Pauli Z operators only [^recio1].
This means that if we have an ``IqpSimulator`` object, we can also estimate the MMD loss.

The implementation in the ``gen_qml`` module only needs an additional parameter, ``n_ops``, that
controls the accuracy of this value. For each of these ``n_ops``, an expectation value will be
calculated with ``n_samples``. The higher the number of operators and samples, the better the
precision.

Let's see it in an example with 20 qubits:

Now, similar to what we did a few sections back in *Optimizing a circuit*, this function can be used
with a ``Trainer`` object to train a quantum generative model given as a parameterized IQP circuit.

Using the last defined 20 qubits circuit:

We can now try to see how well this generative IQP circuit resembles the ground truth. Since we are
not working with a large number of qubits, we can sample from the circuit with the PennyLane
machinery. We can then compare our trained and untrained samples with the ground truth through a
histogram of the bitstring weights and evaluate the distributions.

As we can see the trained circuit closely resembles the ground truth distribution. Although we won't
cover it in this demo, the package also contains tools to evaluate generative models and investigate
model dropping via the Kernel Generalized Empirical Likelihood [^ravuri].


## Conclusion

As a final takeaway, IQPopt stands out as perhaps the only tool that enables researchers to analyze large-scale circuits with potential advantages using numerical methods. By doing so, it opens up opportunities
to explore systems that are too intricate for traditional pen-and-paper calculations and, as a
result, it has the potential to uncover insights that were previously inaccessible.


## References


    Simon C. Marshall, Scott Aaronson, Vedran Dunjko
    "Improved separation between quantum and classical computers for sampling and functional tasks"
    `arXiv:410.20935 <https://arxiv.org/abs/2410.20935>`__, 2024.


    Erik Recio, Joseph Bowles.
    "IQPopt: Fast optimization of instantaneous quantum polynomial circuits in JAX".
    `arXiv:2501.04776 <https://arxiv.org/abs/2501.04776>`__, 2025.


   M. Van den Nest.
   "Simulating quantum computers with probabilistic methods"
   `arXiv:0911.1624 <https://arxiv.org/abs/0911.1624>`__, 2010.


   Arthur Gretton, Karsten M. Borgwardt, Malte J. Rasch, Bernhard Schölkopf, Alexander Smola.
   "A Kernel Two-Sample Test"
   `http://jmlr.org/papers/v13/gretton12a.html <http://jmlr.org/papers/v13/gretton12a.html>`__, in Journal of Machine Learning Research 13.25, pp. 723-773, 2012.


   Suman Ravuri, Mélanie Rey, Shakir Mohamed, Marc Peter Deisenroth.
   "Understanding Deep Generative Models with Generalized Empirical Likelihoods"
   `arXiv:2306.09780 <https://arxiv.org/abs/2306.09780>`__, 2023.
```
