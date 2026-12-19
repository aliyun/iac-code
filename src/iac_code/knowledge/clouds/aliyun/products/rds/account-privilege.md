# 为数据库账号授权

返回：[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。账号与数据库的创建见主入口「数据库账号与库」。

`ALIYUN::RDS::AccountPrivilege` 为数据库账号授予访问指定数据库的权限。 [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

## 何时采用

- 普通账号访问具体数据库时，用本资源逐库授权；高权限账号是否免授权按引擎与建库顺序核实。`ALIYUN::RDS::Account` 的 `AccountType` 可选、默认 `Normal`，`Super` 为高权限且不可原地更新，不能把已有普通账号改成高权限来省授权；随实例创建的主账号类型是 `ALIYUN::RDS::DBInstance` 的 `MasterUserType`，勿混用。SQL Server 高权限账号创建时自动获得已有库的 `db_owner`，账号创建后新增的库不自动获得该权限，须手动授权。SQL Server 高权限账号并非一律不可删除：官方控制台/API 账号管理支持删除，但账号拥有 Schema 时须先转移所有权，删除会清除权限并影响连接；不据此推断 ROS 栈删除结果。 [Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [SQL Server 账号权限](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/create-a-standard-account-privileged-account-and-a-global-read-only-account) · [删除账号](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/delete-an-account-for-an-rds-sql-server-instance)
- 目标实例可以是同栈创建的 `ALIYUN::RDS::DBInstance`，也可以是数据源引用的既有实例；实例 ID 绑定方式见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)。

## 依赖与必填输入

必填 `DBInstanceId`、`AccountName`、`DBName`、`AccountPrivilege`，均为字符串。账号与数据库的就绪方式与依赖写法按「同栈新建与既有绑定的依赖分支」判定；授权资源须绑定实际目标实例、账号与数据库，不要手写与创建资源不一致的值。实例 ID 可来自调用方明确绑定的参数或既有实例数据源的返回；不要误用其他业务输入，也不要把资源逻辑 ID 字符串当成实例 ID。同栈新建时优先引用创建资源的返回：`ALIYUN::RDS::Account` 返回 `AccountName`，`ALIYUN::RDS::Database` 返回 `DBInstanceId`、`DBName`，用 `Fn::GetAtt` 读取后绑定，避免名称或实例归属写错。 [Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [Database](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database)

## 输入参数声明与绑定

资源 `Properties` 的键固定用官方属性名；参数名是 `Parameters` 层由调用方决定的另一套命名，两者不能互相顶替。调用方显式写出参数名、资源逻辑 ID 或 `Ref` 目标时按其所写绑定；未显式指定时按调用方给出的命名规则声明，不默认把属性名当参数名，也不套用其他资源的输入。

本资源四个必填属性均为 `String`，参数 `Type` 按官方属性定义；单值字符串不声明 `Json`。外部必须提供的值用无 `Default` 的参数表达必填：官方 `Parameters` 的 `Required` 字段仅影响控制台前端必填展示，不参与后端验证，不能用它表达必填，调用方未要求时不添加。`AllowedValues` 只用于调用方明确给出的取值限制；`NoEcho` 控制敏感值回显，不替代资源返回引用。参数语法见 [Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)，属性与返回值以 [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege) 为准。

## 同栈新建与既有绑定的依赖分支

先分清账号与数据库是「同栈新建」还是「绑定既有」，再决定依赖写法，两个分支不能混用；授权资源引用了账号和库，不等于已满足官方依赖要求。

- **同栈同时新建库与账号并授权**：同一资源栈同时创建 `ALIYUN::RDS::Database` 与 `ALIYUN::RDS::Account`，并用本资源授权时，官方要求在 **Database 资源**上设置 `DependsOn`，并在该属性中指定对应的 **Account 资源**——依赖写在数据库资源上、方向指向账号资源，不能反写成账号依赖数据库。`DependsOn` 位于 Database 资源的资源级声明（与 `Type`、`Properties` 同级，不是 `Properties` 内的字段），取值为同栈账号资源的逻辑 ID，不是账号名，也不写在 Account 或授权资源上。授权资源仍正常引用所需账号与数据库，但这些引用只建立授权资源自身的依赖，不能替代 Database 对 Account 的这条显式依赖，也不要只在授权资源上写依赖来代替。 [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege) · [Resources](https://help.aliyun.com/zh/ros/user-guide/resources)
- **绑定既有库或账号**：账号与数据库已在栈外存在（或由其他流程维护）时，先核实两者确已创建、属于 `DBInstanceId` 指向的实例，且实例、账号名、库名与授权目标一致，再绑定授权资源；不照搬同栈新建的 `DependsOn` 写法，也不推断未核实的创建结果。栈内没有新建对应 Database/Account 资源时，不存在可指向的同栈依赖对象，不要为授权资源凭空添加依赖，也不为「补齐依赖」虚构栈内资源；若本栈仍新建其中一方，按实际资源图核对必要顺序。实例 ID 取自既有实例数据源返回时，绑定方式见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)。
- **仅声明授权资源，或库/账号来源不明**：仅配置授权、未同栈新建库和账号时，不触发上述同栈创建约定；来源不明时先核实对象来源与存在性，再判断分支。同栈新建以资源栈实际创建成功为准，既有绑定以核实结果为准；不把「模板写了创建资源」或「引用了名称」当作对象已就绪的证明，名称或归属不一致先修正绑定。

最短局部片段（仅示意 `DependsOn` 位置与方向，非完整模板；Database 必填 `DBInstanceId`、`DBName`、`CharacterSetName`）：

```json
{"AppDatabase": {"Type": "ALIYUN::RDS::Database", "DependsOn": "AppAccount", "Properties": {"DBInstanceId": "<实例ID>", "DBName": "<数据库名>", "CharacterSetName": "<按引擎选>"}}}
```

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

## 变更授权与更换绑定对象

官方定义中 `AccountPrivilege` 的「允许更新」为是，`DBInstanceId`、`AccountName`、`DBName` 均为否，据此区分两类变更。 [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

- **只改权限级别**：实例、账号与库名都不变时（如 `ReadOnly` 改为 `ReadWrite`），可在原授权资源上更新 `AccountPrivilege`；新取值仍须满足目标实例的引擎与存储形态分支，多库授权逐位置核对，不要借更新把不匹配的值带进来。
- **更换绑定对象**：换实例、换账号或改库名不属于原地更新，不要直接改这三项并假定授权平滑迁移。先按官方定义与 ROS 栈更新语义核实处理方式与业务影响，再决定变更路径，不推断替换、重建或权限中断范围；改到同栈新建的库与账号时，仍按「同栈新建与既有绑定的依赖分支」核对 Database 资源上指向 Account 的 `DependsOn`。

## 常见故障与配置排查

1. **权限值或组合校验失败**：核对 `DBInstanceId` 是否指向目标实例，再确认实际引擎；PostgreSQL 同时核实存储形态。多库授权逐位置检查，按上表改选不匹配值；未覆盖分支先查官方最新定义，不靠重复提交同一组合代替配置修正。
2. **多库数量校验失败或权限错位**：按「多库授权配对」分别核对两列数量、顺序及每个位置的权限值，确认没有漏配或错配。
3. **账号或数据库未就绪、名称不匹配**：按「同栈新建与既有绑定的依赖分支」核对 Database 的 `DependsOn` 或既有对象存在性与归属；再按「输入参数声明与绑定」逐项核对 `DBInstanceId`、`AccountName`、`DBName` 的调用方绑定、命名、类型与下游引用，避免误用另一资源输入。
4. **读取授权资源返回属性失败**：官方 `AccountPrivilege` 定义未提供 `Fn::GetAtt` 返回属性，不要套用 `ALIYUN::RDS::DBInstance` 或 `DATASOURCE::RDS::DBInstance` 的返回属性。需要输出授权资源自身引用时使用 `Ref`，其目标必须是调用方指定的资源逻辑 ID；不要虚构可读取的属性，也不要用输入参数代替资源引用。
5. **栈更新未按预期变更授权**：先按「变更授权与更换绑定对象」分清改的是权限级别还是绑定对象，确认所改属性是否支持原地更新；绑定对象未变时，再回到引擎与存储形态分支及多库配对逐项核对。
6. **输入参数字段或必填表达不符**：按「输入参数声明与绑定」核对无 `Default` 表达必填、未添加调用方未要求的 `Required`，再核对参数名、类型与下游引用。
