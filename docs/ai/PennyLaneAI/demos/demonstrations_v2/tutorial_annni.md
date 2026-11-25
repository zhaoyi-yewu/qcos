<!-- 由 demo2md.py 从 tutorial_annni/demo.py 转换 -->

Implementing the Hamiltonian
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

In PennyLane, we can easily build the ANNNI's spin Hamiltonian following the same approach as the
[demo on spin Hamiltonians](demos/tutorial_how_to_build_spin_hamiltonians):

Defining phase transition lines
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Due to the competition between the three types of interactions, the ANNNI model exhibits a rich and complex phase diagram.

- The **Ising transition line** occurs at

- The **Kosterlitz-Thouless (KT) transition line** occurs at

- Additionally, another phase transition has been numerically addressed but not yet confirmed. The **Berezinskii-Kosterlitz-Thouless (BKT) transition line** occurs at

![](../_static/demonstration_assets/annni/annni_pd_L.png)

## State preparation

In this section, we prepare the ground states of the system, which will serve as inputs for both QML models. Several methods can be used, including **Variational Quantum Eigensolver (VQE)**, introduced in [^Peruzzo] and demonstrated in the [demo on VQE](demos/tutorial_vqe), and **Matrix Product States (MPS)**, illustrated in the [demo on Constant-depth preparation of MPS with dynamic circuits](demos/tutorial_constant_depth_mps_prep).\
For simplicity, in this demo, we compute the ground state directly by finding the *eigenvector* corresponding to the lowest eigenvalue of the Hamiltonian. The resulting states are then loaded into the quantum circuits using PennyLane’s :class:`~pennylane.StatePrep`.

It is important to note that this approach is only feasible within the classically simulable regime, as it becomes quickly intractable for larger system sizes.

Computing the ground states
^^^^^^^^^^^^^^^^^^^^^^^^^^^
We implement a function to compute the ground state by diagonalizing the Hamiltonian.

## Supervised learning of phases: QCNN

QCNNs are a class of quantum circuits first introduced in [^Cong], inspired by their classical counterparts, Convolutional Neural Networks (CNNs). Like CNNs, QCNNs aim to learn representations from input data by leveraging its local properties. In this implementation, these local properties correspond to the interactions between neighbouring spins.

A QCNN consists of two main components:

- **Convolution layers**: alternating unitaries are applied to pairs of neighbouring spins.

- **Pooling layers**: half of the qubits are measured, and based on the measurement outcome, different rotations are applied to the remaining qubits.

For the output, we consider the model’s probability vector $P(\\kappa, h)$ over the four computational basis states of the final two-qubit system, obtained using :func:`~pennylane.probs`. Each computational basis state is mapped to a specific phase as follows.

- $\\vert 00 \\rangle$: Ferromagnetic.
- $\\vert 01 \\rangle$: Antiphase.
- $\\vert 10 \\rangle$: Paramagnetic.
- $\\vert 11 \\rangle$: Trash class.

Circuit definition
^^^^^^^^^^^^^^^^^^

We now define and implement the QCNN circuit. The `qcnn_ansatz` function builds the QCNN architecture by alternating convolution and pooling layers
until only two qubits remain. The `qcnn_circuit` function embeds an input quantum state through :class:`~pennylane.StatePrep`, applies the QCNN ansatz, and returns
the probability distribution over the final two-qubit system. Finally, we vectorize the circuit for efficient evaluation.

Training of the QCNN
^^^^^^^^^^^^^^^^^^^^

The training is performed by minimizing the **Cross Entropy loss** on the output probabilities

where

- $S$ is the training set,

- $p_j(\\kappa, h)$ is the model’s predicted probability of the system at $(\\kappa, h)$ being in the $j$-th phase,

- $y_j(\\kappa, h)$ represents the one-hot encoded labels for the three phases,

- and $T$ is a temperature factor that controls the sharpness of the predicted probability distribution.

The analytical points of the ANNNI model correspond to specific regions of the phase diagram where the system simplifies into two well-understood limits:

- **Transverse-field Ising model** at $\\kappa = 0$ in which we only have the magnetic field and the nearest-neighbor interactions.

- **Quasi classical model** at $h=0$ in which we only have the nearest and next-nearest-neighbor interactions.

For these points, we can derive the labels analytically which will then be used for the training of the QCNNs.

Mask for the analytical points

![](../_static/demonstration_assets/annni/annni_pd_analytical_L.png)

After the training, much alike in [^Monaco] and [^Caro], we can inspect the model's generalization capabilities,
by obtaining the predicted phase for every point across the 2D phase diagram and compare these predictions
with the phase boundaries identified through density matrix renormalization group (DMRG) methods.

Take the predicted classes for each point in the phase diagram

Despite only being trained on the left and bottom borders of the phase diagram, the QCNN successfully generalizes across the entire diagram, aligning with the phase boundaries predicted by DMRG.

In addition, [^Cea] presents an analysis of the QCNN’s performance as the number of qubits (hence the system's size) increases, showing that the overlap between trash class and the expected floating phase becomes more accurate.

## Unsupervised learning of phases: Quantum Anomaly Detection

Quantum Anomaly Detection (QAD), introduced in [^Kottmann], is the quantum version of an autoencoder. However, unlike classical autoencoders, only the encoding (forward) process is trained here. This is because quantum operations are invertible, making a separate decoder unnecessary.

In this method, we start with a single quantum state $|\\psi(\\kappa, h)\\rangle$ taken from the ANNNI model. The goal is to optimize the parameters $\\theta$ of a quantum circuit $V(\\theta)$ so that it transforms the chosen input state into the following form:

The equation above means that we are trying to find a unitary transformation that "compresses" the important information of the original state into a smaller number of qubits $(N-K)$, while disentangling and resetting the remaining $K$ qubits to the trivial state $|0\\rangle$. In other words, the circuit learns to isolate the relevant features of the quantum state into $|\\phi\\rangle$.

Circuit definition
^^^^^^^^^^^^^^^^^^

We now define and implement the QAD circuit. The `anomaly_ansatz` function builds the QAD architecture. The `anomaly_circuit` function embeds an input quantum state through :class:`~pennylane.StatePrep`, applies the QAD ansatz, and returns the expectation values of the *trash qubits* used to evaluate the compression score.

Training of the QAD
^^^^^^^^^^^^^^^^^^^

The training process for this architecture follows these steps:

1. **Selection of Training Event:** a single quantum state is selected as the training event.

1. **Compression Objective:** the training is performed to achieve the compression of the selected quantum state. This is done by minimizing the following loss function, known as the *compression score*:

In this case, the selected quantum state corresponds to the trivial case with $\\kappa = 0$ and $h = 0$.

After training the circuit to optimally compress the (0,0) state, we evaluate the compression score for all other input states using the learned parameters.

The model is expected to achieve near-optimal compression for states similar to the training state (namely those belonging to the same phase) resulting in a low compression score. Conversely, states from different phases should exhibit poorer compression, leading to a higher compression score.

Evaluate the compression score for each state in the phase diagram

As expected, the compression score is nearly zero within the ferromagnetic phase, while higher scores are observed in the other regions. Surprisingly, the other regions display distinct compression scores that remain consistent within their respective areas.

Using this model, we can clearly identify the three phases and their locations. Furthermore, as observed in [^Cea], by increasing the system size (around ~20 spins), a fourth phase emerges in the anticipated floating phase region. These regions are expected to become more sharply defined at larger system sizes, with more pronounced transitions between phases.

## Conclusion

Quantum many-body systems present a compelling use case for QML models. In this tutorial, we explored two different approaches:

- **Supervised learning**: the QCNN effectively generalizes phase classification beyond its training data, aligning with phase boundaries identified by classical methods.

- **Unsupervised learning**: QAD successfully distinguishes different quantum phases without requiring labelled training data, making it ideal for systems with unknown structures.

These techniques could be valuable for studying spin systems beyond classical simulability, particularly when non-local interactions are present and tensor network methods become inadequate.

## Acknowledgements

The author would like to acknowledge the contributions and support of Michele Grossi, Sofia Vallecorsa, Oriel Kiss and Enrique Rico Ortega from the CERN Quantum Technology Initiative, and Antonio Mandarino, and María Cea Fernández. The author also gratefully acknowledges the support of DESY (Deutsches Elektronen-Synchrotron).

## References

```
Saverio Monaco, Oriel Kiss, Antonio Mandarino, Sofia Vallecorsa, Michele Grossi,
"Quantum phase detection generalization from marginal quantum neural network models",
`PhysRevB.107.L081105 <https://journals.aps.org/prb/abstract/10.1103/PhysRevB.107.L081105>`__, 2023.


Maria Cea, Michele Grossi, Saverio Monaco, Enrique Rico, Luca Tagliacozzo, Sofia Vallecorsa,
"Exploring the Phase Diagram of the quantum one-dimensional ANNNI model",
`arxiv:2402.11022 <https://arxiv.org/abs/2402.11022>`__, 2023.


Alberto Peruzzo, Jarrod McClean, Peter Shadbolt, Man-Hong Yung, Xiao-Qi Zhou, Peter J. Love, Alán Aspuru-Guzik, Jeremy L. O'Brien,
"A variational eigenvalue solver on a quantum processor",
`Nat. Commun. 5, 4213 <https://www.nature.com/articles/ncomms5213>`__, 2013.


Korbinian Kottmann, Friederike Metz, Joana Fraxanet, Niccolo Baldelli,
"Variational Quantum Anomaly Detection: Unsupervised mapping of phase diagrams on a physical quantum computer",
`PhysRevResearch.3.043184 <https://journals.aps.org/prresearch/abstract/10.1103/PhysRevResearch.3.043184>`__, 2022.


Iris Cong, Soonwon Choi, Mikhail D. Lukin,
"Quantum Convolutional Neural Networks",
`Nat. Phys. 15, 1273–1278 <https://www.nature.com/articles/s41567-019-0648-8>`__, 2019.


Matthias C. Caro, Hsin-Yuan Huang, Marco Cerezo, Kunal Sharma, Andrew Sornborger, Lukasz Cincio, Patrick J. Coles,
"Generalization in quantum machine learning from few training data",
`Nat. Commun. 13, 4919 <https://www.nature.com/articles/s41467-022-32550-3>`__, 2022.
```
