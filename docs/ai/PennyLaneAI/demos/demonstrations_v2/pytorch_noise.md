<!-- 由 demo2md.py 从 pytorch_noise/demo.py 转换 -->

Note that we do not need to import the wrapped version of NumPy provided by PennyLane,
as we are not using the default QNode NumPy interface. If NumPy is needed, it is fine to
import vanilla NumPy for use with PyTorch and TensorFlow.

Next, we will create our device:

Here, we create a noisy two-qubit system, simulated via the QVM. If we wish, we could
also build the model on a physical device, such as the `Aspen-M-2` QPU which
can be accessed through Amazon Braket (more details on that will follow).

To make the QNode 'PyTorch aware', we need to specify that the QNode interfaces
with PyTorch. This is done by passing the `interface='torch'` keyword argument.

As a result, this QNode will be set up to accept and return PyTorch tensors, and will
also automatically calculate any analytic gradients when PyTorch performs backpropagation.

Now that the cost function is defined, we can begin the PyTorch optimization.
We create two variables, representing the two free parameters of the variational
circuit, and initialize an Adam optimizer:

As we are using the PyTorch interface, we must use PyTorch optimizers,
*not* the built-in optimizers provided by PennyLane. The built-in optimizers
only apply to the default NumPy/autograd interface.

Optimizing the system for 400 steps:

We can now check the final values of the parameters, as well as the final
circuit output and cost function:

tensor(-0.7055, requires_grad=True)
tensor(6.1330, requires_grad=True)
tensor(0.9551, dtype=torch.float64, grad_fn=<SqueezeBackward0>)
tensor(3.7162, dtype=torch.float64, grad_fn=<PowBackward0>)

## Hybrid GPU-QPU optimization

As PyTorch natively supports GPU-accelerated classical processing, and Amazon
Braket provides quantum hardware access in the form of QPUs, we can run the above code
as a hybrid GPU-QPU optimization with very little modification.

Note that to run the following script, you will need access to Rigetti's QPU.
To connect to a QPU, we can use Amazon Braket. For a dedicated demonstration
on using Amazon Braket, see our tutorial on
[Computing gradients in parallel with Amazon Braket](demos/braket-parallel-gradients).

When using a classical interface that supports GPUs, the QNode will automatically
copy any tensor arguments to the CPU, before applying them on the specified quantum
device. Once done, it will return a tensor containing the QNode result, and
automatically copy it back to the GPU for any further classical processing.
