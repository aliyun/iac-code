# 创建 RDS 账号并授予数据库权限

返回[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。

## 何时拆分资源

`ALIYUN::RDS::Account` 用于创建账号，`ALIYUN::RDS::Database` 用于创建数据库，`ALIYUN::RDS::AccountPrivilege` 用于为已有账号授予指定数据库的权限。授权前，目标账号与数据库必须已经存在且可用；授权资源不能替代账号或数据库创建，也不负责实例、网络或白名单配置。[Account schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [AccountPrivilege schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

## 账号类型与权限选择

创建独立 `Account` 资源时，账号类型属性是 `AccountType`，普通账号用 `Normal`（默认）；`Super` 表示高权限账号。创建实例主账号时，`ALIYUN::RDS::DBInstance` 使用 `MasterUserType` 区分普通账号（`Normal`）和高权限账号（`Super`）。SQL Server 专用的 `Sysadmin` 需先核对目标版本和资源定义。两类资源的字段不能混用，高权限范围及是否还需数据库级授权应按目标引擎核对，不能概括为跨引擎自动拥有当前及未来所有数据库的全部权限。[Account schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [DBInstance schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)

`AccountPrivilege` 的 `DBInstanceId`、`AccountName`、`DBName` 和 `AccountPrivilege` 均为必填 `String`。批量授权时，`DBName` 和 `AccountPrivilege` 各用半角逗号分隔。库名与权限数量必须一致，按顺序一一对应。具体示例和变更限制见[为数据库账号授权](knowledge://clouds/aliyun/products/rds/account-privilege.md)。[GrantAccountPrivilege](https://help.aliyun.com/zh/rds/developer-reference/api-rds-2014-08-15-grantaccountprivilege)

官方页面列出的权限适用关系为：

- MySQL、MariaDB：`ReadWrite`、`ReadOnly`、`DDLOnly`、`DMLOnly`。
- SQL Server：`ReadWrite`、`ReadOnly`、`DBOwner`。
- PostgreSQL 云盘版：`DBOwner`。

这些值有明确的引擎和部署形态适用范围，不是跨引擎通用枚举；其他形态及后续变化以当前[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)为准。

## 复用资源与同栈创建

- **复用已有对象**：传入经过核实的实例 ID、账号名和数据库名，先确认对象存在、属于同一目标实例且权限适用于该引擎，避免把授权指向另一环境。
- **同栈创建对象**：按资源定义用引用传递实例 ID、账号名和数据库名，避免硬编码与同栈创建结果不一致的名称。
- **显式处理特殊依赖**：同一栈同时创建 `ALIYUN::RDS::Database`、`ALIYUN::RDS::Account` 并使用 `AccountPrivilege` 时，官方约定要求在 `Database` 资源上设置 `DependsOn`，指向对应的 `Account`。不要把依赖方向写到账号上；只在授权资源上添加 `DependsOn` 也不能替代这一约定，更不能依赖 JSON 排列顺序。[官方依赖说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

## 易错边界

普通账号需要按数据库授权时，使用 `AccountPrivilege`；不要因为存在高权限账号类型，就省略普通账号的必要授权。账号创建成功不等于已经获得数据库权限，授权成功也不代表应用连接必然成功。

授权失败时分别检查数据库与账号是否就绪、名称是否属于目标实例、逗号格式和权限值是否适用于该引擎。未在 schema 中确认的列表语法或权限模型不要从其他字段、引擎推断。
