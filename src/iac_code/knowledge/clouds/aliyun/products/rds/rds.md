# 阿里云 RDS 产品指南

RDS 是阿里云托管的关系型数据库服务，支持 MySQL、SQL Server、PostgreSQL 和 MariaDB，高可用、备份恢复、监控与弹性伸缩由平台负责。模板可创建账号、数据库等对象，也可只引用既有实例。 [云数据库RDS简介](https://help.aliyun.com/zh/rds/product-overview/what-is-apsaradb-rds-what-is-apsaradb-rds)

## 按场景导航

| 场景 | 先读 |
|------|------|
| 查询既有实例，判定状态与锁定、换算磁盘单位后再配置下游 | [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md) |
| 创建或变更实例前评估可用区、规格与存储 | [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md) |
| 迁移既有实例配置后处置源实例 | [配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md) |

## 资源选择与复核顺序

1. 只读查询既有实例用 `DATASOURCE::RDS::DBInstance`，不接管实例生命周期，声明在 `Resources` 下（无 `DataSources` section）；类型未解析时按只读查询选 `DATASOURCE::`、创建与生命周期管理选 `ALIYUN::` 定位。
2. 创建账号、数据库或授权时先确认目标实例，再按依赖顺序组合 `ALIYUN::RDS::Account`、`ALIYUN::RDS::Database`、`ALIYUN::RDS::AccountPrivilege`。
3. 既有 SQL Server 实例接入 AD 域用 `ALIYUN::RDS::ADInfo`，先核对实例类型、VPC 与域控连通性。
4. 评估可创建规格时先查可用区与规格，再按引擎、系列与资源需求筛选。
5. 模板参数或输出引用失败时，按[静态复核顺序](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)核对绑定、命名与返回值，再查刷新策略与网络。

查证顺序：先读本页与专题；资源类型、输入与返回值查 ROS 资源定义（`GetResourceType` 或官方 schema 页），动态可售与运行态查产品 API。元数据临时不可用时原样重试一次，仍失败则按已引用的官方定义核对并记录临时失败，不判定类型或 API 不支持；网络不可用不重复重试，不用其他类型的属性推断。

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

`ALIYUN::RDS::DBInstance` 创建 RDS 实例，生命周期由资源栈管理；复用既有实例改用下方只读数据源。必填 `Engine`、`EngineVersion`、`DBInstanceClass`、`DBInstanceStorage`（单位 GB，每 5 GB 递增）和 `SecurityIPList`（IP 白名单，半角逗号分隔，不可重复）；MariaDB 必须指定 `VSwitchId`；使用参数查询功能时 `ZoneId`、`DBInstanceStorageType`、`Category` 建议必填，否则校验不完全。新建前先按 [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md) 确认可售组合，完整属性与返回值见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)。

## 引用既有 RDS 实例

`DATASOURCE::RDS::DBInstance` 只读查询既有实例，不创建、修改或释放；目标实例须已存在，查询成功不等于可承接下游写操作。输入、刷新、命名、状态锁定、磁盘单位与引用排查见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)。迁移后处置源实例前，先核对 `DeletionProtection`、`PayType`、`GuardDBInstanceId`，判定流程见 [配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md)。 [DBInstance 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)

## 数据库账号与库

`ALIYUN::RDS::Account` 在指定实例上创建数据库账号，依赖 `DBInstanceId`，账号名与密码由调用方参数传入，勿在输出暴露密码。`ALIYUN::RDS::Database` 在实例下创建数据库，依赖实例 ID，按目标引擎选 `CharacterSetName`。两者可绑定既有实例（用数据源返回的 `DBInstanceId`）或同栈创建的实例，绑定与输出边界见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)；同栈授权按下方 `AccountPrivilege` 依赖顺序。 [Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [Database](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database)

## 既有 RDS SQL Server 实例接入 AD 域

`ALIYUN::RDS::ADInfo` 为 RDS 实例配置 Active Directory 域信息。必填字符串 `DBInstanceId`、`ADAccountName`（域账号）、`ADDNS`（域名）、`ADPassword`（域密码）、`ADServerIpAddress`（域控 IP）。域控须与实例同 VPC，实例类型与连通性按 SQL Server 产品文档核对。域密码用无默认值的 `String` 参数并设 `NoEcho: true`，输出只取所需信息。官方仅返回 `DBInstanceId`、`ADDNS`（`Fn::GetAtt`）。 [ADInfo](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-adinfo) · [RDS SQL Server 实例接入自建域](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/connect-an-apsaradb-rds-for-sql-server-instance-to-a-self-managed-domain)

## 通过 ROS 为数据库账号授权

`ALIYUN::RDS::AccountPrivilege` 为数据库账号授予访问权限，必填 `DBInstanceId`、`AccountName`、`DBName`、`AccountPrivilege`（均为字符串），账号与数据库须先就绪。多库授权配对、权限取值与引擎支持、同栈 `DependsOn` 顺序见 [为数据库账号授权](knowledge://clouds/aliyun/products/rds/account-privilege.md)。 [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

## 最佳实践

- 连接池：应用层用 HikariCP、pgBouncer 等避免连接数暴涨
- 慢查询：开启慢查询日志（阈值 1 秒），按业务调整 `innodb_buffer_pool_size` 等参数
- 只读实例：读多写少场景添加只读实例分担压力
