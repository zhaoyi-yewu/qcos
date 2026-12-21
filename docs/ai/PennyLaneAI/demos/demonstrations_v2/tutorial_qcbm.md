<!-- 由 demo2md.py 从 tutorial_qcbm/demo.py 转换 -->

Armed with these ingredients, we can write code for the QCBM and the loss function.
We first define the `MMD` class for computing the squared MMD loss with radial basis
function kernel. Upon initialization, it calculates the kernel function.

Defining classes helps in caching the kernel instead of calculating it every time to find the
expectation value. Next up, the `QCBM` holds the definition for the quantum circuit born machine
and the objective function to minimize.

## Learning the Bars and Stripes data distribution

We train the QCBM on the Bars and stripes dataset. The dataset has binary black and white images of
size $n \\times n$ pixels. We consider $n=3$ for this tutorial, which will give 14 valid
configurations. The dataset is represented by flattened bitstrings. The quantum circuit will use 9
qubits in total.

The dataset has 9 features per data point. A visualization of one data point is shown below. Each
data point represents a flattened bitstring.

We can plot the full dataset of $3 \\times 3$ images.

Next we compute the integers represented by the valid configurations. We will use them later
to evaluate the performance of the QCBM.

Using the dataset, we can compute the target probability distribution $\\pi(x)$ which is visualized below.

One can observe that it is a uniform distribution and only the probabilities of the valid configurations are
non-zero while rest are zero. Next we define a parameterized quantum circuit to train. This quantum circuit
will act as a generative model, thus, realize a Born machine.

Using the `MMD` and `QCBM` classes defined earlier, we create their respective objects. Using Optax, we
define the Adam optimizer.

We can also verify that the summation in the first line of $\\mathcal{L}$ is equal to the
expectation values in the second line.

Training

```

We define the ``update_step`` method which

- computes the squared MMD loss and gradients.

- apply the update step of our optimizer.

- updates the parameter values.

- calculates the KL divergence.

The KL divergence [^Kull] is a measure of how far the predicted distribution $p_\boldsymbol{\theta}(x)$
is from the target distribution $\pi(x).$

Visualizing the training results, we get the following plot.

Comparing the target probability distribution with the QCBM predictions, we can see that the
predictions results in a good approximation.

Testing
~~~~~~~

To visualize the performance of the model, we generate samples and compute
$\chi \equiv$ P($x$ is a bar or stripe) which is a measure of
generation quality.

Few of the samples are plotted below. The ones with a red border represents
invalid images.

The model is able to learn the target distribution due to a circuit with larger layers. Also,
[^Liu] has argued that training a QCBM with deeper circuits does not suffer from the
vanishing gradients problem.

In contrast to the Bars and Stripes dataset, the Gaussian mixture distribution exhibits
a smooth and non-zero probability for every basis state. Similar to the previous experiment,
we will create an ansatz and measure probabilities.

With the quantum circuit defined, we are ready to optimize the squared MMD loss function
which follows a code similar to the Bars and Stripes case.

Finally, we plot the histogram with the probabilities obtained from QCBM and compare
it with the actual probability distribution.

The histogram (green bars) aligns remarkably well with the exact probability distribution (blue
dashed curve).

## References


   Liu, Jin-Guo, and Lei Wang. “Differentiable learning of quantum circuit born machines.” Physical
   Review A 98.6 (2018): 062324.


   Benedetti, Marcello, et al. “A generative modeling approach for benchmarking and training shallow


   Du, Yuxuan, et al. "Expressive power of parametrized quantum circuits." Physical Review Research
   2.3 (2020): 033125.


   Ackley, David H., Geoffrey E. Hinton, and Terrence J. Sejnowski. "A learning algorithm for
   Boltzmann machines." Cognitive science 9.1 (1985): 147-169.


   Gretton, Arthur, et al. "A kernel method for the two-sample-problem." Advances in neural


   Kullback, Solomon, and Richard A. Leibler. "On information and sufficiency." The annals

```
