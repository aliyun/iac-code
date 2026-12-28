# 为数据库账号授权

用 `ALIYUN::RDS::AccountPrivilege` 为指定 RDS 实例上的账号逐库授权。核对引擎与建库顺序后再判断高权限账号是否需授权。`AccountType` 不支持原地更新，普通账号无法直接改为 `Super`。[AccountPrivilege 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

SQL Server 高权限账号创建时自动获得已有库的 `db_owner`，账号创建后新增的库不自动获得，须手动授权。控制台或 API 删除高权限账号前须转移其拥有的 Schema，删除会清除权限并影响连接。ROS 栈删除行为须另行核实。[Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [SQL Server 账号权限](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/create-a-standard-account-privileged-account-and-a-global-read-only-account) · [删除账号](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/delete-an-account-for-an-rds-sql-server-instance)

## 绑定目标与输入声明

`DBInstanceId`、`AccountName`、`DBName`、`AccountPrivilege` 均为必填 `String`。`Properties` 用官方属性名，`Parameters` 和引用按调用方约定命名。必填参数省略 `Default`，`Required` 仅影响控制台展示。[Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)

- **同栈新建账号和数据库**。用 `Fn::GetAtt` 读取 `ALIYUN::RDS::Account` 的 `AccountName` 和 `ALIYUN::RDS::Database` 的 `DBInstanceId`、`DBName`。在 **Database 资源**上设置 `DependsOn` 指向账号资源逻辑 ID，与 `Type`、`Properties` 同级。授权资源的引用只建立自身依赖。[Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [Database](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database) · [Resources](https://help.aliyun.com/zh/ros/user-guide/resources)
- **复用既有对象**。先核实账号和数据库已就绪且属于同一实例。实例 ID 可来自参数、`DATASOURCE::RDS::DBInstance` 或同栈 `ALIYUN::RDS::DBInstance`。只新建其中一方时按实际资源关系安排依赖，栈外对象无需声明同栈依赖。

以下为 `Resources` 中的建库片段，`AppAccount` 是账号资源逻辑 ID，`CharacterSetName` 按引擎选择。

```json
{"AppDatabase": {"Type": "ALIYUN::RDS::Database", "DependsOn": "AppAccount", "Properties": {"DBInstanceId": "<实例ID>", "DBName": "<数据库名>", "CharacterSetName": "<按引擎选>"}}}
```

## 按引擎与存储形态选择权限

按 `DBInstanceId` 核对引擎，PostgreSQL 还须确认存储形态。参数化权限时按目标分支设置 `AllowedValues`，合并各行会放行不匹配的权限。

| 目标实例分支 | 官方允许的 `AccountPrivilege` 值 | 不匹配或条件不明时 |
| --- | --- | --- |
| MySQL、MariaDB | `ReadWrite`（读写）、`ReadOnly`（只读）、`DDLOnly`（仅 DDL）、`DMLOnly`（仅 DML） | 若配置了 `DBOwner`，按实际操作需求改选本行值。 |
| SQL Server | `ReadWrite`、`ReadOnly`、`DBOwner`（数据库所有者） | 仅需 DDL 或 DML 时另查官方授权方式。 |
| PostgreSQL 云盘版 | `DBOwner` | 先确认可接受数据库所有者权限，否则另查授权方案。 |
| PostgreSQL 其他存储形态或形态不明 | 先核实支持范围 | 按实际存储类型查官方定义。 |

未覆盖组合的查询入口：[AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege) · [GrantAccountPrivilege](https://help.aliyun.com/zh/rds/developer-reference/api-rds-2014-08-15-grantaccountprivilege)

## 多库授权配对

`DBName` 与 `AccountPrivilege` 各用半角逗号分隔，库名与权限数量必须一致，按顺序一一对应。例如 MySQL 的 `DBName` 为 `sales,audit`，`AccountPrivilege` 为 `ReadWrite,ReadOnly`，表示对 sales 读写、对 audit 只读。调整顺序时同步移动对应权限，逐库核实引擎支持的取值。[GrantAccountPrivilege](https://help.aliyun.com/zh/rds/developer-reference/api-rds-2014-08-15-grantaccountprivilege) [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

账号类型和建库依赖见[创建 RDS 账号并授予数据库权限](knowledge://clouds/aliyun/products/rds/database-accounts.md)。`ALIYUN::POLARDB::AccountPrivilege` 是另一产品的授权资源（绑定集群 `DBClusterId` 而非 RDS 实例），其权限枚举与更新语义不适用于本资源，检索命中时不据此推断。

## 变更授权与更换绑定对象

- **只改权限**。实例、账号和库名不变时，可原地更新 `AccountPrivilege`，例如将 `ReadOnly` 改为 `ReadWrite`。多库逐项核对权限值和顺序。
- **改绑定**。更换实例、账号或增删库名均不支持原地更新。先查控制台或 RDS API 的当前授权，核实新对象的归属和依赖，再按 ROS 更新规则评估替换、重建和权限中断风险。
- **核对结果**。授权资源没有 `Fn::GetAtt` 返回属性，输出可用 `Ref` 指向资源逻辑 ID。要核对各库账号权限，查询 `DATASOURCE::RDS::Databases` 的 `Databases` 条目中 `Accounts` 字段。见[数据库清单](knowledge://clouds/aliyun/products/rds/database-inventory.md)。
