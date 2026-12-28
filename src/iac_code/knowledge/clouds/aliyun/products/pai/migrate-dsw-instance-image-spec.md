# 迁移在用 PAI-DSW 实例的镜像与规格

在用 DSW 开发机（云端 IDE 开发环境）需要更换镜像 `ImageUrl` 或调整 ECS 规格 `EcsSpec` 时读本页，属配置迁移与既有资源保护决策。新建实例的必填输入与依赖见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)；只持有实例 ID、只需读取信息时走[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)，数据源只读，不表达变更。

## 先判定所有权与变更路径

- **实例由本栈 `ALIYUN::PaiDswApi::Instance` 创建并管理**：保留原资源、实例 ID 与既有引用。官方资源定义标注 `ImageUrl`、`EcsSpec` 均为必填 `String` 且允许更新（[ALIYUN::PaiDswApi::Instance 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)）。仅因这两项变化时，改 `Properties.ImageUrl`/`Properties.EcsSpec` 或其参数来源后更新栈是默认评估路径；不把删除重建当默认方案（会替换在用实例，引入旧环境处置与新生命周期问题），也不把资源改成数据源来「重试」。
- **实例在栈外，仅由 `DATASOURCE::PaiDswApi::Instance` 只读引入**：数据源不创建、修改或重启实例，改模板不会变更该实例。变更走 PAI 控制台实例详情的「实例配置 → 变更配置」（可改资源信息、环境信息与网络配置）或对应操作文档（[访问 DSW 实例](https://help.aliyun.com/zh/pai/access-dsw-instance)）；把栈外实例导入或接管进本栈的路径当前资料未核实，不在此推断。
- **目标规格可能跨资源类型**：DSW 实例创建后不支持修改资源类型，专属资源与公共资源之间不能互改（[DSW 常见问题](https://help.aliyun.com/zh/pai/faq-about-dsw)）。先确认目标规格仍属当前资源类型；跨资源类型不属于仅改 `EcsSpec` 的栈更新路径，按下文「官方明确需要新建实例的例外」处理。

## 对照允许更新标注

同一官方属性表对顶层属性的标注（来源同上资源定义）：**允许更新**的有 `InstanceName`、`ImageUrl`、`EcsSpec`、`Accessibility`、`Datasets`；**不允许更新**的有 `EnvironmentVariables`、`WorkspaceId`、`Labels`、`SaveImage`、`UserVpc`。同批变更夹带不允许更新的字段时，不套用镜像/规格的允许更新结论；其栈更新处理（替换、报错或其他）当前资料未核实，按[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)确认，既不默认整栈删除重建，也不默认原地生效。字段语义见创建专题与[配置与排查 PAI-DSW 实例标签](knowledge://clouds/aliyun/products/pai/troubleshoot-dsw-instance-labels.md)。

**父属性与子字段的标注分开读**：同一官方资源页的嵌套语法表另有标注——`UserVpc` 本身标为不允许更新，其 `VpcId`、`SecurityGroupId` 子字段却标为允许更新；`Datasets` 及其 `DatasetId`、`MountPath` 子字段两级均标为允许更新。子字段标为允许更新不能推断整块嵌套配置可原地更新，父属性标为不允许更新也不说明其子字段取值在栈更新中如何生效。两级标注不一致、或该嵌套路径的更新方式未核实时，按[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)确认；不据单级标注承诺原地生效，也不据单级标注断定必须删除重建。

## 重启与系统盘影响

变更前确认停机和数据保留条件。

PAI 官方文档已核实的服务影响（[DSW 常见问题](https://help.aliyun.com/zh/pai/faq-about-dsw)、[访问 DSW 实例](https://help.aliyun.com/zh/pai/access-dsw-instance)）：

- **运行中变更规格**：实例运行中经控制台变更规格，更新操作会立即重启实例，变更前先保存实例中的内容。
- **云盘系统盘**（公共资源组创建的实例，以及选择云盘作系统盘的通用资源实例）：重启不丢失数据，pip 安装的包与代码文件保留；变更规格不丢失系统盘数据；更换镜像可能重置系统盘内容，挂载的数据集与 OSS 数据不受影响，变更前把系统盘上的代码与数据复制或移动到数据集/OSS；停止时未扩容的云盘超过 15 天未启动会被清空且无法恢复，扩容过或停止未超 15 天则不丢失。
- **临时存储作系统盘**：两种情形都按临时存储对待——专有资源组实例未挂载数据集时系统盘用作临时存储，停止或删除后数据删除且无法恢复（[访问 DSW 实例](https://help.aliyun.com/zh/pai/access-dsw-instance)）；通用资源实例选择临时存储作系统盘时，不论 AI 资源组是否配有预付费云盘，停止、重启、变更规格或更换镜像都会丢失系统盘数据（[DSW 常见问题](https://help.aliyun.com/zh/pai/faq-about-dsw)）。
- **停机成本与环境保护**：扩容过系统盘的实例停止后系统盘仍持续计费，只有删除实例才停止全部计费，不要为迁移长期停机。需要保留运行环境时，可先用控制台「制作镜像」把当前环境保存为自定义镜像（保存到容器镜像服务 ACR），或把代码与数据移到挂载数据集/OSS。

`SaveImage` 只决定保存环境后是否关闭实例，不是迁移保护或计费开关，且官方标注不允许更新（取值与保存行为见创建专题，计费判别见[选择 PAI-DSW 实例计费方式](knowledge://clouds/aliyun/products/pai/choose-dsw-instance-billing.md)）。

以上是 PAI 服务操作层面已核实的影响；ROS 栈更新是否按与控制台相同的时序编排停止/重启，当前资料未核实，保持未知：执行前后按 ROS 更新事件与 PAI 操作文档核对实际影响，不据「允许更新」承诺无中断切换或环境自动保留，也不推断具体停机时长。

## 官方明确需要新建实例的例外

「不默认删除重建」针对的是仅镜像/规格变化的栈更新路径。下列情形官方文档给出的就是新建实例路径，不要靠改 `EcsSpec`/`ImageUrl` 硬套（[DSW 常见问题](https://help.aliyun.com/zh/pai/faq-about-dsw)）：

- **跨资源类型**：实例创建后不支持修改资源类型，专属资源与公共资源不能互改。需要另一资源类型才具备的能力（如 SSH 配置要求公共资源）时，官方给出的是改用 proxyclient 访问，或重新创建符合要求的实例，而不是原地改规格。
- **系统盘缩容**：DSW 实例磁盘不支持缩容。官方路径是先把原实例制作成自定义镜像，建议先停止原实例以避免计算资源费用，再用新镜像创建实例并验证环境无误，最后释放（删除）原实例以彻底停止计费；删除前备份数据。

新实例验证通过后再释放原实例。

## 核对目标镜像与规格

目标 `ImageUrl`、`EcsSpec` 的可用取值属运行时问题，核对入口与判别（`ListImages`、`ListEcsSpecs`，可用规格受账号、地域和工作空间等条件影响）见创建专题。调用方已提供并核实的取值直接采用；未提供或未核实时先按该专题查询确认，不把任意镜像 URL 或常见 ECS 规格当作可用取值。迁移不改变必填集合（`EcsSpec`、`ImageUrl`、`InstanceName`），`InstanceName` 的命名约束仍适用。

## 变更前核对清单

1. **所有权与最小变更**：确认目标实例由本栈资源管理；保留原资源逻辑 ID、实例 ID 与输出引用，不切换到数据源，也不把删除重建当默认方案（例外见「官方明确需要新建实例的例外」一节）。
2. **变更前基线**：记录实例当前 `ImageUrl`、`EcsSpec`、`InstanceName`、`WorkspaceId` 等取值，作为变更后比对与必要时把属性改回原取值的依据；改回原取值不等于恢复已丢失的环境或数据。调用方已给出现状或已有栈输出时直接采用，需要回读时按 `InstanceId` 走数据源只读查询（输出集合见查询专题），不为回读改写或删除创建资源。
3. **变更范围**：列出本次实际变更的属性并对照允许更新标注；仅 `ImageUrl`/`EcsSpec` 走栈更新评估，夹带不允许更新字段时单独核对其变更方式。
4. **保留既有配置**：必填 `InstanceName` 与既有工作空间、网络、数据集绑定不因迁移丢失，也不把数据源输入混入创建资源。
5. **目标取值与资源类型**：新镜像/规格已按运行时入口核实可用，且目标规格仍属当前资源类型；跨资源类型或系统盘缩容按「官方明确需要新建实例的例外」先建、验证后再释放原实例。
6. **数据与窗口**：确认系统盘类型（云盘/临时存储）与运行状态，按「重启与系统盘影响」一节判断重启、镜像重置与清空风险；变更前保存环境或把数据移到数据集/OSS，安排业务可接受的重启/维护窗口。
7. **服务影响**：停机、重启与环境保留已按官方 FAQ/操作文档核实，或明确列为待确认项。
8. **绑定与下游引用**：换用新输入来源承载规格/镜像时，按创建专题的改绑规则处理（属性绑到点名输入、原参数声明保留、其余参数与字段原样保留）；`EcsSpec`、`ImageUrl` 不误绑业务开关或其他字段；下游 `Ref`/`Fn::GetAtt` 仍指向该资源逻辑 ID，资源与引用其输出的输出项沿用同一 `Condition`，门槛按条件表达式而非条件名选定（见创建专题）。
9. **变更后回读**：用 `Fn::GetAtt` 取 `ImageUrl`/`EcsSpec`/`InstanceId` 确认变更落在原实例；需要回读栈外现状时用数据源按 `InstanceId` 查询，`RefreshOptions` 默认 `Never`，需显式 `Always` 才在栈更新时重新查询（见查询专题）。

## 更新失败时的处理

- 更新失败时先核对字段绑定与必填缺失、目标取值可用性、资源类型/系统盘/运行状态前提；实例仍在时先保护现有环境与数据，回读现状再决定下一步。
