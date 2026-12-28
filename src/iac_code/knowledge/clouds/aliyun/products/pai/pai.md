# 人工智能平台 PAI

PAI 覆盖模型开发、训练与部署。Designer 用于可视化建模，EAS 提供在线推理。详见[人工智能平台 PAI](https://help.aliyun.com/zh/pai/product-overview/what-is-machine-learning-platform-for-ai)。

## 核心选型

| 业务目标 | 采用 | 判断要点 |
| --- | --- | --- |
| 零代码快速训练并部署开源大模型 | Model Gallery（封装 DLC 与 EAS） | 不必先新建 DSW 实例再自行串联训练与部署；判别与 ROS 覆盖边界见[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)。 |
| 已有训练脚本，只提交训练任务 | DLC | 单机和分布式训练均可直接提交。需要 Notebook 或 VSCode 交互式调试时另选 DSW。详见[模块选择](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)。 |
| 需要云端 IDE 交互式开发调试，由资源栈管理实例生命周期 | `ALIYUN::PaiDswApi::Instance` | 创建 DSW 实例并由本栈拥有其生命周期；必填输入、工作空间/网络/数据集依赖、输出与配置排查见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)；企业标签键值排查见[配置与排查 PAI-DSW 实例标签](knowledge://clouds/aliyun/products/pai/troubleshoot-dsw-instance-labels.md)。 |
| 在用实例更换镜像或调整 ECS 规格 | 先评估栈更新 | `ImageUrl` 与 `EcsSpec` 均可更新。先核对所有权、重启和系统盘影响，见[镜像与规格变更](knowledge://clouds/aliyun/products/pai/migrate-dsw-instance-image-spec.md)。 |
| 已持有实例 ID，只需把只读信息引入当前栈 | `DATASOURCE::PaiDswApi::Instance` | 只读查询单个已有实例，不创建、修改或重启实例；唯一必填输入 `InstanceId`，参数声明范围、刷新策略、结果过期排查与输出边界见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。 |
| 需要实例归属的 PAI 工作空间 | `ALIYUN::PAI::Workspace` 或复用已有工作空间 | 工作空间是实例归属与可见性的作用范围，实例经 `WorkspaceId` 关联；同栈创建还是传入已有 ID 按生命周期所有权判断，必填字段与创建后不可更新的字段见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。 |
| 向工作空间添加协作者或调整成员角色 | `ALIYUN::PAI::Member` | 把已有用户加入工作空间，不创建工作空间或实例；`UserId`、`WorkspaceId`、`Roles` 三项必填，`Roles` 为列表、长度 0–7（必填≠至少一个角色，空列表合法）且允许更新，仅调角色不必重建；`UserId`/`WorkspaceId` 不允许更新，栈处理方式未核实。依赖、返回值与更新边界见[管理 PAI 工作空间成员](knowledge://clouds/aliyun/products/pai/manage-workspace-members.md)。 |
| 为 DSW 实例选择计费方式（创建或复用） | 按负载时长与稳定性判别，不默认按量 | 长期稳定负载选包年包月更省，短期或不确定负载（测试、突发、初期项目）选按量，两者适用模块均含 DSW；适用条件、资源包边界与复用核对见[选择 PAI-DSW 实例计费方式](knowledge://clouds/aliyun/products/pai/choose-dsw-instance-billing.md)。 |

## 模板生成与校验

生成或校验 ROS 模板前先加载 `iac-aliyun` 技能。已指定资源类型时直接查对应专题。模块未定时，先判断是否需要交互式开发调试。已核实的类型、字段、约束与输出直接采用。未覆盖、资料冲突或涉及运行时取值时，按[资源定义与取值核对](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)查询。

## 关键约束

- **创建与只读靠类型前缀区分**：`ALIYUN::PaiDswApi::Instance` 创建并由本栈管理实例，`DATASOURCE::PaiDswApi::Instance` 只读查询已有实例；类型末段相同，语义靠 `ALIYUN::`/`DATASOURCE::` 前缀区分，必填输入与可用输出集合也不同（差异见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)）。
- **可见性以工作空间为范围（仅创建资源）**：`Accessibility` 的作用范围是实例关联的工作空间，`PUBLIC` 不是工作空间外公开访问；取值选择与生效条件见创建专题。
- **保存环境≠继续运行（仅创建资源）**：`SaveImage` 决定保存环境后是否关闭实例，不是计费或迁移保护开关；取值选择与意外关闭排查见创建专题。
- **`Instance` 只是类型末段**：既不是属性名也不是资源逻辑 ID；实例 ID 的属性名是 `InstanceId`，`Ref` 创建资源返回它，输出与引用边界见创建与查询专题。
- **输出仍是旧值**：核对数据源的 `Fn::GetAtt` 引用和 `RefreshOptions`。默认 `Never` 沿用上次查询结果，设为 `Always` 才会在每次栈更新时重查。详见[实例查询与刷新](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。

## 相关 Wiki

- [阿里云产品导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)、[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)用于核对条件部署、资源引用、常用函数和参数关联等通用要求。DSW 专题负责说明产品字段与输出。
