<!-- 由 demo2md.py 从 tutorial_qsvt_hardware/demo.py 转换 -->

To find the angles with `pyqsp` we can run this code:

The angles obtained after execution are as follows:

The `pyqsp` angles are obtained in the
context of QSP and are not the same as the ones we have to use in QSVT.
We can use the :func:`~.pennylane.transform_angles` function to transform the angles:

Note that these angles are not exactly the same as those obtained with
:func:`~.pennylane.poly_to_angles`, but they will both produce the same polynomial transformation.
Using the angles computed with :func:`~.pennylane.poly_to_angles` or `pyqsp`, we can now start
working with the template.

## QSVT on hardware

The :class:`~.qp.QSVT` template expects two inputs. The first one is the block encoding operator, :class:`~.qp.PrepSelPrep`,
and the second one is a set of projection operators, :class:`~.qp.PCPhase`, that encode the angles properly.
We will see how to apply them later, but first let's define
a Hamiltonian and manually apply the polynomial of interest:

Now that we know what the target result is, let's see how to apply the polynomial with a quantum circuit instead.
We start by defining the proper input operators for the :class:`~.qp.QSVT` template.

We need |log2(len(coeffs))| = 2 control wires to encode the Hamiltonian

The matrix obtained using QSVT is the same as the one obtained by applying the polynomial
directly to the Hamiltonian! That means the circuit is encoding $p(\\mathcal{H})$ correctly.
The great advantage of this approach is that all the building blocks used in the circuit can be
decomposed into basic gates easily, allowing this circuit
to be easily executed on hardware devices with PennyLane.

Please also note that QSVT encodes the desired polynomial $p(\\mathcal{H})$ as well as
a polynomial $i q(\\mathcal{H}).$ To isolate $p(\\mathcal{H}),$ we have used an auxiliary qubit and considered that
the sum of a complex number and its conjugate gives us twice its real part. We
recommend [this demo](demos/tutorial_apply_qsvt) to learn more about the structure
of the circuit.

## Conclusion

In this brief how-to we demonstrated applying QSVT on a sample Hamiltonian. Note that the algorithm is sensitive to
the block-encoding method, so please make sure that the projection angles are converted to the proper format.
This how-to serves as a guide for running your own workflows and experimenting with more advanced Hamiltonians and polynomial functions.

## References

```
John M. Martyn, Zane M. Rossi, Andrew K. Tan, Isaac L. Chuang.
"A Grand Unification of Quantum Algorithms".
`arXiv preprint arXiv:2105.02859 <https://arxiv.org/abs/2105.02859>`__.
```
