# 核对 PAI-DSW 资源定义与取值

当 PAI 资源字段、嵌套结构、取值或输出不确定，或两份资料冲突时，先判断要回答的是产品能力问题、ROS schema 问题，还是运行时取值问题。不要用一个来源替代另一个来源，也不要把查询失败或资料缺失当成资源不存在。

已核实的字段、路径、约束与输出直接采用。逻辑 ID、参数名和输出名按调用方约定，参数元数据遵循[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 资料分工与查询顺序

1. 先按[模块选型](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)确定业务模块。仅在 DSW 场景下按创建或只读需求查对应资源，比较差异时再同时查两类资源。读完后再决定是否需要外部查询。
2. 专题未覆盖的 ROS 字段必填性、嵌套路径、`AllowedValues`、`AllowedPattern` 和输出属性，以目标资源官方页或 `ROS/GetResourceType` 元数据为准；已知官方页 URL 时先取该页，不为同一字段并行发起检索与抓取：[ALIYUN::PaiDswApi::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)、[DATASOURCE::PaiDswApi::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-paidswapi-instance)、[ALIYUN::PAI::Workspace](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-workspace)、[ALIYUN::PAI::Member](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-member)。
3. 产品模块选择和工作流语义，查[什么是人工智能平台 PAI](https://help.aliyun.com/zh/pai/product-overview/what-is-machine-learning-platform-for-ai)或[PAI 官方文档](https://help.aliyun.com/zh/pai/)中的对应操作文档。
4. `EcsSpec`、`ImageUrl`、`WorkspaceId`、`DatasetId` 这类运行时取值，先由调用方提供；未提供时在官方资料中查询入口，并按实际账号、地域和工作空间确认。本组页面不把这些取值扩展成枚举或校验白名单。

生成或校验 ROS 模板前先加载 `iac-aliyun` 技能。

## 冲突与缺失处理

- 摘录、旧稿或候选模板只给出部分取值时，只能按常见示例处理，并链接完整官方定义；不要把示例扩展成完整枚举、校验白名单或默认行为。
- 资料冲突时，ROS 字段结构以官方资源 schema 为准，产品能力以产品文档为准，运行时可用性以对应查询为准；仍无法判断时保留未知。
- 元数据或文档查询失败时，已覆盖字段直接采用专题结论。未覆盖字段若遇临时故障，稍候原样重试一次。仍失败时报告故障、待核实字段与查询入口，不切换来源反复查询。

- 规格库存、权限、配额、部署结果和运行时健康不在离线资料覆盖范围内；不要用 schema 核对或文档检索结论冒充运行时验收。

## 嵌套路径与输出

- 不要把 SDK/API 参数名直接当作 ROS 属性层级；已核实嵌套路径包括 `Properties.UserVpc.VpcId`、`Properties.UserVpc.SecurityGroupId`、`Properties.Datasets[*].DatasetId`、`Properties.Datasets[*].MountPath`、`Properties.Labels[*].Key`、`Properties.Labels[*].Value`。
- 创建资源与数据源的必填输入和输出集合不同；引用前先分清资源类型，并对照[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。
