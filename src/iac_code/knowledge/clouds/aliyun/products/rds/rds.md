# 阿里云 RDS 产品指南

RDS 是阿里云托管的关系型数据库服务，支持 MySQL、SQL Server、PostgreSQL、MariaDB，容灾、备份恢复、监控与弹性伸缩由平台负责。ROS 可创建实例、账号、数据库、授权与 AD 域配置，也可只读引用既有实例与数据库清单；原生 JSON 模板用必选的 `ROSTemplateFormatVersion: "2015-09-01"`。 [云数据库RDS简介](https://help.aliyun.com/zh/rds/product-overview/what-is-apsaradb-rds-what-is-apsaradb-rds) · [模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)

**选型与查阅**：常规声明、绑定与写输出读对应小节；已覆盖类型的必填、可更新性与返回属性可直接采用、无需联网复核；判据与排查读专题。草稿改写不属跨实例迁移；跨实例迁移、源处置、形态选型与排查读专题。未覆盖或冲突再查官方定义，不据摘录推断。条件启用时，资源与消费其返回值的输出须同处有效分支；必填由省略 `Default` 表达，`Required` 只影响控制台展示、不参与参数校验。 [Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)

## 迁移前查询分流

含处置、释放保护、计费、灾备或状态锁定任一项，用 `DATASOURCE::RDS::DBInstance` 做实例级核对，库级清单不能推断实例级结论；仅确定库级迁移范围用 `DATASOURCE::RDS::Databases`，`Accounts` 只作只读核对；两类都要时各声明一个并绑定同一源实例 ID，先实例级、后库级，不重复同类查询。字段分工、查阅顺序与误用边界见 [配置迁移前的查询分流与查阅顺序](knowledge://clouds/aliyun/products/rds/migration-query-routing.md)。

## 新建实例与规格、存储、IO 选型

`ALIYUN::RDS::DBInstance` 创建实例，生命周期由资源栈管理；复用既有实例改用下方只读数据源。必填 `Engine`、`EngineVersion`、`DBInstanceClass`、`DBInstanceStorage`（GB）、`SecurityIPList`（IP 白名单）；MariaDB 须 `VSwitchId`。完整属性见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)。

扩容先分瓶颈：容量不足才扩存储；容量够而仅 IOPS 触顶，先核实目标组合是否支持高性能云盘弹性 IO，不支持或业务不接受再评估存储类型或规格升配。引擎与系列（`Category`）、弹性 IO 支持范围、可售组合与变配步长见 [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md)；Serverless 取舍与空闲成本见 [实例形态与计费选择](knowledge://clouds/aliyun/products/rds/instance-form-selection.md)；白名单格式、访问面与备份基线见 [网络访问面、备份与性能基线](knowledge://clouds/aliyun/products/rds/network-backup-performance.md)。

## 引用既有 RDS 实例

`DATASOURCE::RDS::DBInstance` 只读查询既有实例，声明在 `Resources` 下（ROS 无 `DataSources` 段），不创建、修改、释放或接管生命周期。无必填输入，`DBInstanceId`、`RefreshOptions` 为可选 `String`；定位确定实例时显式传 `DBInstanceId`，勿为「补齐必填」加创建型属性。结果用 `Fn::GetAtt` 读 `DBInstanceId` 等官方返回属性，不用 `Ref`、输入参数或逻辑 ID 顶替；只读与创建型返回集合不同。 [数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)

状态锁定、刷新语义、磁盘单位换算、下游绑定与引用排查见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)；迁移后处置源实例见 [配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md)。

## 盘点既有实例的数据库清单

`DATASOURCE::RDS::Databases` 用于迁移或建库前只读盘点既有实例的数据库配置，同样声明在 `Resources` 下：必填 `DBInstanceId` 指定实例；可选 `DBName`、`DBStatus` 只作清单筛选；可选 `RefreshOptions` 仅 `Always`、`Never`，默认 `Never`。`Fn::GetAtt` 顶层仅 `DBNames`（库名列表）与 `Databases`（数据库详情列表）。它不建库、不授权、不迁数据、不接管既有库生命周期；实例级结论须用上文实例级查询核对。筛选、输出绑定、跳过/未命中/未刷新的排查与既有库保护见 [只读盘点既有实例的数据库清单](knowledge://clouds/aliyun/products/rds/database-inventory.md)。 [Databases 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-databases)

## 在实例下创建数据库

`ALIYUN::RDS::Database` 在已确定实例下新建库，不能只读查询、导入既有库或对齐字符集。必填 `DBInstanceId`、`DBName`、`CharacterSetName` 均不可更新，仅可选 `DBDescription` 允许更新；库名实例内唯一。命名、描述、按目标引擎选字符集、新建/栈更新与既有库字符集变更入口见 [创建 RDS 数据库与变更排查](knowledge://clouds/aliyun/products/rds/database-creation-change.md)；常规新建与草稿改写只读该页。输出库名用 `Fn::GetAtt` 读 `DBName`。跨实例迁移建库或目标可能有同名库时读 [迁移建库配置并保护既有库](knowledge://clouds/aliyun/products/rds/database-migration.md)：先核实归属、状态与字符集；缺失才按目标引擎新建；同名同字符集不重复声明并改绑下游，异字符集保留既有库、不承诺原地改配，转经核实的变更流程；不明先暂停复查。 [Database](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database)

## 账号与数据库授权

`ALIYUN::RDS::Account` 在实例上创建账号，必填实例 ID，可绑既有实例或同栈实例；密码由参数传入且勿在输出暴露。`AccountType` 默认 `Normal`，普通账号须逐库授权；`Super` 是否免授权按引擎与建库顺序核实。随实例创建的主账号类型是 `DBInstance` 的 `MasterUserType`，勿与 `AccountType` 混用。 [Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account)

`ALIYUN::RDS::AccountPrivilege` 由栈为账号授权数据库访问，非只读查询：官方属性表只有 `DBInstanceId`、`AccountName`、`DBName`、`AccountPrivilege` 四项，均必填 `String`；无 `Fn::GetAtt`，输出用 `Ref`。仅 `AccountPrivilege` 可原地更新，改实例、账号或库名即改绑定；权限值按目标引擎选（PostgreSQL 加核存储形态）。同栈新建库与账号时 `DependsOn` 写在 Database 上指向 Account，绑既有对象不加。选值、多库配对与排查见 [为数据库账号授权](knowledge://clouds/aliyun/products/rds/account-privilege.md)。跨实例迁移授权时源/目标分开只读查询，先判归属再判缺失；声明不等于导入或接管，移除不等于撤权，分流与前后核对见 [迁移授权配置并保护既有授权](knowledge://clouds/aliyun/products/rds/privilege-migration.md)。 [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

## 既有 RDS SQL Server 实例接入 AD 域

`ALIYUN::RDS::ADInfo` 由资源栈为实例配置 Active Directory 域信息，非只读查询。必填 `String` 五项：`DBInstanceId`、`ADAccountName`、`ADDNS`（域名）、`ADPassword`（域密码）、`ADServerIpAddress`（域控 IP，须与实例同 VPC）；实例规格、计费方式与操作账号另有接入前提。返回值仅 `ADDNS`、`DBInstanceId`，用 `Fn::GetAtt` 读取；域密码参数设 `NoEcho: true`。五项输入均不允许更新，域变更先走官方路径。

首次/既有变更判定、接入前提与排查见 [AD 域配置与变更排查](knowledge://clouds/aliyun/products/rds/ad-domain-config.md)；跨实例迁移或目标已有域配置读 [迁移 AD 域配置并保护既有域配置](knowledge://clouds/aliyun/products/rds/ad-domain-migration.md)：先核实目标域状态与归属，未配置才新建，一致不重复声明、不一致走官方变更路径，移除不等于解域。 [ADInfo](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-adinfo)
