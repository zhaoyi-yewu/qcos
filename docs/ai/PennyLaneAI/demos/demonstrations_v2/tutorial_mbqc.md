<!-- 由 demo2md.py 从 tutorial_mbqc/demo.py 转换 -->

**Measurement-based quantum computing (MBQC)**, also known as one-way quantum computing, is an
inventive approach to quantum computing that makes use of *off-line* entanglement as a resource
for computation. A one-way quantum computer starts out with an entangled state, a so-called
*cluster state*, and applies particular single-qubit measurements that correspond to the desired quantum circuit. In this context,
off-line means that the entanglement is created independently from the rest of the
computation, like how a blank sheet of paper is made separately from the text of a book. Coming
from the gate-based model, this method might seem unintuitive to you at first, but the approaches
can be proven to be equally powerful. In MBQC, the measurements *are* the computation and the
entanglement of the cluster state is used as a resource.

The structure of this demo will be as follows. First, we introduce the concept of a cluster
state, the substrate for measurement-based quantum computation. Then, we will move on to explain
how to implement arbitrary quantum circuits, thus proving that MBQC is universal. Lastly, we will
briefly touch upon how quantum error correction (QEC) is done in this scheme.

Throughout this tutorial, we will explain the underlying concepts with the help of some code
snippets using `PennyLane <https://pennylane.readthedocs.io/en/stable/>`_. In the section about QEC,
we will also use Xanadu's quantum error correction simulation software
`FlamingPy <https://flamingpy.readthedocs.io/en/latest/>`_ developed by our architecture team
[^XanaduPassiveArchitecture].

![](../_static/demonstration_assets/mbqc/DALLE-mbqc.png)

..

In MBQC, seeing is computing!

This is a fairly simple cluster state, but we will later see how even
this simple graph is useful for logical operations. Now that we have defined a graph, we can go ahead
and define a circuit to prepare the cluster state.

Observe that the structure of the circuit is fairly simple. It only requires Hadamard
gates on each qubit and then a controlled-$Z$ gate between connected qubits. This part of
the computation is not actually computing anything. In fact, aside from the width and depth of
the desired quantum circuit, the cluster state generation is essentially independent of the
calculation. If you have a reliable way of applying these two operations (Hadamard and
controlled-$Z$), you are ready for the next step: worrying about conditional single-qubit
measurements.

Note that we return a `density matrix <https://en.wikipedia.org/wiki/Density_matrix>`\_ in the
function above.
This allows for us to describe operations beyond unitaries,
such as the teleportation protocol.

Now, let's prepare a random qubit state and see if the teleportation protocol is working as
expected. To do so, we'll generate a random normalized state $|\\psi\\rangle = \\alpha |0\\rangle + \\beta |1\\rangle$
and apply the teleportation protocol to see if the resulting density matrix
describing the second qubit is the same as our input state $|\\psi\\rangle.$

Define helper function for random input state on n qubits

As we can see, $|\\psi\\rangle,$ originally the state of the first qubit, has been transported to the second qubit!

This protocol is one of the main ingredients of one-way quantum computing. Essentially, we
propagate the information in one end of our cluster state to the other end through
successive teleportations. In addition, we can "write" our circuit onto the cluster state by
choosing the measurements adaptively. In the next section, we will see how we can actually do this.

Single-qubit rotations

```
Arbitrary single-qubit rotations are essential operations for a universal quantum computer. In
MBQC, we can implement these rotations by using the entanglement of the cluster state. Any
single-qubit gate can be represented as a composition of three rotations along two different axes,
for example $U(\alpha, \beta, \gamma) = R_x(\gamma)R_z(\beta)R_x(\alpha)$ where
$R_x$ and $R_z$ represent rotations around the $X$ and $Z$ axis,
respectively.

We will see that in our measurement-based scheme, this operation can be implemented using a linear
chain of 5 qubits prepared in a cluster state, as shown in the figure below [^MBQCRealization]. The first qubit
$t_\mathrm{in}$ is prepared in some input state $|\psi_\mathrm{in}\rangle,$
and we are interested in the final state of the output qubit $t_\mathrm{out}.$

![](../_static/demonstration_assets/mbqc/single-qubit-rotation.png)

   ..

The input qubit $t_\mathrm{in}$, together with the intermediate qubits $a_1,$
$a_2,$ and $a_3$ are then measured in the bases

$$
  \mathcal{B}_j(\theta_j) \equiv \left\{\frac{|0\rangle + e^{i\theta_j}|1\rangle}{\sqrt{2}},
  \frac{|0\rangle - e^{i\theta_j}|1\rangle}{\sqrt{2}}\right\},
$$

where the angles $\theta_j$ depend on prior measurement outcomes and
are given by

  \theta_{2} = (-1)^{m_1} \beta, \quad \text{and} \quad \theta_{3} = (-1)^{m_{\mathrm{in}} + m_2} \gamma

with $m_{\mathrm{in}}, m_1, m_2 \in \{0, 1\}$ being the measurement outcomes on nodes
$t_\mathrm{in}$, $a_1$ and $a_2,$ respectively. Note that the
measurement basis is adaptive; the measurement on $a_3,$ for example, depends on the outcome
of earlier measurements in the chain. After these operations, the state of qubit
$t_\mathrm{out}$ is given by


with $m_3$ being the measurement outcome on node $a_3.$ Now note that this unitary 
$\tilde{U}$ is related to our desired unitary $U$ up to
the first two Pauli terms. Luckily, we can correct for these additional Pauli gates by
choosing the measurement basis of qubit $t_\mathrm{out}$ appropriately or correcting for them classically after
the quantum computation.

To demonstrate that this actually works, we will use PennyLane. For simplicity, we will just
show the ability will to perform single-axis rotations $R_z(\theta)$ and
$R_x(\theta)$ for arbitrary $\theta \in [0, 2 \pi).$ Note that these two operations
plus the CNOT also constitute a universal gate set.

To start off, we define the $R_z(\theta)$ gate using two qubits with the gate-based approach
so we can later compare our MBQC approach to it.

Let's now implement an $R_z$ gate on an arbitrary state
in the MBQC formalism.

Next, we will prepare a random input state and compare the two approaches.


Generate a random input state

Seems good! As we can see, the resulting states are practically the same.
For the $R_x(\theta)$ gate we take a similar approach.

Finally, we again compare the two implementations with a random state as an input.


Generate a random input state

Perfect! We have shown that we can implement any single-axis rotation on an arbitrary state in the
MBQC formalism. In the following section we will look at a two-qubit gate to complete our
universal gate set.

Now let's prepare a random input state and check our implementation.

Generate a random 2-qubit state

Arbitrary quantum circuits
```

Once we have established the ability to implement arbitrary single-qubit rotations and a two-qubit
gate, the final step is to show that we can implement arbitrary quantum circuits. To do so,
we simply have to note that we have a *universal gate set* [^DiVincenzo]. The complete computation
can be performed as shown in the figure below. The qubits are teleported along the arrows in the
cluster and single-qubit gates are applied through a selection of measurement bases along these arrays.
Two-qubit gates are implemented along vertical arrows, and the rest of the qubits are measured in the
$Z$-basis, effectively taking them out of the cluster without affecting the neighboring nodes.

![](../_static/demonstration_assets/mbqc/mbqc_info_flow.png)

..

A complete measurement-based quantum computation. Circles $\\odot$ symbolize measurements

However, you might wonder: Is it even feasible to construct the large cluster states that
one-way quantum computation requires? The number of qubits needed to construct a circuit can grow
to be very large, as it not only depends on the number of logical qubits, but also on the depth
of the circuit. At this point, it's good to reiterate that the entanglement of the cluster
state is created *off-line*.

*...the entanglement is created independently from the rest of the computation, like how a blank
sheet of paper is made separately from the text of a book.*

Interestingly enough, we do not have to prepare all of the entanglement at once. Just like we can
already start printing text upon the first few pages, we can apply measurements to one end of the
cluster while growing it at the same time, as shown in the figure below. That is, we can start
printing the text on the first few pages while at the same time reloading the printer's paper
tray!

![](../_static/demonstration_assets/mbqc/measure_entangle.jpeg)

..

Schematic showing how we can also consume the cluster state while we grow it. The blue qubits are in a cluster state,

This feature makes it particularly attractive for photonic quantum computers: we can use
expendable qubits that can't stick around for the full calculation. If we can find a
reliable way to produce qubits and stitch them together through entanglement, we can use it to
produce our cluster state resource! Essentially, we need some kind of qubit factory and a
stitching mechanism that puts it all together. The stitching mechanism depends on the physical
platform; for example, it can be implemented with an Ising interaction [^OneWay2001] or by
interfering two optical modes with a beamsplitter [^XanaduPassiveArchitecture].

For the sake of intuition, you can think of the graph shown above as having two spatial dimensions ($x$
and $y$) and one temporal dimension ($z$). The cluster state alternates between *primal* and *dual sheets*, shown below in more detail.
In principle, any quantum error correction stabilizer code can be `foliated <https://arxiv.org/abs/1607.02579>`\_ into
a graph state for measurement-based QEC [^FoliatedQuantumCodes], [^UniversalFTMBQC]. However, the foliations are particularly nice for `CSS codes <https://errorcorrectionzoo.org/c/css>`\_, named after Calderbank, Shor, and Steane. CSS codes have stabilizers that exclusively contain
$X$-stabilizers *or* $Z$-stabilizers, and include the *surface code* and *colour code* families.
For these CSS codes, you can roughly view the primal and dual sheets as measuring the
$Z$-stabilizers and $X$-stabilizers, respectively. We encourage you to have another
look at the :ref:`figure <fig-surfacecode>` with the distance-3 surface code and try to link it
with the dual and primal sheets shown here!

![](../_static/demonstration_assets/mbqc/primal_dual.png)

The computation and error correction are again performed with single-qubit measurements, as illustrated below.
At each timestep, we measure all the qubits on one sheet of the lattice. The binary
outcomes of these measurements determine the measurement bases for future measurements, and the
last sheet of the lattice contains the encoded result of the computation which can be read out by yet another measurement.

![](../_static/demonstration_assets/mbqc/gif_measuring.gif)

..

Performing an error corrected computation with measurements using the RHG lattice. [^XanaduBlueprint]

## References

```
Robert Raussendorf and Hans J. Briegel (2001) *A One-Way Quantum Computer*,
`Phys. Rev. Lett. 86, 5188
<https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.86.5188>`_.


Swapnil Nitin Shah (2021) *Realizations of Measurement Based Quantum Computing*,
`arXiv <https://arxiv.org/pdf/2112.11601.pdf>`_.
```

J. Eli Bourassa, Rafael N. Alexander, Michael Vasmer, Ashlesha Patil, Ilan Tzitrin,
Takaya Matsuura, Daiqin Su, Ben Q. Baragiola, Saikat Guha, Guillaume Dauphinais, Krishna K.
Sabapathy, Nicolas C. Menicucci, and Ish Dhand (2021) *Blueprint for a Scalable Photonic Fault-Tolerant Quantum Computer*,
`Quantum 5, 392 <https://quantum-journal.org/papers/q-2021-02-04-392/>`\_.

```
Ilan Tzitrin, Takaya Matsuura, Rafael N. Alexander, Guillaume Dauphinais, J. Eli Bourassa,
Krishna K. Sabapathy, Nicolas C. Menicucci, and Ish Dhand (2021) *Fault-Tolerant Quantum Computation with Static Linear Optics*,
`PRX Quantum, Vol. 2, No. 4
<http://dx.doi.org/10.1103/PRXQuantum.2.040353>`_.


Peter W. Shor (1995) *Scheme for reducing decoherence in quantum computer memory*,
`Physical Review A, Vol. 52, Iss. 4
<https://journals.aps.org/pra/abstract/10.1103/PhysRevA.52.R2493>`_.


Daniel Herr, Alexandru Paler, Simon J. Devitt and Franco Nori (2018) *Lattice Surgery on the Raussendorf Lattice*,
`IOP Publishing 3, 3
<https://arxiv.org/abs/1711.04921>`_.


Austin G. Fowler, Matteo Mariantoni, John M. Martinis, Andrew N. Cleland (2012)
*Surface codes: Towards practical large-scale quantum computation*, `arXiv <https://arxiv.org/abs/1208.0928>`_.


Google Quantum AI (2022) *Suppressing quantum errors by scaling a surface code logical qubit*, `arXiv <https://arxiv.org/pdf/2207.06431.pdf>`_.


Nicolas C. Menicucci, Peter van Loock, Mile Gu, Christian Weedbrook, Timothy C. Ralph, and
Michael A. Nielsen (2006) *Universal Quantum Computation with Continuous-Variable Cluster States*,
`arXiv <https://arxiv.org/abs/quant-ph/0605198>`_.
```

David P. DiVincenzo. (2000) *The Physical Implementation of Quantum Computation*,
`arXiv <https://arxiv.org/abs/quant-ph/0002077>`\_.

A. Furusawa, J. L. Sørensen, S. L. Braunstein, C. A. Fuchs,H. J. Kimble, E. S. Polzik. (1998)
*Unconditional Quantum Teleportation*, `Science Vol 282, Issue 5389 <https://www.science.org/doi/10.1126/science.282.5389.706>`\_.

M. A. Nielsen, E. Knill & R. Laflamme. (1998) *Complete quantum teleportation using nuclear
magnetic resonance*, `Nature volume 396, 52–55 <https://www.nature.com/articles/23891>`\_.

S. L. N. Hermans, M. Pompili, H. K. C. Beukers, S. Baier, J. Borregaard & R. Hanson. (2022)
*Qubit teleportation between non-neighbouring nodes in a quantum network*,
`Nature 605, 663–668 <https://www.nature.com/articles/s41586-022-04697-y>`\_.

M. Riebe, H. Häffner, C. F. Roos, W. Hänsel, J. Benhelm, G. P. T. Lancaster, T. W. Körber,
C. Becher, F. Schmidt-Kaler, D. F. V. James & R. Blatt. (2002) *Deterministic quantum
teleportation with atoms*, `Nature 429, 734-737 <https://www.nature.com/articles/nature02570>`\_.

A. Bolt, G. Duclos-Cianci, D. Poulin, T. M. Stace. (2016) *Foliated Quantum Codes*,
`arXiv <https://arxiv.org/abs/1607.02579>`\_.

Sergey Bravyi and Alexei Kitaev. (2004) *Universal quantum computation with ideal Clifford gates and noisy ancillas*,
`arXiv <https://arxiv.org/abs/quant-ph/0403025>`\_.

M. Hein, J. Eisert and H.J. Briegel. (2003) *Multi-party entanglement in graph states*,
`arXiv <https://arxiv.org/abs/quant-ph/0307130>`\_.

Jeremy L. O'Brien. (2007) *Optical quantum computing*, `Science Vol. 318, Issue 5856, 1567-1570   <https://www.science.org/doi/10.1126/science.1142892>`\_.

Austin G. Fowler. (2013) *Polyestimate: instantaneous open source surface code analysis*, `arXiv   <https://arxiv.org/abs/1307.0689>`\_.

M. Hein, W. Dür, J. Eisert, R. Raussendorf, M. Van den Nest, H.J. Briegel. (2006) *Entanglement
in Graph States and its Applications*, `arXiv <https://arxiv.org/abs/quant-ph/0602096>`\_.

Hans J. Briegel and Robert Raussendorf (2001) *Persistent Entanglement in Arrays of
Interacting Particles*, `Phys. Rev. Lett. 86, 910   <https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.86.910>`\_.

Benjamin J. Brown, Sam Roberts. (2018) *Universal fault-tolerant measurement-based quantum computation*, `arXiv   <https://arxiv.org/abs/1811.11780>`\_.
