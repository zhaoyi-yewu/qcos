<!-- 由 demo2md.py 从 tutorial_How_to_optimize_QML_model_using_JAX_catalyst_and_Optax/demo.py 转换 -->

How to optimize a QML model using Catalyst and quantum just-in-time (QJIT) compilation

Once you have set up your quantum machine learning model (which typically includes deciding on your
circuit architecture/ansatz, determining how you embed or integrate your data, and creating your
cost function to minimize a quantity of interest), the next step is **optimization**. That is,
setting up a classical optimization loop to find a minimal value of your cost function.

In this example, we’ll show you how to use `JAX <https://jax.readthedocs.io>`__, an
autodifferentiable machine learning framework, and `Optax <https://optax.readthedocs.io/>`__, a
suite of JAX-compatible gradient-based optimizers, to optimize a PennyLane quantum machine learning
model which has been quantum just-in-time compiled using the :func:`~.pennylane.qjit` decorator and
`Catalyst <https://github.com/pennylaneai/catalyst>`\_\_.

![](../_static/demo_thumbnails/opengraph_demo_thumbnails/OGthumbnail_large_how-to-optimize-qjit-optax_2024-04-23.png)

## Set up your model, data, and cost

Here, we will create a simple QML model for our optimization. In particular:

- We will embed our data through a series of rotation gates.

- We will then have an ansatz of trainable rotation gates with parameters `weights`; it is these

- We will train the QML model on `data`, a `(5, 4)` array, and optimize the model to match

The :func:`catalyst.vmap` function allows us to specify that the first argument to circuit (`data`)
contains a batch dimension. In this example, the batch dimension is the second axis (axis 1).

We will define a simple cost function that computes the overlap between model output and target
data:

Note that the model above is just an example for demonstration – there are important considerations
that must be taken into account when performing QML research, including methods for data embedding,
circuit architecture, and cost function, in order to build models that may have use. This is still
an active area of research; see our `demonstrations <https://pennylane.ai/demonstrations>`\_\_ for
details.

## Initialize your parameters

Now, we can generate our trainable parameters `weights` and `bias` that will be used to train
our QML model.

Plugging the trainable parameters, data, and target labels into our cost function, we can see the
current loss as well as the parameter gradients:

## Create the optimizer

We can now use Optax to create an Adam optimizer, and train our circuit.

We first define our `update_step` function, which needs to do a couple of things:

- Compute the gradients of the loss function. We can

- Apply the update step of our optimizer via `opt.update`

- Update the parameters via `optax.apply_updates`

## JIT-compiling the optimization

In the above example, we just-in-time (JIT) compiled our cost function `loss_fn`. However, we can
also JIT compile the entire optimization loop; this means that the for-loop around optimization is
not happening in Python, but is compiled and executed natively. This avoids (potentially costly)
data transfer between Python and our JIT compiled cost function with each update step.

Note that we use :func:`~pennylane.for_loop` rather than a standard Python for loop, to allow the control
flow to be JIT compatible.

## Timing the optimization

We can time the two approaches (JIT compiling just the cost function, vs JIT compiling the entire
optimization loop) to explore the differences in performance:
