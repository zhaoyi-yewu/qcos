<!-- 由 demo2md.py 从 tutorial_jax_transformations/demo.py 转换 -->

Using JAX with PennyLane

JAX is an incredibly powerful scientific computing library that has been gaining traction in
both the physics and deep learning communities. While JAX was originally designed for
classical machine learning (ML), many of its transformations are also useful
for quantum machine learning (QML), and can be used directly with PennyLane.

![](../_static/demonstration_assets/jax_logo/jax.png)

In this tutorial, we'll go over a number of JAX transformations and show how you can
use them to build and optimize quantum circuits. We'll show examples of how to
do gradient descent with `jax.grad`, run quantum circuits in parallel
using `jax.vmap`, compile and optimize simulations with `jax.jit`,
and control and seed the random nature of quantum computer simulations
with `jax.random`. By the end of this tutorial you should feel just as comfortable
transforming quantum computing programs with JAX as you do transforming your
neural networks.

If this is your first time reading PennyLane code, we recommend going through
the [basic tutorial](demos/tutorial_qubit_rotation)
first. It's all in vanilla NumPy, so you should be able to
easily transfer what you learn to JAX when you come back.

With that said, we begin by importing PennyLane, JAX, the JAX-provided version of NumPy and
set up a two-qubit device for computations. We'll be using the `default.qubit` device
for the first part of this tutorial.

Let's start with a simple example circuit that generates a two-qubit entangled state,
then evaluates the expectation value of the Pauli-Z operator on the first wire.

We can now execute the circuit just like any other python function.

Notice that the output of the circuit is a JAX `DeviceArray`.
In fact, when we use the `default.qubit` device, the entire computation
is done in JAX, so we can use all of the JAX tools out of the box!

Now let's move on to an example of a transformation. The code we wrote above is entirely
differentiable, so let's calculate its gradient with `jax.grad`.

And that's QML in a nutshell! If you've done classical machine learning before,
the above training loop should feel very familiar to you. The only difference is
that we used a quantum computer (or rather, a simulation of one) as part of our
model and cost calculation. In the end, almost all QML problems involve tuning some
parameters and minimizing some cost function, just like classical ML.
While classical ML focuses on learning classical systems like language or vision,
QML is most useful for learning about quantum systems. For example,
[finding chemical ground states](demos/tutorial_vqe)
or learning to [sample thermal energy states](demos/tutorial_vqt).

Let's now set up our ES training loop. The idea is pretty simple. First, we
calculate the expected values of each of our parameters. The cost values
then determine the "weight" of that example. The lower the cost, the larger the weight.
These batches are then used to generate a new set of parameters.

Needed to do randomness with JAX.
For more info on how JAX handles randomness, see the documentation.
https://jax.readthedocs.io/en/latest/jax.random.html

## How to use jax.jit: Compiling Circuit Execution

![](../_static/demonstration_assets/jax_logo/jaxjit.png)

JAX is built on top of `XLA <https://www.tensorflow.org/xla>`__, a powerful
numerics library that can optimize and cross compile computations to different hardware,
including CPUs, GPUs, etc. JAX can compile its computation to XLA via the `jax.jit`
`transform. <https://jax.readthedocs.io/en/latest/jax.html?highlight=jit#jax.jit>`__

When compiling an XLA program, the compiler will do several rounds of optimization
passes to enhance the performance of the computation. Because of this compilation overhead,
you'll generally find the first time calling the function to be slow, but all subsequent
calls are much, much faster. You'll likely want to do it if you're running
the same circuit over and over but with different parameters, like you would find in almost
all variational quantum algorithms.

## Shots and Sampling with JAX

JAX was designed to enable experiments to be as repeatable as possible. Because of this,
JAX requires us to seed all randomly generated values (as you saw in the above
batching example). Sadly, the universe doesn't allow us to seed real quantum computers,
so if we want our JAX to mimic a real device, we'll have to handle randomness ourselves.

To learn more about how JAX handles randomness, visit their
`documentation site. <https://jax.readthedocs.io/en/latest/jax.random.html>`\_\_

To set the random number generating key, you'll have to pass the `jax.random.PRNGKey`
when constructing the device. Because of this, if you want to use `jax.jit` with randomness,
the device construction will have to happen within that jitted method.
