# 阿里云 RDS 产品指南

ROS 支持管理 RDS 实例、账号、数据库、权限和 AD 域配置。复用已有实例时，可用数据源只读查询。

## 迁移前查询分流

1. 核对源实例的释放保护、计费、灾备、状态或锁定信息时，查 `DATASOURCE::RDS::DBInstance`。
2. 仅盘点数据库时，查 `DATASOURCE::RDS::Databases`。其中 `Accounts` 只用于核对权限。
3. 两类都需要时，绑定同一源实例 ID，先查实例再查数据库。见[迁移前查询顺序](knowledge://clouds/aliyun/products/rds/migration-query-routing.md)。

## 新建实例与规格、存储、IO 选型

`ALIYUN::RDS::DBInstance` 创建实例，生命周期由资源栈管理；复用既有实例改用下方只读数据源。必填 `Engine`、`EngineVersion`、`DBInstanceClass`、`DBInstanceStorage`（GB）、`SecurityIPList`（IP 白名单）；MariaDB 须 `VSwitchId`。同栈网络和库存参数绑定见[新建实例与同栈依赖](knowledge://clouds/aliyun/products/rds/create-instance.md)。完整属性见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)。

- 容量不足时按[可售规格和变配步长](knowledge://clouds/aliyun/products/rds/availability.md)扩容。仅 IOPS 触顶时先核实弹性 IO 支持情况，再评估存储类型或规格升级。波动负载见[实例形态与计费](knowledge://clouds/aliyun/products/rds/instance-form-selection.md)。
- RDS MySQL 高可用版支持同区或跨区主备。IP 白名单与关联安全组取并集。见[主备可用区与访问来源](knowledge://clouds/aliyun/products/rds/create-instance.md)、[网络、备份与性能](knowledge://clouds/aliyun/products/rds/network-backup-performance.md)。
- 释放前核对[备份保留与恢复](knowledge://clouds/aliyun/products/rds/backup-restore.md)，手动备份未必在释放后保留。

## RDS MySQL 公网连接计费

申请实例自带的外网地址和通过该地址连接数据库产生的公网流量（入站、出站）均不收费。实例费用另计，外网下载备份文件超出免费额度的部分按量计费。

[外网地址](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/apply-for-or-release-a-public-endpoint-for-an-apsaradb-rds-for-mysql-instance)

## 引用既有 RDS 实例

在 `Resources` 中声明 `DATASOURCE::RDS::DBInstance`。按目标传入 `DBInstanceId`，用 `Fn::GetAtt` 读取实例 ID 和[其他返回属性](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)。更新栈时默认不刷新，需重查时设 `RefreshOptions: Always`。

见[复用条件](knowledge://clouds/aliyun/products/rds/existing-instance.md)、[状态与输出绑定](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)和[迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md)。

## 盘点既有实例的数据库清单

在 `Resources` 中声明 `DATASOURCE::RDS::Databases`，必填 `DBInstanceId`。可用 `DBName`、`DBStatus` 筛选，`RefreshOptions` 默认为 `Never`。输出 `DBNames` 为库名列表，`Databases` 含状态、字符集、描述和账号权限。以下分别为资源和输出片段。

```json
{"SourceDatabases": {"Type": "DATASOURCE::RDS::Databases", "Properties": {"DBInstanceId": {"Ref": "SourceInstanceId"}}}}
```

```json
{"SourceDatabaseNames": {"Value": {"Fn::GetAtt": ["SourceDatabases", "DBNames"]}}}
```

筛选语义、返回条目核对、既有库保护与排查见 [只读盘点既有实例的数据库清单](knowledge://clouds/aliyun/products/rds/database-inventory.md)。 [Databases 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-databases)

## 账号、数据库与授权

[账号](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account)和[数据库](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database)均需实例 ID。密码用敏感参数传入，建库时按引擎选择 `CharacterSetName`。普通账号须逐库授权。见[账号类型与权限](knowledge://clouds/aliyun/products/rds/database-accounts.md)，区分 `AccountType` 与主账号的 `MasterUserType`。

`ALIYUN::RDS::AccountPrivilege` 必填 `DBInstanceId`、`AccountName`、`DBName`、`AccountPrivilege`，仅权限可更新。批量授权时，库名与权限数量必须一致，两列各用英文逗号分隔，按顺序配对。见[按引擎授权](knowledge://clouds/aliyun/products/rds/account-privilege.md)和[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)。

## 既有 RDS SQL Server 实例接入 AD 域

`ALIYUN::RDS::ADInfo` 必填 `DBInstanceId`、`ADAccountName`、`ADDNS`、`ADPassword`、`ADServerIpAddress`。域控与实例需同 VPC，密码参数设 `NoEcho: true`。五项均不可更新，变更前先核对官方域变更流程。用 `Fn::GetAtt` 读取 `ADDNS` 和 `DBInstanceId`。

接入前先核对[域控、DNS、权限和端口要求](knowledge://clouds/aliyun/products/rds/ad-domain.md)。首次配置、既有配置变更与故障排查见 [AD 域配置与变更排查](knowledge://clouds/aliyun/products/rds/ad-domain-config.md)。 [ADInfo](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-adinfo) · [RDS SQL Server 实例接入自建域](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/connect-an-apsaradb-rds-for-sql-server-instance-to-a-self-managed-domain)
