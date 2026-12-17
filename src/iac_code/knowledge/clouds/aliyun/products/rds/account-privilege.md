# 为数据库账号授权

返回：[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。账号与数据库的创建见主入口「数据库账号与库」。

`ALIYUN::RDS::AccountPrivilege` 为数据库账号授予访问指定数据库的权限。 [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

## 何时采用

- 普通账户（`MasterUserType: Normal`）需要访问具体数据库时，用本资源逐库授权；超级账户（`Super`）已拥有全部数据库的全部权限，无需本资源，判定见主入口「账户类型与权限」。
- 目标实例可以是同栈创建的 `ALIYUN::RDS::DBInstance`，也可以是数据源引用的既有实例；实例 ID 绑定方式见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)。

## 依赖与必填输入

必填 `DBInstanceId`、`AccountName`、`DBName`、`AccountPrivilege`，均为字符串。账号与数据库须已存在或由同栈资源先创建，授权资源须绑定实际目标实例、账号与数据库，不要手写与创建资源不一致的值。实例 ID 可来自调用方明确绑定的参数或既有实例数据源的返回；不要误用其他业务输入，也不要把资源逻辑 ID 字符串当成实例 ID。

## 按引擎与存储形态选择权限

先根据授权实际绑定的 `DBInstanceId` 确认目标实例引擎；PostgreSQL 还须确认存储形态。下表是官方 ROS 定义明确列出的分支，取值只适用于对应行，不能作为跨引擎通用枚举或全局校验白名单。多库授权时，每个与 `DBName` 按位置配对的权限值都须满足目标实例条件。 [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

| 目标实例分支 | 官方允许的 `AccountPrivilege` 值 | 不匹配或条件不明时怎么处理 |
| --- | --- | --- |
| MySQL、MariaDB | `ReadWrite`（读写）、`ReadOnly`（只读）、`DDLOnly`（仅 DDL）、`DMLOnly`（仅 DML） | 配了 `DBOwner` 时，按实际所需操作改选本行四个值；不要把 `DBOwner` 套用到此分支。 |
| SQL Server | `ReadWrite`（读写）、`ReadOnly`（只读）、`DBOwner`（数据库所有者） | 配了 `DDLOnly` 或 `DMLOnly` 时，按读写、只读或数据库所有者需求改选本行对应值；若必须仅 DDL 或仅 DML，先核实官方支持的授权方式，不声称其他权限等价。 |
| PostgreSQL 云盘版 | `DBOwner`（数据库所有者） | 配了其他四个值时，确认业务可接受数据库所有者权限后改选 `DBOwner`；不能接受时先核实其他授权方案。 |
| PostgreSQL 其他存储形态或存储形态不明 | 先核实支持范围 | 查询官方资源定义及对应引擎的账号授权资料，不从云盘版或其他引擎推断，也不据摘录未列出而断言支持或禁止。 |

这些分支用于按目标实例选值，不能合并成所有引擎共用的 `AllowedValues`：全局白名单无法表达引擎和存储形态条件，仍可能放行不匹配组合。调用方已明确目标分支及取值限制时，只采用该分支的允许值；引擎或 PostgreSQL 存储形态不明时先核实，不自行增加全局枚举。

未覆盖组合的查询入口：[AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege) · [GrantAccountPrivilege](https://help.aliyun.com/zh/rds/developer-reference/api-rds-2014-08-15-grantaccountprivilege)。

## 多库授权配对

授权多个数据库时，`DBName` 与 `AccountPrivilege` 各用半角逗号分隔，按位置一一对应；两列数量不一致不满足官方配对约束，顺序错位会把权限配到错误的数据库。每个位置的权限值还须分别满足目标实例的引擎与存储形态条件，不能只检查第一个值。

## 同栈创建的依赖顺序

同一栈创建 `ALIYUN::RDS::Database` 和 `ALIYUN::RDS::Account` 时，按官方资源约定在数据库资源上设置 `DependsOn` 指向对应账号资源，并在授权资源中引用所需数据库和账号，避免授权先于账号或数据库就绪。 [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

## 常见故障与配置排查

1. **权限值或组合校验失败**：核对 `DBInstanceId` 是否指向目标实例，再确认实际引擎；PostgreSQL 同时核实存储形态。多库授权逐位置检查，按上表改选不匹配值；未覆盖分支先查官方最新定义，不靠重复提交同一组合代替配置修正。
2. **多库数量校验失败或权限错位**：按「多库授权配对」分别核对两列数量、顺序及每个位置的权限值，确认没有漏配或错配。
3. **账号或数据库未就绪、名称不匹配**：先确认普通账户确需逐库授权，再以 `DBInstanceId` 指向的实际实例为准，逐项核对 `AccountName`、`DBName` 的调用方明确绑定；其余参数按调用方命名规则核对，并检查下游引用，避免误用另一实例、账号或数据库资源的输入。同栈创建还须检查上述 `DependsOn` 与资源引用。
4. **读取授权资源返回属性失败**：官方 `AccountPrivilege` 定义未提供 `Fn::GetAtt` 返回属性，不要套用 `ALIYUN::RDS::DBInstance` 或 `DATASOURCE::RDS::DBInstance` 的返回属性。需要输出授权资源自身引用时使用 `Ref`，其目标必须是调用方指定的资源逻辑 ID；不要虚构可读取的属性，也不要用输入参数代替资源引用。
