<!-- 由 demo2md.py 从 tutorial_estimator_hamiltonian_simulation_gqsp/demo.py 转换 -->

## Conclusion

Hamiltonian simulation with GQSP is a well-established quantum algorithm with many useful applications.
It consists of multiple subroutines that may require time to master, but PennyLane's quantum resource
:mod:`~.pennylane.estimator` elegantly aggregates them into easy-to-use operations. This library of
operations allows us to both rapidly and accurately quantify resources for specific use cases, and assess
their hardware-readiness. Try using :mod:`~.pennylane.estimator` yourself, and see how much it would cost
for you to study other systems using a quantum computer, such as electronic structure, vibrational, and vibronic Hamiltonians.

## References

```
Guang Hao Low, Isaac L. Chuang,
"Hamiltonian simulation by qubitization",
`Quantum, 3, 163 <https://quantum-journal.org/papers/q-2019-07-12-163/>`__, 2019.


Danial Motlagh, Nathan Wiebe,
"Generalized quantum signal processing",
`PRX Quantum 5.2, 020368 <https://journals.aps.org/prxquantum/abstract/10.1103/PRXQuantum.5.020368>`__, 2024.


Justin Elenewski, Christina Camara, Amir Kalev,
"Prospects for NMR spectral prediction on fault-tolerant quantum computers",
`arXiv:2406.09340 <https://arxiv.org/abs/2406.09340>`__, 2024.


Chae-Yeun Park, Pablo A.M. Casares, Juan Miguel Arrazola, Joonsuk Huh,
"The hardness of quantum spin dynamics",
`arXiv:2312.07658 <https://arxiv.org/abs/2312.07658>`__, 2023.
```
