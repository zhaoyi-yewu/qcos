<!-- 由 demo2md.py 从 covalent_cloud_gpu/demo.py 转换 -->

In this tutorial, we’ll demonstrate how to run GPU-accelerated quantum circuit simulations
on `Covalent Cloud <https://www.covalent.xyz>`\_\_ using PennyLane. We will focus on a specific example around
quantum support vector machines (QSVMs) to demonstrate how easy it is to run GPU-accelerated quantum circuit simulations on Covalent Cloud.

QSVMs are essentially `traditional SVMs <https://en.wikipedia.org/wiki/Support_vector_machine>`\_\_ that rely on `embedding kernels <https://en.wikipedia.org/wiki/Kernel_method#Mathematics:_the_kernel_trick>`\_\_ evaluated on
a quantum computer—a.k.a. [quantum embedding kernel](demos/tutorial_kernels_module).
These kernels provide a unique (and perhaps classically intractable) means of measuring pairwise
similarity.

Using GPUs to simulate quantum computers is worthwhile when qubit capacity and/or fidelity
requirements are not met by the available quantum hardware. While QSVMs are relatively tolerant to
noise (an important reason for their current popularity), evaluating kernels on *real* quantum
hardware is not always practical nor necessary.

Covalent Cloud allows us to create `reusable execution environments <https://docs.covalent.xyz/docs/cloud/guides/cloud_custom_environments/>`\_\_, as shown
below. This environment represents a typical setup for running Pennylane on NVIDIA GPUs.

Waiting for environment pennylane-gpu to be ready..................
Name: pennylane-gpu
Status: READY
Estimated Time: 1002 seconds
Notes:

```
	Python version 3.10 was added to the dependencies.
Environment file contains:
==========================
channels:
- conda-forge
dependencies:
- python=3.10
- pip
- cudatoolkit>=11.8
- pip:
  - cuquantum==23.10.0
  - matplotlib==3.8.2
  - Pennylane==0.34.0
  - PennyLane-Lightning[GPU]==0.34.0
  - scikit-learn==1.3.1
  - torch==2.1.2
  - covalent-cloud
name: pennylane-gpu
```

On to the algorithm!

Here’s a function returns a simple quantum kernel based on Pennylane’s `IQP Embedding <https://docs.pennylane.ai/en/stable/code/api/pennylane.IQPEmbedding.html>`\_\_ template.
We’ll use it as-is inside our workflow.

Next, each function destined for remote execution is decorated with `@ct.electron`, with an
`executor <https://docs.covalent.xyz/docs/user-documentation/api-reference/executors/cloud_executor>`\_\_
specified therein. Only tasks that evaluate the simulated quantum kernel should require
`gpu_executor`. For example, we don’t need GPUs to generate our input data:

Classifying with the SVM, on the other hand, requires $O(n^2)$ kernel evaluations, where
$n$ is the dataset size. Accordingly, we’ll use GPUs (i.e. `gpu_executor`) to speed up this
process.

Putting it all together, we can define a QSVM training and testing workflow. This special function
gets decorated with `@ct.lattice`.

Now, to dispatch `run_qsvm` to Covalent Cloud, we call it after wrapping with `ct.dispatch`, as
usual.

Dispatch ID: 0b5d3a08-fe9c-4dc2-910b-0be6eb925663

Train accuracy: 64.7%
Test accuracy: 76.9%

![](../_static/demonstration_assets/covalent_cloud_gpu/covalent_cloud_gpu_19_1.png)

## Full Code
