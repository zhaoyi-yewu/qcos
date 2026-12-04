(soft-env-compat)=

# 运行环境兼容性

## 操作系统兼容性

| 系统 | 支持版本 | 测试状态 |
|:------|:----------------------------------------------|:-----|
| Linux | OpenEuler 24.03 (LTS) | 全量测试 |
| Linux | BigCloud Enterprise Linux For Euler 21.10 LTS | 全量测试 |

## 硬件资源要求

| CPU要求 | CPU核数要求 | 内存要求 |
|:--------|:--------|:--------|
| x86_64 | >=16 | >=128G |

## 编程语言/运行时

| 语言/运行时 | 支持版本 | 测试状态 |
|:-------|:-------|:-----|
| Python | 3.11.6 | 全量测试 |

(qdevice-compat)=

# 量子真机/测控/模拟器驱动兼容性

| 驱动名称 | 厂商/社区 | 驱动类名 | 驱动版本 | 技术路线 | 最大量子比特数 | 转译器 | 是否可用 | 驱动描述 |
|:-------------------------------|:-----------|:-----------------------|:------|:-------|:--------|:-------|:-------|:------------------------------------|
| 空载测试驱动(中性原子) | QCOS | DriverDummy | 0.0.1 | 中性原子 | 10 | cmss | √ | 空载测试驱动(中性原子) |
| Qiskit Aer 模拟器驱动 | Qiskit | DriverQiskitAerSim | 0.0.1 | 通用量子模拟器 | 30 | qiskit | √ | Qiskit Aer 模拟器驱动 |
| Qiskit Qasm 模拟器驱动 | Qiskit | DriverQiskitQasmSim | 0.0.1 | 通用量子模拟器 | 30 | qiskit | √ | Qiskit Qasm 模拟器驱动 |
| QUTIP-模拟器驱动 | QuTiP | DriverQutipSim | 0.0.1 | 通用量子模拟器 | 10 | cmss | √ | QUTIP-模拟器驱动 |
| QUTIP-模拟器驱动(支持ASHN) | QuTiP | DriverQutipAshnSim | 0.0.1 | 通用量子模拟器 | 10 | cmss | √ | QUTIP-模拟器驱动(支持ASHN) |
| Stim驱动 | Stim | DriverStim | 0.0.1 | 专用量子模拟器 | 10 | cmss | √ | Stim驱动 |
| WY-中科酷原-汉原1 中性原子驱动 | 中科酷原 | DriverWuyueHanyuan1 | 0.0.1 | 中性原子 | 100 | cmss | √ | WY-中科酷原-汉原1 中性原子驱动 |
| WY-中科酷原-汉原1 中性原子驱动-Sim | 中科酷原 | DriverWuyueHanyuan1Sim | 0.0.1 | 中性原子 | 25 | cmss | √ | WY-中科酷原-汉原1 中性原子驱动-Sim |
| 中科酷原-汉原1 中性原子驱动 | 中科酷原 | DriverHanyuan1 | 0.0.1 | 中性原子 | 100 | cmss | √ | 中科酷原-汉原1 中性原子驱动 |
| 中科酷原-汉原1-Pulse 中性原子驱动 | 中科酷原 | DriverHanyuan1Pulse | 0.0.1 | 中性原子 | 100 | cmss | √ | 中科酷原-汉原1-Pulse 中性原子驱动 |
| 北京量子院-夸父-Baihua 超导驱动 | 北京量子院 | DriverQuafuBaihua | 0.0.1 | 超导 | 156 | cmss | √ | 北京量子院-夸父-Baihua 超导驱动 |
| 北京量子院-夸父-Dongling 超导驱动 | 北京量子院 | DriverQuafuDongling | 0.0.1 | 超导 | 84 | cmss | √ | 北京量子院-夸父-Dongling 超导驱动 |
| 北京量子院-夸父-Hongluo 超导驱动 | 北京量子院 | DriverQuafuHongluo | 0.0.1 | 超导 | 84 | cmss | √ | 北京量子院-夸父-Hongluo 超导驱动 |
| 北京量子院-夸父-Haituo 超导驱动 | 北京量子院 | DriverQuafuHaituo | 0.0.1 | 超导 | 84 | cmss | √ | 北京量子院-夸父-Haituo 超导驱动 |
| 北京量子院-夸父-Ling 超导驱动 | 北京量子院 | DriverQuafuLing | 0.0.1 | 超导 | 112 | cmss | √ | 北京量子院-夸父-Ling 超导驱动 |
| 北京量子院-夸父-Shenglian 超导驱动 | 北京量子院 | DriverQuafuShenglian | 0.0.1 | 超导 | 84 | cmss | √ | 北京量子院-夸父-Shenglian 超导驱动 |
| 启科量子 AbaQu100 离子阱驱动 | 启科量子 | DriverQudoorAbaQu100 | 0.0.1 | 离子阱 | 20 | cmss | √ | 启科量子 AbaQu100 离子阱驱动 |
| 国仪量子-离子阱驱动 | 国仪量子 | DriverCiqtekIon1 | 0.0.1 | 离子阱 | 5 | dummy | × | 国仪量子 离子阱驱动 |
| 国基量子 百花 超导驱动 | 国基量子 | DriverCetcBaihua | 0.0.1 | 超导 | 156 | cmss | √ | 国基量子 百花 超导驱动 |
| 幺正量子-UQC-Matrix2 离子阱驱动 | 幺正量子 | DriverUQCMatrix2 | 0.0.1 | 离子阱 | 5 | cmss | × | 幺正量子-UQC-Matrix2 离子阱驱动 |
| 玻色量子-天工100 光量子伊辛机驱动 | 玻色量子 | DriverTiangong100 | 0.0.1 | 光量子 | 100 | cmss_qubo | × | 玻色量子-天工100 光量子伊辛机驱动 |
| 玻色量子-天工1000光量子伊辛机驱动-V2 | 玻色量子 | DriverTiangong1000V2 | 0.0.1 | 光量子 | 1000 | dummy | √ | 玻色量子-天工1000光量子伊辛机驱动-V2 |
| 玻色量子-天工550光量子伊辛机驱动-V2 | 玻色量子 | DriverTiangong550V2 | 0.0.1 | 光量子 | 550 | dummy | √ | 玻色量子-天工550光量子伊辛机驱动-V2 |
| 逻辑比特 AGate-100 超导驱动 | 逻辑比特 | DriverLqAGate100 | 0.0.1 | 超导 | 101 | cmss | √ | 逻辑比特 AGate-100 超导驱动 |
| 逻辑比特 MQ02 超导脉冲驱动 | 逻辑比特 | DriverLqMQ02Pulse | 0.0.1 | 超导 | 17 | cmss | √ | 逻辑比特 MQ02 超导脉冲驱动 |
| 逻辑比特 MQ02 超导驱动 | 逻辑比特 | DriverLqMQ02 | 0.0.1 | 超导 | 24 | cmss | √ | 逻辑比特 MQ02 超导驱动 |
| 逻辑比特 QZ01-repetition_code 超导驱动 | 逻辑比特 | DriverLqQZ01RepetitionCode | 0.0.1 | 超导 | 17 | cmss | √ | 逻辑比特 QZ01-repetition_code 超导驱动 |
| 逻辑比特 QZ01-surface_code 超导驱动 | 逻辑比特 | DriverLqQZ01SurfaceCode | 0.0.1 | 超导 | 17 | cmss | √ | 逻辑比特 QZ01-surface_code 超导驱动 |
| 逻辑比特 QZ02 超导驱动 | 逻辑比特 | DriverLqQZ02 | 0.0.1 | 超导 | 20 | cmss | × | 逻辑比特 QZ02 超导驱动 |
| 逻辑比特 QZ03 超导驱动 | 逻辑比特 | DriverLqQZ03 | 0.0.1 | 超导 | 34 | cmss | √ | 逻辑比特 QZ03 超导驱动 |
| 量旋科技 SQC-25 云平台超导驱动 | 量旋科技 | DriverSpinqSqc25 | 0.0.1 | 超导 | 25 | cmss | √ | 量旋科技 SQC-25 云平台超导驱动 |
| 量旋科技 三角座 核磁量子计算机驱动 | 量旋科技 | DriverSpinQTriangulum | 0.0.1 | 核磁共振 | 3 | cmss | √ | 量旋科技 三角座 核磁量子计算机驱动 |
| 量旋科技 双子座 核磁驱动 | 量旋科技 | DriverSpinQGemini | 0.0.1 | 核磁共振 | 2 | cmss | √ | 量旋科技 双子座 核磁驱动 |
| 量旋科技-大熊座-S25 超导量子计算机驱动 (RPC版本) | 量旋科技 | DriverSpinQRpc | 0.0.1 | 超导 | 57 | cmss | √ | 量旋科技-大熊座-S25 超导量子计算机驱动 (RPC版本) |

上表也可以通过QCOS系统命令行查看：

```bash
# qcos-cli list-drivers
```

# 依赖库兼容性

参见pyproject.toml和requirements/venv-configs.toml中定义的Python第三方包版本，建议在容器环境或者venv虚拟环境下运行
