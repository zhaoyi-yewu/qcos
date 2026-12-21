<!-- 由 demo2md.py 从 tutorial_huang_geometric_kernel_difference/demo.py 转换 -->

Quantum kernels: fidelity-based and projected variants

```

We consider **five different kernels** derived from three sources: a classical RBF kernel and two
quantum embedding circuits, **E1** and **E2**.
Each kernel defines a different geometry for measuring similarity between data points.

The classical kernel is the **Radial basis function kernel (RBF).**
This classical baseline is defined as:


This maps data into an infinite-dimensional space where closer inputs remain close, and distant
ones become nearly orthogonal.
It captures a **geometric**, distance-based notion of similarity in input space.

The two quantum embedding circuits are:

- **E1 – Separable RX rotations.**
  Each input feature $x_j$ is encoded into a single qubit using an $RX(x_j)$ gate.
  The circuit is fully separable (no entanglement), producing the quantum state
  $\lvert \psi_{\text{E1}}(x) \rangle$.

- **E2 – IQP embedding.**
  PennyLane’s ``qp.IQPEmbedding`` applies Hadamards, parameterized $RZ(x_j)$ rotations, and
  entangling ZZ gates.
  This creates an entangled quantum state $\lvert \psi_{\text{E2}}(x) \rangle$, inspired by
  Instantaneous Quantum Polynomial (IQP) circuits.

The four quantum kernels derived from the embedding circuits are defined in the following way. 

- **QK – Standard quantum kernels.**
  For both E1 and E2, the kernel is defined by the **fidelity** between quantum states:

  by E1 and E2 respectively. These kernels reflect how aligned two quantum feature states are in
  Hilbert space.

- **PQK – Projected quantum kernels (PQK-E1 / PQK-E2).**
  For a projected quantum kernel, instead of computing fidelity, the output quantum state
  $|\psi(x)\rangle$
  is **measured** to extract the expectation values of Pauli operators:


  A classical **RBF kernel** is then applied to these real-valued vectors:


  We obtain two different projected quantum kernels from E1 and E1:

  E1 and E2, respectively.

Let's define the embedding circuits E1 and E2, and visualize them using an auxiliary drawing function.

Gram matrix computation
~~~~~~~~~~~~~~~~~~~~~~~

Using the kernels defined above, we now build the **Gram (kernel) matrices** required to compute the
practitioner’s metric $g$. For a dataset of $N$ samples and a kernel function $k(\cdot, \cdot)$, the Gram matrix
$K \in \mathbb{R}^{N \times N}$ is defined entrywise as:


Each entry $K_{ij}$ measures how similar two data points are, and the full matrix $K$
provides a **global view** of the data in the kernel’s feature space. 
We compute five such matrices, one for each kernel defined above.

The Gram matrices will be used in downstream evaluations to compare kernel geometries and analyze
expressivity and generalization metrics like $g$.

The following code builds all five Gram (kernel) matrices: Classical, QK-E1, QK-E2, PQK-E1, and PQK-E2.

Next, we compute the projected quantum kernels (Pauli vectors + classical RBF).


---------------------------------------------------------------------------#
Projected quantum kernels                                                  #
---------------------------------------------------------------------------#

Let's now visualize the Gram Matrices. Each matrix shows how similar data points are to each other:
brighter colors indicate higher similarity and different patterns indicate different geometries.

We then compute the practitioner’s metric $g$ for each quantum kernel, according to the formula used in the paper by Huang et al.

What does a high g mean?
~~~~~~~~~~~~~~~~~~~~~~~~~

We can see that in terms of $g$: PQK-E1 > PQK-E2 > QK-E1 > QK-E2.
A common misconception is that a higher geometric difference $g$ automatically means better
classification performance, which might lead us to believe, for example, that in terms of final
accuracy, the ranking will also be PQK-E1 > PQK-E2 > QK-E1 > QK-E2.

This intuition is understandable—after all, a larger $g$ suggests that the quantum kernel
perceives the data very differently from a classical one.
But as we’ll see, **a higher** $g$ **doesn’t always translate into better accuracy, it just
means there’s higher potential for an improvement over the classical model**.
In fact, a higher $g$ can sometimes correspond to worse performance on the original task.

Let’s see this in action.


We train SVMs using each kernel and compare test accuracy

Our test results reveal an important subtlety:
**A higher geometric difference** $g$ **does not guarantee better classification accuracy.**
For instance, **PQK‑E2** achieved perfect test accuracy ($100\%$), despite having a lower
$g$ than PQK‑E1.

This highlights a key message from the paper: The role of $g$ is *not* to predict which kernel 
will perform best on a given task, but rather to obtain a collection of kernels that have the *potential* 
to offer an advantage.

Here, PQK-E1 and PQK-E2 both had the potential for an advantage over classical, but PQK-E2 is the
only one that actually achieved the advantage. As a simple practical rule, if $g$ is low, then
we can immediately discard a quantum kernel, whereas if $g$ is high, we keep the kernel as a
potential solution because it offers a potential for an improvement on our classification problem.
This way, we have an important diagnostic tool to filter out bad quantum kernels for our data.

## Conclusion

In this notebook, we explored a fundamental question in quantum machine learning: Can we anticipate, 
before training, whether a quantum kernel might outperform a classical one?

To address this, we used the geometric difference $g$, a pre-training metric introduced by
Huang et al. that quantifies how *differently* a quantum kernel organizes the data compared to a
classical kernel. The main takeaways from this demonstration are: 

- $g$ **is a diagnostic, not a performance predictor.**
  A large $g$ indicates that the quantum kernel induces a very different geometry from the
  classical one—a *necessary*, but not *sufficient*, condition for quantum advantage.

- **Higher** $g$ **does not imply higher accuracy.**
  In our results, **PQK‑E2** had a high $g$ and achieved perfect accuracy, but **PQK‑E1**,
  with a higher $g$, obtained a lower accuracy on the original task. This confirms that
  $g$ measures *potential*, not realized performance.

- $g$\ ’s **value is in ruling out unpromising kernels.**
  Kernels with very small $g$ are unlikely to offer any meaningful advantage over classical
  methods—the quantum kernel introduces no genuinely new distinctions beyond what a
  classical RBF can produce. By contrast, a high $g$ only tells us that *some advantage may
  be possible*, not that it will be realized.

What if we took labels into account? The authors in [^Huang2021] proposed a method to artificially construct new labels 
that align with a quantum kernel’s geometry. This is a toy construction, but pretty fun to play around with.
Feel free to do so!

## References


    Huang, Hsin-Yuan, Michael Broughton, Masoud Mohseni, Ryan Babbush, Sergio Boixo, Hartmut Neven, and Jarrod R. McClean. 
    "Power of data in quantum machine learning." 
    `Nature Communications 12, 2631 (2021) <https://www.nature.com/articles/s41467-021-22539-9>`__.
```
