# 人工智能平台 PAI

人工智能平台 PAI（Platform of Artificial Intelligence）是阿里云面向企业客户和开发者的一站式 AI 研发平台，覆盖模型开发、模型训练和模型部署。官方资料将核心能力概括为 DSW 交互式建模、Designer 拖拽式可视化建模、DLC 分布式训练和 EAS 模型在线部署（[什么是人工智能平台 PAI](https://help.aliyun.com/zh/pai/product-overview/what-is-machine-learning-platform-for-ai)）。本入口聚焦已整理的 PAI 工作空间、DSW 实例与签名注册 ROS 资源：`ALIYUN::PAI::Workspace` 创建工作空间，`ALIYUN::PaiDswApi::Instance` 创建交互式建模实例，`DATASOURCE::PaiDswApi::Instance` 查询已有实例，`ALIYUN::PAIPlugin::Signature` 注册签名；PAI 还有其他能力与资源，不能因本入口未展开而推断其不存在。

## 核心选型

下表已链接本目录全部专题（DSW 创建、只读查询、工作空间内可见性、能力选型、字段核对，以及签名注册）。按业务目标直接打开对应专题即可，不需要再用 ROS 类型名做全库检索来寻找页面。

| 业务目标 | 采用 | 判断要点 |
| --- | --- | --- |
| 需要由本栈创建 DSW 所属的 PAI 工作空间 | `ALIYUN::PAI::Workspace` | 创建协作工作空间；复用已有或同栈创建按生命周期所有权选择。DSW 通过 `WorkspaceId` 关联且归属不允许更新；工作空间也是 `Accessibility` 的可见范围边界，见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)与[选择 PAI-DSW 工作空间内可见性](knowledge://clouds/aliyun/products/pai/choose-dsw-visibility.md)。 |
| 需要注册业务签名，并由资源栈登记注册结果 | `ALIYUN::PAIPlugin::Signature` | 名称与申请说明须创建前定稿，创建成功不等于已生效；无默认值参数用省略 `Default` 表达必填，未点名时不要额外写 `Required`，细节见[注册 PAI 业务签名](knowledge://clouds/aliyun/products/pai/register-pai-signature.md)。 |
| 需要新的交互式建模环境，并由资源栈管理实例生命周期 | `ALIYUN::PaiDswApi::Instance` | 创建前确定规格、镜像与实例名，再按业务决定工作空间、网络、数据集等配置，见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。 |
| 为 DSW 开发机选择工作空间内可见性 | `ALIYUN::PaiDswApi::Instance` 的可选属性 `Accessibility` | 个人实验或只要求自己及管理员可见选 `PRIVATE`；需要工作空间所有用户可见选 `PUBLIC`。`PUBLIC` 不等于公网开放或角色授权；默认值证据不足时保持未知，见[选择 PAI-DSW 工作空间内可见性](knowledge://clouds/aliyun/products/pai/choose-dsw-visibility.md)。 |
| 已持有实例 ID，只需把只读信息引入当前栈 | `DATASOURCE::PaiDswApi::Instance` | 只读查询，不创建或修改实例；唯一必填输入是 `InstanceId`，必填集合与输出集合已核实、无需在线复核，见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。 |
| 在 DSW、Designer、DLC、EAS 之间选择业务入口 | 先做产品能力选型 | DSW 实例不能替代可视化建模、分布式训练或在线部署，见[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)。 |
| 字段结构、输出或运行时取值不确定 | 分清资料类型 | ROS schema 回答怎么写，产品文档回答该不该用，运行时查询回答当前账号有哪些可用值；专题已核实的字段结论可直接使用、无需在线复核，未覆盖或冲突时再向外查询，在线失败不反复重试同一来源，见[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)。 |

## 关键约束

- 注册 `ALIYUN::PAIPlugin::Signature` 时，`Name` 必填、`Description` 可选，且两者均不允许更新，不得先用占位名称创建再改名或补写申请说明；输出集合、`Reason` 的输出属性与生效边界见[注册 PAI 业务签名](knowledge://clouds/aliyun/products/pai/register-pai-signature.md)（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paiplugin-signature)）。
- 创建实例与查询已有实例对应不同生命周期：前者由资源栈拥有创建生命周期，后者保持只读语义；不要为了读取信息而新建实例，也不要把创建资源配置复制到数据源。
- 资源类型以调用方明确指定的产品与资源模式（创建或只读查询）为准；调用方已点名目标资源时，点名映射即完整交付清单，场景开场白与业务名词只是背景，不构成追加其他产品资源或其输入参数的依据。选型边界见[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)，绑定与来源边界见[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)。
- 创建 DSW 实例时，`EcsSpec`、`ImageUrl`、`InstanceName` 均为必填 `String`。`InstanceName` 仅允许字母、数字和下划线，长度 1–27，精确 `AllowedPattern` 见创建专题；经参数传入时，调用方取值仍须满足该约束（[ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)）。
- `EcsSpec` 与 `ImageUrl` 的可用取值不在本入口枚举；由调用方提供，或在[PAI 官方文档](https://help.aliyun.com/zh/pai/)与官方资源页中确认。不要按 ECS 常见规格或任意镜像地址推断 DSW 可用值。
- 工作空间、用户 VPC、数据集、环境变量、标签和保存行为按业务启用；复用已有资源与同栈创建配套资源的选择见创建专题。
- 并非所有配置都能创建后再改：`WorkspaceId`、`UserVpc`、`EnvironmentVariables`、`Labels`、`SaveImage` 不允许更新，须在创建前定稿；允许更新的属性与变更边界见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。
- 实例通过 `WorkspaceId` 归属 PAI 工作空间（关联 `ALIYUN::PAI::Workspace`），工作空间同时是可见范围的边界；`WorkspaceId` 不允许更新，归属须在创建前确定。复用已有工作空间还是同栈创建见创建专题。
- 数据源唯一必填输入是 `InstanceId`；`RefreshOptions` 只控制查询时机，不表达实例创建、修改或删除意图，取值与默认值见查询专题（[数据源资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-paidswapi-instance)）。
- 两类资源的输出集合不同：在这两类 ROS 资源中，访问地址、`EnvironmentVariables` 与 `UserVpc` 仅创建资源提供，数据源不提供；`PaymentType` 是输出属性，不是输入属性。完整输出差异见查询专题。
- `Ref` 创建资源返回实例 `InstanceId`；`Ref` 数据源可能返回 `String | Null`。条件化数据源与引用它的输出应使用同一 `Condition`。
- 字段核对与文档阅读不能证明规格库存、账号权限、配额、部署结果或运行时健康；这些属于运行时验证范围。

## 相关 Wiki

- [阿里云产品导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)
