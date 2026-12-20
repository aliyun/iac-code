# 云原生分布式数据库 PolarDB-X 产品入口

PolarDB-X（云原生数据库 PolarDB 分布式版）面向高吞吐、大存储、低延时、易扩展、超高可用的业务增长场景，采用集中式/分布式一体化架构：标准版 100% 兼容原生 MySQL，企业版高度兼容 MySQL；需要分布式扩展时，标准版可原地无损升级为企业版，无需数据迁移与应用改造（[官方产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)）。

## 短路判断

先判产品/实例形态、只读引用既有实例清单，还是已有实例上的建库对象，只走命中分支：

- **形态、适用场景或标准版→企业版升级**：首段能力与形态边界足以作答，不声明建库资源，不进 `Mode`、字符集与账号授权；需能力细节或跨层对照才读[产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)。
- **只读盘点既有 DRDS 实例、为输出或下游取实例 ID/属性**：读[DRDS 实例清单只读查询决策](knowledge://clouds/aliyun/products/polardbx/instance-list-query.md)，不建库、不配账号、不接管实例生命周期。
- **已有 2.0 数据库要把现状写入模板或调整配置**：先读[2.0 既有数据库配置迁移与旧库保护](knowledge://clouds/aliyun/products/polardbx/database-existing-config-migration.md)，未核实归属、路径或不可更新项替代方案前停手，不把同名建库当接管。
- **已确认本栈在已有实例上建库/查库/读数据库清单/配账号**：对象层输入到此才需要，按资源行命中对应专题（2.0 建库与清单查询各读对应行专题）；实例不存在、实例代际或对象路径未核实即停手。

资源行已给出各类型对应专题，不按类型名或通用规则全库检索；命中所需专题即读即用，已收录字段、枚举与返回属性直接采用，不凭模板试探，也不为复证重复联网检索。需要覆盖官方定义的完整枚举或字段时，先采用本库已核验清单；本地未覆盖、与目标环境冲突或需确认当前环境支持性，再读[资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)定位官方定义或 `GetResourceType`。

## 资源选型与关键约束

建库依赖已有实例，不创建实例/网络/底层存储、不执行形态升级；只读清单走数据源，不建库、不接管对象或实例生命周期；两代实例、库名、模式/拆分标识不互套；模板不证明实例库存、账号权限或运行时健康。

- [`ALIYUN::PolarDBX::Database`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardbx-database)：已有 2.0 实例上新建或创建时配置数据库，依赖调用方提供实例 ID；`DatabaseName`、`DBInstanceId`、`CharacterSetName`、`Mode` 不可原地更新，`DatabaseDescription` 与 `Accounts` 仅对已核实本栈管理的既有库按允许更新项处理。字段、模式、授权、返回与报错见[建库模式与账号授权选型](knowledge://clouds/aliyun/products/polardbx/database-mode-selection.md)，既有 2.0 库配置迁移与旧库保护见[2.0 既有数据库配置迁移与旧库保护](knowledge://clouds/aliyun/products/polardbx/database-existing-config-migration.md)。
- [`DATASOURCE::PolarDBX::Databases`](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardbx-databases)：已有 2.0 实例上只读查询数据库清单，不建库、不配账号、不接管库/账号/实例生命周期；必填 `DBInstanceId` 指向既有实例，可选库名、刷新与名称/详情输出选择见[数据库清单只读查询决策](knowledge://clouds/aliyun/products/polardbx/database-list-query.md)。
- [`DATASOURCE::DRDS::DrdsInstances`](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsinstances)：只读查询既有 1.0（DRDS）实例清单，供输出或下游绑定实例 ID/属性；`Type`/`Description`/`ResourceGroupId` 筛选、`Never`/`Always` 刷新与 `InstanceIds`/`Instances` 输出判定见[实例清单只读查询决策](knowledge://clouds/aliyun/products/polardbx/instance-list-query.md)。
- [`ALIYUN::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)：已有 1.0 实例上建库，生命周期归本栈，依赖 `DrdsInstanceId`；无 `Fn::GetAtt` 返回，读库属性另接数据源。按需：[字段边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)、[拆分](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)、[时序](knowledge://clouds/aliyun/products/polardbx/database-creation-timing.md)、[创建后查询](knowledge://clouds/aliyun/products/polardbx/database-operations.md)、[变更](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)、[故障](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md)。
- [`DATASOURCE::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)：只读查询既有库，不接管生命周期；按 `DrdsDatabaseName` 查询、无实例 ID 输入，库名经 `Fn::GetAtt` 读返回。按需：[刷新与输出](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)、[迁移基线](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)。
- [`ALIYUN::DRDS::Account`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account)：已有实例上创建实例级账号并声明库权限，不建库；目标库须已存在或同栈建库提供。必填/授权/返回/可更新性见[账号创建与变更](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)；报错见[账号故障](knowledge://clouds/aliyun/products/polardbx/account-troubleshooting.md)。

1.0 栈外既有库/账号迁入先分仅引用、同名新建、栈纳管，未核实接管前保护旧对象与访问路径：[1.0 既有库迁入](knowledge://clouds/aliyun/products/polardbx/database-existing-migration.md)、[垂直拆分迁入](knowledge://clouds/aliyun/products/polardbx/vertical-db-migration-readiness.md)、[既有账号迁入](knowledge://clouds/aliyun/products/polardbx/account-existing-migration.md)。
