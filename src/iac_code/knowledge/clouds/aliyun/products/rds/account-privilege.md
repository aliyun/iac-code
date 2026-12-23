# 为数据库账号授权

返回：[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。四项必填输入、`Ref` 输出与「改权限/改绑定」分流见主入口「账号、数据库与授权」；纯声明资源与输出或判断分流，主入口已够，无需本页。本页只写落地细节。[AccountPrivilege 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

## 何时采用

- 高权限账号是否免授权按引擎与建库顺序核实。`ALIYUN::RDS::Account` 的 `AccountType` 取 `Super`（高权限）时不可原地更新，不能把已有普通账号改成高权限来省授权。
- SQL Server 高权限账号创建时自动获得已有库的 `db_owner`，账号创建后新增的库不自动获得，须手动授权。高权限账号并非一律不可删：控制台/API 可删，但拥有 Schema 时须先转移所有权，删除会清除权限并影响连接；不据此推断 ROS 栈删除结果。 [Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [SQL Server 账号权限](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/create-a-standard-account-privileged-account-and-a-global-read-only-account) · [删除账号](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/delete-an-account-for-an-rds-sql-server-instance)
- 目标实例可以是同栈创建的 `ALIYUN::RDS::DBInstance`，也可以是数据源引用的既有实例；既有实例查询与 `DBInstanceId` 绑定见主入口「引用既有 RDS 实例」。

## 绑定目标与输入声明

授权须绑定真实目标，不手写与创建资源不一致的值：实例 ID 用调用方明确绑定的参数、数据源返回的 `DBInstanceId` 或同栈创建资源的返回，勿把逻辑 ID 当实例 ID，勿挪用其他资源的业务输入。同栈新建优先用 `Fn::GetAtt` 读 `ALIYUN::RDS::Account` 的 `AccountName`、`ALIYUN::RDS::Database` 的 `DBInstanceId` 与 `DBName` 再绑定，避免名称或实例归属写错。`Properties` 键固定用官方属性名，参数名是 `Parameters` 层由调用方命名规则决定的另一套名字，两者不互相顶替；调用方显式写出的参数名、逻辑 ID 或 `Ref` 目标优先。四项均单值 `String`（不声明 `Json`），必填用无 `Default` 的参数表达，不用只影响控制台展示的 `Required`；`AllowedValues`、`NoEcho` 按调用方明确要求写，不替代资源返回引用。 [Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [Database](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database) · [Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)

## 同栈新建与既有绑定的依赖分支

先分清账号与数据库是「同栈新建」还是「绑定既有」，两个分支不能混用。

- **同栈同时新建库与账号并授权**：官方要求在 **Database 资源**上设 `DependsOn` 指向对应 **Account 资源**，方向不能反写，也不写在 Account 或授权资源上。`DependsOn` 是资源级声明（与 `Type`、`Properties` 同级，不是 `Properties` 内的字段），取值为同栈账号资源的逻辑 ID，不是账号名。授权资源对账号和库的引用只建立其自身依赖，不能替代这条显式依赖。 [Resources](https://help.aliyun.com/zh/ros/user-guide/resources)
- **绑定既有库或账号**：对象已在栈外存在或由其他流程维护时，先核实两者确已创建、属于 `DBInstanceId` 指向的实例，且实例、账号名、库名与授权目标一致再绑定；不照搬同栈 `DependsOn` 写法。栈内没有新建对应 Database/Account 资源时不存在可指向的同栈依赖对象，不凭空加依赖，也不为「补齐依赖」虚构栈内资源；只新建其中一方时按实际资源图核对必要顺序。
- **来源不明**：先核实来源与存在性再判分支；「模板写了创建资源」或「引用了名称」都不等于对象已就绪，名称或归属不一致先修正绑定。

最短局部片段（仅示意 `DependsOn` 位置与方向，非完整模板；Database 必填 `DBInstanceId`、`DBName`、`CharacterSetName`）：

```json
{"AppDatabase": {"Type": "ALIYUN::RDS::Database", "DependsOn": "AppAccount", "Properties": {"DBInstanceId": "<实例ID>", "DBName": "<数据库名>", "CharacterSetName": "<按引擎选>"}}}
```

## 按引擎与存储形态选择权限

先按授权实际绑定的 `DBInstanceId` 确认目标实例引擎，PostgreSQL 还须确认存储形态。下表是官方 ROS 定义明确列出的分支，取值只适用于对应行，不能合并成跨引擎通用枚举或全局 `AllowedValues` 白名单（白名单表达不了引擎与存储形态条件，仍会放行不匹配组合）。调用方已明确目标分支与取值限制时只采用该分支的允许值；引擎或 PostgreSQL 存储形态不明时先核实，不自行增加全局枚举。

| 目标实例分支 | 官方允许的 `AccountPrivilege` 值 | 不匹配或条件不明时 |
| --- | --- | --- |
| MySQL、MariaDB | `ReadWrite`（读写）、`ReadOnly`（只读）、`DDLOnly`（仅 DDL）、`DMLOnly`（仅 DML） | 配了 `DBOwner` 时按实际所需操作改选本行值，不把 `DBOwner` 套用到此分支。 |
| SQL Server | `ReadWrite`（读写）、`ReadOnly`（只读）、`DBOwner`（数据库所有者） | 配了 `DDLOnly`/`DMLOnly` 时按读写、只读或所有者需求改选本行值；必须仅 DDL 或仅 DML 时先核实官方授权方式，不声称其他权限等价。 |
| PostgreSQL 云盘版 | `DBOwner`（数据库所有者） | 确认业务可接受数据库所有者权限后改选 `DBOwner`；不能接受时先核实其他授权方案。 |
| PostgreSQL 其他存储形态或形态不明 | 先核实支持范围 | 查官方定义与对应引擎授权资料，不从云盘版或其他引擎推断，也不因摘录未列出就断言支持或禁止。 |

未覆盖组合的查询入口：[AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege) · [GrantAccountPrivilege](https://help.aliyun.com/zh/rds/developer-reference/api-rds-2014-08-15-grantaccountprivilege)

## 多库授权配对

`DBName` 与 `AccountPrivilege` 各用半角逗号分隔，库名与权限数量必须一致，按顺序一一对应。例如 MySQL 的 `DBName` 为 `sales,audit`，`AccountPrivilege` 为 `ReadWrite,ReadOnly`，表示对 sales 读写、对 audit 只读。调整顺序时同步移动对应权限，逐库核实引擎支持的取值。[GrantAccountPrivilege](https://help.aliyun.com/zh/rds/developer-reference/api-rds-2014-08-15-grantaccountprivilege) [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

账号类型和建库依赖见[创建 RDS 账号并授予数据库权限](knowledge://clouds/aliyun/products/rds/database-accounts.md)。`ALIYUN::POLARDB::AccountPrivilege` 是另一产品的授权资源（绑定集群 `DBClusterId` 而非 RDS 实例），其权限枚举与更新语义不适用于本资源，检索命中时不据此推断。

## 变更授权与更换绑定对象

按主入口的「改权限/改绑定」分流结论落地：

- **只改权限级别**：实例、账号与库名都不变时（如 `ReadOnly` 改为 `ReadWrite`），在原授权资源上更新 `AccountPrivilege`；新取值仍须满足上表分支，多库逐位置核对，不借更新把不匹配的值带进来。
- **更换绑定对象（含同时改权限）**：换实例、换账号或改库名（含多库列表增删）不属于原地更新，勿直接改这三项并假定授权平滑迁移。本资源无返回属性，读不回自身授权结果；需要在模板内只读核对既有实例各库的账号信息时，可查询 `DATASOURCE::RDS::Databases` 并读取其 `Databases` 返回列表中各库的 `Accounts`，见 [只读盘点既有实例的数据库清单](knowledge://clouds/aliyun/products/rds/database-inventory.md)，该查询不代替授权变更。变更前先经控制台或 RDS 官方 API 核实当前授权，并核对目标实例、账号、库名（新对象已存在且归属一致），再按官方定义与 ROS 栈更新语义确认变更路径与业务影响，不推断替换、重建、权限中断范围或云端结果。改到同栈新建的库与账号时，仍核对 Database 资源上指向 Account 的 `DependsOn`。

## 常见故障与配置排查

1. **权限值或数量校验失败、权限错位**：核对 `DBInstanceId` 的实例归属与实际引擎（PostgreSQL 加查存储形态），按上表改选不匹配值；多库核对两列数量、顺序与每个位置的值，未覆盖分支查官方最新定义。
2. **账号或库未就绪、名称不匹配**：先按依赖分支核对 `DependsOn` 或既有对象的存在性与归属，再逐项核对三项绑定的参数命名、类型与下游引用，排除误用另一资源输入。
3. **读取返回属性失败**：本资源无 `Fn::GetAtt`，不套用 `ALIYUN::RDS::DBInstance` 或 `DATASOURCE::RDS::DBInstance` 的返回属性；输出用 `Ref` 指向调用方指定的逻辑 ID，不虚构属性、不用输入参数顶替。
4. **栈更新未按预期变更授权**：先分清改权限还是改绑定，确认所改属性是否支持原地更新；绑定对象未变时再回到选值分支与多库配对。
5. **必填或参数字段不符**：核对是否用无 `Default` 表达必填，参数名、类型与下游引用是否按调用方所写。
