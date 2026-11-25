<!-- 由 demo2md.py 从 tutorial_kernels_module/demo.py 转换 -->

## A toy problem

In this demo, we will treat a toy problem that showcases the
inner workings of classification with quantum embedding kernels,
training variational embedding kernels and the available functionalities
to do both in PennyLane. We of course need to start with some imports:

And we proceed right away to create a dataset to work with, the
`DoubleCake` dataset. Firstly, we define two functions to enable us to
generate the data.
The details of these functions are not essential for understanding the demo,
so don't mind them if they are confusing.

Next, we define a function to help plot the `DoubleCake` data:

Let's now have a look at our dataset. In our example, we will work with
3 sectors:

## Defining a Quantum Embedding Kernel

PennyLane's [kernels module](pennylane:code/qp_kernels)
allows for a particularly simple
implementation of Quantum Embedding Kernels. The first ingredient we
need for this is an *ansatz*, which we will construct by repeating a
layer as building block. Let's start by defining this layer:

To construct the ansatz, this layer is repeated multiple times, reusing
the datapoint `x` but feeding different variational
parameters `params` into each of them.
Together, the datapoint and the variational parameters fully determine
the embedding ansatz $U(\\boldsymbol{x}).$
In order to construct the full kernel circuit, we also require its adjoint
$U(\\boldsymbol{x})^\\dagger,$ which we can obtain via \`\`qp.adjoint`.`

Together with the ansatz we only need a device to run the quantum circuit on.
For the purpose of this tutorial we will use PennyLane's `default.qubit`
device with 5 wires in analytic mode.

Let us now define the quantum circuit that realizes the kernel. We will compute
the overlap of the quantum states by first applying the embedding of the first
datapoint and then the adjoint of the embedding of the second datapoint. We
finally extract the probabilities of observing each basis state.

The kernel function itself is now obtained by looking at the probability
of observing the all-zero state at the end of the kernel circuit – because
of the ordering in `qp.probs`, this is the first entry:

Before focusing on the kernel values we have to provide values for the
variational parameters. At this point we fix the number of layers in the
ansatz circuit to $6.$

Now we can have a look at the kernel value between the first and the
second datapoint:

The mutual kernel values between all elements of the dataset form the
*kernel matrix*. We can inspect it via the `qp.kernels.square_kernel_matrix`
method, which makes use of symmetry of the kernel,
$k(\\boldsymbol{x}\_i,\\boldsymbol{x}\_j) = k(\\boldsymbol{x}\_j, \\boldsymbol{x}\_i).$
In addition, the option `assume_normalized_kernel=True` ensures that we do not
calculate the entries between the same datapoints, as we know them to be 1
for our noiseless simulation. Overall this means that we compute
$\\frac{1}{2}(N^2-N)$ kernel values for $N$ datapoints.
To include the variational parameters, we construct a `lambda` function that
fixes them to the values we sampled above.

## Using the Quantum Embedding Kernel for predictions

The quantum kernel alone can not be used to make predictions on a
dataset, because it is essentially just a tool to measure the similarity
between two datapoints. To perform an actual prediction we will make use
of scikit-learn's Support Vector Classifier (SVC).

To construct the SVM, we need to supply `sklearn.svm.SVC` with a function
that takes two sets of datapoints and returns the associated kernel matrix.
We can make use of the function `qp.kernels.kernel_matrix` that provides
this functionality. It expects the kernel to not have additional parameters
besides the datapoints, which is why we again supply the variational
parameters via the `lambda` function from above.
Once we have this, we can let scikit-learn adjust the SVM from our Quantum
Embedding Kernel.

To see how well our classifier performs we will measure which percentage
of the dataset it classifies correctly.

We are also interested in seeing what the decision boundaries in this
classification look like. This could help us spot overfitting issues
visually in more complex data sets. To this end we will introduce a
second helper method.

With that done, let's have a look at the decision boundaries for our
initial classifier:

We see the outer points in the dataset can be correctly classified, but
we still struggle with the inner circle. But remember we have a circuit
with many free parameters! It is reasonable to believe we can give
values to those variational parameters which improve the overall accuracy
of our SVC.

## Training the Quantum Embedding Kernel

To be able to train the Quantum Embedding Kernel we need some measure of
how well it fits the dataset in question. Performing an exhaustive
search in parameter space is not a good solution because it is very
resource intensive, and since the accuracy is a discrete quantity we
would not be able to detect small improvements.

We can, however, resort to a more specialized measure, the
*kernel-target alignment* [^Alignment]. The kernel-target alignment compares the
similarity predicted by the quantum kernel to the actual labels of the
training data. It is based on *kernel alignment*, a similarity measure
between two kernels with given kernel matrices $K_1$ and
$K_2:$

$$
\\operatorname{KA}(K_1, K_2) = \\frac{\\operatorname{Tr}(K_1 K_2)}{\\sqrt{\\operatorname{Tr}(K_1^2)\\operatorname{Tr}(K_2^2)}}.
$$

The training data enters the picture by defining an *ideal* kernel
function that expresses the original labelling in the vector
$\\boldsymbol{y}$ by assigning to two datapoints the product
of the corresponding labels:

$$
k\_{\\boldsymbol{y}}(\\boldsymbol{x}\_i, \\boldsymbol{x}\_j) = y_i y_j.
$$

The assigned kernel is thus $+1$ if both datapoints lie in the
same class and $-1$ otherwise and its kernel matrix is simply
given by the outer product $\\boldsymbol{y}\\boldsymbol{y}^T.$
The kernel-target alignment is then defined as the kernel alignment
of the kernel matrix $K$ generated by the
quantum kernel and $\\boldsymbol{y}\\boldsymbol{y}^T:$

$$
\\operatorname{KTA}\_{\\boldsymbol{y}}(K)
= \\frac{\\operatorname{Tr}(K \\boldsymbol{y}\\boldsymbol{y}^T)}{\\sqrt{\\operatorname{Tr}(K^2)\\operatorname{Tr}((\\boldsymbol{y}\\boldsymbol{y}^T)^2)}}
= \\frac{\\boldsymbol{y}^T K \\boldsymbol{y}}{\\sqrt{\\operatorname{Tr}(K^2)} N}
$$

where $N$ is the number of elements in $\\boldsymbol{y},$
that is the number of datapoints in the dataset.

In summary, the kernel-target alignment effectively captures how well
the kernel you chose reproduces the actual similarities of the data. It
does have one drawback, however: having a high kernel-target alignment
is only a necessary but not a sufficient condition for a good
performance of the kernel [^Alignment]. This means having good alignment is
guaranteed for good performance, but optimal alignment will not always
bring optimal training accuracy with it.

Let's now come back to the actual implementation. PennyLane's
`kernels` module allows you to easily evaluate the kernel
target alignment:

Now let's code up an optimization loop and improve the kernel-target alignment!

We will make use of regular gradient descent optimization. To speed up
the optimization we will not use the entire training set to compute
$\\operatorname{KTA}$ but rather
sample smaller subsets of the data at each step, we choose $4$
datapoints at random. Remember that PennyLane's built-in optimizer works
to *minimize* the cost function that is given to it, which is why we
have to multiply the kernel target alignment by $-1$ to actually
*maximize* it in the process.

We want to assess the impact of training the parameters of the quantum
kernel. Thus, let's build a second support vector classifier with the
trained kernel:

First create a kernel with the trained parameter baked into it.

We expect to see an accuracy improvement vs. the SVM with random
parameters:

We have now achieved perfect classification! 🎆

Following on the results that SVM's have proven good generalisation
behavior, it will be interesting to inspect the decision boundaries of
our classifier:

Indeed, we see that now not only every data instance falls within the
correct class, but also that there are no strong artifacts that would make us
distrust the model. In this sense, our approach benefits from both: on
one hand it can adjust itself to the dataset, and on the other hand
is not expected to suffer from bad generalisation.

## References

```
Thomas Hubregtsen, David Wierichs, Elies Gil-Fuster, Peter-Jan H. S. Derks,
Paul K. Faehrmann, and Johannes Jakob Meyer.
"Training Quantum Embedding Kernels on Near-Term Quantum Computers."
`arXiv:2105.02276 <https://arxiv.org/abs/2105.02276>`__, 2021.


Wang, Tinghua, Dongyan Zhao, and Shengfeng Tian.
"An overview of kernel alignment and its applications."
`Artificial Intelligence Review 43.2: 179-192 <https://link.springer.com/article/10.1007/s10462-012-9369-4>`__, 2015.
```
