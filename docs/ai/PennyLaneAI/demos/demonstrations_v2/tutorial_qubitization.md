<!-- 由 demo2md.py 从 tutorial_qubitization/demo.py 转换 -->

We have chosen an operator that is diagonal in the computational basis because it is easy to identify
eigenvalues and eigenvectors, but the algorithm works with any Hamiltonian. We are going to take
the eigenstate $|\\phi\\rangle = |11\\rangle$ as input and try to estimate its eigenvalue $E = 0.5$ using
this technique.

In PennyLane, the qubitization operator can be easily constructed using the built-in class :class:`~.pennylane.Qubitization`. You simply need to provide the Hamiltonian and the control qubits that define the block encoding. The number of control wires is $⌈\\log_2 k⌉,$ where $k$ is the number of terms in the [LCU representation](demos/tutorial_lcu_blockencoding) of the Hamiltonian.
We will make use of the built-in :class:`~.pennylane.QuantumPhaseEstimation` operator to easily apply the algorithm:

Let's run the circuit and plot the estimated eigenvalue:

The two peaks obtained correspond to the values $|\\theta\\rangle$ and $|-\\theta\\rangle.$
Finally, with some post-processing, we can determine the value of $E:$

Great! We successfully approximated the correct eigenvalue of $E = 0.5.$ 🚀

## Conclusion

In this demo, we explored the concept of qubitization and one of its applications. To achieve this, we combined several key concepts, including [block encoding](demos/tutorial_lcu_blockencoding), [quantum phase estimation](demos/tutorial_qpe), and [amplitude amplification](demos/tutorial_intro_amplitude_amplification). This algorithm serves as a foundation for more advanced techniques like [quantum singular value transformation](demos/tutorial_intro_qsvt). We encourage you to continue studying these methods and apply them in your research.
