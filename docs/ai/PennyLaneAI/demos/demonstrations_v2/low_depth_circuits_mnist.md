<!-- 由 demo2md.py 从 low_depth_circuits_mnist/demo.py 转换 -->

1. Quantum image states

```

Images with $2^n$ pixels are mapped to states of the form
$\left| \psi(\mathbf x) \right> = \frac{1}{\sqrt{2^{n}}}\sum_{j=0}^{2^{n}-1} \left| c(x_j) \right> \otimes \left| j \right>$,
where the **address register** $\left| j\right>$ holds the pixel position ($n$ qubits),
and additional **color qubits** $\left| c(x_j)\right>$ encode the pixel intensities. For
grayscale images, we use the *flexible representation of quantum images (FRQI)*
[^LeFlexible] [^LeAdvances] as an encoding. In this case, the data value
${x}_j$ of each pixel is just a single number corresponding to the grayscale value of that
pixel. We can encode this information in the $z$-polarization of an additional color qubit as
$\left|c({x}_j)\right> = \cos({\textstyle\frac{\pi}{2}} {x}_j) \left| 0 \right> + \sin({\textstyle\frac{\pi}{2}} {x}_j) \left| 1 \right>$,
with the pixel value normalized to ${x}_j \in [0,1]$. Thus, a grayscale image with $2^n$
pixels is encoded into a quantum state with $n+1$ qubits.

For color images, the *multi-channel representation of quantum images (MCRQI)*
[^SunMulti] [^SunRGB] can be used. Python implementations of the MCRQI
encoding and decoding are provided at the end of this demo and are discussed in Ref.
[^Kiwit].

2. Low depth image circuits
```

In general, the complexity of preparing the resulting state *exactly* scales exponentially with the
number of qubits. Known constructions (without auxiliary qubits) use $\\mathcal{O}(4^n)$ gates
[^LeFlexible] [^LeAdvances]. However, encoding typical images this way leads to
lowly entangled quantum states that are well approximated by tensor-network states such as
matrix-product states (MPSs) [^Jobst] whose bond dimension $\\chi$ does not need
to scale with the image resolution. Thus, preparing the state *approximately* with a small error is
possible with a number of gates that scales only as $\\mathcal{O}(\\chi^2n)$, i.e., linearly
with the number of qubits. While the cost of the classical preprocessing may be similar to the exact
state preparation, the resulting quantum circuits are exponentially more efficient.

The following illustration shows the quantum circuits inspired by MPSs. The left side shows a
circuit with a staircase pattern with two layers (represented in turquoise and pink), where
two-qubit gates are applied sequentially, corresponding to a right-canonical MPS. The right side
shows the proposed circuit architecture corresponding to an MPS in mixed canonical form. By
effectively shifting the gates with the dashed outlines to the right, the gates are applied
sequentially outward starting from the center. This reduces the circuit depth while maintaining its
expressivity.

![](/_static/demonstration_assets/low_depth_circuits_mnist/circuit.png)

Illustration of quantum circuits inspired by MPSs

In the following cell, we define the `get_circuit` function that creates a quantum circuit based
on the provided layout. The `circuit_layout` is an attribute of the dataset that specifies the
sequence of quantum gates and their target qubits, which depends on the number of qubits and circuit
depth. After defining the circuit function, we extract the relevant data for binary classification
(digits 0 and 1 only) and compute the quantum states by executing the circuits with their
corresponding parameters. These generated states will be used later for training the quantum
classifier. You can find more information and download the datasets at
`PennyLane Datasets: Low-Depth Image Circuits <https://pennylane.ai/datasets/collection/low-depth-image-circuits>`\_.

## Reconstructing images from quantum states

To investigate how well the low-depth circuits reproduce the target images, we first **reconstruct**
the pictures encoded in each quantum state. The histogram below reports the *fidelity*
$F = \\left|\\langle \\psi\_{\\text{exact}} \\mid \\psi\_{\\text{circ.}} \\rangle\\right|^{2}$, i.e. the
overlap between the exact FRQI state $|\\psi\_{\\text{exact}}\\rangle$ and its 4-layer
center-sequential approximation $|\\psi\_{\\text{circ.}}\\rangle$.

- **Digit 1** samples (orange) cluster at a fidelity $F$ close to 1, indicating that four
  layers already capture these images almost perfectly.
- **Digit 0** samples (blue) display a broader, slightly lower-fidelity distribution, hinting at the
  greater entanglement required to reproduce their curved outline.

On the right we decode the states back into pixel space. In line with the histogram, the
reconstructed “1” is virtually indistinguishable from its original, whereas the reconstructed “0”
shows minor blurring. By selecting a deeper circuit, the quality of the reconstructed images could be
improved by trading quality for efficiency.

3. Quantum classifiers

```

In this demo, we train a **variational quantum circuit** as a classifier. Our datasets require
``N_QUBITS = 11``, therefore we use the same number of qubits for the classifier. Given a data state
$\rho(x)=\lvert\psi(x)\rangle\langle\psi(x)\rvert$, a generic **quantum classifier** evaluates
$f_{\ell}(x) = \operatorname{Tr}\bigl[ O_{\ell}(\theta)\,\rho(x) \bigr]$, with trainable
circuit parameters $\theta$ that rotate a measurement operator $O_\ell$. Variants
explored in the paper [^Kiwit] include

- **Linear VQC** — sequential two‑qubit SU(4) layers (15 parameters per gate).
- **Non‑linear VQC** — gate parameters depend on input data *x* via auxiliary retrieval circuits.
- **Quantum‑kernel SVMs** — replacing inner products by quantum state overlaps.
- **Tensor‑network (MPS/MPO) classifiers** for large qubit counts.

In this demo we use a small linear VQC. The circuit consists of two qubit gates corresponding to
the ``SO(4)`` gates

![](/_static/demonstration_assets/low_depth_circuits_mnist/so4.png)

arranged in the sequential layout.

## Preparing the training / validation split

We start by **casting** the FRQI amplitude vectors and their digit labels into JAX arrays. Next, the
states and labels are shuffled from a pseudorandom key derived from the global ``SEED``. Then, the
data is split into training and validation. Finally, we gather the tensors corresponding to the
training ``(X_train, y_train)`` and validation sets ``(X_val, y_val)``.

## Training setup and loop

We begin by **initializing** the network weights ``params`` with values drawn uniformly from
$[0, 2\pi]$ and initialize the **Adam optimizer** with a learning rate of
$1 \times 10^{-2}$. The **training loop** then iterates for ``EPOCHS``:

1. For each mini-batch, ``train_step`` performs a forward pass, computes the cross-entropy loss and
   accuracy, back-propagates gradients, and updates ``params`` through the optimizer state
   ``opt_state``.
2. Using the *current* parameters, we evaluate the same metrics on the validation set **without**

3. Epoch-mean loss (``tl``, ``vl``) and accuracy (``ta``, ``va``) are appended to the tracking lists


The first epoch will take longer than following epochs because of the just-in-time compilation.


Define the training setup and start the training loop

optimizer

Conclusion
~~~~~~~~~~

In this notebook we have demonstrated the use of low-depth quantum circuits to load and
subsequently classify (a subset of) the MNIST dataset.
By filtering to specific target labels, constructing parametrized circuits from the provided
layouts, and evaluating their states and fidelities, we have gained hands-on experience with
quantum machine learning workflows on real data encodings.

Explore the full set of `provided
datasets <https://pennylane.ai/datasets/collection/low-depth-image-circuits>`__—they contain a
variety of different datasets at varying circuit depths, parameterizations, and target classes. You
can adapt the presented workflow to different subsets and datasets, experiment with your own models,
and contribute back insights on how these benchmark datasets can best support the development of
practical quantum machine learning approaches.


References
~~~~~~~~~~


    F.J. Kiwit, B. Jobst, A. Luckow, F. Pollmann and C.A. Riofrío. Typical Machine Learning Datasets

    https://doi.org/10.1088/2058-9565/ae0123.


    P.Q. Le, F. Dong and K. Hirota. A flexible representation of quantum images for polynomial
    preparation, image compression, and processing operations. *Quantum Inf. Process* 10, 63–84 (2011).
    DOI: https://doi.org/10.1007/s11128-010-0177-y.


    P.Q. Le, A.M. Iliyasu, F. Dong, and K. Hirota. A Flexible Representation and Invertible
    Transformations for Images on Quantum Computers. In: Ruano, A.E., Várkonyi-Kóczy, A.R. (eds) *New
    Advances in Intelligent Signal Processing. Studies in Computational Intelligence*, vol 372.
    Springer, Berlin, Heidelberg (2011). DOI: https://doi.org/10.1007/978-3-642-11739-8_9.


    B. Sun *et al.* A Multi-Channel Representation for images on quantum computers using the RGBα

    Malta, pp. 1-6 (2011). DOI: https://doi.org/10.1109/WISP.2011.6051718.


    B. Sun, A. Iliyasu, F. Yan, F. Dong, and K. Hirota. An RGB Multi-Channel Representation for
    Images on Quantum Computers, *J. Adv. Comput. Intell. Intell. Inform.*, Vol. 17 No. 3, pp. 404–417
    (2013). DOI: https://doi.org/10.20965/jaciii.2013.p0404.


    B. Jobst, K. Shen, C.A. Riofrío, E. Shishenina and F. Pollmann. Efficient MPS representations

    https://doi.org/10.22331/q-2024-12-03-1544.
```
