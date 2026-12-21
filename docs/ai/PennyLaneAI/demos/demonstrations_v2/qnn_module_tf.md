<!-- 由 demo2md.py 从 qnn_module_tf/demo.py 转换 -->

Turning quantum nodes into Keras Layers

```
This demo is only compatible with PennyLane version 0.40 or below.
Tensorflow should also be version 2.15 for this demo to run. The package scikit-learn is

For usage with a later version of PennyLane, please consider using
[PyTorch](demos/tutorial_qnn_module_torch) or [JAX](demos/tutorial_How_to_optimize_QML_model_using_JAX_and_Optax).
```

Creating neural networks in `Keras <https://keras.io/>`\_\_ is easy. Models are constructed from
elementary *layers* and can be trained using a high-level API. For example, the following code
defines a two-layer network that could be used for binary classification:

The model can then be trained using `model.fit() <https://www.tensorflow.org/api_docs/python/tf/keras/Model#fit>`\_\_.

**What if we want to add a quantum layer to our model?** This is possible in PennyLane:
[QNodes](../glossary/hybrid_computation) can be converted into Keras layers and combined
with the wide range of built-in classical
`layers <https://www.tensorflow.org/api_docs/python/tf/keras/layers>`\_\_ to create truly hybrid
models. This tutorial will guide you through a simple example to show you how it's done!

```
A similar demo explaining how to
[turn quantum nodes into Torch layers](demos/tutorial_qnn_module_torch)
```

## Fixing the dataset and problem

Let us begin by choosing a simple dataset and problem to allow us to focus on how the hybrid
model is constructed. Our objective is to classify points generated from scikit-learn's
binary-class
`make_moons() <https://scikit-learn.org/stable/modules/generated/sklearn.datasets.make_moons.html>`\_\_ dataset:

![](/_static/demonstration_assets/qnn_module/sphx_glr_qnn_module_tf_001.png)

## Interfacing with Keras

With the QNode defined, we are ready to interface with Keras. This is achieved using the
:class:`~pennylane.qnn.KerasLayer` class of the :mod:`~pennylane.qnn` module, which converts the
QNode to the elementary building block of Keras: a *layer*. We shall see in the following how the
resultant layer can be combined with other well-known neural network layers to form a hybrid
model.

We must first define the `weight_shapes` dictionary. Recall that all of
the arguments of the QNode (except the one named `inputs`) are treated as trainable
weights. For the QNode to be successfully converted to a layer in Keras, we need to provide the
details of the shape of each trainable weight for them to be initialized. The `weight_shapes`
dictionary maps from the argument names of the QNode to corresponding shapes:

In our example, the `weights` argument of the QNode is trainable and has shape given by
`(n_layers, n_qubits)`, which is passed to
:func:`~pennylane.templates.layers.BasicEntanglerLayers`.

Now that `weight_shapes` is defined, it is easy to then convert the QNode:

With this done, the QNode can now be treated just like any other Keras layer and we can proceed
using the familiar Keras workflow.

## Creating a hybrid model

Let's create a basic three-layered hybrid model consisting of:

1. a 2-neuron fully connected classical layer
1. our 2-qubit QNode converted into a layer
1. another 2-neuron fully connected classical layer
1. a softmax activation to convert to a probability vector

A diagram of the model can be seen in the figure below.

![](/_static/demonstration_assets/qnn_module/qnn_keras.png)

We can construct the model using the
`Sequential <https://www.tensorflow.org/api_docs/python/tf/keras/Sequential>`\_\_ API:

## Training the model

We can now train our hybrid model on the classification dataset using the usual Keras
approach. We'll use the
standard `SGD <https://www.tensorflow.org/api_docs/python/tf/keras/optimizers/SGD>`\_\_ optimizer
and the mean absolute error loss function:

Note that there are more advanced combinations of optimizer and loss function, but here we are
focusing on the basics.

The model is now ready to be trained!

Epoch 1/6
30/30 - 4s - loss: 0.4153 - accuracy: 0.7333 - val_loss: 0.3183 - val_accuracy: 0.7800 - 4s/epoch - 123ms/step
Epoch 2/6
30/30 - 4s - loss: 0.2927 - accuracy: 0.8000 - val_loss: 0.2475 - val_accuracy: 0.8400 - 4s/epoch - 130ms/step
Epoch 3/6
30/30 - 4s - loss: 0.2272 - accuracy: 0.8333 - val_loss: 0.2111 - val_accuracy: 0.8200 - 4s/epoch - 119ms/step
Epoch 4/6
30/30 - 4s - loss: 0.1963 - accuracy: 0.8667 - val_loss: 0.1917 - val_accuracy: 0.8600 - 4s/epoch - 118ms/step
Epoch 5/6
30/30 - 4s - loss: 0.1772 - accuracy: 0.8667 - val_loss: 0.1828 - val_accuracy: 0.8600 - 4s/epoch - 117ms/step
Epoch 6/6
30/30 - 4s - loss: 0.1603 - accuracy: 0.8733 - val_loss: 0.2006 - val_accuracy: 0.8200 - 4s/epoch - 117ms/step

How did we do? The model looks to have successfully trained and the accuracy on both the
training and validation datasets is reasonably high. In practice, we would aim to push the
accuracy higher by thinking carefully about the model design and the choice of hyperparameters
such as the learning rate.

## Creating non-sequential models

The model we created above was composed of a sequence of classical and quantum layers. This
type of model is very common and is suitable in a lot of situations. However, in some cases we
may want a greater degree of control over how the model is constructed, for example when we
have multiple inputs and outputs or when we want to distribute the output of one layer into
multiple subsequent layers.

Suppose we want to make a hybrid model consisting of:

1. a 4-neuron fully connected classical layer

1. a 2-qubit quantum layer connected to the first two neurons of the previous classical layer

1. a 2-qubit quantum layer connected to the second two neurons of the previous classical layer

1. a 2-neuron fully connected classical layer which takes a 4-dimensional input from the

1. a softmax activation to convert to a probability vector

A diagram of the model can be seen in the figure below.

![](/_static/demonstration_assets/qnn_module/qnn2_keras.png)

This model can also be constructed using the `Functional API <https://keras.io/guides/functional_api/>`\_\_:

re-define the layers

As a final step, let's train the model to check if it's working:

Epoch 1/6
30/30 - 7s - loss: 0.3682 - accuracy: 0.7467 - val_loss: 0.2550 - val_accuracy: 0.8000 - 7s/epoch - 229ms/step
Epoch 2/6
30/30 - 7s - loss: 0.2428 - accuracy: 0.8067 - val_loss: 0.2105 - val_accuracy: 0.8400 - 7s/epoch - 224ms/step
Epoch 3/6
30/30 - 7s - loss: 0.2001 - accuracy: 0.8333 - val_loss: 0.1901 - val_accuracy: 0.8200 - 7s/epoch - 220ms/step
Epoch 4/6
30/30 - 7s - loss: 0.1816 - accuracy: 0.8600 - val_loss: 0.1776 - val_accuracy: 0.8200 - 7s/epoch - 224ms/step
Epoch 5/6
30/30 - 7s - loss: 0.1661 - accuracy: 0.8667 - val_loss: 0.1711 - val_accuracy: 0.8600 - 7s/epoch - 224ms/step
Epoch 6/6
30/30 - 7s - loss: 0.1520 - accuracy: 0.8600 - val_loss: 0.1807 - val_accuracy: 0.8200 - 7s/epoch - 221ms/step

Great! We've mastered the basics of constructing hybrid classical-quantum models using
PennyLane and Keras. Can you think of any interesting hybrid models to construct? How do they
perform on realistic datasets?
