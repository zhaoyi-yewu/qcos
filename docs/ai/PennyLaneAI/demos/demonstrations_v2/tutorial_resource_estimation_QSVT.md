<!-- 由 demo2md.py 从 tutorial_resource_estimation_QSVT/demo.py 转换 -->

How to estimate the resource cost of QSVT

The Quantum Singular Value Transformation (QSVT) is a versatile algorithm that is applicable to a wide range of
problems, including unstructured search, Hamiltonian simulation, matrix inversion, and many more [^chuang2021].
PennyLane makes it easy to build circuits and experiment with QSVT using the :func:`~.pennylane.qsvt` function.
For more information on how to use PennyLane's QSVT functionality checkout our other demos:

- `Intro to QSVT <tutorial_intro_qsvt>`\_
- `QSVT in Practice <tutorial_apply_qsvt>`\_
- `How to implement QSVT on hardware <tutorial_qsvt_hardware>`\_

It's important to understand the quantum resource cost of the QSVT algorithm for a variety of system sizes.
Fortunately, PennyLane's resource :mod:`~.pennylane.estimator` module makes that easy, even if the QSVT problem
you're interested in is too big to simulate right now. If you are new to resource estimation in PennyLane or need
a quick refresher, checkout this demo on `how to use PennyLane for Resource Estimation <re_how_to_use_pennylane_for_resource_estimation>`\_.

![](../_static/demo_thumbnails/opengraph_demo_thumbnails/pennylane-demo-resource-estimation-qsvt-open-graph.png)

In this demo, you will learn how to use PennyLane's :mod:`~.pennylane.estimator` module to easily estimate the
cost of QSVT. There are two ways of doing so: the Executable workflow and the Estimator workflow. The
Estimator workflow involves expressing our QSVT circuit using :mod:`~.pennylane.estimator` operators. This
workflow scales for *any* system size, has a simpler UI and produces tighter resource estimates. For users
who have already built a standard PennyLane circuit, the Executable workflow allows for resource estimation
with only one extra line of code.

## Estimating the cost of QSVT

Let's estimate the cost of performing a quintic (5th degree) polynomial transformation to the matrix
$A$:

```
A = \begin{bmatrix}
    0.1 &  0.0 &  0.3 &  0.2 \\
    0.0 & -0.1 &  0.2 & -0.3 \\
    0.3 &  0.2 & -0.1 &  0.0 \\
    0.2 & -0.3 &  0.0 &  0.1 \\
    \end{bmatrix},
```

This particular matrix can be expressed as a linear combination of unitaries (LCU) $A = 0.1 \\cdot Z\_{0}Z\_{1} + 0.2 \\cdot X\_{0}X\_{1} + 0.3 \\cdot X\_{0}Z\_{1}$.
The LCU representation is crucial for building the **block encoding** operator using the standard method of LCUs.
For a recap on this technique, see our demo on `linear combination of unitaries and block encodings <tutorial_lcu_blockencoding>`\_.

Resources from an Executable Workflow
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Suppose we already had a PennyLane circuit which used QSVT to apply the quintic polynomial transformation to
$A$. We can obtain the resource estimate with only a couple of lines of code with
`estimate() <https://docs.pennylane.ai/en/stable/code/api/pennylane.estimator.estimate.estimate.html>`\_.

This works well for small systems. For larger system sizes, we can use some of the other functionalities
from the :mod:`~.pennylane.estimator` module that are designed for scale to estimate the cost of QSVT.

Resources from an Estimator Workflow
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
The LCU representation of $A$ is efficiently stored using the
:class:`~.pennylane.estimator.compact_hamiltonian.PauliHamiltonian` class. This produces a compact object
specifically for resource estimation. The block encoding operator is built with the
`ChangeOpBasis <https://docs.pennylane.ai/en/stable/code/api/pennylane.estimator.ops.ChangeOpBasis.html>`\_
class which uses the compute-uncompute pattern to implement the
$\\text{Prep}^{\\dagger} \\circ \\text{Select} \\circ \\text{Prep}$ operator.

The resources for `QSVT <https://docs.pennylane.ai/en/stable/code/api/pennylane.estimator.templates.QSVT.html>`\_
can then be obtained using this block encoding. Note that these operators are specifically designed for resource
estimation and are *not supported* for execution or simulation in a circuit.

# --- LCU representation of A: ---

Representing the QSVT workflow like this allows us to easily perform resource estimation larger system sizes
without any computational overheads. Let's extend this example to a **50 qubit** system with an LCU of **2000
terms** and a **100th degree** polynomial transformation. Notice how simple it is to update the code
and obtain the cost of this larger system:

# --- LCU representation of A: ---

With PennyLane's resource estimation functionality we can analyze the cost of QSVT workflows for large
system sizes consisting of hundreds of qubits and millions of gates!

## Conclusion

In this demo, you learned how to use PennyLane's :mod:`~.pennylane.estimator` module to determine the
resource requirements for **QSVT**. Now that you are armed with these tools for resource estimation,
I challenge you to find another problem where polynomial transformations may be helpful, and figure out:
what are the logical resource requirements of solving this on a quantum computer?

## References

```
John M. Martyn, Zane M. Rossi, Andrew K. Tan, and Isaac L. Chuang,
"A Grand Unification of Quantum Algorithms"
`arxiv.2105.02859 <https://arxiv.org/abs/2105.02859>`__, 2021.
```
