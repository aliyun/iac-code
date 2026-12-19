# 云原生分布式数据库 PolarDB-X（DRDS）产品入口

云原生数据库 PolarDB 分布式版（简称 PolarDB-X）是阿里云面向高吞吐、大存储、低延时、易扩展和超高可用需求的云原生分布式数据库（[官方产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)）。本入口覆盖 PolarDB-X 1.0（DRDS）资源选择：`ALIYUN::DRDS::DrdsDB` 在已有实例上创建数据库，`DATASOURCE::DRDS::DrdsDB` 按库名只读查询，`ALIYUN::DRDS::Account` 在已有实例上创建实例级账号；三者都不创建实例、网络或底层存储。

## 按需查阅顺序

- “核心选型与直达查阅”给出资源选择与停手条件，“关键约束”给出各资源的必填项与字段边界；细节按对应行的链接读一个专题，同一技术说明只在专题保留一处。
- 字段、命名、类型、枚举、长度、绑定、参数键、返回属性或元数据未定时分资源取页：DrdsDB 与数据源读[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)（含通用绑定/命名/参数键规则）；账号先看“关键约束”，授权或可更新性未定才读[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)。创建后查询、故障、拆分、建库时序或既有库迁移细节按选型行读对应专题。输出直接 `Ref` 逻辑 ID 且不读返回属性时，不因建库资源无 `Fn::GetAtt` 追加数据源。
- 本地未覆盖、官方摘录与 schema 冲突，或需核对目标环境时读[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)。

## 核心选型与直达查阅

| 需求 | 选择 | 先核对与直达 |
| --- | --- | --- |
| 仅评估、选择或升级产品/实例形态 | 暂不声明 DrdsDB | 见[产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md) |
| 在已有实例上创建数据库 | `ALIYUN::DRDS::DrdsDB` | 实例已存在并传入 `DrdsInstanceId`，生命周期归本栈。字段、绑定、参数键或元数据未定才读[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)；拆分方式需本栈决定才读[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)，`DbInstanceIsCreating` 需本栈决定才读[建库时序标志取值](knowledge://clouds/aliyun/products/polardbx/database-creation-timing.md) |
| 只读查询既有数据库属性 | `DATASOURCE::DRDS::DrdsDB` | 库已存在并传入 `DrdsDatabaseName`；无实例 ID 输入，不接管生命周期；栈更新后是否重查看[刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md) |
| 栈外既有库配置迁入模板并保护旧库 | 只读引用选 `DATASOURCE::DRDS::DrdsDB`；栈纳管未核实即停手，不把同名 `ALIYUN::DRDS::DrdsDB` 声明或改模板当接管 | 次序：所有权与目标→只读走基线核对→栈纳管未核实导入/接管流程即停手并保旧库与原访问路径→发现差异才查不可更新与拆分前提，未核实可行路径前停手。需逐分支核对、语义冲突或保护细节才读[既有库配置迁移决策顺序与旧库保护](knowledge://clouds/aliyun/products/polardbx/database-existing-migration.md)，基线释义与垂直库迁入核对另见[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)、[垂直拆分迁入前核对](knowledge://clouds/aliyun/products/polardbx/vertical-db-migration-readiness.md) |
| 调整既有库拆分、挂载、存储、库名、编码、账号或密码 | 不能靠改模板属性原地更新 | 顶层与 `InstDbName` 子属性均标“否”，替代路径见[变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md) |
| 在已有实例上创建实例级账号 | `ALIYUN::DRDS::Account` | 实例已存在并传入 `InstanceId`，只声明权限不建库；授权或可更新性未定才读[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md) |
| 既有账号配置迁入模板 | 先区分仅引用、同名新建与真正接管 | 未核实接管前保留旧账号与访问路径，见[既有账号配置迁移与旧账号保护](knowledge://clouds/aliyun/products/polardbx/account-existing-migration.md) |
| 创建/更新实例级账号失败、更新不生效，或账号侧绑定/类型/输出报错 | 先硬约束（改后重试），后环境未核实（停手） | 顺序：资源选型→四项必填与结构→不可更新字段→`Privilege` 取值→绑定与输出，命中即修正后重试；全部通过仍失败或修正后复现即停手核实（实例/库存在性、同名账号行为、权限组合语义未说明），不反复提交或删旧账号。见[实例级账号常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/account-troubleshooting.md) |
| 建库/查库输出被误当库名、实例 ID 或连接信息 | 先按官方释义纠正绑定 | 见[DrdsDB 常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md) |
| 本栈创建后确需读取库属性 | 先创建，再同库名查询并建立依赖 | 建库资源无 `Fn::GetAtt`，见[创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md) |

## 关键约束

- [`ALIYUN::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583) 是创建资源：`DrdsInstanceId` 必填；`DbInstType` 取 `RDS`/`POLARDB`，`Type` 取 `HORIZONTAL`/`VERTICAL`，水平拆分用 `RdsInstance`（最多 5 个存储实例），垂直拆分用 `InstDbName`（最多 5 个存储实例、每实例 `ShardDbName` 最多 5 个库）＋`AccountName`（须覆盖全部相关库）；全部 10 个顶层属性不允许原地更新，`InstDbName` 子属性同样不可更新，`Fn::GetAtt` 无返回属性。
- [`DATASOURCE::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb) 只读：必填输入只有 `DrdsDatabaseName`；库名等属性经 `Fn::GetAtt` 读返回属性，不用输入参数回显。
- [`ALIYUN::DRDS::Account`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account) 必填 `InstanceId`、`DrdsAccountName`、`Password`（均 String）与 `DbPrivileges`（List，1–1000 项，子项 `DbName`/`Privilege` 必填，承载参数用 `Json`）；账号名、实例、授权库列表与子项 `DbName` 不可原地更新，`Password`、`Description`、子项 `Privilege` 官方标允许更新；`Privilege` 取值说明列出 `R`/`W`/`DDL`/`DML`；`Fn::GetAtt` 返回 `DbPrivileges`、`Description`、`DrdsAccountName`、`Host`、`AccountType`，不含 `Password`。其字段与可更新结论不能套到 DrdsDB 的 `AccountName`/`Password`。

## 关键边界

- `DrdsInstanceId`、`DrdsDatabaseName` 与底层 RDS 实例 ID 指向不同对象，不能互相替代。
- 透明分布式、默认主键拆分、标准版升级企业版、HTAP 与高可用是产品/实例层能力，不是建库参数或追加查询的理由。
- 调用方把业务名称映射到 DrdsDB 且要求只读、不接管时，该名称是资源逻辑 ID，不是 ROS 导入/接管功能；用数据源，不改用创建资源。
- 模板不证明实例库存、账号权限或运行时健康。
