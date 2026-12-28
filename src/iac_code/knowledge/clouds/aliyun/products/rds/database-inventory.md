# 只读盘点既有实例的数据库清单

在 `Resources` 下声明 `DATASOURCE::RDS::Databases`，只读查询单个实例的数据库清单。迁移前核对库名、状态、字符集、描述和账号权限。需要核对源实例保护、计费或状态时，按[迁移前查询顺序](knowledge://clouds/aliyun/products/rds/migration-query-routing.md)先[查实例属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)。[Databases 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-databases)

## 输入与刷新决策

四项输入均为 `String`，允许更新。`Properties` 使用官方属性名，`Parameters` 按调用方约定命名。

- `DBInstanceId` 必填。可用实例 ID 参数，或引用 `DATASOURCE::RDS::DBInstance`、`ALIYUN::RDS::DBInstance` 的实例 ID。外部必填参数省略 `Default`，`Required` 仅影响前端展示。[Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)
- `DBName` 和 `DBStatus` 可选。全量盘点时省略筛选。状态为 `Creating`、`Running` 或 `Deleting`，创建中或删除中的库须复查。清单为空时先核对实例 ID、库名和状态条件，再查刷新策略、权限和网络。
- `RefreshOptions` 可选，参数化时将 `AllowedValues` 限定为 `Never` 和 `Always`。默认 `Never` 时，即使更新栈时改变实例 ID 或筛选条件也不会刷新。源库或权限变动后需要重查时设 `Always` 并更新栈。[Databases 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-databases)

## 返回与输出绑定

- `DBNames` 为库名列表（`List`），可核对遗漏的库。
- `Databases` 为详情列表（`List`），每项含 `DBName`、`DBInstanceId`、`Engine`、`DBStatus`、`CharacterSetName`、`DBDescription` 和 `Accounts`（账号权限信息，`Map`）。取条目字段时按 ROS 内置函数和官方返回结构核对键名。

`Fn::GetAtt` 第一项是数据源逻辑 ID，第二项只能是 `DBNames` 或 `Databases`。按条件启用时，输出和下游资源须与数据源处于同一有效分支。以下分别为 `Resources` 和 `Outputs` 片段。

```json
{"SourceDatabases": {"Type": "DATASOURCE::RDS::Databases", "Properties": {"DBInstanceId": {"Ref": "SourceInstanceId"}}}}
```

```json
{"SourceDatabaseNames": {"Value": {"Fn::GetAtt": ["SourceDatabases", "DBNames"]}},
 "SourceDatabaseDetails": {"Value": {"Fn::GetAtt": ["SourceDatabases", "Databases"]}}}
```

## 迁移落地与既有对象保护

1. 依据清单确定迁移范围。目标实例上用 `ALIYUN::RDS::Database` 建库、`ALIYUN::RDS::Account` 建账号、`ALIYUN::RDS::AccountPrivilege` [逐库授权](knowledge://clouds/aliyun/products/rds/account-privilege.md)，核对引擎、字符集和权限。建库属性如 `CharacterSetName` 只用于创建资源，查询筛选字段按数据源定义填写。[Database](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database) · [Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)
2. 同一实例内库名唯一，使用同名创建资源会冲突。移除数据源只移除查询，保留源实例、数据库及授权。
3. 按官方方案另行迁移数据、切换业务并验证，再评估[源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md)。[云数据库 RDS](https://help.aliyun.com/zh/rds/)
