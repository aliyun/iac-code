# 云原生分布式数据库 PolarDB-X 产品入口

PolarDB-X（云原生数据库 PolarDB 分布式版）面向高吞吐、大存储、低延时、易扩展、超高可用的业务增长场景，采用集中式/分布式一体化架构：标准版 100% 兼容原生 MySQL，企业版高度兼容 MySQL；需要分布式扩展时，标准版可原地无损升级为企业版，无需数据迁移与应用改造（[官方产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)）。

## 按版本选择 ROS 资源

建库前先确认实例存在及版本。1.0（DRDS）和 2.0 的实例 ID、库名、拆分方式及返回属性各有定义。建库资源不创建实例、网络或底层存储。

- **架构与升级**：[产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)介绍高可用部署、默认主键拆分与升级条件。
- **2.0 既有库**：[2.0 既有数据库配置迁移与旧库保护](knowledge://clouds/aliyun/products/polardbx/database-existing-config-migration.md)。先核对属性能否更新，再确认本栈归属。不可更新或归属不明时保留旧库和访问路径。

已收录字段、枚举与返回属性可直接使用。仅在缺少字段、目标环境有差异或需确认支持性时查[资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)。

## ROS 资源与操作

- [`ALIYUN::PolarDBX::Database`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardbx-database)：在已有 2.0 实例上建库，设置字符集、模式、描述或账号授权。见[建库模式与账号授权选型](knowledge://clouds/aliyun/products/polardbx/database-mode-selection.md)。
- [`DATASOURCE::PolarDBX::Databases`](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardbx-databases)：已有 2.0 实例上只读查询数据库清单，不建库、不配账号、不接管库/账号/实例生命周期；必填 `DBInstanceId` 指向既有实例，可选库名、刷新与名称/详情输出选择见[数据库清单只读查询决策](knowledge://clouds/aliyun/products/polardbx/database-list-query.md)。
- [`DATASOURCE::DRDS::DrdsInstances`](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsinstances)：只读查询既有 1.0（DRDS）实例清单，供输出或下游绑定实例 ID/属性；`Type`/`Description`/`ResourceGroupId` 筛选、`Never`/`Always` 刷新与 `InstanceIds`/`Instances` 输出判定见[实例清单只读查询决策](knowledge://clouds/aliyun/products/polardbx/instance-list-query.md)。
- [`ALIYUN::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)：已有 1.0 实例上建库，生命周期归本栈，依赖 `DrdsInstanceId`；无 `Fn::GetAtt` 返回，读库属性另接数据源。按需：[字段边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)、[拆分](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)、[时序](knowledge://clouds/aliyun/products/polardbx/database-creation-timing.md)、[创建后查询](knowledge://clouds/aliyun/products/polardbx/database-operations.md)、[变更](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)、[故障](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md)。
- [`DATASOURCE::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)：只读查询既有库，不接管生命周期；按 `DrdsDatabaseName` 查询、无实例 ID 输入，库名经 `Fn::GetAtt` 读返回。按需：[刷新与输出](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)、[迁移基线](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)。
- [`ALIYUN::DRDS::Account`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account)：已有实例上创建实例级账号并声明库权限，不建库；目标库须已存在或同栈建库提供。必填/授权/返回/可更新性见[账号创建与变更](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)；报错见[账号故障](knowledge://clouds/aliyun/products/polardbx/account-troubleshooting.md)。

1.0 栈外既有库/账号迁入先分仅引用、同名新建、栈纳管，未核实接管前保护旧对象与访问路径：[1.0 既有库迁入](knowledge://clouds/aliyun/products/polardbx/database-existing-migration.md)、[垂直拆分迁入](knowledge://clouds/aliyun/products/polardbx/vertical-db-migration-readiness.md)、[既有账号迁入](knowledge://clouds/aliyun/products/polardbx/account-existing-migration.md)。
