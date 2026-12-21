<!-- 由 demo2md.py 从 tutorial_How_to_optimize_QML_model_using_JAX_and_Optax/demo.py 转换 -->

## Set up your model, data, and cost

We will define a simple cost function that computes the overlap between model output and target
data, and `just-in-time (JIT) compile <https://jax.readthedocs.io/en/latest/jax-101/02-jitting.html>`\_\_ it:

Note that the model above is just an example for demonstration – there are important considerations
that must be taken into account when performing QML research, including methods for data embedding,
circuit architecture, and cost function, in order to build models that may have use. This is still
an active area of research; see our `demonstrations <https://pennylane.ai/demonstrations>`\_\_ for
details.

Now, we can generate our trainable parameters `weights` and `bias` that will be used to train
our QML model.

Plugging the trainable parameters, data, and target labels into our cost function, we can see the
current loss as well as the parameter gradients:

## Create the optimizer

We first define our `update_step` function, which needs to do a couple of things:

- Compute the loss function (so we can track training) and the gradients (so we can apply an

- Apply the update step of our optimizer via `opt.update`

- Update the parameters via `optax.apply_updates`

## Jitting the optimization loop

Note that we use `jax.lax.fori_loop` and `jax.lax.cond`, rather than a standard Python for loop
and if statement, to allow the control flow to be JIT compatible. We also
use `jax.debug.print` to allow printing to take place at function run-time,
rather than compile-time.

## Appendix: Timing the two approaches

We can time the two approaches (JIT compiling just the cost function, vs JIT compiling the entire
optimization loop) to explore the differences in performance:

In this example, JIT compiling the entire optimization loop
is significantly more performant.
