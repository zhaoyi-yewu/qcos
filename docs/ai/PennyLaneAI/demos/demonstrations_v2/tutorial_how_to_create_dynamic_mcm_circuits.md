<!-- 由 demo2md.py 从 tutorial_how_to_create_dynamic_mcm_circuits/demo.py 转换 -->

## Dynamic circuit with a single MCM and conditional

We start with a minimal dynamic circuit on two qubits.

- It rotates one qubit about the `X`-axis and applies a phase to
  the other qubit using a :class:`~.pennylane.T` gate.

- Both qubits are entangled with a :class:`~.pennylane.CNOT` gate.

- The second qubit is measured with :func:`~.pennylane.measure`.

- If we measured a `1` in the previous step, an :class:`~.pennylane.S` gate is applied
  to the first qubit. This conditioned operation is realized with :func:`~.pennylane.cond`.

- Finally, the expectation value of the Pauli `Y` operator on the first qubit is returned.

After this minimal working example, we now construct a more complex circuit showcasing more
features of MCMs and dynamic circuits in PennyLane. We start with some short preparatory
definitions.

## How to dynamically prepare half-filled basis states

We now turn to a more complex example of a dynamic circuit. We will build a circuit that
non-deterministically initializes half-filled computational basis states, i.e., basis states
with as many $1$\\ s as $0$\\ s.

The procedure is as follows:

- Single-qubit rotations and a layer of :class:`~.pennylane.CNOT` gates create an entangled state
  on the first three qubits.

- The first three qubits are measured and for each measured $0,$ another qubit is excited
  from the $|0\\rangle$ state to the $|1\\rangle$ state.

First, we define a quantum subprogram that creates the initial state:

With this subroutine in our hands, let's define the full :class:`~.pennylane.QNode`.
For this, we also create a shot-based device.

Before running this `QNode`, let's sample some random input parameters and draw the circuit:

We see an initial block of gates that prepares the starting state on the
first three qubits, followed by pairs of measurements and conditional bit flips,
applied to pairs of qubits.

Great, now let's finally see if it works:

Indeed, we created half-filled computational basis states, each with its own probability:

## Postselecting dynamically prepared states

We can select only some of these half-filled states by postselecting on measurement outcomes:

As an example, suppose we wanted half-filled states that have a $0$ in the first and a
$1$ in the third position. We do not postselect on the second qubit, which we can indicate
by passing `None` to the `postselect` argument of :func:`~.pennylane.measure`. Again, before
running the circuit, let's draw it first:

Note the indicated postselection values next to the drawn MCMs.

Time to run the postselecting circuit:

We successfully postselected on the desired properties of the computational basis state. Note
that the number of returned samples is reduced, because those samples that do not meet the
postselection criteria are discarded entirely.

## Dynamically correct quantum states

If we do not want to postselect the prepared states but still would like to guarantee some of
the qubits to be in a selected state, we can instead flip the corresponding
pairs of bits if we measured the undesired state:

We can see how the measured values are fed not only into the original conditioned operation,
but also into the two additional bit flips for our "correction" procedure, as long as the
selection criterion is not `None`. Let's execute the circuit:

Note that we kept all samples because we did not postselect, and that (in this particular case)
this evened out the probabilities of measuring either of the two possible bit strings.
Also, note that we conditionally
applied the bit flip operators `qp.X` by comparing an MCM result to
the corresponding selection criterion (`mcm!=sel`). More generally, MCM
results in PennyLane can be processed with standard arithmetic operations. For details,
see the `introduction to MCMs <https://docs.pennylane.ai/en/stable/introduction/measurements.html#mid-circuit-measurements-and-conditional-operations>`\_
and the documentation of :func:`~.pennylane.measure`.

And this is how to create dynamic circuits in PennyLane with mid-circuit measurements!
