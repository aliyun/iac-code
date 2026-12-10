# 实时数仓 Hologres

实时数仓 Hologres 是阿里云一站式实时数仓引擎，支持海量数据实时写入、实时更新与实时分析，兼容 PostgreSQL 协议和语法，覆盖 OLAP 多维分析、即席分析与高并发在线数据服务场景（[产品概述](https://help.aliyun.com/zh/hologres/product-overview/what-is-hologres)）。在 ROS 原生模板中，创建实例由 [`ALIYUN::Hologram::Instance`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hologram-instance) 承担，按实例 ID 只读查询已有实例由 [`DATASOURCE::Hologram::Instance`](https://help.aliyun.com/zh/ros/developer-reference/datasource-hologram-instance) 承担。本页只给出资源选择、核心选型与核实入口；具体配置条件、接线方式与易错边界见对应专题。

## 新建还是复用实例

- **新建实例**：业务需要新的 Hologres 实例，或对模板内实例调整规格、存储与计费时，声明 `ALIYUN::Hologram::Instance`，由本栈负责实例生命周期。必填输入、实例形态、规格存储、计费联动与变配判断见[创建与变配 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-provisioning.md)。
- **复用已有实例**：只需要读取一个已存在实例的信息（供输出、下游引用或变配前核对）时，声明 `DATASOURCE::Hologram::Instance`，按 `InstanceId` 只读查询单个实例详情，不创建、不修改实例；适合实例已由其他栈、手工创建或本栈创建资源先行交付的场景。实例 ID 由调用方提供（外部已有实例），或取自同栈创建资源的输出；两种接线方式、条件查询与输出边界见[复用与查询已有 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-reuse.md)。
- 只需要实例的某个已核实输出属性、且实例就在本栈创建时，直接 `Fn::GetAtt` 创建资源即可，不必额外声明数据源。反过来，想读取或改变已有实例的配置不能靠数据源，查询资源没有写入能力。

## 核心选型

- **实例形态 `InstanceType`**：在通用型、只读从实例（依附主实例）、计算组型与共享形态之间选择；先按负载形态定型，再谈规格与容量。只读从实例引入对主实例的依赖，会改变资源依赖设计。各形态适用场景、官方枚举与待核实项见[创建专题](knowledge://clouds/aliyun/products/hologram/instance-provisioning.md)。
- **计费方式 `PaymentType`**：预付费或后付费，短期弹性/验证性负载与长期稳定负载的取舍不同。计费是先决选择，直接决定购买时长、计费周期与存储容量参数是否生效；先定计费，再补配套参数。官方取值别名集合与联动规则见[创建专题](knowledge://clouds/aliyun/products/hologram/instance-provisioning.md)。
- **变配 `ScaleType`**：调整已有实例规格（升配/降配）属于更新操作，与新建时的规格选择是不同决策，受原规格与计费方式约束；适用条件、判断顺序与栈更新行为见[创建专题](knowledge://clouds/aliyun/products/hologram/instance-provisioning.md)。

## 关键约束与易错边界

- 计费方式与时长、周期、存储参数强耦合，组合写错会导致配置不生效或校验失败；不要把预付费经验套用到后付费（或反之）。
- 两类资源的输出结构不同：创建资源暴露 `InstanceId` 等扁平输出属性，查询资源唯一输出属性是 `Instance`，输出名不能互相套用；对照见两个资源专题。
- 官方属性摘要存在截断（如 `Cpu` 完整规格表、`Endpoints`/`Tags` 列表项结构、`Shared` 描述、`Instance` 内部结构）。截断处只能当作常见示例，不构成完整枚举或校验白名单，使用前先核实。
- 单个场景的取值选择（某规格、某付费方式）不代表产品的全局限制；计费字段仅描述 schema 语义，不构成计费或部署能力承诺。

## 操作判断

- 生成或修改模板时只写需求要求、必填或条件必填的属性，不主动补齐可选默认值；需求文字指定的模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入。
- 不得凭字段名或 API/SDK 参数推断 ROS 层级与列表项结构；标注“待核实”的项先核实再使用，无法确认时在交付说明中注明查询目标，不写入未核实的取值或云端执行结果。
- 模板离线校验只证明结构与字段一致性；可用区库存、账号权限、部署与运行时健康以云端执行为准，不得宣称未执行的云端校验或部署。

## 字段核实与校验

字段核查顺序、ROS `GetResourceType` 的 API 版本与参数、官方文档搜索类目、`ValidateTemplate` 的使用与临时失败降级策略，以及本产品当前待核实项清单，统一见[核实 Hologres 资源字段与模板校验](knowledge://clouds/aliyun/products/hologram/schema-verification.md)。
