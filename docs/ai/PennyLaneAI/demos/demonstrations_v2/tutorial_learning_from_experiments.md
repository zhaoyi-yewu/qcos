<!-- 由 demo2md.py 从 tutorial_learning_from_experiments/demo.py 转换 -->

Quantum advantage in learning from experiments

This demo is based on the article `Quantum advantage in learning from experiments <https://arxiv.org/abs/2112.00778>`\_\_ `[1] <#ref1>`\_\_ by
Hsin-Yuan Huang and co-authors. The article investigates the following
question:

*How useful is access to quantum memory for quantum machine learning?*

They show that access to quantum memory can make a big difference, and
prove that there exist learning problems for which algorithms with
quantum memory require *exponentially less resources* than those
without. We look at one learning task studied in `[1] <#ref1>`\_\_ for
which this is the case.

## The learning task

The learning task we focus on involves deciding if a unitary is
time-reversal symmetric (we’ll call them T-symmetric) or not.
Mathematically, time-reversal symmetry in quantum mechanics involves
reversing the sense of $i$ so that $i \\rightarrow -i.$
Hence, a unitary $U$ is T-symmetric if

Now for the learning task. Let’s say we have a bunch of quantum circuits
$U_1, \\cdots, U_n,$ some of which are T-symmetric and some not,
but we are not told which ones are which.

![](../_static/demonstration_assets/learning_from_experiments/fig1b.png)

## Experiments with and without a quantum memory

![](../_static/demonstration_assets/learning_from_experiments/experiments.png)

First, we will try to solve the task with a conventional experiment. Our
strategy will be as follows:

- For each $U_i,$ we prepare `n_shots` copies of the state
  $U_i\\vert0\\rangle$ and measure each state to generate

- Use an unsupervised classical machine learning algorithm (kernel
  PCA), to try and separate the data into two clusters corresponding to
  T-symmetric unitaries vs. the rest.

If we succeed in clustering the data then we have successfully managed
to discriminate the two classes!

To generate the measurement data, we will measure the states
$U_i\\vert0\\rangle$ in the $y$ basis. The local expectation
values take the form

where $\\sigma_y^{(i)}$ acts on the $i^{\\text{th}}$ qubit.

Using the fact that $\\sigma_y^*=-\\sigma_y$ and the property
$U^*=U$ for T-symmetric unitaries, one finds

Since $E_i$ is a real number, the only solution to this is
$E_i=0,$ which implies that all local expectations values are 0
for this class.

For general unitaries it is not the case that $E_i=0,$ and so it
seems as though this will allow us to discriminate the two classes of
circuits easily. However, for general random unitaries the local
expectation values approach zero exponentially with the number of
qubits: from finite measurement data it can still be very hard to see
any difference! In fact, in the article `exponential separations between learning with and without quantum memory <https://arxiv.org/abs/2111.05881>`\_\_ `[2] <#ref2>`\_\_ it is
proven that using conventional experiments, any successful algorithm
*must* use the unitaries an exponential number of times.

let’s check if that worked:

the measurement outcomes for the first 3 shots

Now we can generate some data. The first 30 circuits in the data set are
T-symmetric and the second 30 circuits are not. Since we are in an
unsupervised setting, the algorithm will not know this information.

Before feeding the data to a clustering algorithm, we will process it a
little. For each circuit, we calculate the mean and the variance of each
output bit and store this in a vector of size `2*qubits`. These
vectors make up our classical data set.

Now we use scikit-learn’s `kernel PCA <https://en.wikipedia.org/wiki/Kernel_principal_component_analysis>`\_\_
package to try and cluster the data. This performs principal component
analysis in a high dimensional feature space defined by a kernel (below
we use the radial basis function kernel).

Let’s plot the result. Here we look at the first two principal
components.

Looks like the algorithm failed to cluster the data. We can try to get a
separation by increasing the number of shots. Let’s increase the number
of shots by 100 and see what happens.

Now we have a separation, however we required a lot of shots from the
quantum circuit. As we increase the number of qubits, the number of
shots we need will scale exponentially (as shown in `[2] <#ref2>`\_\_),
and so conventional strategies cannot learn to separate the data
efficiently.

![](../_static/demonstration_assets/learning_from_experiments/fig3b.png)

Now we generate some raw measurement data, and calculate the mean and
variance of each qubit as before. Our data vectors are now twice as long
since we have twice the number of qubits.

Let’s throw that into Kernel PCA again and plot the result.

Kernel PCA has perfectly separated the two classes! In fact, all the
T-symmetric unitaries have been mapped to the same point. This is
because the circuit is actually equivalent to performing
$U^TU\\otimes \\mathbb{I}\\vert 0 \\rangle,$ which for T-symmetric
unitaries is just the identity operation.

To see this, note that the Hadamard and CNOT gates before
$U_i\\otimes U_i$ map the $\\vert0\\rangle$ state to the
maximally entanged state
$\\vert \\Phi^+\\rangle = \\frac{1}{\\sqrt{2}}(\\vert 00...0\\rangle+ \\vert11...1\\rangle,$
and the gates after $U_i\\otimes U_i$ are just the inverse
transformation. The probability that all measurement outcomes give the
result $+1$ is therefore.

A well known fact about the maximally entanged state is that
$U\\otimes \\mathbb{I}\\vert\\Phi^+\\rangle= \\mathbb{I}\\otimes U^T\\vert\\Phi^+\\rangle.$
The probability is therefore

For T-symmetric unitaries $U_i^T=U_i^\\dagger,$ so this probability
is equal to one: the $11\\cdots 1$ outcome is always obtained.

If we look at the raw measurement data for the T-symmetric unitaries:

We see that indeed this is the only measurement outcome.

To make things a bit more interesting, let’s add some noise to the
circuit. We will define a function `noise_layer(epsilon)` that adds
some random single qubit rotations, where the maximum rotation angle is
`epsilon`.

We redefine our `enhanced_circuit()` function with a noise layer
applied after the unitaries

Now we generate the data and feed it to kernel PCA again.

Nice! Even in the presence of noise we still have a clean separation of
the two classes. This shows that using entanglement can make a big
difference to learning.
