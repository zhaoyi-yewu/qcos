<!-- 由 demo2md.py 从 tutorial_backprop/demo.py 转换 -->

Quantum gradients with backpropagation

```
:property="og:image": https://pennylane.ai/qml/_static/demonstration_assets/sphx_glr_tutorial_backprop_002.png
```

In PennyLane, any quantum device, whether a hardware device or a simulator, can be
trained using the [parameter-shift rule](/glossary/parameter_shift) to compute quantum
gradients. Indeed, the parameter-shift rule is ideally suited to hardware devices, as it does
not require any knowledge about the internal workings of the device; it is sufficient to treat
the device as a 'black box', and to query it with different input values in order to determine the gradient.

When working with simulators, however, we *do* have access to the internal (classical)
computations being performed. This allows us to take advantage of other methods of computing the
gradient, such as backpropagation, which may be advantageous in certain regimes. In this tutorial,
we will compare and contrast the parameter-shift rule against backpropagation, using
the PennyLane :class:`default.qubit <pennylane.devices.default_qubit>`
device.

## The parameter-shift rule

The parameter-shift rule states that, given a variational quantum circuit $U(\\boldsymbol
\\theta)$ composed of parametrized Pauli rotations, and some measured observable $\\hat{B},$ the
derivative of the expectation value

```
\langle \hat{B} \rangle (\boldsymbol\theta) =
\langle 0 \vert U(\boldsymbol\theta)^\dagger \hat{B} U(\boldsymbol\theta) \vert 0\rangle
```

with respect to the input circuit parameters $\\boldsymbol{\\theta}$ is given by

\\nabla\_{\\theta_i}\\langle \\hat{B} \\rangle(\\boldsymbol\\theta)
= \\frac{1}{2}
\\left\[
\\langle \\hat{B} \\rangle\\left(\\boldsymbol\\theta + \\frac{\\pi}{2}\\hat{\\mathbf{e}}\_i\\right)
\- \\langle \\hat{B} \\rangle\\left(\\boldsymbol\\theta - \\frac{\\pi}{2}\\hat{\\mathbf{e}}\_i\\right)
\\right\].

Thus, the gradient of the expectation value can be calculated by evaluating the same variational
quantum circuit, but with shifted parameter values (hence the name, parameter-shift rule!).

Let's have a go implementing the parameter-shift rule manually in PennyLane.

Let's test the variational circuit evaluation with some parameter input:

initial parameters

We can also draw the executed quantum circuit:

Now that we have defined our variational circuit QNode, we can construct
a function that computes the gradient of the $i\\text{th}$ parameter
using the parameter-shift rule.

In order to compute the gradient with respect to *all* parameters, we need
to loop over the index `i`:

We can compare this to PennyLane's *built-in* quantum gradient support by using
the `jax.grad` function. Remember, when we defined the
QNode, we specified that we wanted it to be differentiable using the parameter-shift
method (`diff_method="parameter-shift"`).

Alternatively, we can directly compute quantum gradients of QNodes using
PennyLane's built in :mod:`qp.gradients <pennylane.gradients>` module:

If you count the number of quantum evaluations, you will notice that we had to evaluate the circuit
`2*len(params)` number of times in order to compute the quantum gradient with respect to all
parameters. While reasonably fast for a small number of parameters, as the number of parameters in
our quantum circuit grows, so does both

1. the circuit depth (and thus the time taken to evaluate each expectation value or 'forward' pass), and

1. the number of parameter-shift evaluations required.

Both of these factors increase the time taken to compute the gradient with
respect to all parameters.

Benchmarking

```

Let's consider an example with a significantly larger number of parameters.
We'll make use of the :class:`~pennylane.StronglyEntanglingLayers` template
to make a more complicated QNode.

This circuit has 180 parameters. Let's see how long it takes to perform a forward
pass of the circuit.

We can now estimate the time taken to compute the full gradient vector,
and see how this compares.

create the gradient function

Based on the parameter-shift rule, we expect that the amount of time to compute the quantum
gradients should be approximately $2p\Delta t_{f}$ where $p$ is the number of
parameters and $\Delta t_{f}$ if the time taken for the forward pass. Let's verify this:

## Backpropagation

An alternative to the parameter-shift rule for computing gradients is
`reverse-mode autodifferentiation <https://en.wikipedia.org/wiki/Reverse_accumulation>`__.
Unlike the parameter-shift method, which requires $2p$ circuit evaluations for
$p$ parameters, reverse-mode requires only a *single* forward pass of the
differentiable function to compute
the gradient of all variables, at the expense of increased memory usage.
During the forward pass, the results of all intermediate subexpressions are stored;
the computation is then traversed *in reverse*, with the gradient computed by repeatedly
applying the chain rule.
In most classical machine learning settings (where we are training scalar loss functions
consisting of a large number of parameters),
reverse-mode autodifferentiation is the
preferred method of autodifferentiation—the reduction in computational time enables larger and
more complex models to be successfully trained. The backpropagation algorithm is a particular
special-case of reverse-mode autodifferentiation, which has helped lead to the machine learning
explosion we see today.

In quantum machine learning, however, the inability to store and utilize the results of
*intermediate* quantum operations on hardware remains a barrier to using backprop;
while reverse-mode
autodifferentiation works fine for small quantum simulations, only the
parameter-shift rule can be used to compute gradients on quantum hardware directly. Nevertheless,
when training quantum models via classical simulation, it's useful to explore the regimes where
reverse-mode differentiation may be a better choice than the parameter-shift rule.

Benchmarking
```

When creating a QNode, [PennyLane supports various methods of differentiation](code/api/pennylane.qnode), including `"parameter-shift"` (which we used previously),
`"finite-diff"`, `"reversible"`, and `"backprop"`. While `"parameter-shift"` works with all devices
(simulator or hardware), `"backprop"` will only work for specific simulator devices that are
designed to support backpropagation.

One such device is :class:`default.qubit <pennylane.devices.DefaultQubit>`. It
has backends written using JAX and Autograd, so when used with the
JAX and Autograd interfaces respectively, supports backpropagation.
In this demo, we will use the JAX interface.

When defining the QNode, we specify `diff_method="backprop"` to ensure that
we are using backpropagation mode. Note that this is the *default differentiation
mode* for the `default.qubit` device.

Let's see how long it takes to perform a forward pass of the circuit.

Comparing this to the forward pass from `default.qubit`, we note that there is some potential
overhead from using backpropagation. We can now estimate the time required to perform a
gradient computation via backpropagation:

Unlike with the parameter-shift rule, the time taken to perform the backwards pass appears
of the order of a single forward pass! This can significantly speed up training of simulated
circuits with many parameters.

## Time comparison

Let's compare the two differentiation approaches as the number of trainable parameters
in the variational circuit increases, by timing both the forward pass and the gradient
computation as the number of layers is allowed to increase.

We'll continue to use the same ansatz as before, but to reduce the time taken
to collect the data, we'll reduce the number and repetitions of timings per data
point. Below, we loop over a variational circuit depth ranging from 0 (no gates/
trainable parameters) to 20. Each layer will contain $3N$ parameters, where
$N$ is the number of wires (in this case, we have $N=4$).

We now import matplotlib, and plot the results.

<br>

We can see that the computational time for the parameter-shift rule increases with
increasing number of parameters, as expected, whereas the computational time
for backpropagation appears much more constant, with perhaps a minute linear increase
with $p.$ Note that the plots are not perfectly linear, with some 'bumpiness' or
noisiness. This is likely due to low-level operating system jitter, and
other environmental fluctuations—increasing the number of repeats can help smooth
out the plot.

For a better comparison, we can scale the time required for computing the quantum
gradients against the time taken for the corresponding forward pass:

<br>

We can now see clearly that there is constant overhead for backpropagation with
`default.qubit`, but the parameter-shift rule scales as $\\sim 2p.$
