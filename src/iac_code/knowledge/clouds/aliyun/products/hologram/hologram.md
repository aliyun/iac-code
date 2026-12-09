# 实时数仓 Hologres

实时数仓 Hologres 是阿里云一站式实时数仓引擎，支持海量数据实时写入、实时更新与实时分析，兼容 PostgreSQL 协议和语法，覆盖 OLAP 多维分析、即席分析与高并发在线数据服务场景（[产品概述](https://help.aliyun.com/zh/hologres/product-overview/what-is-hologres)）。在 ROS 原生模板中，创建实例由 [`ALIYUN::Hologram::Instance`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hologram-instance) 承担，按实例 ID 查询已有实例由 [`DATASOURCE::Hologram::Instance`](https://help.aliyun.com/zh/ros/developer-reference/datasource-hologram-instance) 承担。本页只给出资源选择、核心选型与核实入口；具体配置条件、接线方式与易错边界见对应专题。

## 新建还是复用实例

- **新建实例**：声明 `ALIYUN::Hologram::Instance`，必填属性为 `InstanceName`、`InstanceType`、`PaymentType`、`ZoneId`、`Endpoints`（域名列表）。实例形态、规格存储、计费联动与变配判断见[创建与变配 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-provisioning.md)。
- **复用已有实例**：声明 `DATASOURCE::Hologram::Instance`，按 `InstanceId` 只读查询单个实例详情，不创建、不修改实例。实例 ID 由调用方提供（外部已有实例），或取自同栈创建资源的输出。两种接线方式、条件查询与输出边界见[复用与查询已有 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-reuse.md)。
- 只需要实例的某个已核实输出属性、且实例就在本栈创建时，直接 `Fn::GetAtt` 创建资源即可，不必额外声明数据源。

## 核心选型

- **实例形态 `InstanceType`**：在 `Standard`、`Follower`（只读从实例，依附主实例）、`Warehouse`、`Shared` 之间选择；各形态适用场景、主从依赖与待核实项见创建专题。
- **计费方式 `PaymentType`**：预付费（`Subscription`、`PrePaid` 等别名）或后付费（`PayAsYouGo`、`PostPaid` 等别名）。计费是先决选择，直接决定 `Duration`、`PricingCycle` 与存储容量参数是否生效；先定计费，再补时长、周期与存储。完整别名集合与耦合规则见创建专题。
- **变配 `ScaleType`**：调整已有实例规格用 `UPGRADE` / `DOWNGRADE`，与新建时的规格选择是不同操作；适用条件与栈更新行为见创建专题。

## 关键约束与易错边界

- 计费方式与时长、周期、存储参数强耦合，组合写错会导致配置不生效或校验失败；不要把预付费经验套用到后付费。
- 两类资源的输出结构不同：创建资源暴露 `InstanceId` 等扁平输出属性，查询资源唯一输出属性是 `Instance`，输出名不能互相套用。
- 官方属性摘要存在截断（如 `Cpu` 完整规格表、`Endpoints`/`Tags` 列表项结构、`Shared` 描述、`Instance` 内部结构）。截断处只能当作常见示例，不构成完整枚举或校验白名单，使用前先核实。
- 单个场景的取值选择（某规格、某付费方式）不代表产品的全局限制；计费字段仅描述 schema 语义，不构成计费或部署能力承诺。

## 操作判断

- 生成或修改模板时只写需求要求、必填或条件必填的属性，不主动补齐可选默认值；需求文字指定的模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入。
- 不得凭字段名或 API/SDK 参数推断 ROS 层级与列表项结构；标注“待核实”的项先按下方入口核实再使用，无法确认时在交付说明中注明查询目标，不写入未核实的取值或云端执行结果。
- 模板离线校验只证明结构与字段一致性；库存、权限、部署与运行时健康以云端执行为准。环境提供 ROS `ValidateTemplate` 时可用其校验，不可用时不得宣称云端校验或部署已执行。

## 字段核实入口

1. 随任务提供的离线官方产品资料（字段摘要与来源 URL）。
2. ROS `GetResourceType` 查询目标资源类型：用 `aliyun_api_doc`，或环境提供时直接调用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`；ROS OpenAPI 版本为 `2019-09-10`。资源类型是全局资源，查询任一地域即可，不必遍历地域。
3. `aliyun_doc_search` 检索官方文档（ROS 传 `category_id=28850`），或直接阅读上方资源文档。

查询工具未提供或临时失败（元数据暂不可用、DNS 解析失败等）时，改用已核实字段，把未覆盖项标注“待核实”并给出查询目标，不把临时不可用当作能力不支持，也不虚构字段值；工具报“输入无效”属调用参数错误，应核对并修正 product、action、version 与参数后重调，而不是原样重试。不无限重试、不重复读取未变化内容。
