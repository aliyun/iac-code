# 人工智能平台 PAI

人工智能平台 PAI（Platform of Artificial Intelligence）是阿里云面向企业客户和开发者的一站式 AI 研发平台，覆盖模型开发、模型训练和模型部署。官方资料将核心能力概括为 DSW 交互式建模、Designer 拖拽式可视化建模、DLC 分布式训练和 EAS 模型在线部署（[什么是人工智能平台 PAI](https://help.aliyun.com/zh/pai/product-overview/what-is-machine-learning-platform-for-ai)）。本入口聚焦已整理的 DSW 实例 ROS 资源：`ALIYUN::PaiDswApi::Instance` 创建交互式建模实例，`DATASOURCE::PaiDswApi::Instance` 查询已有实例；PAI 还有其他能力与资源，不能因本入口未展开而推断其不存在。

## 核心选型

| 业务目标 | 采用 | 判断要点 |
| --- | --- | --- |
| 需要新的交互式建模环境，并由资源栈管理实例生命周期 | `ALIYUN::PaiDswApi::Instance` | 创建前确定规格、镜像与实例名，再按业务决定工作空间、网络、数据集等配置，见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。 |
| 需要按企业统一规范为 DSW 实例设置 `Labels`，或引入标签后模板校验、创建失败 | 先做标签键值排查 | `Labels` 不是任意键值文本；这些条件适用于该创建资源的 `Properties.Labels` 输入，会直接影响模板校验或创建结果。创建前核对清单、常见违规写法与失败定位见[配置与排查 PAI-DSW 实例标签](knowledge://clouds/aliyun/products/pai/troubleshoot-dsw-instance-labels.md)（[ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)）。 |
| 已持有实例 ID，只需把只读信息引入当前栈 | `DATASOURCE::PaiDswApi::Instance` | 只读查询，不创建或修改实例；必填输入是 `InstanceId`，见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。 |
| 需要实例归属的 PAI 工作空间 | `ALIYUN::PAI::Workspace` 或复用已有工作空间 | 实例经 `WorkspaceId` 归属工作空间；同栈创建还是传入已有 ID 的判断与工作空间必填字段见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。 |
| 在 DSW、Designer、DLC、EAS 之间选择业务入口 | 先做产品能力选型 | DSW 实例不能替代可视化建模、分布式训练或在线部署，见[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)。 |
| 字段结构、输出或运行时取值不确定 | 分清资料类型并按已定生命周期选专题 | 已确定创建或只读查询时先读对应专题；仅需要比较输出边界、资源语义或资料冲突时再读另一专题。ROS schema 回答怎么写，产品文档回答该不该用，运行时查询回答当前账号有哪些可用值，见[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)。 |

## 关键约束

- 创建实例与查询已有实例对应不同生命周期：前者由资源栈拥有创建生命周期，后者保持只读语义；不要为了读取信息而新建实例，也不要把创建资源配置复制到数据源。
- 创建 DSW 实例必须提供 `EcsSpec`、`ImageUrl`、`InstanceName`，实例名有字符与长度约束，经参数传入时调用方取值同样须满足；字段类型、命名正则与可选配置见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)与[ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)。
- `EcsSpec` 与 `ImageUrl` 的可用取值不在本入口枚举；由调用方提供，或在[PAI 官方文档](https://help.aliyun.com/zh/pai/)与官方资源页中确认。不要按 ECS 常见规格或任意镜像地址推断 DSW 可用值。
- 工作空间、用户 VPC、数据集、环境变量、标签、可见性和保存行为按业务启用；复用已有资源与同栈创建配套资源（含 `ALIYUN::PAI::Workspace`、`ALIYUN::ECS::VPC`、`ALIYUN::ECS::SecurityGroup`）的选择见创建专题。
- 数据源必填输入是 `InstanceId`，刷新策略只控制查询时机，不表达实例创建、修改或删除意图；`RefreshOptions` 的枚举与默认行为、`Ref` 返回值边界和同 `Condition` 引用要求见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)与[数据源资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-paidswapi-instance)。
- 两类资源的必填集与输出集合不同：访问地址等输出只能从创建资源获取，`PaymentType` 只能读取不能写入；完整必填与输出对照见查询专题。
- 字段核对与文档阅读不能证明规格库存、账号权限、配额、部署结果或运行时健康；这些属于运行时验证范围。

## 相关 Wiki

- [阿里云产品导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：条件部署、资源引用、常用函数
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数化、AssociationProperty、Label
