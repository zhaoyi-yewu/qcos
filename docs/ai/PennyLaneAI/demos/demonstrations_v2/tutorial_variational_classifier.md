<!-- 由 demo2md.py 从 tutorial_variational_classifier/demo.py 转换 -->

Variational classifier

In this tutorial, we show how to use PennyLane to implement variational
quantum classifiers - quantum circuits that can be trained from labelled
data to classify new data samples. The two examples used are inspired by two of the first papers that
proposed variational circuits as supervised machine learning models:
`Farhi and Neven (2018) <https://arxiv.org/abs/1802.06002>`\_\_ as well as
`Schuld et al. (2018) <https://arxiv.org/abs/1804.00633>`\_\_.

More precisely, the first example shows that a variational circuit can be optimized to
emulate the parity function

```
f: x \in \{0,1\}^{\otimes n} \rightarrow y =
\begin{cases} 1 \text{  if uneven number of 1's in } x \\ 0
\text{ else}. \end{cases}
```

It demonstrates how to encode binary inputs into
the initial state of the variational circuit, which is simply a
computational basis state (*basis encoding*).

The second example shows how to encode real vectors as amplitude vectors into quantum states (*amplitude
encoding*) and how to train a variational circuit to recognize the first two classes of
flowers in the Iris dataset.

## 1. Fitting the parity function

Imports

```

We start by importing PennyLane, the PennyLane-provided version of NumPy,
and an optimizer.

Quantum and classical nodes
```

We then create a quantum device that will run our circuits.

Variational classifiers usually define a “layer” or “block”, which is an
elementary circuit architecture that gets repeated to build the
full variational circuit.

Our circuit layer will use four qubits, or wires, and consists of an arbitrary
rotation on every qubit, as well as a ring of CNOTs that entangles each qubit
with its neighbour. Borrowing from machine learning, we call the parameters
of the layer `weights`.

We also need a way to encode data inputs $x$ into the circuit, so
that the measured output depends on the inputs. In this first example,
the inputs are bitstrings, which we encode into the state of the qubits.
The quantum state $\\psi$ after
state preparation is a computational basis state that has 1s where
$x$ has 1s, for example

The :class:`~pennylane.BasisState` function provided by PennyLane is made to do just
this. It expects `x` to be a list of zeros and ones, i.e. `[0,1,0,1]`.

Now we define the variational quantum circuit as this state preparation routine, followed
by a repetition of the layer structure.

If we want to add a “classical” bias parameter, the variational quantum
classifier also needs some post-processing. We define the full model
as a sum of the output of the quantum circuit, plus the trainable bias.

Cost

```

In supervised learning, the cost function is usually the sum of a loss
function and a regularizer. We restrict ourselves to the standard square loss that
measures the distance between target labels and model predictions.

To monitor how many inputs the current classifier predicted correctly,
we also define the accuracy, or the proportion of predictions that agree with  
a set of target labels.

For learning tasks, the cost depends on the data - here the features and
labels considered in the iteration of the optimization routine.

Optimization
```

Let’s now load and preprocess some data.

```
The parity dataset's :html:`<a href="https://raw.githubusercontent.com/XanaduAI/qml/master/_static/demonstration_assets/variational_classifier/data/parity_train.txt"
download=parity.txt target="_blank">train</a>` and 
:html:`<a href="https://raw.githubusercontent.com/XanaduAI/qml/master/_static/demonstration_assets/variational_classifier/data/parity_test.txt"
download=parity.txt target="_blank">test</a>` sets can be downloaded and
```

We initialize the variables randomly (but fix a seed for
reproducibility). Remember that one of the variables is used as a bias,
while the rest is fed into the gates of the variational circuit.

Next we create an optimizer instance and choose a batch size…

…and run the optimizer to train our model. We track the accuracy - the share of
correctly classified data samples. For this we compute the outputs of the
variational classifier and turn them into predictions in
${-1,1}$ by taking the sign of the output.

As we can see, the variational classifier learned to classify all bit strings from the training set
correctly.

But unlike optimization, in machine learning the goal is to generalize from limited
data to *unseen* examples. Even if the variational quantum circuit
was perfectly optimized with respect to the cost, it might not generalize, a phenomenon
known as *overfitting*.
The art of (quantum) machine learning is to create models and learning procedures
that tend to find "good" minima, or those that lead to models which generalize well.

With this in mind, let's look at a test set of examples we have not used during training:

The quantum circuit has also learnt to predict all unseen examples perfectly well!
This is actually remarkable, since the encoding strategy creates quantum states
from the data that have zero overlap -- and hence the states created from the test
set have no overlap with the states created from the training set. There are
many functional relations the variational circuit could learn from this kind
of representation, but the classifier chooses to label bit strings according
to our ground truth, the parity function.

Let's look at the second example, in which we use another encoding strategy.

## 2. Iris classification

We now move on to classifying data points from the Iris dataset, which are no longer
simple bitstrings but represented as real-valued vectors. The vectors are 2-dimensional,
but we will add some "latent dimensions" and therefore encode inputs into 2 qubits.

Quantum and classical nodes

```

State preparation is not as simple as when we represent a bitstring with
a basis state. Every input x has to be translated into a set of angles
which can get fed into a small routine for state preparation. To
simplify things a bit, we will work with data from the positive
subspace, so that we can ignore signs (which would require another
cascade of rotations around the Z-axis).

The circuit is coded according to the scheme in `Möttönen, et al.
(2004) <https://arxiv.org/abs/quant-ph/0407010>`__, or—as presented
for positive vectors only—in `Schuld and Petruccione
(2018) <https://link.springer.com/book/10.1007/978-3-319-96424-9>`__. We
also decomposed controlled Y-axis rotations into more basic
gates, following `Nielsen and Chuang
(2010) <http://www.michaelnielsen.org/qcqi/>`__.

Let’s test if this routine actually works.

The method computed the correct angles to prepare the desired state!


	The ``default.qubit`` simulator provides a shortcut to
	``state_preparation`` with the command
	``qp.StatePrep(x, wires=[0, 1])``. On state simulators, this just 
	replaces the quantum state with our (normalized) input. On hardware, the operation implements 
	more sophisticated versions of the routine used above.

Data
~~~~

We load the Iris data set. There is a bit of preprocessing to do in
order to encode the inputs into the amplitudes of a quantum state. We will augment the
data points by two so-called "latent dimensions", making the size of the padded data point
match the size of the state vector in the quantum device. We then need
to normalize the data points, and finally, we translate the inputs x to rotation
angles using the ``get_angles`` function we defined above.

Data preprocessing should always be done with the problem in mind; for example, if we do not 
add any latent dimensions, normalization erases any information on the length of the vectors and 
classes separated by this feature will not be distinguishable.


    The Iris dataset can be downloaded
    :html:`<a href="https://raw.githubusercontent.com/XanaduAI/qml/master/_static/demonstration_assets/variational_classifier/data/iris_classes1and2_scaled.txt"
    download=parity.txt target="_blank">here</a>` and should be placed


These angles are our new features, which is why we have renamed X to
“features” above. Let’s plot the stages of preprocessing and play around
with the dimensions (dim1, dim2). Some of them still separate the
classes well, while others are less informative.

This time we want to generalize from the data samples. This means that we want
to train our model on one set of data and test its performance on a second set
of data that has not been used in training. To monitor the
generalization performance, the data is split into training and
validation set.

Optimization
~~~~~~~~~~~~

First we initialize the variables.

Again we minimize the cost, using the imported optimizer.

We can plot the continuous output of the variational classifier for the
first two dimensions of the Iris data set.

We find that the variational classifier learnt a separating line between the datapoints of
the two different classes, which allows it to classify even the unseen validation data with
perfect accuracy.
```
