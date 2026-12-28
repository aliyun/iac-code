# 创建 RDS 账号并授予数据库权限

## 何时拆分资源

用 `ALIYUN::RDS::Account` 创建账号，用 `ALIYUN::RDS::Database` 建库。两者就绪后，用 `ALIYUN::RDS::AccountPrivilege` 为普通账号逐库授权。实例、网络和白名单须单独配置。[Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

## 账号类型与权限选择

独立账号用 `AccountType`，`ALIYUN::RDS::DBInstance` 的主账号用 `MasterUserType`。普通账号为 `Normal`（独立账号默认），高权限账号为 `Super`。SQL Server 专用的 `Sysadmin` 须核对目标版本和资源定义。高权限账号的授权范围取决于引擎和建库顺序，新增数据库也须核对权限。[Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [DBInstance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)

`AccountPrivilege` 的 `DBInstanceId`、`AccountName`、`DBName` 和 `AccountPrivilege` 均为必填 `String`。批量授权时，`DBName` 和 `AccountPrivilege` 各用半角逗号分隔。库名与权限数量必须一致，按顺序一一对应。具体示例和变更限制见[为数据库账号授权](knowledge://clouds/aliyun/products/rds/account-privilege.md)。[GrantAccountPrivilege](https://help.aliyun.com/zh/rds/developer-reference/api-rds-2014-08-15-grantaccountprivilege)

官方页面列出的权限适用关系为：

- MySQL、MariaDB：`ReadWrite`、`ReadOnly`、`DDLOnly`、`DMLOnly`。
- SQL Server：`ReadWrite`、`ReadOnly`、`DBOwner`。
- PostgreSQL 云盘版：`DBOwner`。

这些值有明确的引擎和部署形态适用范围，不是跨引擎通用枚举；其他形态及后续变化以当前[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)为准。

## 复用资源与同栈创建

- **复用已有对象**。核实实例 ID、账号名和库名，确认对象已就绪且属于同一实例。
- **同栈创建并授权**。用引用传递实例 ID、账号名和库名。账号与数据库同时新建时，在 `Database` 资源上设置 `DependsOn` 指向 `Account`。仅在授权资源上加依赖或调整 JSON 排列顺序无法保证先创建账号。[官方依赖说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

授权失败时检查对象归属、依赖、逗号格式和权限值。授权成功后另行验证应用连接。
