# 核对 PAI-DSW 资源定义与取值

[返回人工智能平台 PAI 主入口](knowledge://clouds/aliyun/products/pai/pai.md)

当 PAI 资源字段、嵌套结构、取值或输出不确定，或两份资料冲突时，先判断要回答的是产品能力问题、ROS schema 问题，还是运行时取值问题。不要用一个来源替代另一个来源，也不要把查询失败或资料缺失当成资源不存在。

## 何时核对

出现以下情况时先核对资源定义，再写入模板：字段必填性或嵌套路径不确定、输出属性是否存在不确定、官方摘录只给出部分描述、产品能力与资源字段可能混淆，或不同资料对同一字段给出冲突结论。

## 资料分工与查询顺序

1. 先读本产品入口和对应专题，确认已有结论的适用范围。专题中标注已核实的必填输入、`AllowedValues`、`AllowedPattern`、嵌套路径与输出集合已对照官方资源页，可直接作为 schema 依据；不要为再次确认同一事实重复抓取同一官方页或全库检索。页面未覆盖、摘录截断导致语义不明或来源冲突时，再按下列顺序向外查询。
2. ROS 字段必填性、嵌套路径、`AllowedValues`、`AllowedPattern` 和输出属性，以目标资源官方页或 `ROS/GetResourceType` 元数据为准：[ALIYUN::PaiDswApi::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)、[DATASOURCE::PaiDswApi::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-paidswapi-instance)、[ALIYUN::PAI::Workspace](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-workspace)。运行环境内部的校验数据、资源索引或工具缓存不是官方 schema 来源，结构也不承诺与官方一致（如资源集合可能是列表而非字典），不要为重建字段定义去解析这些内部文件。
3. 产品模块选择和工作流语义，查[什么是人工智能平台 PAI](https://help.aliyun.com/zh/pai/product-overview/what-is-machine-learning-platform-for-ai)或[PAI 官方文档](https://help.aliyun.com/zh/pai/)中的对应操作文档。
4. `EcsSpec`、`ImageUrl`、`WorkspaceId`、`DatasetId` 这类运行时取值，先由调用方提供；未提供时按官方资源页指引的“获取ECS规格列表”“获取镜像列表”“获取工作空间列表”“获取数据集列表”等查询入口，在官方资料中定位，并按实际账号、地域和工作空间确认。本组页面不把这些取值扩展成枚举或校验白名单。

官方 ROS schema 用于回答“怎么写”：字段层级、必填性、枚举和输出属性。官方产品文档用于回答“该不该用”：模块定位、工作流语义和操作前提。运行时查询用于回答“当前账号有哪些可用值”：规格、镜像、工作空间、数据集等库存与权限。

这三类资料都不决定本栈的具体绑定：资源逻辑 ID、参数名、条件名与引用目标由调用方在当次请求中明确指定。已核实的字段事实只回答字段是否存在、必填与取值，不能替代对调用方明确绑定的逐项核对；也不要把资源类型名或其末段当作调用方指定的逻辑 ID。绑定只来自当次请求文本：知识库与官方资料不包含当次请求的逻辑 ID、参数名或答案，不要用请求中的专有名词全库检索来寻找绑定或示例；运行环境内部的源码、校验数据、会话日志以及其他运行或任务目录也不是绑定来源，不要为寻找答案模式去检索它们。请求未给出的绑定保持待确认，不从其他任务或历史运行推断。

## 冲突与缺失处理

- 摘录、旧稿或候选模板只给出部分取值时，只能按常见示例处理，并链接完整官方定义；不要把示例扩展成完整枚举、校验白名单或默认行为。
- 资料冲突时，ROS 字段结构以官方资源 schema 为准，产品能力以产品文档为准，运行时可用性以对应查询为准；仍无法判断时保留未知。
- 在线抓取或检索失败（如域名解析失败）时，先回到对应专题的已核实结论与已提供的官方摘录、产品上下文；不要用全库检索重新寻找页面已给出的同一事实。必填字段、`AllowedPattern`、`AllowedValues` 与输出集合已在官方资源页核实过，不必再在线复核一遍；专题与摘录都未覆盖的细节保持未知，并给出可核实的官方查询入口。
- 区分瞬时与持续失败：`ROS/GetResourceType` 等元数据接口提示“临时不可用”时，短等后重试同一调用一次，仍失败则如实报告临时失败；域名解析失败等持续性问题不反复重试。文档抓取、文档检索与 API 元数据查询可能因同一网络或元数据服务问题一起不可用；域名解析失败说明对外网络通道不可用，不要假设某个检索或元数据工具走内部服务而对同一目标再试，也不要逐个换工具反复重试同一目标，更不要把失败当成资源、字段或 API 不受支持；用已有证据完成结构核对，把库存、权限等运行时前提列为待确认。
- 用 ROS 类型中的产品段（如 `PaiDswApi`）直接查 OpenAPI 元数据，可能无法解析产品或版本；工具提示无可用默认版本时，按提示显式确认产品与 API 版本后再查，版本以官方 API 文档为准，不要凭记忆猜测。ROS 字段核对以官方 ROS 资源页为准；未确认时保持未知，不要按类型名推断接口签名或必填参数。
- 规格库存、权限、配额、部署结果和运行时健康不在离线资料覆盖范围内；不要用 schema 核对或文档检索结论冒充运行时验收。

## 容易踩的坑

- `EcsSpec`、`ImageUrl`、工作空间与数据集取值不在本组页面枚举。调用方未提供且官方资料未确认时，保持未知，不要按 ECS 常见规格、任意镜像地址或字段名推断。
- 不要把 SDK/API 参数名直接当作 ROS 属性层级；已核实嵌套路径包括 `Properties.UserVpc.VpcId`、`Properties.UserVpc.SecurityGroupId`、`Properties.Datasets[*].DatasetId`、`Properties.Datasets[*].MountPath`、`Properties.Labels[*].Key`、`Properties.Labels[*].Value`。
- 创建资源与数据源的必填输入和输出集合不同；引用前先分清资源类型，并对照[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。
- 模板参数的必填性用“不提供 `Default`”表达：参数无值且无默认时 ROS 会报错。`Required` 虽是官方参数属性，但仅控制前端是否显示为必填，不参与校验、也不能使参数必填（[ROS 参数定义](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。声明必填参数（含控制参数与资源输入绑定参数）时只写所需属性并省略 `Default`；不要因“常见模板都写”或“要求必填”而额外添加 `Required`——它不是必填标记，在限定字段集的模板里属于未要求的多余字段，会使按字段集核对的参数校验不通过。
- 属性摘要可能截断描述（如 `Accessibility` 的 `PRIVATE` 说明）；枚举可核对 `AllowedValues`，语义应查完整官方资源页，不要据截断摘录推断。
- 未核实的字段、取值或服务行为不要写入模板，也不要推断部署结果；需要时保留待确认项并给出官方查询入口。
