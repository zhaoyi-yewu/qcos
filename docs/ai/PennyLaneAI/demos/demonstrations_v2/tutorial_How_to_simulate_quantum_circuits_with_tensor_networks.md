<!-- 由 demo2md.py 从 tutorial_How_to_simulate_quantum_circuits_with_tensor_networks/demo.py 转换 -->

## Choosing the method to simulate quantum circuits

The `default.tensor` device can simulate quantum circuits using two different computational methods.
The first is the matrix product state (MPS) representation, and the second is the full contraction approach using a tensor network (TN).
We only need to specify the `method` keyword argument when instantiating the device to choose one or the other.
If not specified, the default method is the MPS.

The MPS method can be seen as a particular case of the TN approach, where the tensor network has a one-dimensional structure.
It can be beneficial for obtaining approximate results, and the degree of approximation can be controlled
via the maximum bond dimension at the expense of memory and computational cost. It is particularly useful for simulating circuits with low entanglement.

On the other hand, the TN method always yields an exact result but can demand higher computational and memory costs depending
on the underlying circuit structure and contraction path.

We set the maximum bond dimension to 50 and the `cutoff` parameter is set to the machine epsilon of the `numpy.complex128` data type.
For this circuit, retaining a maximum of 50 singular values in the singular value decomposition is more than enough to represent the quantum state accurately.
Finally, the contraction strategy is set to `auto-mps`. For an explanation of these parameters, we refer to
the :class:`documentation <.pennylane.devices.default_tensor.DefaultTensor>` of the `default.tensor` device.

As a general rule, choosing the appropriate method and setting the optimal keyword arguments is essential
to achieve the best performance for a given quantum circuit. However, the optimal choice depends on the specific circuit structure.
For optimization tips, we also refer to the `performance checklist <https://quimb.readthedocs.io/en/latest/tensor-circuit.html#performance-checklist>`\_\_
in the `quimb` documentation.

We can now simulate the quantum circuit for different numbers of qubits.
The execution time will generally increase as the number of qubits grows.
The first execution is typically slower due to the initial setup and compilation processes of `quimb`.

Selecting the MPS method, each gate is immediately contracted into the MPS representation of the wavefunction.
Therefore, the structure of the MPS is maintained after each gate application.

To learn more about the MPS method and its theoretical background,
we refer to the extensive literature available on the subject, such as [^orus].

Here, we lazily add each gate to the tensor network without contracting by setting the `contract` keyword argument to `False`.
The contraction optimizer is set to `None`, and the simplification sequence is set to `DCRS`.
As for the MPS method, we refer to the :class:`documentation <.pennylane.devices.default_tensor.DefaultTensor>` for
a list and explanation of the keyword arguments available for the TN method.

We can also visualize the tensor network representation of the quantum circuit with the `draw` method.
This method produces a graphical representation of the tensor network using `quimb`'s plotting functionalities.
The tensor network method usually generates a more complex tensor network than the MPS method.

Since we did not specify the number of qubits when instantiating the device,
the number of tensors in the tensor network is inferred from the last execution of the quantum circuit.
We can visualize the tensor network for 15 qubits.

## References

R. Orús, Annals of Physics 349, 117 (2014), ISSN 0003-
4916, URL https://www.sciencedirect.com/science/article/pii/S0003491614001596.
