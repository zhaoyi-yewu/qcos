<!-- 由 demo2md.py 从 tutorial_vqe_vqd/demo.py 转换 -->

## Variational quantum deflation

The VQD algorithm [^Vqd] is a method used to find the excited states of a quantum system.
It is related to the `VQE algorithm <demos/tutorial_vqe/>`\_\_, which is often used to find the ground state energy of a quantum system.
The main idea of the VQE algorithm is to define a quantum state ansatz that depends on adjustable parameters $\\theta$ and minimize the energy of the system, computed as:

where $\\Psi_0(\\theta)$ is the ansatz. However, this is not enough if we are interested in states other than the ground state.
We must find a function whose minimum is no longer the ground state energy but gives the next excited state.
This is possible by just adding a penalty term to the above function, which accounts for the orthogonality of the states:

where $\\beta$ is a hyperparameter that controls the penalty term and $| \\Psi \\rangle$ is the excited state.
Note that $\\beta$ should be larger than the energy gap between the ground and excited states.
This function can now be minimized to give the first excited state energy.
Similarly, we could iteratively calculate the $k$-th excited states by adding the corresponding penalty term to the previous $k - 1$ excited state.

As easy as that! Let's see how we can run this using PennyLane.

## Finding the ground state

To implement the VQD algorithm, we first need to know the ground state of our system, and it is a breeze to use the data from `PennyLane Datasets <https://pennylane.ai/datasets/>`\_\_ to obtain the Hamiltonian and the ground state
of the hydrogen molecule:

```
To improve viewability of this tutorial, we will suppress any ``ComplexWarning``'s which may be raised during optimization.
The warnings do not impact the correctness of the results, but make it harder to view outputs.
```

The `generate_ground_state` function prepares the ground state of the molecule using the data obtained from the dataset.
Let's use it to check the energy of that state:

We now use the ground state to find the first excited state.

## Finding the excited state

To obtain the excited state we must define our ansatz that generates the state $|\\Psi(\\theta)\\rangle.$

We use an ansatz constructed with [Givens rotations](demos/tutorial_givens_rotations), and we define the circuit for finding the excited state.

The `ansatz` function is the one that generates the state $|\\Psi(\\theta)\\rangle.$
The next step is to calculate the overlap between our generated state and the ground state, using a technique
known as `swap test <https://en.wikipedia.org/wiki/Swap_test>`\_\_.

The `swap_test` function returns the overlap between the generated state and the ground state.

With this we have all the ingredients to define the loss function that we want to minimize:

The `loss_f` function returns the value of the cost function.
The next step is to optimize the parameters of the ansatz to minimize the cost function.

Great! We have found a new energy value, but is this the right one?
One way to check is to access the eigenvalues of the Hamiltonian directly:

We have indeed found an eigenvalue of the Hamiltonian. It may seem that we have skipped the value $-0.5389,$
however the eigenvector corresponding to this eigenvalue belongs to a different particle number sector.
The correct energy value for the first excited state of hydrogen is $-0.53320939,$ consistent with what we obtained with VQD!
We have successfully found the first excited state!

## Conclusion

VQD is a variational method that can be used for calculating low-level excited state energies of quantum systems. Leveraging the
orthogonality of the eigenstates, it adds a regularization penalty to the cost function to allow the search for
the next excited state from the ground state discovered by VQE.

In this tutorial we delved into the capabilities of variational quantum deflation (VQD) using PennyLane to compute
the excited states of a hydrogen molecule.
This illustrated how advanced quantum algorithms can extend beyond basic applications,
offering deeper insights into quantum systems. We invite you to continue exploring these techniques and find more interesting use cases.

## References

```
Higgott, Oscar and Wang, Daochen and Brierley, Stephen
"Variational Quantum Computation of Excited States"
`Quantum 3, 156 (2019) <https://dx.doi.org/10.22331/q-2019-07-01-156>`__.
```
