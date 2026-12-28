# 配置迁移前的查询分流与查阅顺序

配置迁移前先确认源实例 ID 和核对范围。实例 ID 可来自参数、既有引用或查询结果。数据库名、资源逻辑 ID 和输出名不能代替实例 ID。

## 查询分工

| 需要核对的内容 | ROS 类型 | 输入与输出 |
| --- | --- | --- |
| 源实例处置、释放保护、计费、灾备、状态或锁定 | `DATASOURCE::RDS::DBInstance` | 显式传入 `DBInstanceId`，读取 `DeletionProtection`、`PayType`、`GuardDBInstanceId`、`DBInstanceStatus`、`LockMode`。 |
| 数据库迁移范围 | `DATASOURCE::RDS::Databases` | 必填 `DBInstanceId`，可按 `DBName`、`DBStatus` 筛选。读取 `DBNames`（库名列表）或 `Databases`（库名、状态、字符集、描述和账号权限）。 |

[DBInstance 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance) · [Databases 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-databases)

## 迁移前查询顺序

1. 仅盘点数据库时直接查清单。两类都需要时绑定同一源实例 ID，先核对[实例状态与保护配置](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)，再[盘点数据库](knowledge://clouds/aliyun/products/rds/database-inventory.md)。库级条目中的 `DBInstanceId` 和 `Engine` 无法反映实例保护、计费或灾备状态。
2. 每类数据源声明一次，多个输出用 `Fn::GetAtt` 分别取值。按各自需求设置 `RefreshOptions`。默认 `Never` 时更新栈不刷新。改目标或筛选条件后需要重查时设 `Always`。刷新只重新取数。[模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)
3. 按清单在目标实例用 `ALIYUN::RDS::Database` 建库、`ALIYUN::RDS::Account` 建账号、`ALIYUN::RDS::AccountPrivilege` 授权，核对引擎、字符集和权限。源库 `Accounts` 只供核对，目标权限须另行验证。已有同名库时重复创建会冲突。[Database](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database) · [Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)
4. 查询只提供配置清单。数据搬迁、业务切换和验证完成后，按[源实例处置顺序](knowledge://clouds/aliyun/products/rds/migration-disposal.md)重新核对灾备、释放保护及付费方式，再决定是否释放或退订。[云数据库 RDS](https://help.aliyun.com/zh/rds/)
