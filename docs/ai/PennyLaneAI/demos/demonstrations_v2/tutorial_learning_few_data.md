<!-- 由 demo2md.py 从 tutorial_learning_few_data/demo.py 转换 -->

Generalization in QML from few training data

In this tutorial, we dive into the generalization capabilities of quantum machine learning models.
For the example of a `Quantum Convolutional Neural Network (QCNN) <https://pennylane.ai/glossary/qcnn>`\_, we show how its generalization error behaves as a
function of the number of training samples. This demo is based on the paper
*"Generalization in quantum machine learning from few training data"*. by Caro et al. [^CaroGeneralization].

## What is generalization in (Q)ML?

When optimizing a machine learning model, be it classical or quantum, we aim to maximize its performance over the data
distribution of interest (e.g., images of cats and dogs). However, in practice, we are limited to a finite amount of
data, which is why it is necessary to reason about how our model performs on new, previously unseen data. The difference
between the model's performance on the true data distribution and the performance estimated from our training data is
called the *generalization error*, and it indicates how well the model has learned to generalize to unseen data.
Generalization can be seen as a manifestation of the bias-variance trade-off; models that
perfectly fit the training data admit a low bias at the cost of a higher variance, and hence typically perform poorly on unseen
test data. In the classical machine learning community, this trade-off has been extensively
studied and has led to optimization techniques that favour generalization, for example, by regularizing models via
their variance [^NamkoongVariance].
Below, we see a canonical example of this trade-off, with a model having low bias, but high variance
and therefore high generalization error. The low variance model, on the other hand, has a higher
bias but generalizes better.

![](/_static/demonstration_assets/learning_few_data/overfitting.png)

Let us now dive deeper into generalization properties of quantum machine learning (QML) models. We start by describing
the typical data processing pipeline of a QML model. A classical data input $x$ is first encoded in a quantum
state via a mapping $x \\mapsto \\rho(x).$ This encoded state is then processed through a quantum
channel $\\rho(x) \\mapsto \\mathcal{E}\_\\alpha(\\rho(x))$ with learnable parameters $\\alpha.$ Finally, a measurement is performed on the resulting state
to get the final prediction. Now, the goal is to minimize the expected loss over the data-generating distribution
$P$, indicating how well our model performs on new data. Mathematically, for a loss function $\\ell,$ the
expected loss, denoted by $R,$ is given by

where $x$ are the features, $y$ are the labels, and $P$ is their joint distribution.
In practice, as the joint distribution $P$ is generally unknown, this quantity has to be
estimated from a finite amount of data. Given a training set $S = {(x_i,,y_i)}\_{i=1}^N$
with $N$ samples, we estimate the performance of our QML model by calculating the
average loss over the training set

which is referred to as the training loss and is an unbiased estimate of $R(\\alpha).$ This is only a proxy
to the true quantity of interest $R(\\alpha),$ and their difference is called the generalization error

which is the quantity that we explore in this tutorial. Keeping in mind the bias-variance trade-off, one would expect
that more complex models, i.e. models with a larger number of parameters, achieve a lower error on the training data
but a higher generalization error. Having more training data, on the other hand, leads to a better approximation of the
true expected loss and hence a lower generalization error. This intuition is made precise in Ref. [^CaroGeneralization],
where it is shown that $\\mathrm{gen}(\\alpha)$ roughly scales as $\\mathcal{O}(\\sqrt{T / N}),$ where $T$
is the number of parametrized gates and $N$ is the number of training samples.

Generalization bounds for QML models

```
As hinted at earlier, we expect the generalization error to depend both on the richness of the model class, as well as
on the amount of training data available. As a first result, the authors of Ref. [^CaroGeneralization] found that for
a QML model with at most $T$ parametrized local quantum channels, the generalization error depends on $T$
and $N$ according to


We see that this scaling is in line with our intuition that the generalization error scales inversely with the number
of training samples and increases with the number of parametrized gates. However, as is the case for
`quantum convolutional neural networks (QCNNs) <https://pennylane.ai/glossary/qcnn>`_, it is possible to get a more fine-grained bound by including knowledge on the number of gates $M$ which have been reused (i.e. whose parameters are shared across wires). Naively, one could suspect that the generalization error scales as
$\tilde{\mathcal{O}}(\sqrt{MT/N})$ by directly applying the above result (and where
$\tilde{\mathcal{O}}$ includes logarithmic factors). However, the authors of Ref. [^CaroGeneralization] found
that such models actually adhere to the better scaling


With this, we see that for QCNNs to have a generalization error $\mathrm{gen}(\alpha)\leq\epsilon,$ we need a
training set of size $N \sim T \log MT / \epsilon^2.$ For the special case of QCNNs, we can explicitly connect
the number of samples needed for good generalization to the system size $n$ since these models
use $\mathcal{O}(\log(n))$ independently parametrized gates, each of which is used at most $n$ times [^CongQuantumCNN].
Putting the pieces together, we find that a training set of size


is sufficient for the generalization error to be bounded by $\mathrm{gen}(\alpha) \leq \epsilon.$
In the next part of this tutorial, we will illustrate this result by implementing a QCNN to classify different
digits in the classical ``digits`` dataset. Before that, we set up our QCNN.

To construct a convolutional and pooling layer in a quantum circuit, we will
follow the QCNN construction proposed in [^CongQuantumCNN]. The former layer
will extract local correlations, while the latter allows reducing the dimensionality
of the feature vector. In a quantum circuit, the convolutional layer, consisting of a kernel swept
along the entire image, is a two-qubit unitary that correlates neighbouring
qubits.  As for the pooling layer, we will use a conditioned single-qubit unitary that depends
on the measurement of a neighboring qubit. Finally, we use a *dense layer* that entangles all
qubits of the final state using an all-to-all unitary gate as shown in the figure below.

![](/_static/demonstration_assets/learning_few_data/qcnn-architecture.png)

    QCNN architecture. Taken from Ref. [^CongQuantumCNN].

## Breaking down the layers

The convolutional layer should have the weights of the two-qubit unitary as an input, which are
updated at every training step.  In PennyLane, we model this arbitrary two-qubit unitary
with a particular sequence of gates: two single-qubit  :class:`~.pennylane.U3` gates (parametrized by three
parameters, each), three Ising interactions between both qubits (each interaction is
parametrized by one parameter), and two additional :class:`~.pennylane.U3` gates on each of the two
qubits.

The pooling layer's inputs are the weights of the single-qubit conditional unitaries, which in
this case are :class:`~.pennylane.U3` gates. Then, we apply these conditional measurements to half of the
unmeasured wires, reducing our system size by a factor of 2.

We can construct a QCNN by combining both layers and using an arbitrary unitary to model
a dense layer. It will take a set of features — the image — as input, encode these features using
an embedding map, apply rounds of convolutional and pooling layers, and eventually output the
desired measurement statistics of the circuit.

In the problem we will address, we need to encode 64 features
in our quantum state. Thus, we require six qubits ($2^6 = 64$) to encode
each feature value in the amplitude of each computational basis state.

## Training the QCNN on the digits dataset
In this demo, we are going to classify the digits ``0`` and ``1`` from the classical ``digits`` dataset.
Each hand-written digit image is represented as an $8 \times 8$ array of pixels as shown below:

For convenience, we create a ``load_digits_data`` function that will make random training and
testing sets from the ``digits`` dataset from ``sklearn.dataset``:

To optimize the weights of our variational model, we define the cost and accuracy functions
to train and quantify the performance on the classification task of the previously described QCNN:

We are going to perform the classification for training sets with different values of $N.$ Therefore, we
define the classification procedure once and then perform it for different datasets.
Finally, we update the weights using the :class:`pennylane.AdamOptimizer` and use these updated weights to
calculate the cost and accuracy on the testing and training set:

There are some small intricacies for speeding up this code that are worth mentioning. We are using ``jax`` for our training


    Further, we use ``jax.vmap`` to vectorize the execution of the QCNN over all input states, as opposed to looping through the training and test set at every execution.

Finally, we plot the loss and accuracy for both the training and testing set
for all training epochs, and compare the test and train accuracy of the model:

aggregate dataframe

------------


The key takeaway of this work is that some quantum learning 
models can achieve high-fidelity predictions using a few training data points. 
We implemented a model known as the quantum convolutional neural network (QCNN) using PennyLane 
for a binary classification task. Using six qubits, we have trained the QCNN to distinguish 
between handwritten digits of $0$'s and $1's$. With $80$ samples, we have 
achieved a model with accuracy greater than $97\%$ in $100$ training epochs. 
Furthermore, we have compared the test and train accuracy of this model for a different number of 
training samples and found the scaling of the generalization error agrees with the theoretical 
bounds obtained in [^CaroGeneralization].


## References


    Matthias C. Caro, Hsin-Yuan Huang, M. Cerezo, Kunal Sharma, Andrew Sornborger, Lukasz Cincio, Patrick J. Coles.
    "Generalization in quantum machine learning from few training data"
    `arxiv:2111.05292 <https://arxiv.org/abs/2111.05292>`__, 2021.


    Ian Goodfellow, Yoshua Bengio and Aaron Courville.
    `"Deep Learning"2 <http://www.deeplearningbook.org>`__, 2016.


    Hongseok Namkoong and John C. Duchi.
    "Variance-based regularization with convex objectives."
    `Advances in Neural Information Processing Systems
    <https://proceedings.neurips.cc/paper/2017/file/5a142a55461d5fef016acfb927fee0bd-Paper.pdf>`__, 2017.


    Iris Cong, Soonwon Choi, Mikhail D. Lukin.
    "Quantum Convolutional Neural Networks"
    `arxiv:1810.03787 <https://arxiv.org/abs/1810.03787>`__, 2018.


    Alexander LeNail.
    "NN-SVG: Publication-Ready Neural Network Architecture Schematics"
    `Journal of Open Source Software <https://doi.org/10.21105/joss.00747>`__, 2019.
```
