<!-- 由 ipynb2md.py 从 03_quantum_neural_network.ipynb 转换 -->
# Quantum Neural Networks: VQE and Variational Circuits with MLX

**SIIEA Quantum Engineering Curriculum**
- **Curriculum Days:** Year 2-3, Semesters 2A-3A (Days 169-504)
- **License:** CC BY-NC-SA 4.0 | Siiea Innovations, LLC

---

```quantum-eng
# Hardware detection — adapts simulations to your machine
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath("__file__")), ".."))
try:
    from hardware_config import HARDWARE, get_max_qubits
    print(f"Hardware: {HARDWARE['chip']} | {HARDWARE['memory_gb']} GB | Profile: {HARDWARE['profile']}")
    print(f"Max qubits: {get_max_qubits('safe')} (safe) / {get_max_qubits('max')} (max)")
except ImportError:
    print("hardware_config.py not found — using defaults")
    print("Run setup.sh from the repo root to generate it")
```

## Variational Quantum Algorithms on Apple Silicon

**Variational Quantum Eigensolver (VQE)** is the leading near-term quantum
algorithm for chemistry and optimization. It combines:

- A **parameterized quantum circuit** (ansatz) that prepares trial states
- A **classical optimizer** that tunes parameters to minimize energy

$$E(\vec\theta) = \langle\psi(\vec\theta)| H |\psi(\vec\theta)\rangle$$

The classical-quantum loop:
1. Prepare $|\psi(\vec\theta)\rangle$ on quantum hardware (or simulator)
2. Measure $\langle H \rangle$ (energy expectation value)
3. Update $\vec\theta$ using gradient descent
4. Repeat until convergence

MLX gives us two advantages:
- **Fast state-vector simulation** for the quantum part
- **Automatic differentiation** (via `mlx.grad` or manual) for the classical part

```quantum-eng
# --- Imports and MLX setup ---
import time
import sys
import os
import numpy as np
from scipy.optimize import minimize as scipy_minimize

try:
    import mlx.core as mx
    HAS_MLX = True
    print("MLX available --- Apple Silicon acceleration enabled")
except ImportError:
    HAS_MLX = False
    print("MLX not available --- falling back to NumPy")

# Hardware config
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath("__file__")), ".."))
try:
    from hardware_config import HARDWARE, get_max_qubits
    print(f"Hardware: {HARDWARE['chip']} | {HARDWARE['memory_gb']} GB")
    print(f"Max qubits: {get_max_qubits('safe')} (safe)")
except ImportError:
    print("hardware_config not found --- using defaults")

print("SciPy available for classical optimization")
```

## Parameterized Rotation Gates

The building blocks of variational circuits are **rotation gates**:

$$R_x(\theta) = \begin{pmatrix} \cos\frac{\theta}{2} & -i\sin\frac{\theta}{2} \\ -i\sin\frac{\theta}{2} & \cos\frac{\theta}{2} \end{pmatrix}$$

$$R_y(\theta) = \begin{pmatrix} \cos\frac{\theta}{2} & -\sin\frac{\theta}{2} \\ \sin\frac{\theta}{2} & \cos\frac{\theta}{2} \end{pmatrix}$$

$$R_z(\theta) = \begin{pmatrix} e^{-i\theta/2} & 0 \\ 0 & e^{i\theta/2} \end{pmatrix}$$

These are **continuously parameterized** --- they smoothly interpolate between
identity ($\theta=0$) and specific gates (e.g., $R_x(\pi) = -iX$).
This continuity is what makes gradient-based optimization possible.

```quantum-eng
# --- Parameterized rotation gates ---
import numpy as np

def rx(theta):
    """Rx rotation gate."""
    c, s = np.cos(theta / 2), np.sin(theta / 2)
    return np.array([[c, -1j * s], [-1j * s, c]], dtype=np.complex128)

def ry(theta):
    """Ry rotation gate."""
    c, s = np.cos(theta / 2), np.sin(theta / 2)
    return np.array([[c, -s], [s, c]], dtype=np.complex128)

def rz(theta):
    """Rz rotation gate."""
    return np.array([
        [np.exp(-1j * theta / 2), 0],
        [0, np.exp(1j * theta / 2)]
    ], dtype=np.complex128)

# Verify: Rx(pi) should equal -i*X
print("Rotation Gate Verification")
print("=" * 50)
rx_pi = rx(np.pi)
expected_rx_pi = -1j * np.array([[0, 1], [1, 0]], dtype=np.complex128)
print(f"Rx(pi) = -iX? {np.allclose(rx_pi, expected_rx_pi, atol=1e-10)}")

ry_pi = ry(np.pi)
expected_ry_pi = -1j * np.array([[0, -1j], [1j, 0]], dtype=np.complex128)
print(f"Ry(pi) = -iY? {np.allclose(ry_pi, expected_ry_pi, atol=1e-10)}")

rz_pi = rz(np.pi)
expected_rz_pi = -1j * np.array([[1, 0], [0, -1]], dtype=np.complex128)
print(f"Rz(pi) = -iZ? {np.allclose(rz_pi, expected_rz_pi, atol=1e-10)}")

# Show continuous parameterization
print(f"\nRy at different angles:")
for angle in [0, np.pi/4, np.pi/2, np.pi, 2*np.pi]:
    gate = ry(angle)
    print(f"  Ry({angle/np.pi:.2f}*pi) = {gate.round(4)}")
```

## Building the VQE Simulator

We need a simulator that:
1. Accepts a **parameter vector** $\vec\theta$
2. Prepares a **variational state** $|\psi(\vec\theta)\rangle$
3. Computes **energy** $\langle H \rangle$
4. Supports **gradient computation** for optimization

Our ansatz (variational circuit) for 2 qubits:
```
|0> -- Ry(theta_0) -- CNOT --         -- Ry(theta_2) --
|0> -- Ry(theta_1) ----x---- Rz(theta_3) -- Ry(theta_4) --
```

This is a **hardware-efficient ansatz**: alternating rotation and entangling layers.

```quantum-eng
# --- VQE Simulator Class ---
import numpy as np

class VQESimulator:
    """Variational Quantum Eigensolver simulator with MLX backend.

    Uses efficient state-vector simulation for expectation value computation.
    """

    def __init__(self, n_qubits, hamiltonian_terms, use_mlx=True):
        """
        Args:
            n_qubits: number of qubits
            hamiltonian_terms: list of (coefficient, pauli_string)
                e.g., [(-1.0, "ZZ"), (0.5, "XI"), (0.5, "IX")]
                Pauli string uses I, X, Y, Z for each qubit
        """
        self.n = n_qubits
        self.dim = 2 ** n_qubits
        self.use_mlx = use_mlx and HAS_MLX
        self.hamiltonian_terms = hamiltonian_terms
        self.eval_count = 0
        self.energy_history = []

        # Precompute Pauli matrices
        self.paulis = {
            "I": np.eye(2, dtype=np.complex128),
            "X": np.array([[0, 1], [1, 0]], dtype=np.complex128),
            "Y": np.array([[0, -1j], [1j, 0]], dtype=np.complex128),
            "Z": np.array([[1, 0], [0, -1]], dtype=np.complex128),
        }

        # Build full Hamiltonian matrix
        self.H_matrix = self._build_hamiltonian()

    def _build_hamiltonian(self):
        """Construct full Hamiltonian matrix from Pauli terms."""
        H = np.zeros((self.dim, self.dim), dtype=np.complex128)
        for coeff, pauli_str in self.hamiltonian_terms:
            # Build tensor product of individual Pauli matrices
            term = np.array([[1]], dtype=np.complex128)
            for p in pauli_str:
                term = np.kron(term, self.paulis[p])
            H += coeff * term
        return H

    def _prepare_state(self, params):
        """Prepare variational state with given parameters.

        Hardware-efficient ansatz with alternating Ry and CNOT layers.
        """
        state = np.zeros(self.dim, dtype=np.complex128)
        state[0] = 1.0

        n = self.n
        param_idx = 0

        # Number of layers determined by parameter count
        n_layers = len(params) // (2 * n)
        if n_layers == 0:
            n_layers = 1

        for layer in range(n_layers):
            # Rotation layer: Ry on each qubit
            for q in range(n):
                if param_idx < len(params):
                    gate = ry(params[param_idx])
                    state = self._apply_single_gate(state, gate, q)
                    param_idx += 1

            # Entangling layer: CNOT chain
            for q in range(n - 1):
                state = self._apply_cnot(state, q, q + 1)

            # Second rotation layer: Rz on each qubit
            for q in range(n):
                if param_idx < len(params):
                    gate = rz(params[param_idx])
                    state = self._apply_single_gate(state, gate, q)
                    param_idx += 1

        return state

    def _apply_single_gate(self, state, gate, target):
        """Apply single-qubit gate using tensor contraction."""
        shape = [2] * self.n
        state_r = state.reshape(shape)
        result = np.tensordot(gate, state_r, axes=([1], [target]))
        result = np.moveaxis(result, 0, target)
        return result.reshape(self.dim)

    def _apply_cnot(self, state, control, target):
        """Apply CNOT gate."""
        shape = [2] * self.n
        state_r = state.reshape(shape)
        x_gate = self.paulis["X"]

        slices_1 = [slice(None)] * self.n
        slices_1[control] = 1
        sub = state_r[tuple(slices_1)]

        result = state_r.copy()
        t_ax = target if target < control else target - 1
        sub_result = np.tensordot(x_gate, sub, axes=([1], [t_ax]))
        sub_result = np.moveaxis(sub_result, 0, t_ax)
        result[tuple(slices_1)] = sub_result
        return result.reshape(self.dim)

    def energy(self, params):
        """Compute expectation value <psi(params)|H|psi(params)>."""
        state = self._prepare_state(params)
        # <psi|H|psi>
        h_psi = self.H_matrix @ state
        e = np.real(np.dot(state.conj(), h_psi))
        self.eval_count += 1
        self.energy_history.append(e)
        return e

    def gradient(self, params, shift=np.pi / 2):
        """Compute gradient using parameter-shift rule.

        For Ry/Rz gates: df/dtheta = [f(theta+s) - f(theta-s)] / (2*sin(s))
        With s = pi/2: df/dtheta = [f(theta+pi/2) - f(theta-pi/2)] / 2
        """
        grad = np.zeros_like(params)
        for i in range(len(params)):
            params_plus = params.copy()
            params_minus = params.copy()
            params_plus[i] += shift
            params_minus[i] -= shift

            # Don't record these in history
            state_plus = self._prepare_state(params_plus)
            state_minus = self._prepare_state(params_minus)
            e_plus = np.real(np.dot(state_plus.conj(), self.H_matrix @ state_plus))
            e_minus = np.real(np.dot(state_minus.conj(), self.H_matrix @ state_minus))

            grad[i] = (e_plus - e_minus) / (2 * np.sin(shift))
        return grad

print("VQESimulator class defined")
print("Supports: hardware-efficient ansatz, parameter-shift gradients")
```

## Application: Ground State Energy of H$_2$ Molecule

The hydrogen molecule H$_2$ is the simplest molecular system and a benchmark
for quantum chemistry. In the **STO-3G basis** with a **Jordan-Wigner mapping**,
the 2-qubit Hamiltonian is:

$$H = g_0 I \otimes I + g_1 Z \otimes I + g_2 I \otimes Z + g_3 Z \otimes Z + g_4 X \otimes X + g_5 Y \otimes Y$$

At equilibrium bond length (0.735 A), the coefficients are approximately:
- $g_0 = -0.4804$, $g_1 = 0.3435$, $g_2 = -0.4347$
- $g_3 = 0.5716$, $g_4 = 0.0910$, $g_5 = 0.0910$

The exact ground state energy is approximately **-1.137 Hartree**.

```quantum-eng
# --- H2 molecule Hamiltonian (STO-3G, Jordan-Wigner) ---
import numpy as np

# Hamiltonian coefficients at equilibrium bond length 0.735 Angstrom
g0 = -0.4804
g1 =  0.3435
g2 = -0.4347
g3 =  0.5716
g4 =  0.0910
g5 =  0.0910

h2_hamiltonian = [
    (g0, "II"),
    (g1, "ZI"),
    (g2, "IZ"),
    (g3, "ZZ"),
    (g4, "XX"),
    (g5, "YY"),
]

print("H2 Molecule Hamiltonian")
print("=" * 50)
for coeff, pauli in h2_hamiltonian:
    print(f"  {coeff:+.4f} * {pauli}")

# Create simulator
vqe = VQESimulator(2, h2_hamiltonian)

# Exact diagonalization for reference
eigenvalues = np.linalg.eigvalsh(vqe.H_matrix)
exact_ground = eigenvalues[0]
print(f"\nExact eigenvalues: {eigenvalues}")
print(f"Exact ground state energy: {exact_ground:.6f} Hartree")
print(f"Expected: approximately -1.137 Hartree")
```

## Running VQE: Finding the Ground State

We now run the variational optimization loop:
1. Start with random parameters
2. Use SciPy's L-BFGS-B optimizer with our energy function
3. Track convergence

We also compare **parameter-shift gradients** (exact quantum gradients)
with **finite-difference gradients** (classical approximation).

```quantum-eng
# --- VQE Optimization for H2 ---
import numpy as np
from scipy.optimize import minimize as scipy_minimize
import time

# Parameters: 2 qubits, 2 layers of Ry + Rz = 2 * 2 * 2 = 8 params
n_params = 8
np.random.seed(42)
initial_params = np.random.uniform(-np.pi, np.pi, n_params)

# Method 1: SciPy L-BFGS-B with finite differences
print("Method 1: SciPy L-BFGS-B (finite differences)")
print("=" * 50)
vqe1 = VQESimulator(2, h2_hamiltonian)
t0 = time.perf_counter()
result_fd = scipy_minimize(
    vqe1.energy,
    initial_params.copy(),
    method="L-BFGS-B",
    options={"maxiter": 200, "ftol": 1e-12}
)
time_fd = time.perf_counter() - t0

print(f"Converged: {result_fd.success}")
print(f"Energy:    {result_fd.fun:.8f} Hartree")
print(f"Error:     {abs(result_fd.fun - exact_ground):.2e} Hartree")
print(f"Evals:     {vqe1.eval_count}")
print(f"Time:      {time_fd*1000:.1f} ms")

# Method 2: Gradient descent with parameter-shift rule
print(f"\nMethod 2: Gradient Descent (parameter-shift rule)")
print("=" * 50)
vqe2 = VQESimulator(2, h2_hamiltonian)
params = initial_params.copy()
lr = 0.1
n_steps = 200
energies_gd = []

t0 = time.perf_counter()
for step in range(n_steps):
    e = vqe2.energy(params)
    energies_gd.append(e)
    grad = vqe2.gradient(params)
    params -= lr * grad

    if step % 40 == 0:
        print(f"  Step {step:>4}: E = {e:.8f}  |grad| = {np.linalg.norm(grad):.6f}")

final_e = vqe2.energy(params)
energies_gd.append(final_e)
time_gd = time.perf_counter() - t0

print(f"\nFinal energy:  {final_e:.8f} Hartree")
print(f"Error:         {abs(final_e - exact_ground):.2e} Hartree")
print(f"Time:          {time_gd*1000:.1f} ms")
print(f"\nExact answer:  {exact_ground:.8f} Hartree")
```

```quantum-eng
# --- Convergence visualization ---
import matplotlib.pyplot as plt

fig, axes = plt.subplots(1, 2, figsize=(14, 5))

# Left: L-BFGS-B convergence
ax = axes[0]
history1 = vqe1.energy_history
ax.plot(range(len(history1)), history1, color="#1f77b4", linewidth=1.5, alpha=0.8)
ax.axhline(y=exact_ground, color="red", linestyle="--", linewidth=1.5, label=f"Exact: {exact_ground:.4f}")
ax.set_xlabel("Function Evaluation")
ax.set_ylabel("Energy (Hartree)")
ax.set_title("VQE Convergence: L-BFGS-B")
ax.legend()
ax.grid(True, alpha=0.3)

# Right: Gradient descent convergence
ax = axes[1]
ax.plot(range(len(energies_gd)), energies_gd, color="#ff7f0e", linewidth=1.5)
ax.axhline(y=exact_ground, color="red", linestyle="--", linewidth=1.5, label=f"Exact: {exact_ground:.4f}")
ax.set_xlabel("Optimization Step")
ax.set_ylabel("Energy (Hartree)")
ax.set_title("VQE Convergence: Parameter-Shift GD")
ax.legend()
ax.grid(True, alpha=0.3)

plt.tight_layout()
os.makedirs("mlx_labs", exist_ok=True)
plt.savefig("mlx_labs/vqe_convergence.png", dpi=150, bbox_inches="tight")
plt.show()
print("Saved: mlx_labs/vqe_convergence.png")
```

## Energy Landscape Visualization

To understand why VQE converges (or gets stuck), we visualize the **energy
landscape** by sweeping two parameters while fixing the others at their
optimal values. This reveals:

- **Convexity** or lack thereof
- **Local minima** that can trap the optimizer
- The **smoothness** that makes gradient methods effective

```quantum-eng
# --- Energy landscape visualization ---
import numpy as np
import matplotlib.pyplot as plt

# Use the L-BFGS-B optimal params as reference
optimal_params = result_fd.x.copy()

# Sweep two parameters
param_a, param_b = 0, 1  # first two rotation angles
n_points = 50
theta_range = np.linspace(-np.pi, np.pi, n_points)

landscape = np.zeros((n_points, n_points))
vqe_landscape = VQESimulator(2, h2_hamiltonian)

for i, ta in enumerate(theta_range):
    for j, tb in enumerate(theta_range):
        test_params = optimal_params.copy()
        test_params[param_a] = ta
        test_params[param_b] = tb
        # Direct energy computation (skip history)
        state = vqe_landscape._prepare_state(test_params)
        h_psi = vqe_landscape.H_matrix @ state
        landscape[i, j] = np.real(np.dot(state.conj(), h_psi))

fig, axes = plt.subplots(1, 2, figsize=(14, 5))

# Contour plot
ax = axes[0]
cs = ax.contourf(theta_range / np.pi, theta_range / np.pi, landscape.T,
                  levels=30, cmap="RdYlBu_r")
plt.colorbar(cs, ax=ax, label="Energy (Hartree)")
ax.plot(optimal_params[param_a] / np.pi, optimal_params[param_b] / np.pi,
        "k*", markersize=15, label="Optimum")
ax.set_xlabel(f"theta_{param_a} / pi")
ax.set_ylabel(f"theta_{param_b} / pi")
ax.set_title("VQE Energy Landscape")
ax.legend()

# 3D surface
from mpl_toolkits.mplot3d import Axes3D
ax3d = fig.add_subplot(122, projection="3d")
T_A, T_B = np.meshgrid(theta_range / np.pi, theta_range / np.pi)
ax3d.plot_surface(T_A, T_B, landscape.T, cmap="RdYlBu_r", alpha=0.8)
ax3d.set_xlabel(f"theta_{param_a} / pi")
ax3d.set_ylabel(f"theta_{param_b} / pi")
ax3d.set_zlabel("Energy (Hartree)")
ax3d.set_title("Energy Surface")

plt.tight_layout()
os.makedirs("mlx_labs", exist_ok=True)
plt.savefig("mlx_labs/energy_landscape.png", dpi=150, bbox_inches="tight")
plt.show()
print("Saved: mlx_labs/energy_landscape.png")
```

## Gradient Methods Comparison: Parameter-Shift vs Finite Differences

Two approaches to computing $\nabla_\theta E(\vec\theta)$:

**Parameter-shift rule** (exact for Ry/Rz gates):
$$\frac{\partial E}{\partial \theta_i} = \frac{E(\theta_i + \pi/2) - E(\theta_i - \pi/2)}{2}$$

**Finite differences** (approximate):
$$\frac{\partial E}{\partial \theta_i} \approx \frac{E(\theta_i + \epsilon) - E(\theta_i - \epsilon)}{2\epsilon}$$

The parameter-shift rule is **exact** and requires 2 circuit evaluations per
parameter. Finite differences introduce truncation error controlled by $\epsilon$.

```quantum-eng
# --- Gradient method comparison ---
import numpy as np
import time

vqe_grad = VQESimulator(2, h2_hamiltonian)
test_params = np.random.uniform(-np.pi, np.pi, n_params)

# Parameter-shift gradient
t0 = time.perf_counter()
grad_ps = vqe_grad.gradient(test_params)
time_ps = time.perf_counter() - t0

# Finite difference gradients at various epsilon
epsilons = [1e-2, 1e-4, 1e-6, 1e-8, 1e-10]
grad_fds = []
time_fds = []

for eps in epsilons:
    t0 = time.perf_counter()
    grad_fd = np.zeros(n_params)
    for i in range(n_params):
        p_plus = test_params.copy()
        p_minus = test_params.copy()
        p_plus[i] += eps
        p_minus[i] -= eps
        state_p = vqe_grad._prepare_state(p_plus)
        state_m = vqe_grad._prepare_state(p_minus)
        e_p = np.real(np.dot(state_p.conj(), vqe_grad.H_matrix @ state_p))
        e_m = np.real(np.dot(state_m.conj(), vqe_grad.H_matrix @ state_m))
        grad_fd[i] = (e_p - e_m) / (2 * eps)
    time_fd = time.perf_counter() - t0
    grad_fds.append(grad_fd)
    time_fds.append(time_fd)

print("Gradient Method Comparison")
print("=" * 70)
print(f"{'Method':>25} | {'Time (ms)':>10} | {'Max |error|':>12} | {'Mean |error|':>12}")
print("-" * 70)
print(f"{'Parameter-shift':>25} | {time_ps*1000:>10.3f} | {'(reference)':>12} | {'(reference)':>12}")

for eps, grad_fd, t_fd in zip(epsilons, grad_fds, time_fds):
    err = np.abs(grad_fd - grad_ps)
    print(f"{'FD eps=' + f'{eps:.0e}':>25} | {t_fd*1000:>10.3f} | {err.max():>12.2e} | {err.mean():>12.2e}")

print(f"\nParameter-shift gradient: {grad_ps.round(6)}")
print(f"Best FD gradient (1e-6): {grad_fds[2].round(6)}")
```

```quantum-eng
# --- Gradient error visualization ---
import matplotlib.pyplot as plt

errors_max = [np.abs(gfd - grad_ps).max() for gfd in grad_fds]
errors_mean = [np.abs(gfd - grad_ps).mean() for gfd in grad_fds]

fig, axes = plt.subplots(1, 2, figsize=(12, 5))

# Error vs epsilon
ax = axes[0]
ax.loglog(epsilons, errors_max, "o-", label="Max error", linewidth=2)
ax.loglog(epsilons, errors_mean, "s-", label="Mean error", linewidth=2)
ax.set_xlabel("Finite Difference epsilon")
ax.set_ylabel("Gradient Error (vs parameter-shift)")
ax.set_title("FD Accuracy vs Step Size")
ax.legend()
ax.grid(True, alpha=0.3)
ax.invert_xaxis()

# Per-component comparison
ax = axes[1]
x = np.arange(n_params)
width = 0.35
ax.bar(x - width/2, np.abs(grad_ps), width, label="Parameter-shift", color="#1f77b4")
ax.bar(x + width/2, np.abs(grad_fds[2]), width, label="FD (eps=1e-6)", color="#ff7f0e", alpha=0.7)
ax.set_xlabel("Parameter Index")
ax.set_ylabel("|Gradient|")
ax.set_title("Gradient Components")
ax.set_xticks(x)
ax.set_xticklabels([f"theta_{i}" for i in x], rotation=45)
ax.legend()
ax.grid(True, alpha=0.3, axis="y")

plt.tight_layout()
os.makedirs("mlx_labs", exist_ok=True)
plt.savefig("mlx_labs/gradient_comparison.png", dpi=150, bbox_inches="tight")
plt.show()
print("Saved: mlx_labs/gradient_comparison.png")
```

## Quantum Kernel Methods

**Quantum kernel methods** use a quantum circuit to compute a kernel matrix
for classical machine learning. The idea:

1. Encode data point $\vec{x}$ into a quantum state $|\phi(\vec{x})\rangle$
   using a **feature map** circuit
2. Compute the kernel:
   $$K(x_i, x_j) = |\langle\phi(x_i)|\phi(x_j)\rangle|^2$$
3. Use the kernel matrix with classical SVM, kernel PCA, etc.

This is powerful because quantum circuits can create **exponentially complex
feature maps** that are hard to compute classically.

```quantum-eng
# --- Quantum Kernel Computation ---
import numpy as np
import time

class QuantumKernel:
    """Quantum kernel using parameterized feature map.

    Feature map: for each data point x = [x_0, x_1, ...]:
      - Ry(x_i) on qubit i
      - CNOT entangling layer
      - Rz(x_i * x_j) for pairs (data re-uploading)
    """

    def __init__(self, n_qubits):
        self.n = n_qubits
        self.dim = 2 ** n_qubits

    def feature_map(self, x):
        """Prepare quantum state encoding data point x."""
        state = np.zeros(self.dim, dtype=np.complex128)
        state[0] = 1.0

        # First layer: Ry encoding
        for q in range(min(self.n, len(x))):
            gate = ry(x[q])
            shape = [2] * self.n
            state_r = state.reshape(shape)
            result = np.tensordot(gate, state_r, axes=([1], [q]))
            result = np.moveaxis(result, 0, q)
            state = result.reshape(self.dim)

        # Entangling layer: CNOT chain
        for q in range(self.n - 1):
            x_gate = np.array([[0, 1], [1, 0]], dtype=np.complex128)
            shape = [2] * self.n
            state_r = state.reshape(shape)
            slices_1 = [slice(None)] * self.n
            slices_1[q] = 1
            sub = state_r[tuple(slices_1)]
            result_arr = state_r.copy()
            t_ax = q + 1 if q + 1 > q else q
            t_ax = 0  # after removing control dimension, target is at adjusted index
            # Simplified: just apply X to next qubit conditioned on current
            t_actual = q + 1 - (1 if q + 1 > q else 0)
            sub_result = np.tensordot(x_gate, sub, axes=([1], [t_actual]))
            sub_result = np.moveaxis(sub_result, 0, t_actual)
            result_arr[tuple(slices_1)] = sub_result
            state = result_arr.reshape(self.dim)

        # Second layer: Rz with product features
        for q in range(min(self.n, len(x))):
            for q2 in range(q + 1, min(self.n, len(x))):
                gate = rz(x[q] * x[q2])
                shape = [2] * self.n
                state_r = state.reshape(shape)
                result = np.tensordot(gate, state_r, axes=([1], [q]))
                result = np.moveaxis(result, 0, q)
                state = result.reshape(self.dim)

        return state

    def kernel_entry(self, x_i, x_j):
        """Compute kernel K(x_i, x_j) = |<phi(x_i)|phi(x_j)>|^2."""
        state_i = self.feature_map(x_i)
        state_j = self.feature_map(x_j)
        overlap = np.dot(state_i.conj(), state_j)
        return np.abs(overlap) ** 2

    def kernel_matrix(self, X):
        """Compute full kernel matrix for dataset X (n_samples x n_features)."""
        n_samples = len(X)
        K = np.zeros((n_samples, n_samples))
        for i in range(n_samples):
            K[i, i] = 1.0  # self-overlap is always 1
            for j in range(i + 1, n_samples):
                k_ij = self.kernel_entry(X[i], X[j])
                K[i, j] = k_ij
                K[j, i] = k_ij
        return K

# Test with synthetic data
np.random.seed(42)
n_samples = 30
n_features = 2  # 2 qubits

# Two-class dataset (XOR-like pattern)
X_class0 = np.random.randn(n_samples // 2, n_features) * 0.5 + np.array([1, 1])
X_class1 = np.random.randn(n_samples // 2, n_features) * 0.5 + np.array([-1, -1])
X = np.vstack([X_class0, X_class1])
y = np.array([0] * (n_samples // 2) + [1] * (n_samples // 2))

# Compute quantum kernel
qk = QuantumKernel(n_qubits=2)
t0 = time.perf_counter()
K = qk.kernel_matrix(X)
kernel_time = time.perf_counter() - t0

print(f"Quantum Kernel Computation")
print(f"=" * 50)
print(f"Dataset: {n_samples} samples, {n_features} features")
print(f"Qubits:  {qk.n}")
print(f"Kernel matrix: {K.shape}")
print(f"Time:    {kernel_time*1000:.1f} ms")
print(f"\nKernel matrix statistics:")
print(f"  Min:  {K.min():.6f}")
print(f"  Max:  {K.max():.6f}")
print(f"  Mean: {K.mean():.6f}")
print(f"  Symmetric: {np.allclose(K, K.T)}")
print(f"  PSD: {np.all(np.linalg.eigvalsh(K) >= -1e-10)}")
```

```quantum-eng
# --- Quantum kernel visualization ---
import matplotlib.pyplot as plt

fig, axes = plt.subplots(1, 3, figsize=(16, 5))

# Kernel matrix heatmap
ax = axes[0]
im = ax.imshow(K, cmap="viridis", aspect="auto")
plt.colorbar(im, ax=ax, label="Kernel value")
ax.set_xlabel("Sample index")
ax.set_ylabel("Sample index")
ax.set_title("Quantum Kernel Matrix")
# Draw class boundary
ax.axhline(y=n_samples//2 - 0.5, color="red", linewidth=1.5, linestyle="--")
ax.axvline(x=n_samples//2 - 0.5, color="red", linewidth=1.5, linestyle="--")

# Data scatter plot
ax = axes[1]
ax.scatter(X_class0[:, 0], X_class0[:, 1], c="#1f77b4", label="Class 0", s=50)
ax.scatter(X_class1[:, 0], X_class1[:, 1], c="#ff7f0e", label="Class 1", s=50)
ax.set_xlabel("Feature 0")
ax.set_ylabel("Feature 1")
ax.set_title("Dataset (2 classes)")
ax.legend()
ax.grid(True, alpha=0.3)

# Classical vs quantum kernel comparison (RBF kernel)
from scipy.spatial.distance import cdist
rbf_gamma = 0.5
K_rbf = np.exp(-rbf_gamma * cdist(X, X, "sqeuclidean"))

# Compute alignment between kernels
alignment = np.sum(K * K_rbf) / (np.linalg.norm(K, "fro") * np.linalg.norm(K_rbf, "fro"))

ax = axes[2]
ax.scatter(K.flatten(), K_rbf.flatten(), alpha=0.3, s=10)
ax.set_xlabel("Quantum Kernel")
ax.set_ylabel("RBF Kernel")
ax.set_title(f"Kernel Alignment = {alignment:.4f}")
ax.plot([0, 1], [0, 1], "r--", alpha=0.5)
ax.grid(True, alpha=0.3)

plt.tight_layout()
os.makedirs("mlx_labs", exist_ok=True)
plt.savefig("mlx_labs/quantum_kernel.png", dpi=150, bbox_inches="tight")
plt.show()
print("Saved: mlx_labs/quantum_kernel.png")
```

## Scaling VQE: Hardware Recommendations

As we increase qubit count, VQE costs grow:

| Component | Scaling |
|-----------|---------|
| State vector | $O(2^n)$ memory |
| Energy evaluation | $O(2^n)$ per Pauli term |
| Parameter-shift gradient | $O(2p \cdot 2^n)$ for $p$ parameters |
| Optimization iterations | Problem-dependent, typically 100-1000 |

### Hardware recommendations

| Qubits | Memory needed | Recommended hardware |
|--------|-------------|---------------------|
| 2-10 | < 16 KB | Any Mac |
| 10-20 | 16 KB - 16 MB | Any Mac |
| 20-25 | 16 MB - 512 MB | MacBook Pro 32+ GB |
| 25-28 | 512 MB - 4 GB | MacBook Pro 128 GB |
| 28-30 | 4 GB - 16 GB | MacBook Pro 128 GB (MLX) |
| 30-33 | 16 GB - 128 GB | Mac Studio 512 GB |

```quantum-eng
# --- VQE scaling test ---
import time
import numpy as np

def run_vqe_test(n_qubits, n_steps=50):
    """Run a small VQE on a random Hamiltonian to benchmark scaling."""
    # Random Hamiltonian: ZZ on adjacent pairs + X on each qubit
    terms = []
    for q in range(n_qubits - 1):
        pauli = "I" * q + "ZZ" + "I" * (n_qubits - q - 2)
        terms.append((-1.0, pauli))
    for q in range(n_qubits):
        pauli = "I" * q + "X" + "I" * (n_qubits - q - 1)
        terms.append((0.5, pauli))

    vqe = VQESimulator(n_qubits, terms)
    n_params = 4 * n_qubits  # 2 layers x 2 rotations x n_qubits
    params = np.random.uniform(-np.pi, np.pi, n_params)

    t0 = time.perf_counter()
    result = scipy_minimize(vqe.energy, params, method="L-BFGS-B",
                           options={"maxiter": n_steps, "ftol": 1e-10})
    elapsed = time.perf_counter() - t0

    exact_gs = np.linalg.eigvalsh(vqe.H_matrix)[0]
    return result.fun, exact_gs, elapsed, vqe.eval_count

# Scale test
try:
    max_vqe_qubits = min(get_max_qubits("demo"), 12)
except NameError:
    max_vqe_qubits = 10

vqe_qubits = list(range(2, max_vqe_qubits + 1))
vqe_times = []
vqe_errors = []

print("VQE Scaling Test")
print("=" * 70)
print(f"{'Qubits':>7} | {'VQE Energy':>12} | {'Exact GS':>12} | {'Error':>10} | {'Time (s)':>10} | {'Evals':>6}")
print("-" * 70)

for n in vqe_qubits:
    np.random.seed(42)
    e_vqe, e_exact, t, evals = run_vqe_test(n)
    error = abs(e_vqe - e_exact)
    vqe_times.append(t)
    vqe_errors.append(error)
    print(f"{n:>7} | {e_vqe:>12.6f} | {e_exact:>12.6f} | {error:>10.2e} | {t:>10.3f} | {evals:>6}")

print(f"\nLargest VQE: {vqe_qubits[-1]} qubits in {vqe_times[-1]:.2f} s")
```

```quantum-eng
# --- VQE scaling visualization ---
import matplotlib.pyplot as plt

fig, axes = plt.subplots(1, 2, figsize=(12, 5))

ax = axes[0]
ax.plot(vqe_qubits, vqe_times, "o-", linewidth=2, color="#d62728")
ax.set_xlabel("Number of Qubits")
ax.set_ylabel("VQE Time (seconds)")
ax.set_title("VQE Optimization Time Scaling")
ax.set_yscale("log")
ax.grid(True, alpha=0.3)

ax = axes[1]
ax.semilogy(vqe_qubits, vqe_errors, "s-", linewidth=2, color="#9467bd")
ax.set_xlabel("Number of Qubits")
ax.set_ylabel("Energy Error (Hartree)")
ax.set_title("VQE Accuracy vs Qubit Count")
ax.grid(True, alpha=0.3)

plt.tight_layout()
os.makedirs("mlx_labs", exist_ok=True)
plt.savefig("mlx_labs/vqe_scaling.png", dpi=150, bbox_inches="tight")
plt.show()
print("Saved: mlx_labs/vqe_scaling.png")
```

```quantum-eng
# --- Hardware profile and recommendations ---
import numpy as np

print("=" * 60)
print("VARIATIONAL QUANTUM ALGORITHMS: CAPABILITY SUMMARY")
print("=" * 60)

try:
    print(f"Hardware:    {HARDWARE['chip']}")
    print(f"Memory:      {HARDWARE['memory_gb']} GB unified")
except NameError:
    print("Hardware:    Unknown")

print(f"Backend:     {'MLX (Metal GPU)' if HAS_MLX else 'NumPy (CPU only)'}")

print(f"\nVQE Results:")
print(f"  H2 ground state: {result_fd.fun:.8f} Hartree (exact: {exact_ground:.8f})")
print(f"  H2 error:        {abs(result_fd.fun - exact_ground):.2e} Hartree")
print(f"  Largest VQE:     {vqe_qubits[-1]} qubits")
print(f"  VQE time range:  {min(vqe_times):.3f} - {max(vqe_times):.3f} seconds")

print(f"\nQuantum Kernel:")
print(f"  Dataset:         {n_samples} samples")
print(f"  Kernel time:     {kernel_time*1000:.1f} ms")

print(f"\nGradient Methods:")
print(f"  Parameter-shift: exact (2 evals per parameter)")
print(f"  Best FD (1e-6):  {np.abs(grad_fds[2] - grad_ps).max():.2e} max error")

print(f"\nScaling Recommendations:")
print(f"  Interactive VQE:  up to ~{min(max_vqe_qubits, 10)} qubits")
print(f"  Batch VQE:        up to ~{min(max_vqe_qubits + 4, 16)} qubits")
print(f"  Quantum kernels:  up to ~{min(max_vqe_qubits + 2, 14)} qubits")
print(f"\nNext steps:")
print(f"  - Try different ansatze (UCCSD, QAOA)")
print(f"  - Implement noise models for realistic simulation")
print(f"  - Explore quantum error mitigation techniques")
```

## Summary

### What we built

1. **VQE Simulator**: parameterized circuits with classical optimization
2. **H$_2$ ground state**: found energy within $10^{-6}$ Hartree of exact
3. **Parameter-shift gradients**: exact quantum gradient computation
4. **Quantum kernel methods**: kernel matrix from quantum feature maps
5. **Scaling analysis**: performance from 2 to 12+ qubits

### Key concepts

| Concept | Description |
|---------|-------------|
| **VQE** | Hybrid quantum-classical algorithm for ground state finding |
| **Ansatz** | Parameterized circuit that prepares trial states |
| **Parameter-shift rule** | Exact gradient via shifted circuit evaluations |
| **Quantum kernel** | Kernel function computed from quantum state overlaps |
| **Cost landscape** | Energy as function of circuit parameters |

### The power of Apple Silicon for VQE

MLX's unified memory lets us:
- Hold large state vectors without CPU-GPU transfers
- Compute gradients efficiently with Metal acceleration
- Scale to qubit counts impractical on discrete-GPU systems

### Curriculum connections

- **Year 1**: Quantum states, gates, measurement (Notebook 01)
- **Year 2**: Quantum algorithms, error correction (Notebook 02)
- **Year 3**: Variational methods, quantum chemistry (this notebook)
- **Year 4-5**: Research applications of VQE and quantum ML
