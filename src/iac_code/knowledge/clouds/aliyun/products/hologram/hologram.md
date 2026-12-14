# 实时数仓 Hologres

实时数仓 Hologres 是阿里云一站式实时数仓引擎，支持海量数据实时写入、实时更新与实时分析，兼容 PostgreSQL 协议和语法，覆盖 OLAP 多维分析、即席分析与高并发在线数据服务场景（[产品概述](https://help.aliyun.com/zh/hologres/product-overview/what-is-hologres)）。在 ROS 原生模板中，创建实例由 [`ALIYUN::Hologram::Instance`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hologram-instance) 承担，按实例 ID 只读查询已有实例由 [`DATASOURCE::Hologram::Instance`](https://help.aliyun.com/zh/ros/developer-reference/datasource-hologram-instance) 承担。本页只给出资源选择、核心选型与核实入口；细节见对应专题。

查阅路径（按决策先后）：

1. 先按下节定资源：只读查询与迁移、变配前核对选 `DATASOURCE::Hologram::Instance`，只读[复用专题](knowledge://clouds/aliyun/products/hologram/instance-reuse.md)（必填属性、接线、刷新、核对清单与输出均在该页，无需读创建专题）；新建或栈内变配选 `ALIYUN::Hologram::Instance`，读[创建与变配专题](knowledge://clouds/aliyun/products/hologram/instance-provisioning.md)。
2. 涉及输入参数命名、类型映射或参数元数据（`Default`、`Required`、`AllowedValues`、`NoEcho`）时，读两类资源通用的[模板参数绑定与命名](knowledge://clouds/aliyun/products/hologram/template-parameters.md)。
3. 只有专题未覆盖、截断或标“待核实”的字段才按[核实专题](knowledge://clouds/aliyun/products/hologram/schema-verification.md)外查。

两类类型名已对照官方资源目录核实，逐字使用即可；本入口链接即完整索引。已标注官方来源的结论即已核实，直接据此写模板；对已核实字段再做“确认式”联网或检索属于重复查询，不改变结论、只增加耗时。需求指定的引用写法照写，待核实语义不阻塞交付。

## 新建还是复用实例

- **新建实例**：业务需要新的 Hologres 实例，或对模板内实例调整规格、存储与计费时，声明 `ALIYUN::Hologram::Instance`，由本栈负责实例生命周期。必填输入、实例形态、规格存储、计费联动与变配判断见[创建与变配 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-provisioning.md)。
- **复用已有实例**：只需要读取一个已存在实例的信息（供输出、下游引用或迁移、变配前核对）时，声明 `DATASOURCE::Hologram::Instance`（单数，勿类推复数/列表变体），按 `InstanceId` 只读查询单个实例详情，不创建、不修改、不重建实例；实例须已存在（其他栈、手工或本栈创建资源先行交付），ID 由调用方传入或取同栈创建资源输出。只读查询不能用创建资源加 `DeletionPolicy` 等保留策略替代——创建资源会接管生命周期。迁移或变配前核对栈外实例，按[复用专题](knowledge://clouds/aliyun/products/hologram/instance-reuse.md)“迁移或变配前的核对顺序”依决策先后核对：状态与暂停原因 → 计费类型分支（预付费查到期与续费；按量付费无到期时间）→ 当前规格基线；需要当前值时显式 `RefreshOptions: Always`（默认 `Never` 栈更新时不刷新）。
- 只需要实例的某个已核实输出属性、且实例就在本栈创建时，直接 `Fn::GetAtt` 创建资源即可，不必额外声明数据源。反过来，数据源没有写入能力，不能靠它修改已有实例的配置。

## 核心选型

- **实例形态 `InstanceType`**：在通用型、只读从实例（依附主实例）、计算组型与共享形态之间选择；先按负载形态定型，再谈规格与容量。只读从实例引入对主实例的依赖，共享形态无需指定计算规格，这些都会改变资源依赖与必填项设计。各形态适用场景、官方枚举与待核实项见[创建专题](knowledge://clouds/aliyun/products/hologram/instance-provisioning.md)。
- **计费方式 `PaymentType`**：预付费或后付费，短期弹性/验证性负载与长期稳定负载的取舍不同。计费是先决选择，直接决定购买时长、计费周期与存储容量参数是否生效；先定计费，再补配套参数。官方取值别名集合与联动规则见[创建专题](knowledge://clouds/aliyun/products/hologram/instance-provisioning.md)。
- **变配 `ScaleType`**：通过栈更新调整已有实例的计算规格或存储，属于更新操作，与新建时的规格选择是不同决策。选型结论：方向必须与数值一致，且至少一项规格严格变化，空字段维持原规格。方向判定规则与三类常见错误写法的逐一判定、修正见[创建与变配专题](knowledge://clouds/aliyun/products/hologram/instance-provisioning.md)。

## 关键约束与易错边界

- 计费方式与时长、周期、存储参数强耦合，组合写错会导致配置不生效或校验失败；不要把预付费经验套用到后付费（或反之）。
- 两类资源的输出结构不同：创建资源暴露 `InstanceId` 等扁平输出属性，查询资源唯一 `Fn::GetAtt` 输出属性是 `Instance`，官方标注为 `Map`，含 `PaymentType`、`Cpu`、`StorageSize`、`Status` 等实例信息字段（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-hologram-instance)）；输出名不能互相套用，Map 内部字段的引用边界见复用专题。
- 输入不能跨资源套用：`InstanceId`、`RefreshOptions` 是查询资源的输入，创建资源没有 `InstanceId` 输入（它是创建资源的输出）。属性绑定按语义一一对应，不要把启停等控制开关误绑为业务属性值；参数命名规则覆盖范围、类型映射与取值约束写法见[模板参数绑定与命名](knowledge://clouds/aliyun/products/hologram/template-parameters.md)。
- 官方属性摘录仍有截断（如 `Endpoints`/`Tags` 列表项结构、`Shared` 完整语义）：截断处只是常见示例，不构成完整枚举或校验白名单；摘要未列 AllowedValues 也不代表字段没有取值限制。数据源 `Instance` 的 `Map` 输出与常见字段、`Cpu` 常见规格与变配方向规则已由官方正文核实，但 Map 内部字段的取值写法未展示，不能凭字段名推断（核实路径见核实专题）。
- 单个场景的取值选择（某规格、某付费方式）不代表产品的全局限制；计费字段仅描述 schema 语义，不构成计费或部署能力承诺。

## 操作判断

- 生成或修改模板时只写需求要求、必填或条件必填的属性，不主动补齐可选默认值，也不添加需求未要求的参数约束、参数元数据或顶层字段（顶层如 `Description`、`Metadata`）；需求文字指定的模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入。专题中的操作建议（如 `RefreshOptions: Always`）非必填，需求限定只用要求字段时不写入。
- 参数必填性只由不写 `Default` 表达，`Required` 仅影响前端展示、不参与校验；称输入“必填”不是补写 `Required: true` 的依据。完整规则见[模板参数绑定与命名](knowledge://clouds/aliyun/products/hologram/template-parameters.md)。
- 不得凭字段名或 API/SDK 参数推断 ROS 层级与列表项结构；标注“待核实”的项先核实再使用，无法确认时在交付说明中注明查询目标，不写入未核实的取值或云端执行结果。
- 模板离线校验只证明结构与字段一致性；可用区库存、账号权限、部署与运行时健康以云端执行为准，不得宣称未执行的云端校验或部署。

## 字段核实与校验

字段核查顺序、ROS `GetResourceType` 的 API 版本与参数、官方文档搜索类目、`ValidateTemplate` 的使用与临时失败降级策略，以及本产品当前待核实项清单，统一见[核实 Hologres 资源字段与模板校验](knowledge://clouds/aliyun/products/hologram/schema-verification.md)。
