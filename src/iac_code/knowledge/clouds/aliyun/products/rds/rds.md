# 阿里云 RDS 选型指南

## 相关知识

- [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md)
- [RDS MySQL 备份查询与恢复](knowledge://clouds/aliyun/products/rds/backup-restore.md)（在用或已释放实例、备份集与时间点恢复）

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
| 高可用版（HA） | 视引擎和配置而定 | 生产 | RDS MySQL 主备可同区或跨区，自动切换不保证跨可用区容灾 |
| 三节点企业版（Cluster） | 三 AZ | 金融/关键系统 | 一主两备，RPO=0 |

RDS MySQL 高可用版只指定单个主区和一台交换机时，说明模板未显式指定备区，不能据此承诺主备跨区，也不要断言备库一定在同区。应用层跨区不决定数据库的备区。[高可用系列](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/rds-high-availability-edition)

ROS `ALIYUN::RDS::DBInstance` 指定主备跨区时，先核实规格和主备区组合可售。

- `ZoneId` 指定主区，`SlaveZoneIds` 列出不同的备区。`VSwitchId` 用 `Fn::Join` 按先主后备的顺序将对应交换机 ID 用英文逗号拼成字符串。
- 另选 `MultiAZ: true` 时不能同时指定 `ZoneId`。[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)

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

## RDS MySQL 公网连接计费

申请实例自带的[外网地址](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/apply-for-or-release-a-public-endpoint-for-an-apsaradb-rds-for-mysql-instance)和通过该地址连接数据库产生的公网流量（入站、出站）均不收费。实例费用另计，外网下载备份文件超出免费额度的部分按量计费。

## RDS MySQL 访问来源

[IP 白名单与关联安全组](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/set-security-group) 同时生效，允许来源取并集。安全组放行的是组内 ECS 实例，组的入站规则不会收窄已放行的 IP 网段。仅走内网也不代表仅应用层可访问。

核对 [ROS DBInstance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance) 的必填 `SecurityIPList` 和可选 `SecurityGroupId`。只允许指定应用 ECS 时，每台实例的 [PrivateIp](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecs-instance) 返回单个 IP 字符串。单台直接引用，多台将各自的 `Fn::GetAtt` 放入同一个列表，用一次 `Fn::Join` 以英文逗号拼接。不必再关联安全组，若保留则核对其全部成员。明确允许整个 VPC 时才填写对应网段，并如实说明范围。数据库登录仍需认证。

## 备份策略

- 自动备份：开启，保留 7 天以上
- 备份时间：业务低峰期（如凌晨 2-4 点）
- 跨地域备份：关键数据开启，防止地域级灾难

## RDS MySQL 释放后备份留存

- 实例内手动备份只增加恢复点，不改变释放后的保留策略。查看目标实例的 `DescribeBackupPolicy.ReleasedKeepPolicy`，字段缺失时先核实，不能按默认值推断。
- `None` 不保留任何实例备份，包括手动备份。`Lastest` 只保留最后一个已完成的备份，`All` 保留全部已完成的备份。后续备份可能替换需要的最后一个恢复点。
- 需要留存时，释放前确认实例支持该策略、策略已生效且覆盖所需的已完成备份。否则先将数据逻辑导出至独立存储并验证可恢复。云盘快照备份不支持直接下载。

## 账户类型与权限

- `MasterUserType: Super`：超级账户，自动拥有所有数据库的全部权限，**不需要**创建 `ALIYUN::RDS::AccountPrivilege` 资源
- `MasterUserType: Normal`：普通账户，需通过 `ALIYUN::RDS::AccountPrivilege` 单独授权数据库访问权限

## 最佳实践

- 连接池：应用层使用连接池（如 HikariCP、pgBouncer），避免连接数暴涨
- 慢查询：开启慢查询日志，阈值 1 秒
- 参数调优：生产环境根据业务调整 `innodb_buffer_pool_size` 等核心参数
- 只读实例：读多写少场景添加只读实例分担压力

## 既有 RDS SQL Server 实例接入 AD 域

`ALIYUN::RDS::ADInfo` 为 RDS 实例配置 Active Directory 域信息。必填属性 `DBInstanceId`（实例 ID）、`ADAccountName`（域账号）、`ADDNS`（域名）、`ADPassword`（域账号密码）和 `ADServerIpAddress`（域控服务器 IP）均为字符串。按 ROS 资源文档要求，将域控和实例放在同一 VPC，并按 SQL Server 产品文档核对实例类型及网络连通性。使用无默认值的 `String` 参数传递密码，为该参数设置 `NoEcho: true`，输出只读取所需的信息。该资源可用 `Fn::GetAtt` 读取 `DBInstanceId` 和 `ADDNS`。 [ADInfo](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-adinfo) · [RDS SQL Server 实例接入自建域](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/connect-an-apsaradb-rds-for-sql-server-instance-to-a-self-managed-domain)

## 通过 ROS 为数据库账号授权

`ALIYUN::RDS::AccountPrivilege` 为数据库账号授予访问权限。必填的 `DBInstanceId`、`AccountName`、`DBName` 和 `AccountPrivilege` 均为字符串。一次指定多个数据库时，`DBName` 和 `AccountPrivilege` 各用半角逗号分隔，名称与权限按位置一一对应。权限可选 `ReadWrite`、`ReadOnly`、`DDLOnly` 和 `DMLOnly`，按目标引擎支持情况选择。同一栈创建 `ALIYUN::RDS::Database` 和 `ALIYUN::RDS::Account` 时，按官方资源约定让数据库通过 `DependsOn` 依赖账号，并在授权资源中引用所需数据库和账号。 [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

## 库存相关属性（模板中须参数化为 Parameters）

| 属性 | 说明 |
|------|------|
| ZoneId | 可用区 |
| DBInstanceClass | 数据库实例规格 |
| DBInstanceStorageType | 存储类型 |
