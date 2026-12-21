<!-- 由 demo2md.py 从 braket-parallel-gradients/demo.py 转换 -->

SV1 can now be loaded with the standard PennyLane :func:`~.pennylane.device`:

Note the `parallel=True` argument. This setting allows us to unlock the power of parallel
execution on SV1 for gradient calculations. We'll also load `default.qubit` for comparison.

Note that a local Braket device `braket.local.qubit` is also available. See the
`documentation <https://amazon-braket-pennylane-plugin-python.readthedocs.io>`\_\_ for more details.

## Benchmarking circuit evaluation

We will now compare the execution time for the remote Braket SV1 device and `default.qubit`. Our
first step is to create a simple circuit:

![](../_static/circuit.png)

In this circuit, each of the 25 qubits has a controllable rotation. A final block of two-qubit
CNOT gates is added to entangle the qubits. Overall, this circuit has 25 trainable parameters.
Although not particularly relevant for practical problems, we can use this circuit as a testbed
for our comparison.

The next step is to convert the above circuit into a PennyLane :func:`~.pennylane.QNode`.

Let's now compare the execution time between the two devices:

Execution time on remote device (seconds): 7.571744918823242
Execution time on local device (seconds): 27.32159185409546

Nice! These timings highlight the advantage of using the Amazon Braket SV1 device for simulations
with large qubit numbers. In general, simulation times scale exponentially with the number of
qubits, but SV1 is highly optimized and running on AWS remote servers. This allows SV1 to
outperform `default.qubit` in this 25-qubit example. The time you see in practice for the
remote device will also depend on factors such as your distance to AWS servers.

## Benchmarking gradient calculations

Now let us compare the gradient-calculation times between the two devices. Remember that when
loading the remote device, we set `parallel=True`. This allows the multiple device executions
required during gradient calculations to be performed in parallel, so we expect the
remote device to be much faster.

First, consider the remote device:

Gradient calculation time on remote device (seconds): 6.4775872230529785

Now, the local device:

Gradient calculation time on local device (seconds): 181.5902488231659

Wow, the local device needs around 3 minutes! Compare this to less around 6 seconds spent
calculating the gradient on SV1. This provides a powerful lesson in parallelization.

What if we had run on SV1 with `parallel=False`? It would have taken around 3 minutes—still
faster than a local device, but much slower than running SV1 in parallel.

## Scaling up QAOA for larger graphs

The quantum approximate optimization algorithm (QAOA) is a candidate algorithm for near-term
quantum hardware that can find approximate solutions to combinatorial optimization
problems such as graph-based problems. We have seen in the main
:doc:`QAOA tutorial<demos/tutorial_qaoa_intro>` how QAOA successfully solves the minimum vertex
cover problem on a four-node graph.

Here, let's be ambitious and try to solve the maximum cut problem on a twenty-node graph! In
maximum cut, the objective is to partition the graph's nodes into two groups so that the number
of edges crossed or 'cut' by the partition is maximized (see the diagram below). This problem is
NP-hard, so we expect it to be tough as we increase the number of graph nodes.

![](../_static/max-cut.png)

Let's first set the graph:

![](../_static/20_node_graph.png)

We will use the remote SV1 device to help us optimize our QAOA circuit as quickly as possible.
First, the device is loaded again for 20 qubits

Note the specification of `max_parallel=20`. This means that up to `20` circuits will be
executed in parallel on SV1 (the default value is `10`).

The QAOA problem can then be set up following the standard pattern, as discussed in detail in
the :doc:`QAOA tutorial<demos/tutorial_qaoa_intro>`.

We're now set up to train the circuit! Note, if you are training this circuit yourself, you may
want to increase the number of iterations in the optimization loop and also investigate changing
the number of QAOA layers.

The following demo fails due to a bug in the PennyLane-Braket plugin. Details about this bug can be found

```
Initial cost: -29.98570234095953
Completed iteration 1
Time to complete iteration: 11.028863906860352 seconds
Cost at step 1: -29.995107300982195
Completed iteration 2
Time to complete iteration: 10.132628917694092 seconds
Cost at step 2: -29.99981056829394
Completed iteration 3
Time to complete iteration: 9.985284090042114 seconds
Cost at step 3: -30.00233965117029
Completed iteration 4
Time to complete iteration: 10.059210062026978 seconds
Cost at step 4: -30.01206799710033
Completed iteration 5
Time to complete iteration: 9.966963052749634 seconds
Cost at step 5: -30.048670540725286
Completed iteration 6
Time to complete iteration: 11.216133832931519 seconds
Cost at step 6: -30.13240170461342
Completed iteration 7
Time to complete iteration: 10.09446096420288 seconds
Cost at step 7: -30.25935979157505
Completed iteration 8
Time to complete iteration: 10.020287990570068 seconds
Cost at step 8: -30.41499293575487
Completed iteration 9
Time to complete iteration: 10.345153093338013 seconds
Cost at step 9: -30.587353834845057
Completed iteration 10
Time to complete iteration: 10.07306981086731 seconds
Cost at step 10: -30.76855713404487
Parameters saved to params.npy
```

This example shows us that a 20-qubit QAOA problem can be trained within around 1-2 minutes per
iteration by using parallel executions on the Amazon Braket SV1 device to speed up gradient
calculations. If this problem were run on `default.qubit` without parallelization, we would
expect for training to take much longer.

The results of this optimization can be investigated by saving the parameters
:download:`here </_static/demonstration_assets/braket/params.npy>` to your working directory. See if you can
analyze the performance of this optimized circuit following a similar strategy to the
:doc:`QAOA tutorial<demos/tutorial_qaoa_intro>`. Did we find a large graph cut?

## Large-scale experiments with Hybrid Jobs

We have seen how we can use PennyLane on Braket to solve graph optimization problems with QAOA.
However, we have only used Amazon Braket for the quantum simulations, leaving the classical
Python code to run on our laptop.
This is great for getting started with small experiments, but for large-scale algorithms running
them on a laptop is impractical due to potential crashes, restarts or even hardware limitations
such as limited memory. With Amazon Braket Hybrid Jobs, you can send your entire algorithm, both
classical and quantum parts, to run on AWS while you get a coffee!

With a single line of code, we'll see how to scale from PennyLane simulators on your laptop to
run full-scale experiments on AWS that leverage both powerful classical compute and quantum
devices. For more details on hybrid jobs see
[getting started with hybrid jobs](demos/getting_started_with_hybrid_jobs).

```
The remaining demo is only compatible with Python version 3.10. Consequently, the latest supported
PennyLane version is ``pennylane==0.42``.
```

In the following code, we run the same QAOA optimization as before, but this time on an
`Amazon EC2 ml.c5.xlarge instance <https://aws.amazon.com/ec2/instance-types/c5/>`\_\_
instead of our laptop. We specify this with the `instance_config` for our hybrid job.
A complete set of options is available in the `Braket documentation <https://docs.aws.amazon.com/braket/latest/developerguide/braket-hybrid-job-decorator.html>`\_\_.

Now we create a hybrid job by calling the function as usual. This returns an `AwsQuantumJob`
object that contains the device ARN, region, and job name. The hybrid job will start running
immediately since we are not using a QPU in this example.

AwsQuantumJob('arn':'arn:aws:braket:<aws-region>:\<account_id>:job/qaoa-training-1695044583')

'QUEUED'

{'parameters': \[[-0.2615367426048209, -0.46218141633156967],
[0.3853200394389563, 0.2402391372931216]\],
'final_cost': -37.76176577995996,
'braket_tasks_cost': 0}

Now that we have the metrics, we can plot the convergence of the loss function.
We use the pandas library to load the metrics into a DataFrame, and plot the loss as a function of
iteration number.

![](../_static/demonstration_assets/braket/qaoa_training.png)
