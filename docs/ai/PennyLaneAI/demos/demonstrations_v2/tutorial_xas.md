<!-- 由 demo2md.py 从 tutorial_xas/demo.py 转换 -->

Since we will be using PennyLane for other aspects of this calculation, we want to make sure the molecular orbital coefficients are consistent between our PennyLane and PySCF calculations.
To do this, we can obtain the molecular orbital coefficients from PennyLane using :func:`~.pennylane.qchem.scf`, and change the coefficients in the `hf` instance to match.

Next, let’s define the active space we will use for our calculation.
This will be the number of orbitals $n\_\\mathrm{cas}$ and the number of electrons.
For $\\mathrm{N}_2$, we will use an active space of five orbitals and four electrons.
Running a `CASCI` instance allows us to calculate the ground state of our system with this selected active space.
The `CASCI` method in PySCF is equivalent to a `full-configuration interaction <https://en.wikipedia.org/wiki/Full_configuration_interaction>`_\_ (FCI) procedure on a subset of molecular orbitals.

To implement this state as a PennyLane state vector, we need to convert the `casci_state` into a format that is easy to import into PennyLane.
One way to do this is to use a sparse matrix representation to turn `casci_state` into a dictionary, and then use :func:`~pennylane.qchem.convert.import_state` to import into PennyLane.
Here is how you can turn a full-configuration interaction matrix like `casci_state` into a dictionary.

Lastly, we will use the helper function :func:`~.pennylane.qchem.convert._sign_chem_to_phys` to adjust the sign of state components to match what they should be for the PennyLane orbital occupation number ordering.
Then, we can import the state into PennyLane using :func:`~.pennylane.qchem.convert._wfdict_to_statevector`.

```
In general, states from computation chemistry workflows will have spin orbitals ordered in chemists' notation, such that all of one spin is on the left, and the other on the right. 
PennyLane uses the physicists' notation, where the spatial orbitals are ordered, and the spins alternate up and down. 
When changing a state from one convention to the next, the sign of some state amplitudes need to change to adhere to the fermionic anticommutation rules. 
The helper function :func:`~.pennylane.qchem.convert._sign_chem_to_phys` does this sign adjustment for us.
```

Dipole operator action

```

The electromagnetic field of the incident X-rays can excite the electronic state through the `dipole operator <https://en.wikipedia.org/wiki/Transition_dipole_moment>`__. 
The action of this operator is implemented in PennyLane as :func:`~pennylane.qchem.dipole_moment`. 
We can calculate that operator, convert it to a matrix, and apply it to our initial state $|I\rangle$ to obtain $\hat m_\rho|I\rangle$.

To generate this operator, we have to specify which molecular orbitals are in our active space. 
We can obtain the indices of the included and excluded orbitals using :func:`~pennylane.qchem.active_space` to obtain the lists ``active`` and ``core``, respectively.

The action of the dipole operator will be split into the three cartesian directions $x,\ y$ and $z$, which we will loop over to obtain the states $\hat m_{\{x,y,z\}}|I\rangle$. 
This will give us an operator that describes general absorption of electro-magnetic radiation for our molecule, including for energies outside of the XAS regime [^DipoleApprox]. 
This is fine for our simple example, but for more complex instances you may want to modify the dipole operator to restrict the final states (see the Appendix for more details).

Get core and active orbital indices.

When converting the operator ``m_rho`` to the matrix ``dipole_matrix_rho``, the full set of wires needs to be specified, otherwise the matrix may not have the right dimension (if, for example, the operator is zero along any cartesian direction).

Let’s prepare the circuit that will initialize our qubit register with this state.
We will need $2 n_\mathrm{cas}$ wires, which is twice the number of orbitals in our active space, since we need to account for spin. 
We will also add one auxiliary wire for the measurement circuit, which we will prepare as the 0 wire with an applied Hadamard gate.

To guarantee that $\langle I|\hat m_\rho|I\rangle$ is zero, we require that the ``Mole`` object’s nuclear-charge-weighted centre is at the origin. 
    This is true from our construction, since the geometry was defined to be symmetric about the origin, but we want to emphasize the importance of this condition.

## Time Evolution

Next we will discuss how to prepare the electronic Hamiltonian for efficient time evolution in the Hadamard test circuit. 
We will perform compressed double factorization (CDF) on the Hamiltonian to approximate it as a series of fragments, each of which can be fast-forwarded in a Trotter product formula.

If you haven’t yet, go read the demo [How to build compressed double-factorized Hamiltonians](demos/tutorial_how_to_build_compressed_double_factorized_hamiltonians), because that is exactly what we are going to do!
You could also look at Section III in Ref. [^Fomichev2025].

Electronic Hamiltonian
```

Our electronic Hamiltonian is

where $a^{(\\dagger)}\_{p\\gamma}$ is the annihilation (creation) operator for a molecular orbital $p$ with spin $\\gamma$, $E$ is the nuclear core constant, $N$ is the number of spatial orbitals, and $(p|\\kappa|q)$ and $(pq|rs)$ are the one- and two-electron integrals, respectively [^Cohn2021].

The core constant and the one- and two-electron integrals can be computed in PennyLane using :func:`~pennylane.qchem.electron_integrals`.

We will have to convert these to chemists' notation [^Sherrill2005].

Next, we will perform compressed double factorization of the Hamiltonian's two-electron integrals to approximate them as a sum of $L$ fragments

where $Z^{(\\ell)}$ is symmetric and $U^{(\\ell)}$ is orthogonal.
These matrices can be calculated using PennyLane’s :func:`~pennylane.qchem.factorize` function, with `compressed=True`.
By default, $L$ is set as twice the number of orbitals in our active space.
The `Z` and `U` output here are arrays of $L$ fragment matrices with dimension $n\_\\mathrm{cas} \\times n\_\\mathrm{cas}$.

Note there are some terms in this decomposition of the two-electron integrals that are exactly diagonalizable, and can be combined with the one-electron integrals to simplify how the Hamiltonian time evolution is implemented.
We call these the “one-electron extra” terms and add them to the one-electron integrals.
We can then diagonalize their sum into the matrix $Z^{(0)}$ with basis rotation matrix $U^{(0)}$ using `np.linalg.eigh`, for easy implementation in the simulation circuit.

Calculate the one-electron extra terms.

Constructing the time-propagation circuit

```

The main work of our algorithm will be to implement the time evolution of the Hamiltonian fragments by using a Trotter product formula.

The trick when time evolving a compressed double-factorized Hamiltonian is to use `Thouless’s theorem <https://joshuagoings.com/assets/Thouless_theorem.pdf>`__ [^Thouless1960] to construct a size $2^{n_\mathrm{cas}} \times 2^{n_\mathrm{cas}}$ unitary ${\bf U}^{(\ell)}$ that is induced by the single-particle basis transformation $U^{(\ell)}$ (of size $n_\mathrm{cas} \times n_\mathrm{cas}$). 
The Jordan-Wigner transform can then turn the number operators $a^\dagger_p a_p = n_{p}$ into Pauli $Z$ rotations, via $n_p = (1-\sigma_{z,p})/2$. 
Note the $1/2$ term will affect the global phase, and we will have to keep track of that carefully. 
The resulting Hamiltonian looks like the following (for a derivation see Appendix A of Ref. [^Fomichev2025])

$$
  H_\mathrm{CDF} &= \left(E + \sum_k Z_k^{(0)} - \frac12 \sum_{\ell, kj} Z_{kj}^{(\ell)} + \frac14 \sum_{\ell,k} Z_{kk}^{(\ell)} \right) {\bf 1} \\
  &- \frac12 {\bf U}^{(0)} \left[ \sum_k Z_k^{(0)} \sum_\gamma \sigma_{z, k\gamma} \right] ({\bf U}^{(0)})^{T} \\ 
  &+ \frac18 \sum_\ell {\bf U}^{(\ell)} \left[\sum_{(k, \gamma)\neq(j, \beta)} \left(Z_{kj}^{(\ell)}\sigma_{z, k\gamma}\sigma_{z, j\beta}\right)\right]({\bf U}^{(\ell)})^T\,.
$$

The first term is a sum of the core constant and constant factors that arise from the Jordan-Wigner transform and is just a global phase. The second and third terms are the one- and two-electron fragments, respectively. 
Below is an illustration of the circuit we will use to implement the one- and two-electron fragments in a time-evolution of the factorized Hamiltonian.

![](../_static/demonstration_assets/xas/UZU_circuits.png)

   Figure 4: One- and two-electron fragment implementations in the time-evolution circuit (ignoring global phases). 
   Basis rotations are applied to both spin sections of the register.

We can use :class:`~pennylane.BasisRotation` to generate a `Givens decomposition <demos/tutorial_givens_rotations>`__ for the large unitary ${\bf U}^{(\ell)}$ that is generated by the single-particle basis rotation $U^{(\ell)}$ via Thouless' theorem. 
Note that we can do this separately for both spin-halves of the register, since our Hamiltonian does not mix spin sectors: this is cheaper than having one large unitary for the entire register.

Next we write a function to perform the Z rotations. 
Controlled arbitrary-angle rotations are expensive. 
To reduce the cost of having to implement many controlled Z rotations at angles determined by the matrices $Z^{(\ell)}$, we instead implement *uncontrolled* Z rotations sandwiched by CNOT gates.

![](../_static/demonstration_assets/xas/double_phase_trick.png)

   Figure 5: Double-phase trick to decompose expensive controlled-Z rotations into an uncontrolled-Z rotation sandwiched by CNOT gates.

For the one-electron terms, we loop over both the spin and orbital indices, and apply the Z rotations using this double-phase trick. 
The two-electron fragments are implemented the same way, except the two-qubit rotations use :class:`~pennylane.MultiRZ`.
Notice that this is also where we keep track of part of the global phase from the constant term in the Hamiltonian.

For the factorized Hamiltonian $H_\mathrm{CDF} = \sum_j^N H_j$, with non-commuting fragments $H_j$, a second-order product formula approximates the time evolution for a time step $\tau$ as


Note in the formula above, the second product of time-evolution fragments is reversed in order.
The function ``first_order_trotter`` will implement the $U$ rotations and $Z$ rotations, and adjust the global phase from the core constant term. 
It will also be able to reverse the order of applied fragments so we can later construct the second-order Trotter step.
Finally, we can further reduce cost by tracking the last $U$ rotation used: that way we can implement two consecutive rotations at once as $V^{(\ell)} = U^{(\ell-1)}(U^{(\ell)})^T$, halving the number of rotations required per Trotter step.

Our function ``second_order_trotter`` implements a second-order Trotter step, returning a :class:`~pennylane.QNode`. 
The returned circuit applies :class:`~pennylane.StatePrep` to prepare the register in the previous quantum state, and then two ``first_order_trotter`` evolutions for time ``step/2``, first in the nominal order and then reversed. The total step size is ``step``.

## Measurement

To measure the expectation value of the time evolution operator, we use a Hadamard test circuit. 
Using :class:`~pennylane.StatePrep` to set the state as it was returned by the time evolution, we can then measure both the real and imaginary expectation values using :func:`~pennylane.expval` for operators :class:`~pennylane.PauliX` and :class:`~pennylane.PauliY`, respectively.

We can only obtain both real and imaginary expectation values at once in a *simulated* circuit. 
An actual implementation would have to switch between the real and imaginary components by inserting a phase gate, shown in the circuit diagram below.

![](../_static/demonstration_assets/xas/hadamard_test_circuit.png)

   Figure 6: *Hadamard test circuit to measure the expectation value of the time-evolution operator*. 
   With the phase gate $S^\dagger$ present (absent), this gives the real (imaginary) part of the time-domain Green’s function.

With our measurement circuit defined, let's discuss the number of shots we will use at each time step to obtain accurate expectation values. 
To start, we define the simulation parameters we are going to use, which are:

- The Lorentzian width $\eta$ of the spectrum peaks, representing the experimental resolution.
- The time step $\tau$, which should be small enough to resolve the largest frequency components we want to determine.
- The maximum number of time steps $j_\mathrm{max}$, which sets the largest evolution time. This determines how finely we can resolve the features in our spectrum.
- The total number of shots we will use for all time steps.

To improve the efficiency of our algorithm we can employ a sampling distribution that takes advantage of the decaying Lorentzian kernel [^Fomichev2025]. 
As we can see from the equation at the end of the "Time-domain evolution" section, the contribution of longer evolution times to the overall $G_\rho(\omega)$ are exponentially suppressed by the $e^{-\eta t}$ factor. 
By reducing the number of shots allocated to long times by this same exponential factor, we can reduce the total number of shots needed to obtain the required precision for $G_\rho(\omega)$ relative to uniform sampling.
This is implemented below by creating ``shots_list``, which distributes the ``total_shots`` among the time steps, weighted exponentially by the Lorentzian kernel. 
The parameter $\alpha$ can adjust this weighting, s.t. for $\alpha > 1$ there is more weight at shorter times.

## Run Simulation

Finally, we can run the simulation to determine the expectation values at each time step, allowing us to construct the time-domain Green’s function. 
We also sum the expectation values for each Cartesian direction $\rho.$


  In the simulation below, we are cheating! 
  We store the state before every measurement, and then start the time evolution from that state when we move on to the next time step.
  This way, we only have to compute *one step* to get to the next time increment.
  This is not possible on a real quantum device -- every time you measure the state you have to start from scratch and compute all previous time steps again.
  However, when using a simulated quantum device, like ``lightning.qubit``,  this trick can save computation time.
See this trick in action below.

Next we plot the time-domain output, which is both the real and imaginary components of the time-domain Green's function. 
We restrict the plot to the first 100 time steps.

From the plot above, we can see a `beat note <https://en.wikipedia.org/wiki/Beat_(acoustics)>`__, indicating there are two strong frequencies in our spectrum. 

To calculate the Fourier transform of the time-domain Green’s function, we can use an expression where the real and imaginary components of the expectation values are separate, since we have them stored in different arrays.


where $\mathbb{E}$ is the expectation value. 
We calculate this below, but also multiply the normalization factors over to the right side.

Since our chosen active space for $\mathrm{N}_2$ is small, we can easily calculate a classical spectrum for comparison. 
We will need the final state energies and the overlaps. 
These can be computed with PySCF, by reusing the ``mycasci`` instance we created earlier.
By increasing the number of roots in the ``fcisolver`` and rerunning the instance, we can obtain the energies of the excited final states. 
We can also calculate the transition density matrix in the molecular orbital basis between the final states and the initial state, $\langle F| \hat m_\rho |I \rangle$. 

Use CASCI to solve for excited states.

With the energies and the overlaps, we can compute the absorption cross section directly from the formula in the introduction.

Let’s plot and compare the classical and quantum spectra.

Nice! We find our time-domain simulation method exactly reproduces the classical spectrum -- all that hard work paid off!
Looking closely, we can see there are two strong peaks, as predicted from the beat note in the expectation values in Figure 7. 
If we worked with a larger active space, we would obtain more features in the spectrum. 
The spectrum calculated from the full orbital space is shown in Section V in Ref. [^Fomichev2025].


## Conclusion

The XAS spectroscopy algorithm for studying battery materials is some of the closest we've been able to get to an industrially meaningful application of fault-tolerant quantum computers. 
The ultralocal physics of X-ray absorption allow us to focus on simulating relatively small clusters and active spaces, significantly reducing qubit and gate requirements relative to ground-state energy estimation. 
At the same time, the observable we target -- the absorption spectrum -- remains classically hard.
In this tutorial, we have implemented a simplified version of the algorithm as presented in Ref. [^Fomichev2025]. 
The algorithm represents a culmination of many optimizations for time-evolving an electronic Hamiltonian, leveraging product formulas to achieve a very small qubit footprint. 
Thanks to this, we're even able to simulate it classically! 
We hope that when fault tolerant hardware reaches maturity, this implementation might even form the basis for the quantum program we will write to simulate advanced battery cathodes. 


## References


   Stepan Fomichev, Kasra Hejazi, Ignacio Loaiza, Modjtaba Shokrian Zini, Alain Delgado, Arne-Christian
   Voigt, Jonathan E. Mueller, and Juan Miguel Arrazola, “Simulating X-ray absorption spectroscopy of

   (2024) <https://arxiv.org/abs/2405.11015>`__.


   Stepan Fomichev, Pablo A. M. Casares, Jay Soni, Utkarsh Azad, Alexander Kunitsa, Arne-Christian
   Voigt, Jonathan E. Mueller, and Juan Miguel Arrazola, “Fast simulations of X-ray absorption spectroscopy

   (2025) <https://arxiv.org/abs/2506.15784>`__.


   Aram W. Harrow, Avinatan Hassidim, and Seth Lloyd, "Quantum algorithm for linear systems of equations". `PRL 103, 150502 (2009) <https://doi.org/10.1103/PhysRevLett.103.150502>`__.


   This is only general within the dipole approximation, which is the assumption that the wavelength of radiation is much larger than the size of the molecule. 


   Jeffrey Cohn, Mario Motta, and Robert M. Parrish, “Quantum filter diagonalization with compressed
   double-factorized Hamiltonians”. `PRX Quantum 2, 040352
   (2021) <https://doi.org/10.1103/PRXQuantum.2.040352>`__.


   C. David Sherrill, `“Permutational symmetries of one- and two-electron integrals”
   (2005) <https://vergil.chemistry.gatech.edu/static/content/permsymm.pdf>`__.


   David J. Thouless, “Stability conditions and nuclear rotations in the Hartree-Fock theory”. `Nuclear
   Physics, 21, 225-232 (1960) <https://doi.org/10.1016/0029-5582(60)90048-1>`__.


   Ignacio Loaiza and Artur F Izmaylov, “Block-invariant symmetry shift: Preprocessing technique for
   second-quantized Hamiltonians to improve their decompositions to linear combination of unitaries”.
   `J. Chem. Theory Comput. 19, 22, 8201–8209 (2023) <https://doi.org/10.1021/acs.jctc.3c00912>`__.


   Andrew M. Childs, Aaron Ostrander, and Yuan Su, “Faster quantum simulation by randomization”. `Quantum
   3, 182 (2019) <https://doi.org/10.22331/q-2019-09-02-182>`__.

## Appendix: Further optimizations

There are more optimizations for this algorithm that are included in Ref. [^Fomichev2025] that we did not implement in the above code. 
One could further optimize the compressed double-factorized Hamiltonian by applying a block-invariant symmetry shift (BLISS) [^Loaiza2023] to the Hamiltonian prior to the factorization. 
This is already detailed in the `demo on CDF Hamiltonians <demos/tutorial_how_to_build_compressed_double_factorized_hamiltonians>`__.

Another optimization is to use a randomized second-order Trotter formula for the time evolution. 
As discussed in Ref. [^Childs2019], the errors in deterministic product formulas scale with the number of commutators of the Hamiltonian terms. 
One could instead randomly permute the Hamiltonian term orderings between different Trotter steps, such that many of the commutator error terms cancel. 

Core-valence separation approximation
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

For larger molecular instances, a simplifying approximation is to restrict the excited states in the calculation to only include those of relevance for XAS, which are states where a *core* electron is excited, i.e. there exists a hole in the core orbitals. 
These are known as core-excited states, and lie significantly above the valence-excited states in energy. 
Typically the frequency range is focused on a target atom in a molecular cluster, and also near a transition energy, such as targeting core $1s$ electrons.

![](../_static/demonstration_assets/xas/core_valence.png)

   Figure 9: *Core-valence separation.* A much larger amount of energy is required to excite core electrons into valence orbitals compared to electrons already in low-lying valence orbitals. 

To make the restriction to core-excited states in practice, we need to turn off the two-electron terms that couple core-excited and valence-excited states. 
These terms are in general small, but by setting them to zero the coupling is removed entirely from the time evolution. 
To implement the core-valence separation approximation in an XAS simulation algorithm, there are two steps:

- Before performing compressed double factorization on the two-electron integrals, remove from the two-electron integrals the terms that include at least one core orbital and at least one valence orbital. This decouples the core-excited and valence-excited state manifolds.
- Remove all the matrix elements from the dipole operator that do *not* include exactly one core orbital. This allows the quantum algorithm to start directly in the core-excited state manifold.

This approximation would be useful when simulating a complex molecular instance, such as a cluster in a lithium-excess material.
```
