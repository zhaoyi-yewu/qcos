<!-- 由 demo2md.py 从 tutorial_how_to_use_noise_models/demo.py 转换 -->

Noise models are essential for understanding and describing the effects of physical errors
in a quantum computation. They allow for simulating the imperfections in state evolution
arising from environment-based `errors <https://pennylane.ai/codebook/07-error-correction/>`\_\_,
state preparation routines, measurements, and more.

Here, we show how to use the features provided in PennyLane's :mod:`~.pennylane.noise`
module to construct and manipulate noise models, enabling noisy simulation (see the [noise module documentation](pennylane:code/qp_noise) for more details). In PennyLane,
noise models are constructed from two main components:

1. Boolean conditions (referred to as *conditionals*) that dictate whether noise is inserted into the circuit.
1. Callables (called noise *functions*) that apply noise operations when a corresponding condition is satisfied.

The following figure is an example that shows how a noise model transforms a sample circuit by inserting
amplitude and phase damping errors for :class:`~.pennylane.RX`
and :class:`~.pennylane.RY` gates, respectively.

In the upcoming sections, we will first cover the underlying components of
noise models and learn how to use them to construct desired noise models.
Finally, we will use our noise model to perform noisy simulations.

Noise functions

```

Callables that apply noise operations are referred to as **noise functions** and have the
signature ``fn(op, **metadata) -> None``. Their definition has no return statement and
contains the error operations that are *inserted* when a gate operation in the circuit
satisfies corresponding conditional. There are a few ways to construct noise functions:

1. **Single-instruction noise functions:** To add a single-operation noise, we can use
   :func:`~pennylane.noise.partial_wires`. It performs a partial initialization of the

2. **User-defined noise functions:** For adding more sophisticated and custom noise,


For example, one can use the following to insert a depolarization error and show
the error that gets queued with an example gate operation:

Creating a noise model
```

We can now create a PennyLane :class:`~.pennylane.NoiseModel` by stitching together
multiple condition-callable pairs, where noise operations are inserted into the
circuit when their corresponding condition is satisfied. For the first pair, we
will use the previously constructed conditional and callable to insert a depolarization
error after :class:`~.pennylane.RX` gates that satisfy $|\\phi| < 1.0$ and that
act on the wires $\\in {0, 1}$.

Next, we construct a pair to mimic thermal relaxation errors that are encountered
during the state preparation via :class:`~.pennylane.ThermalRelaxationError`:

By default, noise operations specified by a noise function will be inserted *after* the
gate operation that satisfies the conditional. However, they can be inserted in a custom
order by manually queuing the evaluated gate operation via :func:`~pennylane.apply`
within the function definition. For example, we can add a sandwiching constant-valued
rotation error for :class:`~.pennylane.Hadamard` gates on the wires $\\in {0, 1}$:

Finally, we can build the noise model with some required `metadata` for `noise2`:

Adding noise models to your workflow

```

Now that we have built our noise model, we can learn how to use it.
A noise model can be applied to a circuit or device via the
:func:`~pennylane.add_noise` transform. For example, consider
the following circuit that performs the evolution and de-evolution
of a given initial state based on some parameters:

To attach the ``noise_model`` to this quantum circuit, we use the
:func:`~.pennylane.add_noise` transform:

We can then use the ``noisy_circuit`` to run noisy simulations as shown below:

The fidelity for the state obtained from the ideal circuit is $\approx 1.0$,
which is expected since our circuit effectively does nothing to the initial state.
We see that this is not the case for the result obtained from the noisy simulation,
due to the error operations inserted in the circuit.
```
