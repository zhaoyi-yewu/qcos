<!-- 由 ipynb2md.py 从 Lab08_Grover_search_with_an_unknown_number_of_solutions.ipynb 转换 -->

# Lab 8 Grover’s search with an unknown number of solutions

Prerequisite

- [Ch.3.8 Grover's Algorithm](/course/ch-algorithms/grovers-algorithm)
- [Ch.3.9 Quantum Counting](/course/ch-algorithms/quantum-counting)

Other relevant materials

- [Section 3.3 Measuring T1 in Ch.6.1](https://learn.qiskit.org/course/quantum-hardware-pulses/calibrating-qubits-using-qiskit-pulse#T1)
- [QCQI] Michael A. Nielsen and Isaac L. Chuang. 2011. Quantum Computation and Quantum Information

```python3
from qiskit import *
from qiskit.tools.visualization import plot_histogram
from qiskit.quantum_info import Operator, Statevector
from qiskit.tools.monitor import job_monitor
from qiskit.ignis.mitigation.measurement import *

import numpy as np
import matplotlib.pyplot as plt
```

## Part 1: Quantum Counting

**Goal**

Construct a circuit for quantum counting implementing the IPE (Iterative Phase Estimation) algorithm to find the number of solutions to a search problem.

In [Ch.3.10 Grover's Algorithm](/course/ch-algorithms/grovers-algorithm), we learned how to find search problem solutions through Grover's algorithm and the number of solutions utilizing the quantum counting circuit in [Ch.3.11 Quantum Counting](/course/ch-algorithms/quantum-counting). The number of solutions together with the number of total items in the search space determines the number of Grover iterations, and the number of oracle calls that are required. In the part 1 of this lab, we build the quantum counting circuit implementing IPE the algorithm rather than the way the circuit was created in [Ch.3.11 Quantum Counting](/course/ch-algorithms/quantum-counting) using Quantum Phase Estimation (QPE).

### 1. Find the number of solutions of the given oracle for a search problem through quantum counting.

#### Step A. Construct a gate for Grover iteration.

Consider the search space with the total number of item, $N = 8$. Run the following cell to construct an oracle of a search problem.

```python3
## Create an Oracle

N = 8 # the number of total items in the search space
m = int(np.log2(N)) # the number of qubits required to construct the search space with N items

myqc = QuantumCircuit(m, name='Oracle')
myqc.x(1)
myqc.z(range(2))
myqc.x(1)

Oracle = myqc.to_gate()
```

📓 Complete the circuit, `qc`, to create Grover iteration gate/operator, `Grover`, by adding the diffuser, explained as the step 3 in the first section `1.Introdcution` of [Ch.3.10 Grover's Algorithm](/course/ch-algorithms/grovers-algorithm).

```python3
qc = QuantumCircuit(m)
qc.append(Oracle, range(m))

### your code goes here

####

Grover = qc.to_gate()
```

#### 📓Step B. Build a quantum circuit, <code>circ</code>, for quantum counting employing the IPE algorithm to find the eigenvalue of the Grover iterator, <code>Grover</code> that we made in Step A.

Read [Ch.3.11 Quantum Counting](/course/ch-algorithms/quantum-counting) before you start. Suppose the number of iteration of the IPE here is three, which corresponds to three counting qubits in QPE (Quantum Phase Estimate) circuit. (In other words, set the number of classical register three.)

```python3
###### your code goes here

###################    
circ.draw()
```

#### 📓Step C. Execute the circuit that you built in Step B and find the number of solutions, $M$, from the estimated phase.

```python3
sim = Aer.get_backend('qasm_simulator')
shots = 20000
```

```python3
####### Your code goes here

```

## Part 2: Implementing Grover's algorithem with an augmented Oracle

**Goal**

Construct a new augmented oracle to double the search space when the number of solutions, $M$, is more than or equal to the number of total items, $N$, $M \\geq N/2$.

When the number of solutions, $M$, is more than or equal to a half of the total items, $N$ ( $M \\geq N/2$ ),
the angle $\\theta (= \\arcsin(2\\sqrt{M(N-M)}/N) )$, the amount of rotation toward to the solutions through each Grover iteration, gets smaller as $M$ varies from $N/2$ to $N$. Therefore, the number of oracle calls required by the search algorithm rather increases with $M$ even though it should be easier to find a solution to the problem when the majority of the items is solution. In Part 2 of this lab, we build a new augmented oracle that double the search space to resolve the issue.

### 1. Understand the problem.

#### 📓Step A. Verify that the angle $\\theta$ gets smaller as $M$ varies from $N/2$ to $N$.

Plot the relationship between $M$ and $\\theta$ when $N = 2^{10}$.

```python3
## Your code goes here

```

#### 📓Step B. Obtain the angle $\\theta$ and the number of the Grover iterations, $R$, needed to find the solutions of the oracle in Part 1 and interprete the result.

In [QCQI] p253, $R$, is estimated through $R = CI(\\frac{\\arccos \\sqrt{M/N}}{\\theta})$ where $\\theta$ is determined from $\\sin\\theta = \\frac{2\\sqrt{M(N-M)}}{N}$ and $CI(x)$ denotes the integer closest to the real number $x$, where by convention we round halves down, $CI(3.5)=3$, for example.

```python3
N = 8
## Your code goes here

```

### 2. Find the solutions to the search problem from Part 1.

The solutions can be still found through Grover's algorithm when $M \\geq N/2$ by doubling the search space with a single additional qubit $|q\\rangle$ in the search index and building a new augmented oracle with the total number of items, $2N$, and $M$ number of solutions.

#### 📓Step A. Build a new augmented oracle gate/operator, <code>Oracle_new</code>, in the doubled search space.

With this new oracle in the doubled search space, the problem now is defined to find $M$ solutions out of 16 ( = 2x$N$ ) total items. Therefore, less than half the items in the new search space are now solutions.

As explained in [QCQI] Ch.6.1.4 (p255), the new augmented oracle marks an item only if it is a solution to the search problem and the extra bit is set to zero. The augmented oracle may be constructed using one application of the original oracle, `Oracle` in Part 1 and elementary quantum gates, using the extra qubit $|q\\rangle$.

```python3
## your code goes here

```

#### 📓Step B. Evaluate the number of Grover iterations, $R$, needed to find $M$ solutions among the total 16 items.

```python3
## Your code goes here

```

#### 📓Step C. Create a quantum circuit <code>qc_final</code> to find solutions to the search problem applying Grover iteration <code>R</code> times.

A `diffuser` gate, that consist Grover iteration with `Oracle_new`, should be built accordingly for the new search space. Check the section 3.3.1 `Qiskit Implementation` in [Ch.3.10 Grover's Algorithm](/course/ch-algorithms/grovers-algorithm) to learn how to build a general diffuser.

```python3
## Your code goes here

##########################

qc_final.draw()
```

```python3
count = execute(qc_final, sim ,shots=shots).result().get_counts()
plot_histogram(count)
```

#### 📓Step D. Check if the solutions are correct using the original oracle, <code>Oracle</code>, in Part 1.

```python3
## your code goes here

```

## Part 3: Grover circuit on Noisy Quantum System

**Goal**

Execute the Grover circuit, that we built in Part 2 on a real quantum systems.

In Part 3, we run the circuit `qc_final` that we set up in Part 2 to find the solutions to the search problem on a real quantum system. Since the present day quantum computers are noisy, the answer from it will not be the same as the simulation result that we obtained in Part 2. We examine how noise affects the outcome and discuss the possible sources of the error.

#### Step A. Run the following cell to load your account and set the backend.

```python3
provider = IBMQ.load_account()
backend = provider.get_backend('ibmq_athens')
```

#### 📓Step B. Generate multiple ( as many as you want ) transpiled circuits of <code>qc_final</code>. Choose one with the minimum circuit depth.

As we learned in Lab5, we can increase the fidelity in the reults from noisy quantum systems by minimizing the depth of the circuit that we run.

```python3
## your code goes here

```

#### 📓Step C. Execute the circuit on the backend.

```python3
shots = 8192
## Your code goes here

```

#### 📓Step D. Plot the histogram of the result from <code>ibmq_athens</code> together with the simulation result to compare and discuss how noise affects the result.

Think about why some of the solutions are affected by noise more than others.

```python3
## Your code goes here

```
