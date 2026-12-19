# 核对 PAI-DSW 资源定义与取值

[返回人工智能平台 PAI 主入口](knowledge://clouds/aliyun/products/pai/pai.md)

当 PAI 资源字段、嵌套结构、取值或输出不确定，或两份资料冲突时，先判断要回答的是产品能力问题、ROS schema 问题，还是运行时取值问题。不要用一个来源替代另一个来源，也不要把查询失败或资料缺失当成资源不存在。

## 何时核对

创建与查询专题已记录的必填字段、约束与输出可直接采用。入口或对应专题已覆盖所需必填性、类型、嵌套路径和输出且无冲突时，不必读取本页，也不为这些字段发起文档抓取或检索。确认已核实的必填清单（含“补齐全部必填属性”这类要求）、模块选型判别、已列输出集合、调用方以「必填参数/无默认值」描述外部输入（参数级声明按对应资源专题处理），或读取通用 ROS 模板语法页/加载模板生成技能，都不是进入本页的理由。调用方给出的逻辑 ID、参数名、输出名、参数命名约定与通用元数据风格不是资源定义问题，按调用方约定书写，不在本页或全库检索同名样例。出现以下情况时再核对资源定义：本组专题未覆盖的字段必填性或嵌套路径、输出属性是否存在不确定、官方摘录只给出部分描述、产品能力与资源字段可能混淆，或不同资料对同一字段给出冲突结论。

## 资料分工与查询顺序

1. 先读产品入口完成模块选型与创建/只读判定：是否需要交互式开发调试等模块判别在入口与[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)解决，不靠资源字段核对；判定走 DLC 等非 DSW 场景时不进入 DSW 创建/查询专题与本页。入口已判定创建或只读查询后，直接读对应资源专题并确认已有结论的适用范围；只有该专题未覆盖或存在冲突时才进入本页。外部查询在读完专题后单独决定，不与专题读取同批预发。不要为确认同一个字段同时展开创建与查询专题，除非要比较输出边界、资源语义或资料冲突。已有结论没有覆盖时再向外查询。
2. 专题未覆盖的 ROS 字段必填性、嵌套路径、`AllowedValues`、`AllowedPattern` 和输出属性，以目标资源官方页或 `ROS/GetResourceType` 元数据为准；已知官方页 URL 时先取该页，不为同一字段并行发起检索与抓取：[ALIYUN::PaiDswApi::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)、[DATASOURCE::PaiDswApi::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-paidswapi-instance)、[ALIYUN::PAI::Workspace](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-workspace)、[ALIYUN::PAI::Member](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-member)、[ALIYUN::PAIPlugin::Signature](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paiplugin-signature)。
3. 产品模块选择和工作流语义，查[什么是人工智能平台 PAI](https://help.aliyun.com/zh/pai/product-overview/what-is-machine-learning-platform-for-ai)或[PAI 官方文档](https://help.aliyun.com/zh/pai/)中的对应操作文档。
4. `EcsSpec`、`ImageUrl`、`WorkspaceId`、`DatasetId` 这类运行时取值，先由调用方提供；未提供时在官方资料中查询入口，并按实际账号、地域和工作空间确认。本组页面不把这些取值扩展成枚举或校验白名单。

官方 ROS schema 用于回答“怎么写”：字段层级、必填性、枚举和输出属性。官方产品文档用于回答“该不该用”：模块定位、工作流语义和操作前提。运行时查询用于回答“当前账号有哪些可用值”：规格、镜像、工作空间、数据集等库存与权限。模板技能包、技能包目录及其流程/策略生成参考不是资源定义或产品能力来源，不为确认字段或模板骨架去加载、翻查它们；已覆盖字段也不因读取通用语法页而重新外查。

## 冲突与缺失处理

- 摘录、旧稿或候选模板只给出部分取值时，只能按常见示例处理，并链接完整官方定义；不要把示例扩展成完整枚举、校验白名单或默认行为。
- 资料冲突时，ROS 字段结构以官方资源 schema 为准，产品能力以产品文档为准，运行时可用性以对应查询为准；仍无法判断时保留未知。
- 官方元数据抓取或文档检索临时失败（如 DNS 解析失败）时，先判断字段是否已被专题覆盖：已覆盖则直接采用专题结论，不重试、不换工具、不抓副本；“再确认/保险”不是外查理由。API 元数据失败后再抓官方页、或官方页失败后再搜索同一结论，都属于重复确认。未覆盖字段才在判断为临时故障时短暂等待后原样重试一次；仍失败则报告该查询临时失败，未记录的属性保持未知并给出官方查询入口，不推断资源、字段或 API 不受支持，也不因此阻塞结论。不要对同一来源重复失败请求，也不要为寻找另一份 schema 副本扩大检索范围。
- 证据不全时，记录可核实的查询入口并保留未知；不要在多个来源间反复切换以掩盖证据缺失，也不凭空补写字段。
- 规格库存、权限、配额、部署结果和运行时健康不在离线资料覆盖范围内；不要用 schema 核对或文档检索结论冒充运行时验收。

## 容易踩的坑

- `EcsSpec`、`ImageUrl`、工作空间与数据集取值不在本组页面枚举。调用方未提供且官方资料未确认时，保持未知，不要按 ECS 常见规格、任意镜像地址或字段名推断。
- 不要把 SDK/API 参数名直接当作 ROS 属性层级；已核实嵌套路径包括 `Properties.UserVpc.VpcId`、`Properties.UserVpc.SecurityGroupId`、`Properties.Datasets[*].DatasetId`、`Properties.Datasets[*].MountPath`、`Properties.Labels[*].Key`、`Properties.Labels[*].Value`。
- 创建资源与数据源的必填输入和输出集合不同；引用前先分清资源类型，并对照[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。
- 未核实的字段、取值或服务行为不要写入模板，也不要推断部署结果；需要时保留待确认项并给出官方查询入口。
