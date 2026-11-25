<!-- 由 demo2md.py 从 ensemble_multi_qpu/demo.py 转换 -->

Ensemble classification with Rigetti and Qiskit devices

This tutorial outlines how two QPUs can be combined in parallel to help solve a machine learning
classification problem.

We use the `rigetti.qvm` device to simulate one QPU and the `qiskit.aer` device to
simulate another. Each QPU makes an independent prediction, and an ensemble model is
formed by choosing the prediction of the most confident QPU. The iris dataset is used in this
tutorial, consisting of three classes of iris flower. Using a pre-trained model and the PyTorch
interface, we'll see that ensembling allows the QPUs to specialize towards
different classes.

Let's begin by importing the prerequisite libraries:

This tutorial requires the `pennylane-rigetti` and `pennylane-qiskit` packages, which can be
installed by following the instructions `here <https://pennylane.ai/install>`__. We also
make use of the `PyTorch interface <https://docs.pennylane.ai/en/stable/introduction/interfaces.html>`\_,
which can be installed from `here <https://pytorch.org/get-started/locally/>`__.

## Load data

The next step is to load the iris dataset.

We shuffle the data and then embed the four features into a two-dimensional space for ease of
plotting later on. The first two principal components of the data are used.

We will be encoding these two features into quantum circuits using :class:`~.pennylane.RX`
rotations, and hence renormalize our features to be between $[-\\pi, \\pi].$

The data is split between a training and a test set. This tutorial uses a model that is
pre-trained on the training set.

Finally, let's take a quick look at our data:

![](/_static/demonstration_assets/ensemble_multi_qpu/ensemble_multi_qpu_001.png)

The circuits for both QPUs are shown in the figure below:

![](/_static/demonstration_assets/ensemble_multi_qpu/diagram_circuits.png)

We finally combine the two devices into a :class:`~.pennylane.QNode` list:

Postprocessing into a prediction
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

The `predict_point` function below allows us to find the ensemble prediction, as well as keeping
track of the individual predictions from each QPU.

We include a `parallel` keyword argument for evaluating the :class:`~.pennylane.QNode` list
in a parallel asynchronous manner. This feature requires the `dask` library, which can be
installed using `pip install "dask[delayed]"`. When `parallel=True`, we are able to make
predictions faster because we do not need to wait for one QPU to output before running on the
other.

Next, let's define a function to make a predictions over multiple data points.

## Make predictions

To test our model, we first load a pre-trained set of parameters which can also be downloaded
by clicking :download:`here <../_static/demonstration_assets/ensemble_multi_qpu/params.npy>`.

We can then make predictions for the training and test datasets.

Predicting on training dataset
Completed up to iteration 10
Completed up to iteration 20
Completed up to iteration 30
Completed up to iteration 40
Completed up to iteration 50
Completed up to iteration 60
Completed up to iteration 70
Completed up to iteration 80
Completed up to iteration 90
Completed up to iteration 100
Completed up to iteration 110
Completed up to iteration 120
Predicting on test dataset
Completed up to iteration 10
Completed up to iteration 20

Training accuracy (ensemble): 0.824
Training accuracy (QPU0): 0.648
Training accuracy (QPU1): 0.296

Test accuracy (ensemble): 0.72
Test accuracy (QPU0): 0.56
Test accuracy (QPU1): 0.24

Choices: \[0 0 1 1 0 0 1 0 0 0 1 0 0 0 0 0 0 1 1 0 0 1 0 1 1 0 0 0 1 0 0 1 0 1 0 0 0
0 1 1 0 0 0 0 0 0 0 1 1 0 0 0 0 0 1 0 0 0 0 0 1 0 0 0 1 1 0 0 0 0 1 0 0 0
0 0 0 0 0 1 1 1 1 0 0 0 1 0 1 0 0 1 0 0 1 0 0 0 0 0 0 0 0 0 1 0 0 0 0 1 0
1 0 0 0 1 0 0 0 0 0 0 1 0 1 0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 1 1 1 0 1 0 0
0 0\]
Choices counts: Counter({0: 110, 1: 40})

We can hence find the predictions each QPU was responsible for.

When QPU0 was chosen by the ensemble, it made the following distribution of predictions:
Counter({0: 55, 2: 55})

When QPU1 was chosen by the ensemble, it made the following distribution of predictions:
Counter({1: 37, 0: 3})

Distribution of classes in iris dataset: Counter({0: 50, 2: 50, 1: 50})

We can again compare the ensemble model with the individual models from each QPU.

![](/_static/demonstration_assets/ensemble_multi_qpu/ensemble_multi_qpu_002.png)

![](/_static/demonstration_assets/ensemble_multi_qpu/ensemble_multi_qpu_003.png)

![](/_static/demonstration_assets/ensemble_multi_qpu/ensemble_multi_qpu_004.png)
