# 人工智能平台 PAI

人工智能平台 PAI（Platform of Artificial Intelligence）是阿里云一站式 AI 研发平台，覆盖模型开发、训练与部署：DSW 提供云端 IDE（Notebook/VSCode）交互式建模开发机，DLC 提交分布式或单机训练作业（无需手动购买机器和配置环境，用法与本地训练脚本一致），Designer 拖拽式可视化建模，EAS 部署在线推理服务，Model Gallery 封装 DLC 与 EAS 零代码训练部署开源大模型（[什么是人工智能平台 PAI](https://help.aliyun.com/zh/pai/product-overview/what-is-machine-learning-platform-for-ai)）。本入口聚焦 DSW 实例、工作空间与成员，并索引 PAIPlugin 签名注册与既有签名变更排查。

## 核心选型

| 业务目标 | 采用 | 判断要点 |
| --- | --- | --- |
| 零代码快速训练并部署开源大模型 | Model Gallery（封装 DLC 与 EAS） | 不必先新建 DSW 实例再自行串联训练与部署；判别与 ROS 覆盖边界见[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)。 |
| 已有本地训练脚本，只提交单机或分布式训练任务，无需交互式调试 | DLC 训练作业，不新建 DSW 实例 | 判别轴是是否需要 Notebook/VSCode 交互式开发调试，不是单机/分布式；无需交互式调试的单机训练同样走 DLC。判定走 DLC 即结束选型，不进入创建字段或资源定义核对，细则见[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)。 |
| 需要云端 IDE 交互式开发调试，由资源栈管理实例生命周期 | `ALIYUN::PaiDswApi::Instance` | 创建 DSW 实例并由本栈拥有其生命周期；必填输入、工作空间/网络/数据集依赖、输出与配置排查见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)；企业标签键值排查见[配置与排查 PAI-DSW 实例标签](knowledge://clouds/aliyun/products/pai/troubleshoot-dsw-instance-labels.md)。 |
| 在用 DSW 实例更换镜像或调整 ECS 规格 | 先评估栈更新，不默认删除重建 | `ImageUrl`、`EcsSpec` 官方标注必填且允许更新，仅这两项变化时栈更新是默认评估路径；允许更新≠已核实不中断或自动保留环境。所有权判别、已核实的重启/系统盘影响、官方明确需新建实例的例外与变更前核对清单见[迁移在用 PAI-DSW 实例的镜像与规格](knowledge://clouds/aliyun/products/pai/migrate-dsw-instance-image-spec.md)。 |
| 已持有实例 ID，只需把只读信息引入当前栈 | `DATASOURCE::PaiDswApi::Instance` | 只读查询单个已有实例，不创建、修改或重启实例；唯一必填输入 `InstanceId`，参数声明范围、刷新策略、结果过期排查与输出边界见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。 |
| 需要实例归属的 PAI 工作空间 | `ALIYUN::PAI::Workspace` 或复用已有工作空间 | 工作空间是实例归属与可见性的作用范围，实例经 `WorkspaceId` 关联；同栈创建还是传入已有 ID 按生命周期所有权判断，必填字段与创建后不可更新的字段见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。 |
| 向工作空间添加协作者或调整成员角色 | `ALIYUN::PAI::Member` | 把已有用户加入工作空间，不创建工作空间或实例；`UserId`、`WorkspaceId`、`Roles` 均必填，`Roles` 为列表、长度 0–7，空列表合法且允许更新，仅调角色不必重建；`UserId`/`WorkspaceId` 不允许更新。依赖与更新边界见[管理 PAI 工作空间成员](knowledge://clouds/aliyun/products/pai/manage-workspace-members.md)。 |
| 为 DSW 实例选择计费方式（创建或复用） | 按负载时长与稳定性判别，不默认按量 | 长期稳定负载选包年包月更省，短期或不确定负载选按量，适用模块均含 DSW；适用条件、资源包边界与复用核对见[选择 PAI-DSW 实例计费方式](knowledge://clouds/aliyun/products/pai/choose-dsw-instance-billing.md)。 |
| 首次注册签名，或已注册签名后要改名称/说明 | 先分流：首次注册用 `ALIYUN::PAIPlugin::Signature`，既有签名变更先核官方路径 | `Name` 必填、`Description` 可选，二者均不允许更新；常见故障与配置排查、输出解读与未知边界见[注册与变更 PAI 签名](knowledge://clouds/aliyun/products/pai/register-and-change-pai-signature.md)。 |

## 查阅路径（按决策先后）

1. **已点名资源类型与创建/只读语义**：按上表直达专题。新建或配置 DSW 读创建专题；只读查询与输出过期排查读查询专题；保存后实例意外关闭读创建专题；变更在用实例镜像/规格加读迁移专题；标签问题加读标签专题；工作空间复用或同栈创建见创建专题；新增成员或调整角色读成员专题；签名注册或变更读签名专题；模块未定才读能力选型专题，计费未定才读计费专题。专题已覆盖类型串、必填集合与类型、命名约束、输出属性与引用写法；同一结论不重复核对通用 ROS 语法或参数规范。类型串与专题路径以本页为准；不再全库检索类型名或大小写变体来确认资源是否存在。
2. **未点名资源或模块**：先按上表 DLC 行的交互式开发调试判别轴定模块，再按该模块所在行直达专题。
3. **仅未覆盖、冲突或运行时取值**才读[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)，按其顺序选择官方资源页/`GetResourceType`、产品文档或运行时查询；已覆盖字段直接采用专题结论。「再保险」不是外查理由；检索临时失败不推翻已覆盖结论，也不证明资源不存在，重试与缺失处理见该专题。

## 关键约束

- **创建与只读靠类型前缀区分**：`ALIYUN::PaiDswApi::Instance` 创建并由本栈管理实例，`DATASOURCE::PaiDswApi::Instance` 只读查询已有实例；类型末段相同，语义靠 `ALIYUN::`/`DATASOURCE::` 前缀区分，必填输入与可用输出集合也不同（差异见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)）。
- **可见性以工作空间为范围（仅创建资源）**：`Accessibility` 的作用范围是实例关联的工作空间，`PUBLIC` 不是工作空间外公开访问；取值选择与生效条件见创建专题。
- **保存环境≠继续运行（仅创建资源）**：`SaveImage` 决定保存环境后是否关闭实例，不是计费或迁移保护开关；取值选择与意外关闭排查见创建专题。
- **`Instance` 只是类型末段**：既不是属性名也不是资源逻辑 ID；实例 ID 的属性名是 `InstanceId`，`Ref` 创建资源返回它，输出与引用边界见创建与查询专题。
- **栈更新后查询输出仍旧值，先核对刷新策略再动实例（仅数据源）**：栈外已改规格、镜像或计费而本栈更新后输出仍旧，先确认该输出取自数据源的 `Fn::GetAtt` 返回值，再按 `RefreshOptions` 归因——缺省 `Never` 时更新栈从不重查，属预期行为而非查询失败；要每次栈更新都重查现状，改的是数据源的 `RefreshOptions`（设为 `Always`）而不是实例属性，且只读查询不能据此修改或重建实例。判别步骤与回读现状的时点边界见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。

## 相关 Wiki

- [阿里云产品导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)、[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：条件部署、资源引用、常用函数、AssociationProperty 等通用语法，仅当调用方要求且本组专题未覆盖时读取；DSW 字段、输出与引用写法已由专题覆盖，这两页不是复核入口。
