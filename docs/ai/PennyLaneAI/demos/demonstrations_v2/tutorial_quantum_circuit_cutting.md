<!-- 由 demo2md.py 从 tutorial_quantum_circuit_cutting/demo.py 转换 -->

Given the above quantum circuit, our goal is to simulate a 3-qubit quantum
circuit on a 2-qubit quantum computer. This means that we have to cut
the circuit such that the resulting subcircuits have at most 2 qubits.

Apart from ensuring that the number of qubits for each subcircuit does not
exceed the number of qubits on our quantum device, we also have to ensure
that the resulting subcircuits have the most efficient classical
post-processing. This is not quite trivial to determine in most cases, but
for the above circuit, the best cut location turns out to be between
the two `CZ` gates on qubit 1 (more on this later). Hence, we place a
`WireCut` operation at that location as shown below:

The dashed line and the scissors between the two `CZ` gates on qubit 1 in the
above figure show where we have chosen to cut. This is where the `WireCut`
operation is inserted. `WireCut` is used to manually mark locations for
wire cuts.

Next, we apply `qp.cut_circuit` operation as a decorator to the
`circuit` function to perform circuit cutting on the quantum circuit.

Let's explore what happens behind the scenes in `qp.cut_circuit`. When the
`circuit` qnode function is executed, the quantum circuit is converted to
a `quantum tape <https://pennylane.ai/blog/2021/08/how-to-write-quantum-function-transforms-in-pennylane/>`\_\_
and then to a graph. Any `WireCut` in the quantum
circuit graph is replaced with `MeasureNode` and `PrepareNode` pairs as
shown in figure 2. The `MeasureNode` is the point on the cut qubit that
indicates where to measure the observable $O_i$ after cut. On the other
hand, the `PrepareNode` is the point on the cut qubit that indicates where
to initialize the state $\\rho$ after cut.
Both `MeasureNode` and `PrepareNode` are placeholder
operations that allow us to cut the quantum circuit graph and then iterate
over measurements of Pauli observables and preparations of their corresponding
eigenstate configurations at cut locations.

##################################################################
![](../_static/demonstration_assets/quantum_circuit_cutting/MeasurePrepareNodes.png)

```
Figure 2. Replace WireCut with MeasureNode and PrepareNode
```

Cutting at the said location gives two graph fragments with 2 qubits each. To
separate these fragments into different subcircuit graphs, the
`fragment_graph()` function is called to pull apart the quantum circuit
graph as shown in figure 3. The subcircuit graphs are reconverted back to
quantum tapes and `qp.cut_circuit` runs multiple configurations of the
2-qubit subcircuit tapes which are then post-processed to replicate the result
of the uncut circuit.

**Automatic cut placement**

```

## Randomized Circuit Cutting

After reviewing the standard circuit cutting based on Pauli measurements
on single qubits, we are now ready to discuss an improved circuit
cutting protocol that uses randomized measurements to speed up circuit
cutting. Our description of this method will be based on the recently
published work [^Lowe2022].

The key idea behind this approach is to use measurements in an entangled
basis that is based on a unitary 2-design to get more information about
the state with fewer measurements compared to single-qubit Pauli
measurements.

The concept of 2-designs is simple — a unitary 2-design is a finite
collection of unitaries such that the average of any degree 2 polynomial
function of a linear operator over the design is exactly the same as the
average over Haar random measure. For further explanation of this measure read
the [Haar Measure demo](demos/tutorial_haar_measure).

More precisely, let $P(U)$ be a polynomial with homogeneous degree at most two in
the entries of a unitary matrix $U,$ and degree two in the complex
conjugates of those entries. A unitary 2-design is a set of $L$
unitaries $\{U_{L}\}$ such that


The elements of the Clifford group over the qubits being cut are an
example of a 2-design. We don’t have a lot of space here to go into too
many details. But fear not - there is an [entire demo](demos/tutorial_unitary_designs)
dedicated to this wonderful topic!

![](../_static/demonstration_assets/quantum_circuit_cutting/flowchart.svg)

    Figure 4. Illustration of Randomized Circuit Cutting based on Two-Designs. Taken from [^Lowe2022].

If $k$ qubits are being cut, then the dimensionality of the
Hilbert space is $d=2^{k}.$ The key idea of Randomized Circuit Cutting
is to employ two different quantum channels with probabilities such that together
they comprise a resolution of Identity. In the randomized measurement circuit
cutting procedure, we trace out the $k$ qubits and prepare a random basis
state with probability $d/(2d+1).$ For a linear operator
$X \in \mathbf{L}(\mathbb{C}^{d})$ acting on the $k$ qubits,
this operation corresponds to the completely depolarizing channel


Otherwise, we perform a measure-and-prepare protocol based on
a unitary 2-design (e.g. a random Clifford) with probability
$(d+1)/(2d+1),$ corresponding to the channel


The sets of Kraus operators for the channels $\Psi_{1} and \Psi_{0}$ are


  \Psi_{1}(X) \xrightarrow{} \left\{ \frac{|i\rangle \langle j|}{\sqrt{d}} \right\} \quad
  \Psi_{0}(X) \xrightarrow{} \left\{ \frac{\mathbf{1}}{\sqrt{d+1}} ~,~ \frac{|i\rangle \langle j|}{\sqrt{d+1}} \right\}~,

where indices $i,j$ run over the $d$ basis elements.

Together, these two channels can be used to obtain a resolution of the
Identity channel on the $k$-qubits as follows


By employing this procedure, we can estimate the outcome of the original
circuit by using the cut circuits. For an error threshold of
$\varepsilon,$ the associated overhead is
$O(4^{k}(n+k^{2})/\varepsilon^{2}).$ When $k$ is a small
constant and the circuit is cut into roughly two equal halves, this
procedure effectively doubles the number of qubits that can be
simulated given a quantum device, since the overhead is $O(4^k)$
which is much lower than the $O(16^k)$ overhead of cutting with single-qubit
measurements. Note that, although the overhead incurred is smaller, the
average depth of the circuit is greater since a random Clifford unitary
over the $k$ qubits has to be implemented when randomized measurement
is performed.

## Comparison

We have seen that looking at circuit cutting through the lens of
2-designs can be a source of considerable speedups. A good test case
where one may care about accurately estimating an observable is the
[Quantum Approximate Optimization Algorithm](demos/tutorial_qaoa_intro)
(QAOA). In its simplest form, QAOA concerns itself with finding the
lowest energy state of a *cost Hamiltonian* $H_{\mathcal{C}}:$


on a graph $G=(V,E),$ where $Z_i$ is a Pauli-$Z$
operator. The normalization factor is just here so that expectation
values do not lie outside the $[-1,1]$ interval.

Setup
~~~~~

Suppose that we have a specific class of graphs we care about and
someone already provided us with optimal angles $\gamma$ and
$\beta$ for QAOA of depth $p=1.$ Here’s how to map the input
graph $G$ to the QAOA circuit that solves our problem:

![](../_static/demonstration_assets/quantum_circuit_cutting/graph_to_circuit.svg)

    Figure 5. An example of mapping an input interaction graph to a QAOA
    circuit. (Note: the “stick” gates represent the ZZ rotation gates, to avoid


Let’s generate a similar QAOA graph to the one in the figure this using
`NetworkX <https://networkx.org/>`__!

For this graph, optimal QAOA parameters read:


   \gamma ^* \approx -0.240 \; ; \qquad \beta ^* \approx 0.327 \quad \Rightarrow \quad \left\langle H_\mathcal{C} \right\rangle ^* \approx -0.248

We also define our cost operator $H_{\mathcal{C}}$ as a function.
Because it is diagonal in the computational basis, we only need to
define its action on computational basis bitstrings.

Let’s make a quick and simple QAOA circuit in PennyLane. Before we actually
cut the circuit, we have to briefly think about the cut placement. First, we
want to apply all ZZ rotation gates corresponding to the ``top_edges``, place the wire
cut, and then the ``bottom_edges``, to ensure that the circuit actually splits
in two after cutting.

Let’s construct the ``QuantumTape`` corresponding to this template and
draw the circuit:

The Pauli cutting method
~~~~~~~~~~~~~~~~~~~~~~~~

To run fragment subcircuits and combine them into a finite-shot estimate
of the optimal cost function using the Pauli cut method, we can use
built-in PennyLane functions. We simply use the ``qp.cut_circuit_mc``
transform and everything is taken care of for us.

Note that we have already introduced the ``qp.cut_circuit`` transform
in the previous section. The ``_mc`` appendix stands for Monte Carlo and
is used to calculate finite-shot estimates of observables. The
observable itself is passed to the ``qp.cut_circuit_mc`` transform as a
function mapping a bitstring (circuit sample) to a single number.

We can obtain the cost estimate by simply running ``qaoa`` like a
“normal” ``QNode``. Let’s do just that for a grid of values so we can
study convergence.

We will save these results for later and plot them together with results
of the randomized measurement method.

The randomized channel-based cutting method
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

As noted earlier, the easiest way to mathematically represent the
randomized channel-based method is to write down Kraus operators for the
relevant channels, $\Psi _0$ and $\Psi _1.$ Once we have
represented them in explicit matrix form, we can simply use ``qp.QubitChannel``.


To get our matrices, we represent the computational basis set along the
$k$ cut wires as a unit vector


  \left\vert i \right\rangle \mapsto (0, \ldots, 1,\ldots,0)

with the 1 positioned at index $i.$ Therefore:


   \left\vert i \right\rangle \left\langle j \right\vert \mapsto \begin{pmatrix}
       0 & 0 & \cdots & 0 & 0 \\
       0 & \ddots & \cdots & 0 & 0 \\
       \vdots & 0 & 1 & 0 & \vdots \\
       0 & 0 & \cdots & \ddots & 0 \\
       0 & 0 & \cdots & 0 & 0 \\
   \end{pmatrix}

where the 1 sits at column $i$ and row $j.$

Given this representation, a neat way to get all Kraus operators’ matrix
representations is the following:

Our next task is to generate two new ``QuantumTape`` objects from our
existing ``tape``, one for $\Psi _0$ and one for $\Psi _1.$
Currently, a ``qp.WireCut`` dummy gate is used to represent the cut
position and size. So, iterating through gates in ``tape``:

-  If the gate is a ``qp.WireCut``, we apply the ``qp.QubitChannel``

   tapes.
-  Otherwise, just apply the same existing gate to both new tapes.

In code, this looks like:

Verify that we get the expected values:

You may have noticed that both generated tapes have the same size as
the original ``tape``. It may seem that no circuit cutting actually took
place. However, this is just an artifact of the way we chose to
represent **classical communication** between subcircuits.
Measure-and-prepare channels at work here are more naturally implemented
on a mixed-state simulator. On a real quantum device, however,
introducing a classical communication step is equivalent to separating
the circuit into two.

Given that we are dealing with quantum channels, we need a mixed-state
simulator. Luckily, PennyLane has just what we need:

We only need a single run for each of the two generated tapes, ``tape0`` and
``tape1``, collecting the appropriate number of samples. NumPy can
take care of this for us - we let ``np.choice`` make our decision on
which tape to run for each shot:

Time to run the simulator!

Now that we have the result stored in ``samples``, we still need to do
some post-processing to obtain final estimates of the QAOA cost. In the
case of a single cut, the resolution of the identity discussed earlier
implies


   \left\langle H_\mathcal{C} (x) \right\rangle  = (d +1) \left\langle H_\mathcal{C} (x) \right\rangle _{z=0} - d \left\langle H_\mathcal{C} (x) \right\rangle _{z=1},

where $d=2^k$ and $z=0,1$ corresponds to circuits with inserted
channels $\Psi _{0,1}.$

Let’s plot the results comparing the two methods:

We see that the randomized method converges faster than the Pauli method
- fewer shots will get us a better estimate of the true cost function.
This is even more apparent when we increase the number of shots and go
to larger graphs and/or QAOA depths $p.$ For example, here are
some results that include cost variances as well as mean values for a
varying number of shots.

![](../_static/demonstration_assets/quantum_circuit_cutting/shots_vs_cost_p1.svg)

![](../_static/demonstration_assets/quantum_circuit_cutting/shots_vs_cost_p2.svg)

    Figure 6. An example of QAOA cost convergence for a circuit cut both


The randomized method offers a quadratic overhead reduction. In
practice, for larger cuts, we see that it offers a performance that is orders of magnitude
better than that of the Pauli method. For larger circuits, even at
$10^6$ shots, Pauli estimates still sometimes leave the allowed
interval of $[-1,1].$

However, these improvements come at the cost of increased circuit depth
due to inserting random Clifford gates and additional classical
communication required.

Multiple cuts and mid-circuit measurements
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Careful readers may have noticed that QAOA at depth $p=1$ has a
specific structure of a [Matrix Product State](demos/tutorial_tn_circuits)
(MPS) circuit. However, in order to cut a $p=2$ QAOA circuit, we
would need 2 cuts. This introduces some subtleties within the context of
classical simulation that we point out here.

The measurement performed as a part of the first cut always induces a
reduced state on the remaining wires. If the circuit has an MPS
structure, we can just measure all qubits at once —a part of the
measured bitstring gets passed into the second fragment and the
remaining bits go directly into the output bitstring. However, when we
try the same thing on a non-MPS circuit, additional gates need to be
applied on the wires that now hold a reduced state. This is the other
reason why it is easier to simulate circuit cutting of a non-MPS circuit
with a mixed-state simulator.

![](../_static/demonstration_assets/quantum_circuit_cutting/mid_circuit_measure.svg)

    Figure 7. A schematic representation of the mid-circuit measurement
    “problem”.

Note that, in these cases, memory requirements of classical simulation
are increased from $O(2^n)$ to $O(4^n).$ However, this is
only a constraint for classical simulation where we have to choose
between state-vector and density-matrix approaches. Real quantum
devices don’t have such limitations, of course.


## References


    T. Peng, A. Harrow, M. Ozols, and X. Wu (2019) "Simulating Large Quantum Circuits on a Small Quantum Computer".
    (`arXiv <https://arxiv.org/abs/1904.00102>`__)


    A. Lowe et. al. (2022) "Fast quantum circuit cutting with randomized measurements".
    (`arXiv <https://arxiv.org/abs/2207.14734>`__)
```
