<!-- 由 demo2md.py 从 tutorial_learning_dynamics_incoherently/demo.py 转换 -->

## 1. Creating an unknown target quantum process

For our unknown quantum process, we will use the
time evolution of a Hamiltonian:

For the Hamiltonian, $H,$ we choose a transverse-field Ising Hamiltonian (as in
[^Jerbi]):

where $n$ is the number of qubits and $\\alpha$ are randomly generated weights.

More specifically, we will approximate $U(H, t)$ via
`Trotterization <https://en.wikipedia.org/wiki/Hamiltonian_simulation#Product_formulas>`\_.
We first create the Hamiltonian and Trotterize later with :class:`~pennylane.TrotterProduct`.

## 2. Creating random initial states

The next step is to prepare a set of initial states. We will then apply the
unknown quantum process to each of these states and measure the output to create input-output
pairs. Later, we will train a model circuit to generate the same input-output pairs, thus
reproducing the unknown quantum process.

Ideally, our input states should be uniformly distributed over the state space. If they are all
clustered together, our model circuit will not learn to approximate the unknown quantum process
behavior for states that are very different from our training set.

For quantum systems, this means we want to sample
[Haar-random states](demos/tutorial_haar_measure), as done below.

On a personal computer, this method becomes slow (>1 second) around 10 qubits.

Since `target_circuit` returns :func:`~pennylane.classical_shadow`, running the circuit with a
`shot` value gives the desired number of classical shadow measurements.
We use this to create a set of shadows for each initial state.

## 4. Creating a model circuit that will learn the target process

Now that we have the classical shadow measurements, we need to create a model circuit that
learns to produce the same output as the target circuit.

As done in [^Jerbi], we create a model circuit with the same gate structure as the target
circuit. If the target quantum process were truly unknown, then we would choose a general
variational quantum circuit like in the
[Variational classifier demo](demos/tutorial_variational_classifier).

We use *local* measurements to keep the computational complexity low and

For this reason, the following circuit returns local density matrices for each qubit. In
hardware, the density matrix is obtained via state tomography using Pauli measurements or classical shadows.

## 5. Training using classical shadows in a cost function

We now have to find the optimal parameters for `model_circuit` to mirror the `target_circuit`.
We can estimate the similarity between the circuits according to this cost function (see
Appendix B of [^Jerbi]):

where $n$ is the number of qubits, $N$ is the number of initial states, $\\psi^{(j)}$
are random states, $U$ is our target unitary operation, and $O_i$ is the local density
matrix for qubit $i$ after applying the \`\`model_circuit`.` That is, the local states
$\\rho\_{i}^{(j)}$ are used as the observables:

We can calculate this cost for our system by using the
`shadow measurements <#time-evolution-and-classical-shadow-measurements>`\_ to estimate
the expectation value of $O_i.$ Roughly, this cost function measures the fidelity between
the model circuit and the target circuit, by proxy of the single-qubit reduced states
$\\rho\_{i}^{(j)}$ of the model over a variety of input-output pairs.

We can plot the cost over the iterations and compare it to the ideal cost.

find the ideal parameters from the original Trotterized Hamiltonian

In this case, we see
that the ideal cost is greater than 0. This is because for the ideal parameters, the model outputs
and target outputs are equal:

Since the single-qubit reduced states used in the
cost function are mixed states, the trace of their square is less than one:

The ideal cost $C^l_N(\\theta)$ is therefore greater than 0.

We can also look at the :func:`trace_distance <pennylane.math.trace_distance>` between the unitary
matrix of the target circuit and the model circuit. As the circuits become more similar with each
training iteration, we should see the trace distance decrease and reach a low value.

## Using the Learning Dynamics Incoherently PennyLane Dataset

In Jerbi et al. [^Jerbi], the authors perform this procedure to learn dynamics incoherently on a
larger, 16-qubit transverse-field Ising
Hamiltonian, and use classical shadow samples from quantum hardware to estimate the cost function.
The corresponding `Learning Dynamics Incoherently PennyLane Dataset <https://pennylane.ai/datasets/other/learning-dynamics-incoherently>`\_\_
can be downloaded via the :mod:`qp.data` module.

The unknown target Hamiltonian, Haar-random initial states, and resulting classical shadow
measurements are all available in the dataset.

We use few shadows to keep the computational time low and the dataset contains only two

We only need to create the model circuit, cost function, and train.
For these we use the same model circuit as
`above <#creating-a-model-circuit-that-will-learn-the-target-process>`\_, updated to reflect
the increased number of qubits.

We can then minimize the cost to train the model to output the same states as the target circuit.
For this, we can use the cost function from
`before <#training-using-classical-shadows-in-a-cost-function>`\_,
as long as we update the number of qubits and the number of random states.

As a quick check, we can take a look at the density matrices
to see whether the training was successful:

After training, the model outputs are closer to the target outputs, but not quite the same.
This is due to the limitations of this learning method. Even for a simple circuit like the
short-time evolution of a first order single Trotter step, it requires a large number of
shadow measurements and training states to faithfully reproduce the underlying quantum process.
The results can be improved by increasing the number of training states and
[classical shadow measurements](demos/tutorial_classical_shadows).
