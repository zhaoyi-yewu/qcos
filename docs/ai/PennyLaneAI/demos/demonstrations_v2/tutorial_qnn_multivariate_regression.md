<!-- 由 demo2md.py 从 tutorial_qnn_multivariate_regression/demo.py 转换 -->

Multidimensional regression with a variational quantum circuit

In this tutorial, we show how to use a variational quantum circuit to fit the simple multivariate function

In [^schuld] it has been shown that, under some conditions, there exist variational quantum circuits that are expressive enough to realize any possible set
of Fourier coefficients. We will use a simple two-qubit parameterized quantum circuit to construct a partial Fourier series for fitting
the target function.

The main outline of the process is as follows:

1. Build a circuit consisting of layers of alternating data-encoding and parameterized training blocks.

1. Optimize the expectation value of the circuit output against a target function to be fitted.

1. Obtain a partial Fourier series for the target function. Since the function is not periodic, this partial Fourier series will only approximate the function in the region we will use for training.

1. Plot the optimized circuit expectation value against the exact function to compare the two.

## What is a quantum model?

A quantum model $g\_{\\vec{\\theta}}(\\vec{x})$ is the expectation value of some observable $M$ estimated
on the state prepared by a parameterized circuit $U(\\vec{x}, \\vec{\\theta})$:

By repeatedly running the circuit with a set of parameters $\\vec{\\theta}$ and set of data points $\\vec{x}$, we can
approximate the expectation value of the observable $M$ in the state $U(\\vec{x}, \\vec{\\theta}) | 0 \\rangle.$ Then, the parameters can be
optimized to minimize some loss function.

## Building the variational circuit

In this example, we will use a variational quantum circuit to find the Fourier series that
approximates the function $f(x_1, x_2) = \\frac{1}{2} \\left( x_1^2 + x_2^2 \\right)$. The variational circuit that we are using is made up of $L$ layers. Each layer consists of a *data-encoding block*
$S(\\vec{x})$ and a *training block* $W(\\vec{\\theta})$. The overall circuit is:

The training blocks $W(\\vec{\\theta})$ depend on the parameters $\\vec{\\theta}$ that can be optimized classically.

![](../_static/demonstration_assets/qnn_multivariate_regression/qnn_circuit.png)

We will build a circuit such that the expectation value of the $Z\\otimes Z$ observable is a partial Fourier series
that approximates $f(\\vec{x})$, i.e.,

Then, we can directly plot the partial Fourier series. We can also apply a Fourier transform to
$g\_{\\vec{\\theta}}$, so we can obtain the Fourier coefficients, $c\_\\vec{\\omega}$. To know more about how to obtain the
Fourier series, check out these two related tutorials [^demoschuld], [^demoqibo].

## Constructing the quantum circuit

First, let's import the necessary libraries and seed the random number generator. We will use Matplotlib for plotting and JAX [^demojax] for optimization.
We will also define the device, which has two qubits, using :func:`~.pennylane.device`.

Now we will construct the data-encoding circuit block, $S(\\vec{x})$, as a product of $R_z$ rotations:

$$
S(\\vec{x}) = R_z(x_1) \\otimes R_z(x_2).
$$

Specifically, we define the $S(\\vec{x})$ operator using the :class:`~.pennylane.AngleEmbedding` function.

For the $W(\\vec{\\theta})$ operator, we will use an ansatz that is available in PennyLane, called :class:`~.pennylane.StronglyEntanglingLayers`.

Now we will build the circuit in PennyLane by alternating layers of $W(\\vec{\\theta})$ and $S(\\vec{x})$ layers. On this prepared state, we estimate the expectation value of the $Z\\otimes Z$ operator, using PennyLane's :func:`~.pennylane.expval` function.

The function we will be fitting is $f(x_1, x_2) = \\frac{1}{2} \\left( x_1^2 + x_2^2 \\right)$, which we will define as `target_function`:

Now we will specify the range of $x_1$ and $x_2$ values and store those values in an input data vector. We are fitting the function for $x_1, x_2 \\in [-1, 1]$ using 30 evenly spaced samples for each variable.

Now we build the training data with the exact target function $f(x_1, x_2)$. To do so, it is convenient to\
create a two-dimensional grid to make sure that, for each value of
$x_1,$ we perform a sweep over all the values of $x_2$ and vice-versa.

We define `x_train` and `y_train` using the above vectors, reshaping them for our convenience

## Optimizing the circuit

We want to optimize the circuit above so that the expectation value of $Z \\otimes Z$
approximates the exact target function. This is done by minimizing the mean squared error between
the circuit output and the exact target function. In particular, the optimization
process to train the variational circuit will be performed using JAX, an auto differentiable machine learning framework
to accelerate the classical optimization of the parameters. Check out [^demojax]
to learn more about
how to use JAX to optimize your QML models.

![](../_static/demonstration_assets/qnn_multivariate_regression/qnn_diagram.jpg)

Here, we are choosing an Adam optimizer with a learning rate of 0.05 and 300 steps.

Now we will train the variational circuit with 4 layers and obtain a vector $\\vec{\\theta}$ with the optimized parameters.

If you run this yourself, you'll see that the training step with JAX is extremely fast!
Once the optimized $\\vec{\\theta}$ has been obtained, we can use those parameters to build our fitted version of the function.

To compare the fitted function to the exact target function, let's take a look at the $R^2$ score:

Let's now plot the results to visually check how good our fit is!

Cool! We have managed to successfully fit a multidimensional function using a parametrized quantum circuit!
