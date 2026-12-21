<!-- 由 demo2md.py 从 how_to_catalyst_lightning_gpu/demo.py 转换 -->

How to use Catalyst with Lightning-GPU

We have been sharing details about how to use
`Catalyst <https://docs.pennylane.ai/projects/catalyst>`__,
our quantum just-in-time (QJIT) compiler framework,
to optimize and compile hybrid quantum-classical programs
with different `PennyLane devices <https://pennylane.ai/plugins>`__.
Here, we will demonstrate how to leverage the power of
`Lightning-GPU <https://docs.pennylane.ai/projects/lightning/en/stable/lightning_gpu/device.html>`\_\_
to accelerate your quantum simulations.

Lightning-GPU is our high-performance CUDA-backed state-vector simulator for PennyLane.
This device enables fast quantum circuit simulations on NVIDIA GPUs
and has been recently integrated with Catalyst.

![](../_static/demo_thumbnails/opengraph_demo_thumbnails/OGthumbnail_Lightning_GPU_Catalyst.png)

Let's get started with setting up the environment and running a simple example
to highlight Catalyst with Lightning-GPU features.

## Setting up your environment

Using Lightning-GPU is particularly beneficial when dealing with large quantum circuits or
when running simulations that require significant computational resources.
By offloading the heavy linear algebra operations to GPUs,
we can achieve substantial performance improvements.

Lightning-GPU can be used on systems equipped with NVIDIA GPUs of generation SM 7.0 (Volta) and greater,
specifically, it is optimized for Linux X86-64 or ARM64 machines with CUDA-12 installed.

To use Catalyst with Lightning-GPU, you need to install PennyLane,
the :func:`~pennylane.qjit` compiler framework, and the Lightning-GPU plugin (`lightning.gpu`).
These packages can be installed from the Python Package Index (PyPI) using the following command:

If you are using a different hardware configuration or operating system,
you may need to install these packages from source.
Detailed instructions for source installation can be found
in the respective `documentation <https://pennylane.ai/install>`\_\_ of each package.

1.2454125296886156

Lightning-GPU has feature parity with `the rest of Lightning state-vector simulators <https://docs.pennylane.ai/projects/lightning/en/stable>`\_\_,
providing native support for many PennyLane's operations and measurement processes with
a fast adjoint-Jacobian differentiation implementation.

In the next section, we demonstrate how to compute the gradient of your quantum programs
using the native adjoint-Jacobian method on this device.

[ -1.1102230e-16 ... -7.2645772e-01 0.0000000e+00]

Note that in the above example, we didn't use `method="adjoint"`.
The adjoint-Jacobian is the default gradient method when you compile
and run your program on Lightning-GPU.

## Optimize parameters

Now that we have seen how to leverage the device differentiation capabilities,
we can move on to further optimizing the circuit parameters using Catalyst.
We follow the same steps as in
[the VQE demo](demos/tutorial_how_to_quantum_just_in_time_compile_vqe_catalyst),
to QJIT-compile the entire optimization workflow.

```
    energy, grads = catalyst.value_and_grad(circuit)(params)
    updates, opt_state = opt.update(grads, opt_state)

    catalyst.debug.print("Step = {i}", i=i)


@qp.qjit


    (params, opt_state) = qp.for_loop(0, 10, 1)(update_step)(params, opt_state)


>>> optimization(weights)
```

## Précis

In this tutorial, we have shown how to use Catalyst with Lightning-GPU
to accelerate quantum simulations on NVIDIA GPUs.
We have compiled a simple quantum circuit with Catalyst,
computed the gradient of the circuit using the adjoint-Jacobian method,
and optimized the circuit parameters using Catalyst and Optax.

To learn more about all the integrated devices,
check out the [Catalyst Devices](catalyst:dev/devices) guide.
