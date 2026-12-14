# 为数据库账号授权

返回：[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。账号与数据库的创建见主入口「数据库账号与库」。

`ALIYUN::RDS::AccountPrivilege` 为数据库账号授予访问指定数据库的权限。 [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

## 何时采用

- 普通账户（`MasterUserType: Normal`）需要访问具体数据库时，用本资源逐库授权；超级账户（`Super`）已拥有全部数据库的全部权限，无需本资源，判定见主入口「账户类型与权限」。
- 目标实例可以是同栈创建的 `ALIYUN::RDS::DBInstance`，也可以是数据源引用的既有实例；实例 ID 绑定方式见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)。

## 依赖与必填输入

必填 `DBInstanceId`、`AccountName`、`DBName`、`AccountPrivilege`，均为字符串。账号与数据库须已存在或由同栈资源先创建；授权资源引用它们的实际 ID 与名称，不要手写与创建资源不一致的值，也不要用输入参数或资源逻辑 ID 顶替实例 ID。

## 多库授权配对

授权多个数据库时，`DBName` 与 `AccountPrivilege` 各用半角逗号分隔，按位置一一对应；两列数量不一致或顺序错位会把权限授到错误的库。

## 权限取值与引擎支持

常见取值如 `ReadWrite`（读写）、`ReadOnly`（只读）、`DDLOnly`（仅 DDL）、`DMLOnly`（仅 DML）；官方 `GrantAccountPrivilege` 另定义 `DBOwner`。各引擎与版本支持的取值组合以官方定义为准，不要把前四个常见值当作完整枚举或校验白名单。 [GrantAccountPrivilege](https://help.aliyun.com/zh/rds/developer-reference/api-rds-2014-08-15-grantaccountprivilege) · [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

## 同栈创建的依赖顺序

同一栈创建 `ALIYUN::RDS::Database` 和 `ALIYUN::RDS::Account` 时，按官方资源约定在数据库资源上设置 `DependsOn` 指向对应账号资源，并在授权资源中引用所需数据库和账号，避免授权先于账号或数据库就绪。 [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

## 易错边界

- 给超级账户再授权：多余操作，权限模型判定见主入口。
- 把 `ReadWrite`、`ReadOnly`、`DDLOnly`、`DMLOnly` 当作全部取值：官方另有 `DBOwner`，按目标引擎核对官方定义。
- 多库授权两列数量或顺序错位，权限授到错误的库。
- 同栈未设 `DependsOn`，授权早于账号或数据库创建。
