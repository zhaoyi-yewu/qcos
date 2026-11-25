<!-- 由 demo2md.py 从 qsim_beyond_classical/demo.py 转换 -->

## Preparations

As always, we begin by importing the necessary modules. We will use
PennyLane, along with some PennyLane-Cirq specific operations, as well as
Cirq.

To start, we need to define the qubit grid that we will use for mimicking
Google's Sycamore chip, although we will only use 12 qubits instead of
the 54 that the actual chip has. This is so that you can run
this demo without having access to a supercomputer!

We define the 12 qubits in a rectangular grid, setting the coordinates for
each qubit following the paper's supplementary dataset [^Martinis2020]. We also create
a mapping between the wire number and the Cirq qubit to more easily reference
specific qubits later. Feel free to play around with different grids and
number of qubits. Just keep in mind that the grid needs to stay
connected. You could, for example, remove the final row (last four qubits
in the list) to simulate an 8-qubit system.

Now let's create the `qsim` device, available via the Cirq plugin, making
use of the `wires` and `qubits` keywords that we defined above.
First, we need to define the number of 'shots' per circuit instance to
be used—where the number of shots simply corresponds to the number
of times that the circuit is sampled. This will also be needed later when
calculating the cross-entropy benchmarking fidelity. The more shots, the
more accurate the results will be. 500,000 shots will be used here—the same
number of samples used in the paper—but feel free to
change this (depending on your own computational restrictions).

The next step would be to prepare the necessary gates. Some of these
gates are not natively supported in PennyLane, but are accessible
through the Cirq plugin. We can define the remaining gates by hand.

For the single-qubit gates we need the $\\sqrt{X}$ and
$\\sqrt{Y}$ gates, which can be written as $RX(\\pi/2)$ and
$RY(\\pi/2)$ respectively, as well as the $\\sqrt{W}$ gate,
where $W = \\frac{X + Y}{2}.$ The latter is easiest defined by its
unitary matrix

\\frac{1}{\\sqrt{2}}
\\begin{bmatrix}
1 & \\sqrt{i} \\
\\sqrt{-i} & 1 \\
\\end{bmatrix}.

The $\\sqrt{X}$ gate is already implemented in PennyLane, while the
two other gates can be implemented as follows:

For the two-qubit gates we need the iSWAP gate

\\begin{bmatrix}
1 & 0 & 0 & 0 \\
0 & 0 & i & 0 \\
0 & i & 0 & 0 \\
0 & 0 & 0 & 1
\\end{bmatrix},

as well as the CPhase gate

\\begin{bmatrix}
1 & 0 & 0 & 0 \\
0 & 1 & 0 & 0 \\
0 & 0 & 1 & 0 \\
0 & 0 & 0 & e^{-i\\phi}
\\end{bmatrix},

both accessible via the Cirq plugin.

At this point we can define the gate sequence, which is the order the
two-qubit gates are applied to the different qubit pairs. For example,
`["A", "B"]` would mean that the two-qubit gates are first applied to
all qubits connected with label A, and then, during the next full cycle,
the two-qubit gates are applied to all qubits connected with label B.
This would then correspond to a 2-cycle run (or a circuit with a depth of
2).

While we can define any patterns we'd like, the two gate sequences below
are the ones that are used in the paper. The shorter one is
used for their classically verifiable benchmarking. The slightly
longer sequence, which is much harder to simulate classically, is used
for estimating the cross-entropy fidelity in what they call the "supremacy
regime". We will use the shorter gate sequence for the following
demonstration; feel free to play around with other combinations.

The single-qubit gates are randomly selected and applied to each qubit in
the circuit, while avoiding the same gate being applied to the same wire
twice in a row. We do this by creating a helper function `generate_single_qubit_gate_list()` that
specifies the order in which the single-qubit
gates should be applied. We can use this list within the
circuit to know which gate to apply when.

Finally, we can define the circuit itself and create a QNode that we will
use for circuit evaluation with the `qsim` device. The two-qubit gates
are applied to the qubits connected by A, B, C, or D as defined above.
The circuit ends with a half-cycle, consisting of only a layer of
single-qubit gates.

From the QNode, we need both the probabilities of the measurement
results, as well as raw samples. To facilitate this, we add a keyword
argument to our circuit allowing us to switch between the two returns. We
take samples from the computational basis state using all wires, which will return bitstrings of
values $0$ and $1,$ corresponding to the states
$\\left|0\\right>$ and $\\left|1\\right>.$

## The cross-entropy benchmarking fidelity

The performance metric that is used in the experiment, and the one that we
will use in this demo, is called the linear cross-entropy benchmarking
fidelity. It's defined as

F\_{XEB} = 2^{n}\\left\<P(x_i)\\right> - 1,

where $n$ is the number of qubits, $P(x_i)$ is the
probability of bitstring $x_i$ computed for the ideal quantum
circuit, and the average is over the observed bitstrings.

The idea behind using this fidelity is that it will be close to 1 for
samples obtained from random quantum circuits, such as the one we defined
above, and close to zero for a uniform probability distribution, which
can be effectively sampled from classically. Sampling a bitstring from a
random quantum circuit would follow the distribution

Pr(p) = (N - 1)(1- p)^{N-2},

where $N = 2^n$ is the number of possible bitstrings [^Boixo2018].
This distribution is approximated well by the Porter-Thomas distribution,
given by $Pr(p) = Ne^{-Np},$ a characteristic property of chaotic quantum
systems. From this we can then calculate the expectation value
$\\left\<P(x_i)\\right>$ as follows:

\\left\<P(x_i)\\right> = \\int_0^1 p^2 N (N-1)(1-p)^{N-2}dp = \\frac{2}{N+1},

which leads to the theoretical fidelity

F\_{XEB} = 2^{n}\\left\<P(x_i)\\right> - 1 = \\frac{2N}{N+1} - 1.

We implement this fidelity as the function below, where `samples` is a
list of sampled bitstrings, and `probs` is a list with corresponding
sampling probabilities for the same noiseless circuit.

We set a random seed and use it to calculate the probability for all the
possible bitstrings. It is then possible to sample from exactly the same
circuit by using the same seed. Before calculating the cross-entropy
benchmarking fidelity, the Pauli-Z samples need to be converted into
their corresponding bitstrings, since we need the samples to be in the
computational basis.

```
Every time the previously defined circuit is run using the ``qsim`` device, ``qsimcirq``

More information about this warning can be found in the `Measurement sampling
```

Similarly, we can sample random bitstrings from a uniform probability
distribution by generating all basis states, along with their
corresponding bitstrings, and sample directly from them using NumPy.

Finally, let's compare the two different values. Sampling from the
circuit's probability distribution should give a fidelity close to 1,
while sampling from a uniform distribution should give a fidelity
close to 0.

```
The cross-entropy benchmarking fidelity may output


For an infinite amount of samples, or circuit runs, the observed
```

Circuit's distribution: 1.0398803
Uniform distribution: 0.0013487

Theoretical: 0.9995118
Observed: 0.9999512

## References

```
Arute, F., Arya, K., Babbush, R. et al. "Quantum supremacy using a programmable

`Nature 574, 505-510 (2019) <https://doi.org/10.1038/s41586-019-1666-5>`__.


Arute, F., Arya, K., Babbush, R. et al. Supplementary information for "Quantum

`arXiv:1910.11333 (2019) <https://arxiv.org/abs/1910.11333>`__


Martinis, John M. et al. (2020), `Quantum supremacy using a programmable


Boixo, S., Isakov, S.V., Smelyanskiy, V.N. et al. Characterizing quantum supremacy

`Nature Phys 14, 595-600 (2018) <https://doi.org/10.1038/s41567-018-0124-x>`__


Sohaib, Alam M. and Zeng, W., `Unpacking the Quantum Supremacy Benchmark with Python
<https://medium.com/@sohaib.alam/unpacking-the-quantum-supremacy-benchmark-with-python-67a46709d>`__
```
