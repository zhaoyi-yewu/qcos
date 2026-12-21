<!-- 由 demo2md.py 从 tutorial_guide_to_pennylane_knowing_qiskit/demo.py 转换 -->

In this demo, we're going to demonstrate to you the fundamentals of PennyLane and all that makes it awesome, with
the idea in mind that you're coming from Qiskit. If you want to follow along on your computer, all you’ll
need to do is install the `PennyLane-Qiskit plugin <https://docs.pennylane.ai/projects/qiskit/en/stable/>`\_\_:

Now, let’s get started.

To convert this circuit to PennyLane, you just use `qp.from_qiskit`:

Want to measure some expectation values of Pauli operators, as well? Use `qp.from_qiskit_op` to
convert a `SparsePauliOp` into PennyLane’s equivalent operator.

Then, you can *append* the expectation value measurement — done with `qp.expval` — to the PennyLane
circuit when you create it with `qp.from_qiskit`:

And just like that, you’re in PennyLaneLand! ... *It's in your ears and in your eyes!* 🎶 . Now you might be asking: “What is `pl_func` and how
could I use it further?” To answer those questions, we need to get to know PennyLane a little better.

When we use `qp.from_qiskit` on our Qiskit circuit, this is equivalent to creating this function
in PennyLane.

Qubits in PennyLane are called *wires*. Why? As was mentioned, PennyLane is a hardware-agnostic
framework, and “wires” is a hardware-agnostic term for quantum degrees of freedom that

Now that we have the full picture of how a circuit gets created and executed in PennyLane, let’s take
a step back and summarize what’s going on.

The first thing you’ll notice is that PennyLane’s primitives are Pythonic and array-like; quantum circuits
are *functions*, returning measurements that behave like `NumPy arrays <https://numpy.org/doc/stable/reference/generated/numpy.array.html>`\_\_. The function `pl_circuit` is
called a *quantum node* (QNode), which is the union of two things:

- **A quantum function that contains quantum instructions**. This is `pl_func`, which just contains
  quantum operations (gates) and returns a measurement. In this case, `qp.counts(wires=1)` is
  the measurement, which counts the number of times each basis state is sampled and returns a dictionary
  whose values are NumPy arrays.

- **A device** (e.g., `qp.device("default.qubit")`). PennyLane has `many devices you can choose from <https://pennylane.ai/plugins/#built-in-devices>`\_\_,
  but `"default.qubit"` is our battle-tested Python state vector simulator.

As for measurements in PennyLane, they are quite different from Qiskit's V2 primitives.
[PennyLane's measurement API](introduction/measurements) comprises ergonomic functions that a QNode
can return, including

- :func:`~pennylane.state`: returns the quantum state vector,

- :func:`~pennylane.probs`: returns the probability distribution of the quantum state, and

- :func:`~pennylane.expval`: returns the expectation value of a provided observable.

All of this allows for a QNode to be called like a regular Python function, executing on the device
you specified and returning the measurement you asked for — as simple as that 🌈.

Alternatively, wrapping a quantum
function with :class:`qp.QNode <pennylane.QNode>` is the same as *decorating* it with :func:`@qp.qnode(dev) <pennylane.qnode>`:

This is a minor point, but both approaches work.

What's great about converting your work in Qiskit to PennyLane is that now you have access to all
of `PennyLane's plugins <https://pennylane.ai/plugins/>`\_\_, meaning you can run your Qiskit circuit on more than just IBM hardware! All
you need to do is install the plugin of interest and change the name of the device in `qp.device`.
