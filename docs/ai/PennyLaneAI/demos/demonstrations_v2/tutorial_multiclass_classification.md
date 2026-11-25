<!-- 由 demo2md.py 从 tutorial_multiclass_classification/demo.py 转换 -->

Multiclass margin classifier

*Author: Safwan Hossein — Posted: 09 April 2020. Last updated: 28 January 2021.*

In this tutorial, we show how to use the PyTorch interface for PennyLane
to implement a multiclass variational classifier. We consider the iris database
from UCI, which has 4 features and 3 classes. We use multiple one-vs-all
classifiers with a margin loss (see `Multiclass Linear SVM <http://cs231n.github.io/linear-classify/>`__) to classify data. Each classifier is implemented
on an individual variational circuit, whose architecture is inspired by
`Farhi and Neven (2018) <https://arxiv.org/abs/1802.06002>`__ as well as
`Schuld et al. (2018) <https://arxiv.org/abs/1804.00633>`\_\_.

|

![](../_static/demonstration_assets/multiclass_classification/margin_2.png)

|

Initial Setup

```

We import PennyLane, the PennyLane-provided version of NumPy,
relevant torch modules, and define the constants that will
be used in this tutorial.

Our feature size is 4, and we will use amplitude embedding.
This means that each possible amplitude (in the computational basis) will
correspond to a single feature. With 2 qubits (wires), there are
4 possible states, and as such, we can encode a feature vector
of size 4.

Quantum Circuit
```

We first create the layer that will be repeated in our variational quantum
circuits. It consists of rotation gates for each qubit, followed by
entangling/CNOT gates

We now define the quantum nodes that will be used. As we are implementing our
multiclass classifier as multiple one-vs-all classifiers, we will use 3 QNodes,
each representing one such classifier. That is, `circuit1` classifies if a
sample belongs to class 1 or not, and so on. The circuit architecture for all
nodes are the same. We use the PyTorch interface for the QNodes.
Data is embedded in each circuit using amplitude embedding.

The variational quantum circuit is parametrized by the weights. We use a
classical bias term that is applied after processing the quantum circuit's
output. Both variational circuit weights and classical bias term are optimized.

Loss Function

```

Implementing multiclass classifiers as a number of one-vs-all classifiers
generally evokes using the margin loss. The output of the $i$ th classifier, $c_i$
on input $x$ is interpreted as a score, $s_i$ between [-1,1].
More concretely, we have:


The multiclass margin loss attempts to ensure that the score for the correct
class is higher than that of incorrect classes by some margin. For a sample $(x,y)$
where $y$ denotes the class label, we can analytically express the mutliclass
loss on this sample as:


where $\Delta$ denotes the margin. The margin parameter is chosen as a hyperparameter.
For more information, see `Multiclass Linear SVM <http://cs231n.github.io/linear-classify/>`__.

Classification Function
```

Next, we use the learned models to classify our samples. For a given sample,
compute the score given to it by classifier $i,$ which quantifies how likely it is that
this sample belongs to class $i.$ For each sample, return the class with the highest score.

Data Loading and Processing

```

Now we load in the iris dataset and normalize the features so that the sum of the feature
elements squared is 1 ($\ell_2$ norm is 1).

Training Procedure
~~~~~~~~~~~~~~~~~~

In the training procedure, we begin by first initializing randomly the parameters
we wish to learn (variational circuit weights and classical bias). As these are
the variables we wish to optimize, we set the ``requires_grad`` flag to ``True``. We use
minibatch training—the average loss for a batch of samples is computed, and the
optimization step is based on this. Total training time with the default parameters
is roughly 15 minutes.
```
