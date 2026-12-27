# 日常检查、研究验证与证据冻结

单独运行 `python scripts/check.py` 检查共享算法、配置、数据契约、续跑、Pilot 和 R1 的小型验证，最后运行 mypy。
修改某个专题时把它加到命令中。默认通过只代表上述范围通过。

## 本地入口

```console
python -m pip install -e ".[typecheck]"
python scripts/check.py
python scripts/check.py --profile core r5
python scripts/check.py --profile matching --list
python scripts/check.py --profile dashboard --tests-only
```

`--list` 只加载所选测试并列出名称，不执行测试或恢复文件。
`--tests-only` 省去全源码 mypy，适合单独运行研究验证。测试失败、导入失败或所选的必需验证被跳过均不能算作通过。

| 要验证的范围 | `--profile` 参数 | 使用条件 |
|---|---|---|
| 共享基础与小型参考算例 | `core` | 默认。仅测试可用标准库。含 Python 在原生扩展缺失时的行为 |
| 数学结构与界 | `r5` | 标准库小例使用 R3、R4 的部分函数，不依赖历史配置或 GPU |
| 最大覆盖常规研究，含 R5 | `coverage` | R2、R3、R4 共享实现与输入，保留联合验证。安装数值依赖 |
| 有限改派在线匹配 | `matching` | NumPy 2.3.5、SciPy 1.18.1。只跑小型已知答案与损坏输入 |
| R2 加速与进程管理 | `accel` | 包含 Numba 编译、恢复和无卡进程清退，不执行真实 GPU |
| 全部研究 | `research` | 合并 coverage、matching、accel，核查全部活跃脚本归属 |
| 产品、工具、扩展回归 | `dashboard`、`review`、`checks`、`extended` | 分别覆盖界面服务与比较、审查工具、检查与冻结工具、CLI 端到端及输出校验等 |
| Windows 兼容性 | `platform` | 进程、路径、CSV 与 CLI |
| 全量发现与回归 | `full` | 全部研究依赖，允许已有的平台和可选依赖条件跳过 |

完整研究环境和回归命令如下，CI 研究任务使用 Python 3.12。基础非研究回归仍覆盖 Python 3.11。

```console
python -m pip install -e ".[typecheck,fast-verification]" scipy==1.18.1
python scripts/check.py --profile research --tests-only
python scripts/check.py --profile full
```

仅 R4 DUAL 的预检需要从旧提交恢复缺失的 R2 配置。R2 的跨研究汇总检查和 R3 确认检查使用 R3 配置。
恢复不联网，不覆盖已有输入。若浅克隆缺旧提交，按[贡献指南](../CONTRIBUTING.md#verification)准备缺失配置。
直接调用 unittest 前需自行准备相应输入。`project.ps1 test` 与 `test-fast` 保留原有全量入口和配置准备方式。

安装原生扩展后用 `python scripts/check_rust.py` 验证实际可用性与等价性。
`--profile rust` 单独选择 Python 侧的原生相关测试。真实显卡使用 `--profile cuda --tests-only`，
需要 CUDA、CuPy、可用设备以及适合编译缓存的 ASCII 路径。无卡的进程清退测试只替代缓存初始化。
在独立环境安装 `.[oracle]` 和 `matplotlib==3.11.1` 后运行 `--profile optional --tests-only`，要求求解与绘图都成功。

## 测试归属与远端执行范围

新测试继承模块归属，未知测试模块保守进入核心。将新功能放在相应模块中，避免把耗时的专项测试放入共享模块。
[分组定义](../scripts/check_profiles.py)复用研究入口和辅助脚本的归属。完整研究与完整回归检查
`analysis/` 及在线匹配的活跃脚本，排除独立研究的 `output/` 和 `evidence/` 快照。
专项只检查所选组。共享输入、算法或验证代码有变化时扩大检查范围。

PR 按共同祖先至 head 的完整差异合并范围。保留原有四项状态
`unit tests (ubuntu-latest, Python 3.12)`、`platform tests (windows-latest, Python 3.12)`、
`research verification` 与 `static type check`。Ubuntu 单测通过 `--omit-research` 避免重复执行研究任务。
请勿用该选项代替研究验证。

- 仅新增或修改[允许的普通说明文档](../.github/scripts/classify_ci_changes.py)时，状态说明免跑理由。打包读取的 README、实验设计、匹配协议、配置和夹具均不能靠 Markdown 后缀获得豁免。
- R5 单独验证。在线匹配变更同时检查其 Dashboard 接口。Dashboard 和审查工具变更在 Linux 与 Windows 上覆盖对应专项。修改 `tests/*_browser.cjs` 会选中界面的 Python 回归，浏览器脚本本身仍需单独运行。
- 共享代码、检查系统、未知改动、删除、重命名、异常差异或历史不完整时保守扩大范围。Rust 双平台构建区分契约检查与额外性能诊断。
- main 和手动运行保留六格非研究测试与复现矩阵（Ubuntu、Windows 各 Python 3.11、3.12、3.13），另跑完整研究、静态类型、真实可选求解与绘图，以及双平台 Rust 验证。

## 研究定义与独立复核

新增研究结果入口必须绑定可执行的独立重算、已知答案和损坏/不完整状态拒绝场景。
审查者要实际执行有效和无效输入，并检查验证器不调用生产器的关键计算函数。
读取配置、生成输入和计算稳定身份的共享基础设施应明确说明。

涉及数学定义或认证方法时，另一代理应从原始文献独立核对适用条件、定义、公式和
反例，再与实现比较。记录复核者为代理还是外部领域人员；代理一致不代表外部同行认可，
也不能消除共同的模型或理解错误。

R4 后续需分别检查有效性与紧度：精确小实例上的 G≤O≤U、失效前缀、无效证书、
未完成验证和零分母；LP 另核验数值可行性及保守修正。L5 DUAL 按其专门的对偶定义
核验，不与一般 LP 对偶混用。紧度异常有诊断价值，紧度正常不证明正确。本改动不实现 R4。

## 仅在冻结时保存证据

探索及尚未冻结的数据仍留在本机；没有自动备份，不声称解决冻结前的丢失风险。
报告冻结前，先完成研究验证，在运行说明中记录源码提交、环境、配置、种子、
实际验证命令、结果、失败记录和局限，再显式选择所需文件：

```console
python scripts/freeze_evidence.py prepare --batch example-v1 --file configs/quick.json --file results/example/raw_results.csv --file results/example/instances.csv --notes results/example/run-notes.md --output results/frozen-example-v1
python scripts/freeze_evidence.py publish --snapshot results/frozen-example-v1
```

示例路径需要替换为真实批次。文件选择至少包含实际设计、原始输入/运行结果以及支撑
结论所需的轨迹或汇总；不上传整个 results。工具保存运行说明，但不替代科学验证，
也不因退出码为零就证明说明里的研究结论。

prepare 生成只包含所选证据和 FREEZE.md 的独立 Git 仓库，不发布。
检查文件清单及大小后再 publish；默认目的地是当前 checkout 的 origin。
远端分支名为 `codex/evidence/<batch-id>`。设置该命名空间的禁止删除和非快进规则后，
再进行首次真实冻结。每批次使用新名称，不能覆盖旧证据；修订使用新批次并说明关系。

publish 正常推送后重新读取远端提交，并从远端获取证据树核对，成功才输出 Frozen。
报告引用返回的提交 ID。网络失败保留准备好的本地快照；对同一提交可安全重试。
单文件超过 50 MiB 会失败，必须另行选择经过确认的存储方法，不会静默漏掉大文件。
Git 的对象完整性保护不能代替独立数值验证；源码 tag 也不会保存被忽略的数据。

日常命令的前后对照见[第二轮精简结果](checks_round2.zh-CN.md)。9 月原流程的历史比较见[第一次检查分层](checks_comparison.zh-CN.md)。
