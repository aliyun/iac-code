# 阿里云 RDS 产品指南

RDS 是阿里云托管的关系型数据库服务，支持 MySQL、SQL Server、PostgreSQL 和 MariaDB，高可用、备份恢复、监控与弹性伸缩由平台负责。模板可创建账号、数据库等对象，也可只引用既有实例。 [云数据库RDS简介](https://help.aliyun.com/zh/rds/product-overview/what-is-apsaradb-rds-what-is-apsaradb-rds)

## 按场景导航

| 场景 | 先读 |
|------|------|
| 查询既有实例，判定状态与锁定、换算磁盘单位后再配置下游 | [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md) |
| 波动或间歇负载，选 Serverless 或常规实例 | [实例形态与计费选择](knowledge://clouds/aliyun/products/rds/instance-form-selection.md) |
| 创建或变更实例前评估可用区、规格与存储 | [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md) |
| 迁移既有实例配置后处置源实例 | [配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md) |

只读引用既有实例只需读对应专题；形态、可售与处置专题仅在涉及相应决策时读取。

## 资源选择与复核顺序

1. 只读查询既有实例用 `DATASOURCE::RDS::DBInstance`，不接管实例生命周期，声明在 `Resources` 下（无 `DataSources` section）；类型未解析时按只读查询选 `DATASOURCE::`、创建与生命周期管理选 `ALIYUN::` 定位。
2. 创建账号、数据库或授权时先确认目标实例，再按依赖顺序组合 `ALIYUN::RDS::Account`、`ALIYUN::RDS::Database`、`ALIYUN::RDS::AccountPrivilege`。
3. 既有 SQL Server 实例接入 AD 域用 `ALIYUN::RDS::ADInfo`，先核对实例类型、VPC 与域控连通性。
4. 评估可创建规格时先固定引擎、版本、地域与可用性要求，再核实实例形态与可售组合。
5. 模板参数或输出引用失败时，按[引用失败时的核对要点](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)核对绑定、类型与返回值，再查刷新策略与网络。

查证顺序：资源类型、输入与返回值以 ROS 资源定义（`GetResourceType` 或官方 schema 页）为准，动态可售与运行态以产品 API 为准。元数据或网络临时失败不证明类型或 API 不支持；RDS 各类型的输入、返回值与属性名须分别核对，不用其他 ROS 类型或其他产品专题类比推断。

## 引擎与系列

先固定应用兼容的引擎与版本，再按可用性架构选系列（`Category`）：生产优先高可用系列，开发/测试可用基础系列，读多写少评估集群系列。引擎特性、系列代码与可售组合见 [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md)。

## 规格与存储

规格代码、容量估算与可售范围见 [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md)，以查询结果和购买页为准。生产优先 ESSD PL1，高并发写入用 PL2/PL3，测试用更低价的 SSD。

## 网络配置

- 生产只开放内网访问，禁止公网直连；开发/测试可临时开放公网，访问来源用安全组或 IP 白名单严格限制

## 备份策略

- 自动备份：开启，保留 7 天以上
- 备份时间：业务低峰期（如凌晨 2-4 点）
- 跨地域备份：关键数据开启，防止地域级灾难

## 账户类型与权限

- `MasterUserType: Super`：超级账户已拥有全部数据库的全部权限，无需 `ALIYUN::RDS::AccountPrivilege`；`Normal`：普通账户须用它单独授权数据库访问权限

## 新建实例

`ALIYUN::RDS::DBInstance` 创建 RDS 实例，生命周期由资源栈管理；复用既有实例改用下方只读数据源。必填 `Engine`、`EngineVersion`、`DBInstanceClass`、`DBInstanceStorage`（单位 GB，每 5 GB 递增）和 `SecurityIPList`（IP 白名单，半角逗号分隔，不可重复）；MariaDB 必须指定 `VSwitchId`；使用参数查询功能时 `ZoneId`、`DBInstanceStorageType`、`Category` 建议必填，否则校验不完全。新建前先按 [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md) 确认可售组合。

负载波动或间歇时，先固定引擎、版本、地域与可用性要求，再核实目标组合是否支持 Serverless 及其自动扩缩容、自动启停：支持且业务接受弹性容量与唤醒延迟时可选 Serverless；稳定负载或不支持时优先常规实例，按可售组合评估规格与存储。人工暂停仅部分实例支持，与 Serverless 自动启停条件不同；「暂停只付存储费」与宣传折扣不作默认成本假设。判定分支、官方核实入口、启停条件与空闲成本假设见 [实例形态与计费选择](knowledge://clouds/aliyun/products/rds/instance-form-selection.md)。完整属性与返回值见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)。

## 引用既有 RDS 实例

`DATASOURCE::RDS::DBInstance` 只读查询既有实例，不创建、修改或释放；目标实例须已存在，查询成功不等于可承接下游写操作。输入、刷新、绑定、状态锁定、磁盘单位与引用排查见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)。迁移后处置源实例前，先核对 `DeletionProtection`、`PayType`、`GuardDBInstanceId`，判定流程见 [配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md)。 [DBInstance 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)

## 数据库账号与库

`ALIYUN::RDS::Account` 在指定实例上创建数据库账号，依赖 `DBInstanceId`，账号名与密码由调用方参数传入，勿在输出暴露密码。`ALIYUN::RDS::Database` 在实例下创建数据库，依赖实例 ID，按目标引擎选 `CharacterSetName`。两者可绑定既有实例（用数据源返回的 `DBInstanceId`）或同栈创建的实例，绑定与输出边界见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)；同栈授权按下方 `AccountPrivilege` 依赖顺序。 [Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [Database](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database)

## 既有 RDS SQL Server 实例接入 AD 域

`ALIYUN::RDS::ADInfo` 为 RDS 实例配置 Active Directory 域信息。必填字符串 `DBInstanceId`、`ADAccountName`（域账号）、`ADDNS`（域名）、`ADPassword`（域密码）、`ADServerIpAddress`（域控 IP）。域控须与实例同 VPC，实例类型与连通性按 SQL Server 产品文档核对。域密码用无默认值的 `String` 参数并设 `NoEcho: true`，输出只取所需信息。官方仅返回 `DBInstanceId`、`ADDNS`（`Fn::GetAtt`）。 [ADInfo](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-adinfo) · [RDS SQL Server 实例接入自建域](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/connect-an-apsaradb-rds-for-sql-server-instance-to-a-self-managed-domain)

## 通过 ROS 为数据库账号授权

`ALIYUN::RDS::AccountPrivilege` 为数据库账号授予访问权限，必填 `DBInstanceId`、`AccountName`、`DBName`、`AccountPrivilege`（均为字符串），账号与数据库须先就绪。多库授权配对、权限取值与引擎支持、同栈 `DependsOn` 顺序见 [为数据库账号授权](knowledge://clouds/aliyun/products/rds/account-privilege.md)。 [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

## 最佳实践

- 连接池：应用层用 HikariCP、pgBouncer 等避免连接数暴涨；Serverless 自动启停时保活连接会阻止暂停，按形态取舍
- 慢查询：开启慢查询日志（阈值 1 秒），按业务调整 `innodb_buffer_pool_size` 等参数
- 只读实例：读多写少场景添加只读实例分担压力
