<!-- 由 demo2md.py 从 tutorial_how_to_quantum_just_in_time_compile_vqe_catalyst/demo.py 转换 -->

## Simple VQE workflow

The VQE algorithm takes a molecular Hamiltonian and a parametrized circuit preparing the trial state
of the molecule. The cost function is defined as the expectation value of the Hamiltonian computed
in the trial state. With VQE, the lowest energy state of the Hamiltonian can be computed using an
iterative optimization of the cost function. In PennyLane, this optimization is performed by a
classical optimizer which (in principle) leverages a quantum computer to evaluate the cost function
and calculate its gradient at each optimization step.

Step 1: Create the Hamiltonian

```

The first step is to specify the molecule we want to simulate. We can download the $H_3^+$
Hamiltonian from the `PennyLane Datasets
service <https://pennylane.ai/datasets/h3-cation>`__:

Step 2: Create the cost function
```

Here, we prepare the initial state of the quantum circuit using the Hartree-Fock state, and then use
the :class:`~pennylane.DoubleExcitation` template to create our parametrized circuit ansatz.
Finally, we measure the expectation value of our Hamiltonian.

The Hartree-Fock State

Step 3: Optimize the circuit

```

Since we are using AutoGrad, we can use PennyLane’s built-in
:class:`~pennylane.GradientDescentOptimizer` to optimize the circuit.

## Quantum just-in-time compiling VQE

To take advantage of quantum just-in-time compilation, we need to modify the above workflow in two
ways:

1. Instead of AutoGrad/NumPy, We need to use `JAX <https://github.com/google/jax>`__, a machine


2. We need to decorate our workflow with the :func:`~pennylane.qjit` decorator, to indicate that


When dealing with more complex workflows, we may also need to update/adjust other aspects, including
how we write control flow. For more details, see the `Catalyst sharp bits
documentation <https://docs.pennylane.ai/projects/catalyst/en/stable/dev/sharp_bits.html>`__.

Step 2: Create the QJIT-compiled cost function
```

When creating the cost function, we want to make sure that all parameters and arrays are created
using JAX. We can now decorate the cost function with :func:`~pennylane.qjit`:

Step 3: Optimize the QJIT-compiled circuit

```

We can now optimize the circuit. Unlike before, we cannot use PennyLane’s built-in optimizers (such
as :func:`~.GradientDescentOptimizer`) here, as they are designed to work with AutoGrad and are
not JAX compatible.

Instead, we can use `Optax <https://github.com/google-deepmind/optax>`__, a library designed for
optimization using JAX, as well as the :func:`~.catalyst.value_and_grad` function, which allows us to
differentiate through quantum just-in-time compiled workflows while also returning the cost value.
Here we use :func:`~.catalyst.value_and_grad` as we want to be able to print out and track our
cost function during execution, but if this is not required the :func:`~.catalyst.grad` function
can be used instead.

Step 4: QJIT-compile the optimization
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

In the above example, we QJIT-compiled *just* the optimization update step, as well as the cost
function. We can instead rewrite the above so that the *entire* optimization loop is QJIT-compiled,
leading to further performance improvements:

Note that here we use the QJIT-compatible :func:`~pennylane.for_loop` function, which allows
classical control flow in hybrid quantum-classical workflows to be compiled.
```
