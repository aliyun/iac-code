# 阿里云 RDS 产品指南

RDS 是阿里云托管的关系型数据库服务，支持 MySQL、SQL Server、PostgreSQL、MariaDB，容灾、备份恢复、监控与弹性伸缩由平台负责。ROS 可创建实例、账号、数据库、授权与 AD 域配置，也可只读引用既有实例与数据库清单；原生 JSON 模板用必选的 `ROSTemplateFormatVersion: "2015-09-01"`。 [云数据库RDS简介](https://help.aliyun.com/zh/rds/product-overview/what-is-apsaradb-rds-what-is-apsaradb-rds) · [模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)

**读取边界**：先按小节选类型。各节已给出用途、选择条件、关键输入、官方返回集合与最短片段；常规生成、替换绑定、写输出或设条件时读完对应小节即可，不必再 grep RDS 知识库、打开专题或先联网。专题仅用于跨级核对、处置、选型、冲突或排查。条件启用时，资源与消费其返回值的输出须同处有效分支。参数命名、条件与元数据属调用方约定；必填用无 `Default` 的参数表达，`Required` 仅前端展示、不影响验证。 [Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)

## 迁移前查询分流

按任务边界一次选定，避免两类查询往复：

1. **先判定是否包含源实例处置或保护核对**：含处置、释放保护、计费、灾备或状态锁定任一项，先用 `DATASOURCE::RDS::DBInstance` 完成实例级核对；库级清单不能推断这些实例级结论。
2. **仅确定库级迁移范围时，用 `DATASOURCE::RDS::Databases`**；`Accounts` 只作只读核对。
3. **两类都要时各声明一个数据源**，绑定同一源实例 ID，先实例级、后库级，不重复声明同类查询；再按需设 `RefreshOptions`。

字段分工、查阅顺序、刷新语义与误用边界见 [配置迁移前的查询分流与查阅顺序](knowledge://clouds/aliyun/products/rds/migration-query-routing.md)；常规库级只读模板读下文数据库清单一节即可。

## 新建实例与规格、存储、IO 选型

`ALIYUN::RDS::DBInstance` 创建实例，生命周期由资源栈管理；复用既有实例改用下方只读数据源。必填 `Engine`、`EngineVersion`、`DBInstanceClass`、`DBInstanceStorage`（GB）、`SecurityIPList`（IP 白名单）；MariaDB 须 `VSwitchId`。同栈网络和库存参数绑定见[新建实例与同栈依赖](knowledge://clouds/aliyun/products/rds/create-instance.md)。完整属性见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)。

扩容先分瓶颈：容量不足才扩存储；容量够而仅 IOPS 触顶，先核实目标组合是否支持高性能云盘弹性 IO（存储不变、IOPS 上限自动升降），不支持或业务不接受再评估存储类型或规格升配，不要一遇 IO 触顶就扩存储或升更高 PL。引擎与系列（`Category`）、弹性 IO 支持范围、可售组合与变配步长见 [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md)；Serverless 取舍与空闲成本见 [实例形态与计费选择](knowledge://clouds/aliyun/products/rds/instance-form-selection.md)；白名单格式、访问面与备份基线见 [网络访问面、备份与性能基线](knowledge://clouds/aliyun/products/rds/network-backup-performance.md)。

## 引用既有 RDS 实例

`DATASOURCE::RDS::DBInstance` 只读查询既有实例，声明在 `Resources` 下（ROS 无 `DataSources` 段），不创建、修改、释放或接管生命周期。无必填输入，`DBInstanceId`、`RefreshOptions` 为可选 `String`；定位确定实例时显式传 `DBInstanceId`，勿为「补齐必填」加创建型属性。结果用 `Fn::GetAtt` 读 `DBInstanceId` 等官方返回属性，不用 `Ref`、输入参数或逻辑 ID 顶替；只读与创建型返回集合不同。 [数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)

要判断是否复用实例，先读[复用已有实例的条件和依赖](knowledge://clouds/aliyun/products/rds/existing-instance.md)。状态与锁定判定、刷新语义、磁盘单位换算、下游绑定与引用排查见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)；迁移后处置源实例见 [配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md)。

## 盘点既有实例的数据库清单

`DATASOURCE::RDS::Databases` 用于把既有实例的数据库配置迁入新模板前只读盘点，资源同样声明在 `Resources` 下：必填 `DBInstanceId` 指定源实例；可选 `DBName`、`DBStatus` 只作清单筛选；可选 `RefreshOptions` 仅 `Always`、`Never`，默认 `Never`。`Fn::GetAtt` 顶层仅 `DBNames`（库名列表）与 `Databases`（逐库返回库名、状态、字符集、描述与账号权限信息）。它不建库、不授权、不迁数据、不接管既有库生命周期；实例级释放保护、计费、灾备与状态须用上文实例级查询核对。最短局部片段（非完整模板，名称仅作示例）：

```json
{"SourceDatabases": {"Type": "DATASOURCE::RDS::Databases", "Properties": {"DBInstanceId": {"Ref": "SourceInstanceId"}}}}
```

```json
{"SourceDatabaseNames": {"Value": {"Fn::GetAtt": ["SourceDatabases", "DBNames"]}}}
```

筛选语义、返回条目核对、既有库保护与排查见 [只读盘点既有实例的数据库清单](knowledge://clouds/aliyun/products/rds/database-inventory.md)。 [Databases 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-databases)

## 账号、数据库与授权

`ALIYUN::RDS::Account`、`ALIYUN::RDS::Database` 在实例上建账号与库，均必填实例 ID，可绑既有实例（数据源返回的 `DBInstanceId`）或同栈实例；密码由参数传入且勿在输出暴露，建库按引擎选 `CharacterSetName`。`AccountType` 默认 `Normal`，普通账号须逐库授权；`Super` 是否免授权按引擎与建库顺序核实。随实例创建的主账号类型是 `DBInstance` 的 `MasterUserType`，勿与 `AccountType` 混用。资源拆分和账号类型见[创建账号与数据库](knowledge://clouds/aliyun/products/rds/database-accounts.md)。 [Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [Database](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database)

`ALIYUN::RDS::AccountPrivilege` 由栈为普通账号逐库授权，不是只读查询：官方仅四项必填单值 `String`（`DBInstanceId`、`AccountName`、`DBName`、`AccountPrivilege`），属性集合完整；无 `Fn::GetAtt`，输出资源自身用 `Ref`，不用输入参数顶替。批量授权时，`DBName` 与 `AccountPrivilege` 各用半角逗号分隔，库名与权限数量必须一致，按顺序一一对应。仅 `AccountPrivilege` 允许更新，改实例、账号或库名任一项即改绑定，不能按原地更新处理，不推断替换、重建或云端结果。权限值按目标实例引擎选（PostgreSQL 加核存储形态），不设跨引擎全局枚举。同栈新建库与账号时，`DependsOn` 写在 Database 上指向 Account；只绑既有对象不加此依赖。绑定核实、按引擎选值、多库配对与变更排查见 [为数据库账号授权](knowledge://clouds/aliyun/products/rds/account-privilege.md)。 [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

## 既有 RDS SQL Server 实例接入 AD 域

`ALIYUN::RDS::ADInfo` 由资源栈为实例配置 Active Directory 域信息，非只读查询。必填 `String` 五项：`DBInstanceId`、`ADAccountName`、`ADDNS`（域名）、`ADPassword`（域密码）、`ADServerIpAddress`（域控 IP，须与实例同 VPC）；实例规格、计费方式与操作账号另有接入前提。返回值仅 `ADDNS`、`DBInstanceId`，用 `Fn::GetAtt` 读取，不用 `Ref`、输入参数或逻辑 ID 顶替；域密码参数设 `NoEcho: true`。五项输入均不允许更新：改任一项都不是原地更新，先走官方域变更路径，不推断替换、重建或停机。

接入前先核对[域控、DNS、权限和端口要求](knowledge://clouds/aliyun/products/rds/ad-domain.md)。首次配置、既有配置变更与故障排查见 [AD 域配置与变更排查](knowledge://clouds/aliyun/products/rds/ad-domain-config.md)。 [ADInfo](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-adinfo) · [RDS SQL Server 实例接入自建域](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/connect-an-apsaradb-rds-for-sql-server-instance-to-a-self-managed-domain)
