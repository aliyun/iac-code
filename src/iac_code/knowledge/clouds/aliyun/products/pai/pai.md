# 人工智能平台 PAI

人工智能平台 PAI（Platform of Artificial Intelligence）是阿里云面向企业客户和开发者的一站式 AI 研发平台，覆盖模型开发、模型训练和模型部署。官方资料将核心能力概括为 DSW 交互式建模、Designer 拖拽式可视化建模、DLC 分布式训练和 EAS 模型在线部署（[什么是人工智能平台 PAI](https://help.aliyun.com/zh/pai/product-overview/what-is-machine-learning-platform-for-ai)）。本入口聚焦已整理的 PAI 工作空间、成员、DSW 实例与签名注册 ROS 资源：`ALIYUN::PAI::Workspace` 创建工作空间，`ALIYUN::PAI::Member` 添加用户到工作空间，`ALIYUN::PaiDswApi::Instance` 创建交互式建模实例，`DATASOURCE::PaiDswApi::Instance` 查询已有实例，`ALIYUN::PAIPlugin::Signature` 注册签名；PAI 还有其他能力与资源，不能因本入口未展开而推断其不存在。

## 核心选型

按下表的业务目标或故障现象打开对应专题。专题中标注“已核实”的必填输入、取值与输出集合已对照官方资源页，可直接作为 schema 依据；页面未覆盖、摘录截断或来源冲突时，按[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)的资料分工与查询顺序处理；输入绑定、参数类型或输出属性报错时，先分清创建资源与只读数据源各自支持的返回属性。

| 业务目标 | 采用 | 判断要点 |
| --- | --- | --- |
| 需要由本栈创建 DSW 所属的 PAI 工作空间 | `ALIYUN::PAI::Workspace` | 工作空间是 PAI 的协作单元，也是 `Accessibility` 可见范围的边界；名称与环境划分须创建前定稿。复用已有还是同栈创建按生命周期所有权选择，见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。 |
| 把用户加入 PAI 工作空间，或排查加入后仍看不到 DSW 开发机 | `ALIYUN::PAI::Member` | 添加用户到工作空间的创建/配置资源，不是只读查询。`Roles`（列表）、`UserId`、`WorkspaceId` 均必填，仅 `Roles` 允许更新。登记成功不等于开发机可见或已授权，`PRIVATE` 下普通成员本就不可见；分层排查顺序、成员输出核对与常见故障排查见[排查成员加入后看不到 DSW 开发机](knowledge://clouds/aliyun/products/pai/troubleshoot-member-dsw-visibility.md)（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-member)）。 |
| 需要注册业务签名，并由资源栈登记注册结果 | `ALIYUN::PAIPlugin::Signature` | 名称与申请说明须创建前定稿，创建成功不等于已生效；输入绑定、输出与生效边界见[注册 PAI 业务签名](knowledge://clouds/aliyun/products/pai/register-pai-signature.md)。 |
| 需要新的交互式建模环境，并由资源栈管理实例生命周期 | `ALIYUN::PaiDswApi::Instance` | 创建前确定规格、镜像与实例名，再按业务决定工作空间、网络、数据集、环境变量、标签与保存行为，见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。 |
| 为 DSW 开发机选择工作空间内可见性 | `ALIYUN::PaiDswApi::Instance` 的可选属性 `Accessibility` | 只要求自己及管理员可见选 `PRIVATE`；需要工作空间所有用户可见选 `PUBLIC`。`PUBLIC` 不等于公网开放或角色授权；默认值证据不足时保持未知，见[选择 PAI-DSW 工作空间内可见性](knowledge://clouds/aliyun/products/pai/choose-dsw-visibility.md)。 |
| 已持有实例 ID，只需把只读信息引入当前栈 | `DATASOURCE::PaiDswApi::Instance` | 只读查询，不创建或修改实例；唯一必填输入是 `InstanceId`，必填集合与输出集合已对照官方资源页核实，见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。 |
| 在 DSW、Designer、DLC、EAS 之间选择业务入口 | 先做产品能力选型 | DSW 实例不能替代可视化建模、分布式训练或在线部署，见[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)。 |

## 关键约束

- 创建与只读分工：不要为了读取信息而新建实例，也不要把创建资源的配置复制到数据源。两类资源支持的返回属性不同（访问地址类输出仅创建资源提供），引用前先分清资源类型，见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。
- 资源类型以调用方点名的产品与资源模式（创建或只读查询）为准；点名映射即交付范围，场景开场白与业务名词只是背景，不据此追加其他产品资源或其输入参数，见[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)。
- 创建 DSW 实例必填 `EcsSpec`、`ImageUrl`、`InstanceName`；`InstanceName` 仅允许字母、数字和下划线，长度 1–27，精确 `AllowedPattern` 见创建专题。规格与镜像取值不在本入口枚举，由调用方提供或在[PAI 官方文档](https://help.aliyun.com/zh/pai/)与官方资源页确认，不要按 ECS 常见规格或任意镜像地址推断（[ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)）。
- 创建前定稿：实例的 `WorkspaceId`、`UserVpc`、`EnvironmentVariables`、`Labels`、`SaveImage`，以及成员登记的 `UserId`、`WorkspaceId` 都不允许更新，归属、网络与成员身份不能按“先建后改”设计；允许更新的属性与变更边界见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)与[排查成员加入后看不到 DSW 开发机](knowledge://clouds/aliyun/products/pai/troubleshoot-member-dsw-visibility.md)。
- 实例与成员登记都通过 `WorkspaceId` 归属工作空间，工作空间同时是可见范围的边界；两者指向同一工作空间是成员看到该开发机的前提之一，能否看到还取决于 `Accessibility` 取值，见[选择 PAI-DSW 工作空间内可见性](knowledge://clouds/aliyun/products/pai/choose-dsw-visibility.md)。
- 字段核对与文档阅读不能证明规格库存、账号权限、配额、部署结果或运行时健康；这些属于运行时验证范围，未确认时保持未知，见[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)。

## 相关 Wiki

- [阿里云产品导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)
