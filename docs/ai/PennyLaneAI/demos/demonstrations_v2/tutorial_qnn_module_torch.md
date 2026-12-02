<!-- 由 demo2md.py 从 tutorial_qnn_module_torch/demo.py 转换 -->

**What if we want to add a quantum layer to our model?** This is possible in PennyLane:
[QNodes](../glossary/hybrid_computation) can be converted into `torch.nn` layers and
combined with the wide range of built-in classical
`layers <https://pytorch.org/docs/stable/nn.html>`\_\_ to create truly hybrid
models. This tutorial will guide you through a simple example to show you how it's done!

```
A similar demo explaining how to
[turn quantum nodes into Keras layers](demos/qnn_module_tf)
```

## Fixing the dataset and problem

Let us begin by choosing a simple dataset and problem to allow us to focus on how the hybrid
model is constructed. Our objective is to classify points generated from scikit-learn's
binary-class
`make_moons() <https://scikit-learn.org/stable/modules/generated/sklearn.datasets.make_moons.html>`\_\_ dataset:

## Defining a QNode

Our next step is to define the QNode that we want to interface with `torch.nn`. Any
combination of device, operations and measurements that is valid in PennyLane can be used to
compose the QNode. However, the QNode arguments must satisfy additional [conditions](code/api/pennylane.qnn.TorchLayer) including having an argument called `inputs`. All other
arguments must be arrays or tensors and are treated as trainable weights in the model. We fix a
two-qubit QNode using the
[default.qubit](code/api/pennylane.devices.default_qubit.DefaultQubit) simulator and
operations from the [templates](introduction/templates) module.

## Interfacing with Torch

With the QNode defined, we are ready to interface with `torch.nn`. This is achieved using the
:class:`~pennylane.qnn.TorchLayer` class of the :mod:`~pennylane.qnn` module, which converts the
QNode to the elementary building block of `torch.nn`: a *layer*. We shall see in the
following how the resultant layer can be combined with other well-known neural network layers
to form a hybrid model.

We must first define the `weight_shapes` dictionary. Recall that all of
the arguments of the QNode (except the one named `inputs`) are treated as trainable
weights. For the QNode to be successfully converted to a layer in `torch.nn`, we need to provide
the details of the shape of each trainable weight for them to be initialized. The
`weight_shapes` dictionary maps from the argument names of the QNode to corresponding shapes:

In our example, the `weights` argument of the QNode is trainable and has shape given by
`(n_layers, n_qubits)`, which is passed to
:func:`~pennylane.templates.layers.BasicEntanglerLayers`.

Now that `weight_shapes` is defined, it is easy to then convert the QNode:

With this done, the QNode can now be treated just like any other `torch.nn` layer and we can
proceed using the familiar Torch workflow.

## Creating a hybrid model

Let's create a basic three-layered hybrid model consisting of:

1. a 2-neuron fully connected classical layer
1. our 2-qubit QNode converted into a layer
1. another 2-neuron fully connected classical layer
1. a softmax activation to convert to a probability vector

A diagram of the model can be seen in the figure below.

![](/_static/demonstration_assets/qnn_module/qnn_torch.png)

We can construct the model using the
`Sequential <https://pytorch.org/docs/stable/generated/torch.nn.Sequential.html>`\_\_ API:

## Training the model

We can now train our hybrid model on the classification dataset using the usual Torch
approach. We'll use the
standard `SGD <https://pytorch.org/docs/stable/optim.html#torch.optim.SGD>`\_\_ optimizer
and the mean absolute error loss function:

Note that there are more advanced combinations of optimizer and loss function, but here we are
focusing on the basics.

The model is now ready to be trained!

How did we do? The model looks to have successfully trained and the accuracy is reasonably
high. In practice, we would aim to push the accuracy higher by thinking carefully about the
model design and the choice of hyperparameters such as the learning rate.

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

![](/_static/demonstration_assets/qnn_module/qnn2_torch.png)

This model can also be constructed by creating a new class that inherits from the
`torch.nn` `Module <https://pytorch.org/docs/stable/nn.html#torch.nn.Module>`\_\_ and
overriding the `forward()` method:

As a final step, let's train the model to check if it's working:

Great! We've mastered the basics of constructing hybrid classical-quantum models using
PennyLane and Torch. Can you think of any interesting hybrid models to construct? How do they
perform on realistic datasets?
