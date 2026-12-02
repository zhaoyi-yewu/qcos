<!-- 由 demo2md.py 从 getting_started_with_hybrid_jobs/demo.py 转换 -->

Getting started with Amazon Braket Hybrid Jobs

This tutorial provides an introduction to running hybrid quantum-classical algorithms using
PennyLane on `Amazon Braket <https://aws.amazon.com/braket/>`\_\_. With Amazon Braket, you gain access to both real quantum devices and
scalable classical compute, enabling you to push the boundaries of your algorithm.

In this tutorial, we'll walk through how to create your first hybrid quantum-classical algorithms on AWS.
With a single-line-of-code, we'll see how to scale from PennyLane simulators on your laptop to running full-scale experiments on AWS that leverage both powerful classical compute and quantum devices.
You'll gain understanding of the hybrid jobs queue, including QPU priority queuing, and learn how to scale classical resources for resource-intensive tasks.
We hope these tools will empower you to start experimenting today with hybrid quantum algorithms!

![](/_static/demonstration_assets/getting_started_with_hybrid_jobs/socialthumbnail_large_getting_started_with_hybrid_jobs.png)

## Amazon Braket Hybrid Jobs

Amazon Braket Hybrid Jobs offers a way for you to run hybrid quantum-classical algorithms that
require both classical resources and quantum processing units (QPUs). Hybrid Jobs is designed to
spin up the requested classical compute, run your algorithm, and release the instances after
completion so you only pay for what you use. This workflow is ideal for long-running iterative
algorithms involving both classical and quantum resources. Simply package up your code into a single
function, create a hybrid job with a single line of code, and Braket will schedule it to run as soon
as possible without interruption.

Hybrid jobs have a separate queue from quantum tasks, so once your algorithm starts running, it will
not be interrupted by variations in the quantum task queue. This helps your long-running algorithms
run efficiently and predictably. Any quantum tasks created from a running hybrid job will be run
before any other quantum tasks in the queue. This is particularly beneficial for iterative hybrid
algorithms where subsequent tasks depend on the outcomes of prior quantum tasks. Examples of such
algorithms include the Quantum Approximate Optimization Algorithm (QAOA), Variational Quantum
Eigensolver (VQE), or Quantum Machine Learning (QML). You can also monitor your algorithm's progress in near-real
time, enabling you to keep track of costs, budget, or custom metrics such as training loss or
expectation values.

Importantly, on specific QPUs, running your algorithm in Hybrid Jobs benefits from `parametric compilation <https://docs.aws.amazon.com/braket/latest/developerguide/braket-jobs-parametric-compilation.html>`\_\_.
This reduces the overhead associated with the computationally expensive compilation step by compiling a circuit only once and not for every iteration in your hybrid algorithm.
This dramatically reduces the total runtime for many variational algorithms.
For long-running hybrid jobs, Braket automatically uses the updated calibration data from the hardware provider when compiling your circuit to ensure the highest quality results.

## Getting started with PennyLane

Let’s set up an algorithm that makes use of both classical and quantum resources. We adapt the :doc:`PennyLane qubit rotation tutorial<demos/tutorial_qubit_rotation>`.

```
The following demo is only compatible with Python version 3.10. Consequently, the latest supported PennyLane
```

First, we define a quantum simulator to run the algorithm on. In this example, we will use the Braket
local simulator before moving onto a QPU.

Now we define a circuit with two rotation gates and measure the expectation value in the
$Z$-basis.

Finally, we create a classical-quantum loop that uses gradient descent to minimize the expectation value.

We add the `log_metric` function from Braket to record the training progress (see `metrics documentation <https://amazon-braket-sdk-python.readthedocs.io/en/stable/_apidoc/braket.jobs.metrics.html>`__).
When running on AWS, `log_metric` records the metrics in `Amazon CloudWatch <https://aws.amazon.com/cloudwatch/>`__, which is accessible
through the Braket console page or the Braket SDK. When running locally on your laptop,
`log_metric` prints the iteration numbers.

To run the entire algorithm, we call the qubit rotation function to see that it runs correctly.

Metrics - timestamp=1695043649.822114; expval=0.38894534132396147; iteration_number=0;
Metrics - timestamp=1695043649.8757634; expval=0.12290715413453956; iteration_number=1;
Metrics - timestamp=1695043649.9254549; expval=-0.09181374013482171; iteration_number=2;
Metrics - timestamp=1695043649.973501; expval=-0.2936094099948542; iteration_number=3;
Metrics - timestamp=1695043650.020348; expval=-0.5344079938678078; iteration_number=4;
[0.6767967215302757, 2.3260934173312653]

## Running as a hybrid job

To run our algorithm for a long time, we can run it asynchronously with Amazon Braket Hybrid Jobs,
which fully manages the classical infrastructure so you can focus on the algorithm. For example, you
can train a larger circuit, or increase the number of iterations. Note that each hybrid job has
at least a one minute startup time since it creates a containerized environment on Amazon EC2. So
for very short workloads, such as a single circuit or a batch of circuits, it may suffice for you to
use quantum tasks.

We now show how you can go from running your local Python function to running it as a hybrid job.
Note that only Python 3.10 is supported by default. For custom environments, you can opt to hybrid
job scripts, or a custom container from Amazon Elastic Container Registry (ECR) (see `containers documentation <https://docs.aws.amazon.com/braket/latest/developerguide/braket-jobs-byoc.html>`\_\_).

The first step to creating a hybrid job is to annotate which function you want to run with the
`@hybrid_job` decorator. Then you create the job by invoking the function as you would for normal
Python functions. However, the decorated function returns the hybrid job handle rather than the
result of the function. To retrieve the results after it has been completed, use `job.result()`.

The required device argument in the `@hybrid_job` decorator specifies the QPU that the hybrid job
will have priority access to.
The device string you give is accessible in the hybrid job instance as the environment variable `AMZN_BRAKET_DEVICE_ARN`.

When using on-demand simulators or `embedded simulators <https://docs.aws.amazon.com/braket/latest/developerguide/pennylane-embedded-simulators.html>`__,
you may provide the device argument as string of the form: `"local:<provider>/<simulator_name>"` or simply `None`.
For example, you may set `"local:pennylane/lightning.qubit"` for the `PennyLane lightning simulator <https://pennylane.ai/performance>`__.

In the following code, we annotate the `qubit_rotation` function from above. It is redefined inside the
`hybrid_job` context as the job only has access to local variables and functions.

Now we create a hybrid job by calling the function as usual. This returns an `AwsQuantumJob` object
that contains the device ARN, region, and job name.

AwsQuantumJob('arn':'arn:aws:braket:<aws-region>:\<account_id>:job/qubit-rotation-hybrid-job-1695044583')

'QUEUED'

{'result': [0.036420360224358496, 3.1008192940506736]}

![](/_static/demonstration_assets/getting_started_with_hybrid_jobs/simulator.png)

To get a sense of how long we will wait before the hybrid job runs, we can check the hybrid job
queue depth with `AwsDevice(device_arn).queue_depth().jobs`. We can also check if the device is
currently available with `AwsDevice(device_arn).is_available`.

When there are no other hybrid jobs in the queue ahead of you, and the device is available, the
hybrid job will start running.

Running the following cell will only run once the QPU is available. This may take a long

Cost Management Dashboard on the AWS console.

AwsQuantumJob('arn':'arn:aws:braket:<aws-region>:\<account_id>:job/qpu-qubit-rotation-hybrid-job-1695044576')
{'result': [0.034321330234338991, 3.058282990501767]}

![](/_static/demonstration_assets/getting_started_with_hybrid_jobs/qpu.png)
