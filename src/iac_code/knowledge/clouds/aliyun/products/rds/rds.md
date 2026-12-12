# 阿里云 RDS 产品指南

RDS 是阿里云托管的关系型数据库服务，支持 MySQL、SQL Server、PostgreSQL 和 MariaDB，适合把高可用、备份恢复、监控与弹性伸缩交给云服务托管。模板既可以创建数据库账号、数据库等对象，也可以只引用既有实例。 [云数据库RDS简介](https://help.aliyun.com/zh/rds/product-overview/what-is-apsaradb-rds-what-is-apsaradb-rds)

## 相关专题

- [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)
- [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md)

## 资源选择顺序

1. 只引用既有 RDS 实例、不新建实例时，使用 `DATASOURCE::RDS::DBInstance`。
2. 创建账号、数据库或授权时，先确认目标实例，再按依赖顺序组合 `ALIYUN::RDS::Account`、`ALIYUN::RDS::Database` 和 `ALIYUN::RDS::AccountPrivilege`。
3. 评估可创建规格时，先查询可用规格，再按引擎、系列、资源需求和可用区筛选。

## 引擎选择

| 引擎 | 推荐场景 | 说明 |
|------|----------|------|
| MySQL | Web 应用、电商、SaaS | 生态最广，开源友好 |
| PostgreSQL | 复杂查询、GIS、分析 | 功能最全，支持 JSON、扩展 |
| SQL Server | .NET 应用、企业系统 | Windows 生态，需授权费 |
| MariaDB | MySQL 替代 | 兼容 MySQL，开源 |

**推荐选择**：优先 MySQL 8.0 或 PostgreSQL 15，除非有特殊需求。

## 版本推荐

- MySQL：**8.0**（长期支持，性能优于 5.7）
- PostgreSQL：**15** 或 **16**
- SQL Server：2019 Enterprise/Standard

## 系列（Edition）

| 系列 | 可用区 | 适用 | 说明 |
|------|--------|------|------|
| 基础版（Basic） | 单 AZ | 开发/测试 | 无主备，成本低，不建议生产用 |
| 高可用版（HA） | 双 AZ | 生产 | 主备架构，自动切换，推荐 |
| 三节点企业版（Cluster） | 三 AZ | 金融/关键系统 | 一主两备，RPO=0 |

## 规格推荐

| 场景 | 推荐规格 | 存储 |
|------|----------|------|
| 开发/测试 | rds.mysql.s1.small (1c2g) | 20 GB |
| 小型应用 | mysql.n2.medium.1 (2c4g) | 100 GB |
| 中型应用 | mysql.n4.large.1 (4c8g) | 200 GB |
| 高并发/大数据 | mysql.n8.xlarge.1 (8c32g) | 500+ GB |

## 存储类型

- **ESSD PL1**：推荐，高 IO，适合大多数生产场景
- **SSD**：性能略低，成本低，适合测试环境
- **ESSD PL2/PL3**：极高 IO，适合高并发写入场景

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

## 引用既有 RDS 实例

`DATASOURCE::RDS::DBInstance` 用于查询既有 RDS 实例，不创建或修改实例。模板不新建实例、仅把既有实例信息用于输出或后续配置时采用；目标实例应已存在且可查询。实例 ID 是否显式传入、栈更新时选择 `Never` 还是 `Always`、以及应暴露哪些返回属性，见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)。 [DBInstance 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)

## 数据库账号与库

`ALIYUN::RDS::Account` 用于在指定实例上创建数据库账号，核心依赖是 `DBInstanceId`，账号名与密码应由调用方参数传入，不要在输出中暴露密码。`ALIYUN::RDS::Database` 用于在实例下创建数据库，依赖实例 ID，并需按目标引擎选择 `CharacterSetName`。两者可以引用既有实例或同栈创建的实例；同栈创建并授权时遵循下方 `AccountPrivilege` 的依赖顺序。 [Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [Database](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database)

## 既有 RDS SQL Server 实例接入 AD 域

`ALIYUN::RDS::ADInfo` 为 RDS 实例配置 Active Directory 域信息。必填属性 `DBInstanceId`（实例 ID）、`ADAccountName`（域账号）、`ADDNS`（域名）、`ADPassword`（域账号密码）和 `ADServerIpAddress`（域控服务器 IP）均为字符串。按 ROS 资源文档要求，将域控和实例放在同一 VPC，并按 SQL Server 产品文档核对实例类型及网络连通性。使用无默认值的 `String` 参数传递密码，为该参数设置 `NoEcho: true`，输出只读取所需的信息。该资源可用 `Fn::GetAtt` 读取 `DBInstanceId` 和 `ADDNS`。 [ADInfo](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-adinfo) · [RDS SQL Server 实例接入自建域](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/connect-an-apsaradb-rds-for-sql-server-instance-to-a-self-managed-domain)

## 通过 ROS 为数据库账号授权

`ALIYUN::RDS::AccountPrivilege` 为数据库账号授予访问权限。必填的 `DBInstanceId`、`AccountName`、`DBName` 和 `AccountPrivilege` 均为字符串。一次指定多个数据库时，`DBName` 和 `AccountPrivilege` 各用半角逗号分隔，名称与权限按位置一一对应。权限可选 `ReadWrite`、`ReadOnly`、`DDLOnly` 和 `DMLOnly`，按目标引擎支持情况选择。同一栈创建 `ALIYUN::RDS::Database` 和 `ALIYUN::RDS::Account` 时，按官方资源约定让数据库通过 `DependsOn` 依赖账号，并在授权资源中引用所需数据库和账号。 [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

## 最佳实践

- 连接池：应用层使用连接池（如 HikariCP、pgBouncer），避免连接数暴涨
- 慢查询：开启慢查询日志，阈值 1 秒
- 参数调优：生产环境根据业务调整 `innodb_buffer_pool_size` 等核心参数
- 只读实例：读多写少场景添加只读实例分担压力

## 库存相关属性（模板中须参数化为 Parameters）

| 属性 | 说明 |
|------|------|
| ZoneId | 可用区 |
| DBInstanceClass | 数据库实例规格 |
| DBInstanceStorageType | 存储类型 |
