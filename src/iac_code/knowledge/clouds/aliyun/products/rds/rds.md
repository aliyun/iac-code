# 阿里云 RDS 产品指南

RDS 是阿里云托管的关系型数据库服务，支持 MySQL、SQL Server、PostgreSQL 和 MariaDB，适合把高可用、备份恢复、监控与弹性伸缩交给云服务托管。模板既可以创建数据库账号、数据库等对象，也可以只引用既有实例。 [云数据库RDS简介](https://help.aliyun.com/zh/rds/product-overview/what-is-apsaradb-rds-what-is-apsaradb-rds)

## 按场景导航

| 场景 | 先读 |
|------|------|
| 查询既有实例，判定状态与锁定、换算磁盘单位后再配置下游 | [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md) |
| 创建或变更实例前评估可用区、规格与存储 | [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md) |

## 资源选择与复核顺序

1. 只读查询既有实例用 `DATASOURCE::RDS::DBInstance`，不接管实例生命周期。
2. 创建账号、数据库或授权时先确认目标实例，再按依赖顺序组合 `ALIYUN::RDS::Account`、`ALIYUN::RDS::Database`、`ALIYUN::RDS::AccountPrivilege`。
3. 为既有 SQL Server 实例接入 Active Directory 域时，使用 `ALIYUN::RDS::ADInfo`，先核对实例类型、VPC 与域控连通性。
4. 评估可创建规格时，先查询可用区和规格，再按引擎、系列、资源需求与可用区筛选。
5. 模板参数或输出引用失败时，按[静态复核顺序](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)核对绑定、命名与返回值，再查刷新策略与网络。

查证顺序：先读本页与专题结论，再按资源链接核对完整属性与返回值；动态可售信息查产品 API。抓取或检索失败（如网络不可用）不重复重试，不改用其他类型的属性推断。

## 引擎选择

| 引擎 | 推荐场景 | 说明 |
|------|----------|------|
| MySQL | Web 应用、电商、SaaS | 生态最广，开源友好 |
| PostgreSQL | 复杂查询、GIS、分析 | 功能最全，支持 JSON、扩展 |
| SQL Server | .NET 应用、企业系统 | Windows 生态，需授权费 |
| MariaDB | MySQL 替代 | 兼容 MySQL，开源 |

**推荐选择**：优先 MySQL 8.0（长期支持）或 PostgreSQL 15/16；SQL Server 常用 2019 Enterprise/Standard。

## 系列（Category）

| 系列 | 适用 | 说明 |
|------|------|------|
| 基础系列（`Basic`） | 开发/测试 | 单节点无主备，成本低，不建议生产用 |
| 高可用系列（`HighAvailability`） | 生产 | 主备架构，自动切换，推荐 |
| 集群系列（`cluster`，SQL Server 为 `AlwaysOn`） | 读多写少、需弹性节点 | 一主多备、备节点可读，MGR 可保障 RPO=0 |
| 三节点企业系列（`Finance`） | 金融/关键系统 | 三节点强一致复制 |

系列代码取值见 [CreateDBInstance](https://help.aliyun.com/zh/rds/developer-reference/api-rds-2014-08-15-createdbinstance)，集群系列说明见 [RDS MySQL集群系列](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/rds-cluster-edition)。

## 规格与存储

规格代码与容量估算见 [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md)，可售范围以查询结果和购买页为准。

## 存储类型

生产优先 ESSD PL1，高并发写入用 PL2/PL3，测试可用成本更低的 SSD；可选类型以可售查询结果为准。

## 网络配置

- 生产环境：只开放内网访问，禁止公网直连
- 开发/测试：可临时开放公网，IP 白名单严格限制
- 使用安全组或 IP 白名单控制访问来源

## 备份策略

- 自动备份：开启，保留 7 天以上
- 备份时间：业务低峰期（如凌晨 2-4 点）
- 跨地域备份：关键数据开启，防止地域级灾难

## 账户类型与权限

- `MasterUserType: Super`：超级账户，自动拥有所有数据库的全部权限，**不需要**创建 `ALIYUN::RDS::AccountPrivilege` 资源
- `MasterUserType: Normal`：普通账户，需通过 `ALIYUN::RDS::AccountPrivilege` 单独授权数据库访问权限

## 新建实例

`ALIYUN::RDS::DBInstance` 用于创建 RDS 数据库实例，实例生命周期由资源栈管理；复用既有实例时改用下方只读数据源。必填 `Engine`、`EngineVersion`、`DBInstanceClass`、`DBInstanceStorage`（单位 GB，每 5 GB 递增）和 `SecurityIPList`（IP 白名单，半角逗号分隔，不可重复）；MariaDB 必须指定 `VSwitchId`；使用参数查询功能时 `ZoneId`、`DBInstanceStorageType`、`Category` 建议必填，否则校验不完全。新建前先按 [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md) 确认可售组合，完整属性与返回值见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)。

## 引用既有 RDS 实例

`DATASOURCE::RDS::DBInstance` 只读查询既有 RDS 实例，不创建、修改或释放实例，目标实例须已存在且可查询；查询成功不等于实例可承接下游写操作。输入与刷新取值、参数命名、状态与锁定判定、磁盘单位换算与引用排查见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)。 [DBInstance 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)

## 数据库账号与库

`ALIYUN::RDS::Account` 用于在指定实例上创建数据库账号，核心依赖是 `DBInstanceId`，账号名与密码应由调用方参数传入，不要在输出中暴露密码。`ALIYUN::RDS::Database` 用于在实例下创建数据库，依赖实例 ID，并需按目标引擎选择 `CharacterSetName`。两者可以引用既有实例或同栈创建的实例；引用既有实例时可先通过 `DATASOURCE::RDS::DBInstance` 查询，并把返回的 `DBInstanceId` 绑定到下游资源，参数绑定与输出边界见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)。同栈创建并授权时遵循下方 `AccountPrivilege` 的依赖顺序。 [Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [Database](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database)

## 既有 RDS SQL Server 实例接入 AD 域

`ALIYUN::RDS::ADInfo` 为 RDS 实例配置 Active Directory 域信息。必填属性 `DBInstanceId`（实例 ID）、`ADAccountName`（域账号）、`ADDNS`（域名）、`ADPassword`（域账号密码）和 `ADServerIpAddress`（域控服务器 IP）均为字符串。按 ROS 资源文档要求，将域控和实例放在同一 VPC，并按 SQL Server 产品文档核对实例类型及网络连通性。使用无默认值的 `String` 参数传递密码，为该参数设置 `NoEcho: true`，输出只读取所需的信息。该资源可用 `Fn::GetAtt` 读取 `DBInstanceId` 和 `ADDNS`。 [ADInfo](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-adinfo) · [RDS SQL Server 实例接入自建域](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/connect-an-apsaradb-rds-for-sql-server-instance-to-a-self-managed-domain)

## 通过 ROS 为数据库账号授权

`ALIYUN::RDS::AccountPrivilege` 为数据库账号授予访问权限。必填的 `DBInstanceId`、`AccountName`、`DBName` 和 `AccountPrivilege` 均为字符串。一次指定多个数据库时，`DBName` 和 `AccountPrivilege` 各用半角逗号分隔，名称与权限按位置一一对应。权限可选 `ReadWrite`、`ReadOnly`、`DDLOnly` 和 `DMLOnly`，按目标引擎支持情况选择。同一栈创建 `ALIYUN::RDS::Database` 和 `ALIYUN::RDS::Account` 时，按官方资源约定让数据库通过 `DependsOn` 依赖账号，并在授权资源中引用所需数据库和账号。 [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

## 最佳实践

- 连接池：应用层使用连接池（如 HikariCP、pgBouncer），避免连接数暴涨
- 慢查询：开启慢查询日志，阈值 1 秒
- 参数调优：生产环境根据业务调整 `innodb_buffer_pool_size` 等核心参数
- 只读实例：读多写少场景添加只读实例分担压力
