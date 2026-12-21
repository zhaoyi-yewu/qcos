<!-- 由 demo2md.py 从 tutorial_diffable_shadows/demo.py 转换 -->

Compute expectation values and derivatives thereof in the common way in PennyLane.

Each call of :func:`qp.shadow_expval <pennylane.shadow_expval>` performs the number of shots dictated by the device.
So to avoid unnecessary device executions you can provide a list of observables to :func:`qp.shadow_expval <pennylane.shadow_expval>`.

Alternatively, you can compute expectation values by first performing the shadow measurement and then perform classical post-processing using the :class:`~.pennylane.ClassicalShadow`
class methods.

After recording these `T=1000` quantum measurements, we can post-process the results to arbitrary local expectation values of Pauli strings.
For example, we can compute the expectation value of a Pauli string

or of a Hamiltonian:

This way of computing expectation values is not automatically differentiable in PennyLane though.

We now compare estimating the observable with classical shadows vs the canonical estimation.

Unsurprisingly, the deviation is consistently smaller by directly measuring the observable since we are not discarding any measurement results.

We now group these into qubit-wise-commuting (qwc) groups using :func:`~pennylane.pauli.group_observables` to learn the number of
groups. We need this number to make a fair comparison with classical shadows as we allow for only `T/n_groups` shots per group, such that
the total number of shots is the same as for the classical shadow execution. We again compare both approaches.

We see that as expected the performance is more or less the same since no quantum measurements are discarded for the shadows in this case.
Depending on the chosen random seed there are quantitative variations to this image, but the overall qualitative result remains the same.

Molecular Hamiltonians

```
We now look at the more realistic case of measuring a molecular Hamiltonian. We tak $\text{H}_2\text{O}$ as an example. 
You can find more details on this Hamiltonian in [demos/tutorial_quantum_chemistry](demos/tutorial_quantum_chemistry).
We start by building the Hamiltonian and enforcing qwc groups by setting ``grouping_type='qwc'``.

We use a pre-prepared Ansatz that approximates the $\text{H}_2\text{O}$ ground state for the given geometry. You can construct this Ansatz by running VQE, see [demos/tutorial_vqe.](demos/tutorial_vqe.)
We ran this once on an ideal simulator to get the exact result of the energy for the given Ansatz.

We again follow the same simple strategy of giving each group the same number of shots ``T/n_groups`` for ``T`` total shots.

For this realistic example, one is clearly better advised to directly compute the expectation values
and not waste precious quantum resources on unused measurements in the classical shadow protocol.
```
