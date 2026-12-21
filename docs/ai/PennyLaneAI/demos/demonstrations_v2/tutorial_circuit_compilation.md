<!-- 由 demo2md.py 从 tutorial_circuit_compilation/demo.py 转换 -->

Given an arbitrary quantum circuit, it is usually hard to clearly understand what is really
happening. To obtain a better picture, we can shuffle the commuting operations to better distinguish
between groups of single-qubit and two-qubit gates. We can easily do so by applying the
:func:`~pennylane.transforms.commute_controlled` transform, which pushes all single-qubit gates
towards a `direction` (defaults to the right).

With this rearrangement, we can clearly identify a few operations that cancel
out. For instance, the two consecutive CNOT gates on the last two wires can
both be removed. This can be achieved with the :func:`~pennylane.transforms.cancel_inverses`
transform, which removes consecutive inverse operations.

Consecutive rotations along the same axis can also be merged. For example, we can combine the two
:class:`~pennylane.RX` rotations on the first qubit into a single one with the sum of the angles.
Additionally, the two :class:`~pennylane.RY` rotations on the first qubit and the two :class:`~pennylane.RZ`
rotations on the third qubit will cancel each other. We can combine these rotations with the
:func:`~pennylane.transforms.merge_rotations` transform. We can choose which rotations to merge
with `include_gates` (defaults to `None`, meaning all). Furthermore, the merged rotations
with a resulting angle lower than `atol` are directly removed.

Combining these simple circuit transforms, we have reduced the complexity of our original circuit.
This will make it cheaper to execute and less prone to errors. However, there is still room for
improvement. Let's take it a step further in the following section!

As a final remark, we can directly apply the transforms to our circuit when we define it
using their decorator forms (beware the reverse order!).

## Circuit compilation

A sequence of transforms is also called a compile pipeline. We can chain
multiple transforms into a :class:`~pennylane.CompilePipeline` that can
be easily reused to transform a circuit:

In the resulting circuit, we can identify further operations that can be
combined, such as the consecutive :class:`~pennylane.CNOT` gates on the first
two qubits, and then recursively the two :class:`~pennylane.Hadamard` gates
on the second qubit. Therefore, we could apply the pipeline a second time.

Let us see the resulting circuit with two passes.

Compile pipelines can be easily composed and modified. Now let's create a new
pipeline from the original by repeating the same sequence of transforms twice
and then decomposing the optimized circuit into a gate set so that it could
be executed on a device that can only execute single-qubit rotations and the
:class:`~pennylane.CNOT` gate.

We can see how the Hadamard and control-Y gates have been decomposed into a series of single-qubit
rotations and CNOT gates. We're ready to run our circuit on the quantum device. Great job!

## Conclusion

In this tutorial, we have learned the basic principles of the compilation of quantum circuits.
Combining simple circuit transforms that are applied repeatedly during each pass of the compiler, we can
significantly reduce the complexity of our quantum circuits.

To continue learning, you can explore the documentation for the :mod:`~pennylane.transforms` module, which
contains other circuit transformations present in the PennyLane. You can even learn how to create your own transform!
