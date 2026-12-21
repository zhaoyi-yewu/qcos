<!-- 由 demo2md.py 从 tutorial_state_preparation/demo.py 转换 -->

Training a quantum circuit with PyTorch

tutorial_isingmodel_PyTorch 3-qubit Ising model in PyTorch

In this notebook, we build and optimize a circuit to prepare arbitrary
single-qubit states, including mixed states. Along the way, we also show
how to:

1. Construct compact expressions for circuits composed of many layers.
1. Succinctly evaluate expectation values of many observables.
1. Estimate expectation values from repeated measurements, as in real
   hardware.

The most general state of a qubit is represented in terms of a positive
semi-definite density matrix $\\rho$ with unit trace. The density
matrix can be uniquely described in terms of its three-dimensional
*Bloch vector* $\\vec{a}=(a_x, a_y, a_z)$ as:

where $\\sigma_x, \\sigma_y, \\sigma_z$ are the Pauli matrices. Any
Bloch vector corresponds to a valid density matrix as long as
$|\\vec{a}|\\leq 1.$

The *purity* of a state is defined as $p=\\text{Tr}(\\rho^2),$ which
for a qubit is bounded as $1/2\\leq p\\leq 1.$ The state is pure if
$p=1$ and maximally mixed if $p=1/2.$ In this example, we
select the target state by choosing a random Bloch vector and
renormalizing it to have a specified purity.

To start, we import PennyLane, NumPy, and PyTorch for the optimization:

Unitary operations map pure states to pure states. So how can we prepare
mixed states using unitary circuits? The trick is to introduce
additional qubits and perform a unitary transformation on this larger
system. By "tracing out" the ancilla qubits, we can prepare mixed states
in the target register. In this example, we introduce two additional
qubits, which suffices to prepare arbitrary states.

The ansatz circuit is composed of repeated layers, each of which
consists of single-qubit rotations along the $x, y,$ and $z$
axes, followed by three CNOT gates entangling all qubits. Initial gate
parameters are chosen at random from a normal distribution. Importantly,
when declaring the layer function, we introduce an input parameter
$j,$ which allows us to later call each layer individually.

number of qubits in the circuit

Here, we use the `default.qubit` device to perform the optimization, but this can be changed to
any other supported device.

When defining the QNode, we introduce as input a Hermitian operator
$A$ that specifies the expectation value being evaluated. This
choice later allows us to easily evaluate several expectation values
without having to define a new QNode each time.

Since we will be optimizing using PyTorch, we configure the QNode
to use the PyTorch interface:

Our goal is to prepare a state with the same Bloch vector as the target
state. Therefore, we define a simple cost function

where $\\vec{a}=(a_1, a_2, a_3)$ is the target vector and
$\\vec{a}'=(a'\_1, a'\_2, a'\_3)$ is the vector of the state prepared
by the circuit. Optimization is carried out using the Adam optimizer.
Finally, we compare the Bloch vectors of the target and output state.

cost function
