# 云原生分布式数据库 PolarDB-X（DRDS）产品入口

云原生数据库 PolarDB 分布式版（简称 PolarDB-X）是阿里云面向高吞吐、大存储、低延时、易扩展和超高可用需求的云原生分布式数据库（[官方产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)）。本入口覆盖 PolarDB-X 1.0（DRDS）的数据库与实例级账号资源：`ALIYUN::DRDS::DrdsDB` 在既有实例建库，`DATASOURCE::DRDS::DrdsDB` 只读查库，`ALIYUN::DRDS::Account` 创建实例级账号。

## 核心选型

| 需求 | 结论 | 关键前提 |
| --- | --- | --- |
| 仅评估、选择或升级产品/实例形态 | 暂不声明 DrdsDB 资源 | 先在产品/实例层决策，见[产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md) |
| 在已有实例上创建数据库 | `ALIYUN::DRDS::DrdsDB` | 目标实例已存在并传入 `DrdsInstanceId`；条件字段见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md) |
| 建库时底层 RDS 仍在创建中，还是复用已就绪 RDS | `DbInstanceIsCreating` 分别取 `true`、`false` | 按发起时 RDS 状态定值，不可经栈更新改值，见[建库时序标志取值](knowledge://clouds/aliyun/products/polardbx/database-creation-timing.md) |
| 在已有实例上创建实例级账号 | `ALIYUN::DRDS::Account` | 实例已存在并传入 `InstanceId`；必填 `DrdsAccountName`、`Password`、`DbPrivileges`（≥1 项库权限）；不创建实例或库，只引用既有账号名时不声明本资源，见[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md) |
| 控制台或其他栈已有账号，想把密码、描述、库授权迁入模板管理 | 先区分仅引用、同名新建与真正接管 | 官方资源正文只列创建语义，未列导入/接管；同名声明不等于接管，未核实前保留旧账号和原访问路径，不承诺无损迁移，见[既有账号配置迁移与旧账号保护](knowledge://clouds/aliyun/products/polardbx/account-existing-migration.md) |
| 只读查询既有数据库属性 | `DATASOURCE::DRDS::DrdsDB` | 库已存在并传入 `DrdsDatabaseName`；无实例 ID 属性，不接管生命周期；字段见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)，输出误绑定见[常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md) |
| 迁移前先只读核对既有库基线 | 按官方释义记录基线 | 官方释义 `StorageType`＝拆分模式、`SplitMode`＝数据库类型；冲突未消解不推进迁移，查询不证明可无损迁移，见[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md) |
| 改既有库拆分、挂载实例、存储类型、库名、编码、账号或密码 | 不能靠原地更新建库资源属性完成 | 官方 10 个属性允许更新均为“否”，见[变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md) |
| 改账号密码、描述、授权库、权限或账号名/实例 | 按官方“允许更新”列逐项判定（限本栈账号） | 密码、描述可原地；账号名、实例与增删授权库不可；`Privilege` 子项与列表结论不一致见[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md) |
| 库可能在栈外变更且需随栈更新持续核对，还是仅一次性读取基线 | 前者显式 `RefreshOptions` 取 `Always`，后者保留默认 `Never` | 默认 `Never` 栈更新成功也不重查，`Always` 每次栈更新重查；该属性允许更新，取值决策不改参数绑定，不承诺下游变更或云端结果，见[刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md) |
| 查询输出被误当库名、实例 ID、连接信息或回填输入 | 先对照官方释义纠正绑定 | `DrdsDatabaseName` 是库名；`Schema`、`InstRole` 语义不同，访问地址未列，见[DrdsDB 常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md) |
| 创建后确需读取库属性 | 先创建，再按同一库名查询并建立依赖 | 建库资源无 `Fn::GetAtt` 返回属性；字段与依赖见能力页 |

**读取路径**：常规选型与输出判断读本页和[能力页](knowledge://clouds/aliyun/products/polardbx/capabilities.md)；其余按上表或专题索引取页。

## 关键边界

- `DrdsInstanceId`、`DrdsDatabaseName` 与底层 RDS 实例 ID 指向不同对象，不能互相替代；`DrdsDatabaseName`、`RefreshOptions` 只是数据源输入，创建资源没有。
- 输出库属性用 `Fn::GetAtt` 读数据源返回属性，不用输入参数替代；调用方指定输出引用资源自身时用 `Ref` 逻辑 ID。仅在调用方要求或下游确需时追加查询。
- 账号资源字段与返回属性自成一套，读账号属性不必追加查询；与建库账号字段的变更结论不可互套。
- 透明分布式、默认主键拆分、标准版原地升级企业版、一体化架构、HTAP 与高可用属产品/实例层能力，不是建库参数，也不是追加查询的理由。
- 调用方把业务名称映射到 DrdsDB 且要求只读、不接管生命周期时，该名称是资源逻辑 ID，不是 ROS 导入/接管功能；用数据源，不改用创建资源。
- 两个 DrdsDB 资源都不管理实例、账号、网络或底层存储的生命周期（实例级账号归 `ALIYUN::DRDS::Account`），前提由既有资源或调用方满足；模板判断不证明实例库存、账号权限、部署可行性或运行时健康。

## 按需专题

- [产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)：产品/实例形态、规格、升级或资源选择未定。
- [能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)：字段类型、枚举、数量上限、返回属性与绑定前核对。
- [拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)：新库水平/垂直拆分、专属字段互斥与账号前提。
- [建库时序标志取值](knowledge://clouds/aliyun/products/polardbx/database-creation-timing.md)：同栈新建与复用已就绪 RDS 的取值与不可更新边界。
- [变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)：既有库配置变更能否原地更新。
- [账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)：账号创建前提、变更判定与返回属性。
- [既有账号配置迁移与旧账号保护](knowledge://clouds/aliyun/products/polardbx/account-existing-migration.md)：同名新建、接管与仅引用区分，旧账号保护。
- [迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)：返回属性语义、基线核对项与冲突处理。
- [刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)：`RefreshOptions` 默认/显式刷新与更新后输出。
- [DrdsDB 常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md)：输出误绑定判定、输入/类型/输出错误与配置排查。
- [创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)：复用、同栈创建、创建后查询、依赖与参数表达。
- [官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)：本地缺失、冲突或需核对目标环境 schema 时的入口。

资料入口：[`ALIYUN::DRDS::Account`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account) · [`ALIYUN::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583) · [`DATASOURCE::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)。
