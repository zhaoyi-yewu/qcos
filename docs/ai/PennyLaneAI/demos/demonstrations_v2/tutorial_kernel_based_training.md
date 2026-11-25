<!-- 由 demo2md.py 从 tutorial_kernel_based_training/demo.py 转换 -->

## Background

Let us consider a *quantum model* of the form

where $| \\phi(x)\\rangle$ is prepared
by a fixed `embedding circuit <https://pennylane.ai/glossary/quantum_embedding>`\_\_ that
encodes data inputs $x,$
and $\\mathcal{M}$ is an arbitrary observable. This model includes variational
quantum machine learning models, since the observable can
effectively be implemented by a simple measurement that is preceded by a
variational circuit:

![](../_static/demonstration_assets/kernel_based_training/quantum_model.png)

|

For example, applying a circuit $G(\\theta)$ and then
measuring the Pauli-Z observable $\\sigma^0_z$ of the first qubit
implements the trainable measurement
$\\mathcal{M}(\\theta) = G^{\\dagger}(\\theta) \\sigma^0_z G(\\theta).$

The main practical consequence of approaching quantum machine learning with a
kernel approach is that instead of training $f$ variationally,
we can often train an equivalent classical kernel method with a kernel executed on a
quantum device. This *quantum kernel*
is given by the mutual overlap of two data-encoding quantum states,

Kernel-based training therefore bypasses the processing and measurement
parts of common variational circuits, and only depends on the
data encoding.

If the loss function $L$ is the `hinge loss <https://en.wikipedia.org/wiki/Hinge_loss>`__, the kernel method
corresponds to a standard `support vector machine <https://en.wikipedia.org/wiki/Support-vector_machine>`__ (SVM)
in the sense of a maximum-margin classifier. Other convex loss functions
lead to more general variations of support vector machines.

More precisely, we can replace variational with kernel-based

Theory predicts that kernel-based training will always find better or equally good

functions, and it is out of our scope to establish whether one training method finds a better minimum than

We begin by importing all sorts of useful methods:

The second step is to define a data set. Since the performance
of the models is not the focus of this demo, we can just use
the first two classes of the famous `Iris data set <https://en.wikipedia.org/wiki/Iris_flower_data_set>`\_\_.
Dating back to as far as 1936,
this toy data set consists of 100 samples of four features each,
and gives rise to a very simple classification problem.

We use the `angle-embedding template <https://docs.pennylane.ai/en/stable/code/api/pennylane.AngleEmbedding.html>`\_\_
which needs as many qubits as there are features:

To implement the kernel we could prepare the two states $| \\phi(x) \\rangle,$ $| \\phi(x') \\rangle$
on different sets of qubits with angle-embedding routines $S(x), S(x'),$
and measure their overlap with a small routine called a `SWAP test <https://en.wikipedia.org/wiki/Swap_test>`\_\_.

However, we need only half the number of qubits if we prepare
$| \\phi(x)\\rangle$ and then apply the inverse embedding
with $x'$ on the same qubits. We then measure the projector onto
the initial state $|0..0\\rangle \\langle 0..0|.$

![](../_static/demonstration_assets/kernel_based_training/kernel_circuit.png)

To verify that this gives us the kernel:

```
 \begin{align*}
     \langle 0..0 |S(x') S(x)^{\dagger} \mathcal{M} S(x')^{\dagger} S(x)  | 0..0\rangle &= \langle 0..0 |S(x') S(x)^{\dagger} |0..0\rangle \langle 0..0| S(x')^{\dagger} S(x)  | 0..0\rangle  \\
     &= |\langle 0..0| S(x')^{\dagger} S(x)  | 0..0\rangle |^2\\
     &= | \langle \phi(x') | \phi(x)\rangle|^2 \\
     &= \kappa(x, x').
 \end{align*}
```

Note that a projector $|0..0 \\rangle \\langle 0..0|$ can be constructed
using the `qp.Hermitian` observable in PennyLane.

Altogether, we use the following quantum node as a *quantum kernel
evaluator*:

A good sanity check is whether evaluating the kernel of a data point and
itself returns 1:

The way an SVM with a custom kernel is implemented in scikit-learn
requires us to pass a function that computes a matrix of kernel
evaluations for samples in two different datasets A, B. If A=B,
this is the `Gram matrix <https://en.wikipedia.org/wiki/Gramian_matrix>`\_\_.

Training the SVM optimizes internal parameters that basically
weigh kernel functions.
It is a breeze in scikit-learn, which is designed
as a high-level machine learning library:

Let’s compute the accuracy on the test set.

The SVM predicted all test points correctly.
How many times was the quantum device evaluated?

This number can be derived as follows: For $M$ training samples,
the SVM must construct the $M \\times M$ dimensional kernel gram
matrix for training. To classify $M\_{\\rm pred}$ new samples, the
SVM needs to evaluate the kernel at most $M\_{\\rm pred}M$ times to get the
pairwise distances between training vectors and test samples.

```
Depending on the implementation of the SVM, only $S \leq M_{\rm pred}$
*support vectors* are needed.
```

Let us formulate this as a function, which can be used at the end of the demo
to construct the scaling plot shown in the introduction.

With $M = 75$ and $M\_{\\rm pred} = 25,$ the number of kernel evaluations
can therefore be estimated as:

The single additional evaluation can be attributed to evaluating the kernel once above
as a sanity check.

Using the variational principle of training, we can propose an *ansatz*
for the variational circuit and train it directly. By
increasing the number of layers of the ansatz, its expressivity
increases. Depending on the ansatz, we may only
search through a subspace of all measurements for the best
candidate.

Remember from above, the variational training does not optimize
*exactly* the same cost as the SVM, but we try to match them as closely
as possible. For this we use a bias term in the quantum model, and train
on the hinge loss.

We also explicitly use the `parameter-shift <https://pennylane.ai/glossary/parameter_shift>`\_\_
differentiation method in the quantum node, since this is a method which works on hardware as well.
While `diff_method='backprop'` or `diff_method='adjoint'` would reduce the number of
circuit evaluations significantly, they are based on tricks that are only suitable for simulators,
and can therefore not scale to more than a few dozen qubits.

We now summarize the usual training and prediction steps into two
functions similar to scikit-learn's `fit()` and `predict()`. While
it feels cumbersome compared to the one-liner used to train the kernel method,
PennyLane—like other differentiable programming libraries—provides a lot more
control over the particulars of training.

In our case, most of the work is to convert between numpy and torch,
which we need for the differentiable `relu` function used in the hinge loss.

Let’s train the variational model and see how well we are doing on the
test set.

The variational circuit has a slightly lower
accuracy than the SVM—but this depends very much on the training settings
we used. Different random parameter initializations, more layers, or more steps may indeed get
perfect test accuracy.

How often was the device executed?

That is a lot more than the kernel method took!

Let’s try to understand this value. In each optimization step, the variational
circuit needs to compute the partial derivative of all
trainable parameters for each sample in a batch. Using parameter-shift
rules, we require roughly two circuit
evaluations per partial derivative. Prediction uses only one circuit
evaluation per sample.

We can formulate this as another function that will be used in the scaling plot below.

This estimates the circuit evaluations in variational training as:

The estimate is a bit higher because it does not account for some optimizations
that PennyLane performs under the hood.

It is important to note that while they are trained in a similar manner,
the number of variational circuit evaluations differs from the number of
neural network model evaluations in classical machine learning, which would be given by:

In each step of neural network training, and due to the clever implementations of automatic differentiation,
the backpropagation algorithm can compute a
gradient for all parameters in (more-or-less) a single run.
For all we know at this stage, the no-cloning principle prevents variational circuits from using these tricks,
which leads to `n_training` in `circuit_evals_variational` depending on the number of parameters, but not in
`model_evals_nn`.

For the same example as used here, a neural network would therefore
have far fewer model evaluations than both variational and kernel-based training:

## Which method scales best?

This is how the three methods compare:

This is the plot we saw at the beginning.
With current hardware-compatible training methods, whether kernel-based training
requires more or fewer quantum circuit evaluations
than variational training depends on how many parameters the latter needs.
If variational circuits turn out to be as parameter-hungry as neural networks,
kernel-based training will outperform them for common machine learning tasks. However,
if variational learning only turns out to require few parameters (or if more efficient training methods are found),
variational circuits could in principle match the linear scaling of neural networks trained with backpropagation.

The practical take-away from this demo is that unless your variational circuit has significantly fewer
parameters than training data, kernel methods could be a much faster alternative!

Finally, it is important to note that fault-tolerant quantum computers may change the picture
for both quantum and classical machine learning.
As mentioned in `Schuld (2021) <https://arxiv.org/abs/2101.11020>`\_\_,
early results from the quantum machine learning literature show that
larger quantum computers will most likely enable us to reduce
the quadratic scaling of kernel methods to linear scaling, which may make classical as well as quantum kernel methods a
strong alternative to neural networks for big data processing one day.
