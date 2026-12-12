# DMS 新版数据库实例录入

[返回数据管理 DMS 主入口](knowledge://clouds/aliyun/products/dms/dms.md)

## 何时采用

使用 `ALIYUN::DMS::Instance2` 把已经存在的数据库实例录入新版 DMS，纳入 DMS 的管理、授权、审计或查询体系；字段、枚举、条件与输出以 [官方 Instance2 页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dms-instance2) 为准。该资源只建立新版 DMS 录入关系，不创建数据库实例本身，也不替代 RDS、ECS、VPC 或数据库网关等底层资源；录入前需确认实例、网络、数据库账号与 DMS 侧 DBA 用户可用。

官方常见示例是录入 VPC 内已存在的 RDS MySQL：`EcsRegion` 填实例地域，`DbaId` 填 DMS 用户 ID，`SafeRule` 使用已存在的规则集名称。

- 新旧版本选择：需求或调用方明确要求新版 DMS 录入时使用 `Instance2`；沿用旧版建模时继续使用 `ALIYUN::DMS::Instance`，见 [DMS 数据库实例注册](knowledge://clouds/aliyun/products/dms/register-instance.md)。两者的 DBA 标识与条件必填不同，不要因字段同名互相迁移约束。
- 同栈创建：先用对应云产品资源创建或引用底层实例，并确认连接地址、端口与数据库账号可用，再录入 DMS；底层资源变更仍由对应云产品资源管理。
- 复用存量：数据库已在新版 DMS 录入且只需查询元数据时，不需要重复声明 Instance2；查询建模见 [DMS 数据库查询](knowledge://clouds/aliyun/products/dms/query-database.md)。

建模顺序：先确认需求确实要求新版录入；再按业务环境选择 `EnvType`，按实例实际来源选择 `InstanceSource`，并检查 `EcsRegion` 条件；然后确认数据库连接信息与 `DbaId`；最后按跨库查询需求决定 `UseDsql` 与 `DataLinkName`。

## 环境与来源条件

先确定 `EnvType` 与 `InstanceSource`，再检查由它们触发的条件字段；两者是独立分类，不能互相替代。

`EnvType` 为必填 String，官方完整取值为：`product`（生产环境）、`dev`（开发环境）、`pre`（预发环境）、`test`（测试环境）、`sit`（SIT 环境）、`uat`（UAT 环境）、`pet`（压测环境）、`stag`（STAG 环境）。按业务环境逐字选择；不要用 `InstanceType`、`NetworkType` 或实例来源值替代环境值。

`InstanceSource` 为必填 String，官方完整取值与 `EcsRegion` 条件如下：

| `InstanceSource` | 含义 | `EcsRegion` |
|---|---|---|
| `PUBLIC_OWN` | 公网自建实例 | 官方未列为必填触发值 |
| `RDS` | RDS 实例 | 必填 |
| `ECS_OWN` | ECS 自建实例 | 必填 |
| `VPC_IDC` | VPC IDC 自建实例 | 必填 |
| `GATEWAY` | 数据库网关实例 | 必填 |

`EcsRegion` 填数据库实例所在地域；字段名包含 `Ecs`，但触发范围不限于 ECS 自建来源。官方页未把 `PUBLIC_OWN` 列入该必填触发值，不要据此推断禁止填写或存在其他默认规则；其他地域、网络或来源约束仍以官方资源页为准。

## 跨库查询与 DBA 标识

- `UseDsql` 是整型开关，`0` 表示关闭跨库查询，`1` 表示开启。取 `1` 时 `DataLinkName` 必填；DBLink 名称只能使用小写字母与下划线（`_`），并需在租户内保持全局唯一。官方仅声明 `UseDsql` 为 `1` 时 `DataLinkName` 必填，其他取值是否填写按业务决策和官方完整定义核对。
- `DataLinkName` 校验失败时先修正名称：改为符合上述格式且租户内未占用的值；不要为了绕过 `UseDsql` 为 `1` 时的必填要求而擅自把开关改为 `0`。
- `DbaId` 为必填 Integer，填写实例 DBA 角色的用户 ID。先确认该用户已录入 DMS 并具备 DBA 角色，再调用 `ListUsers` 查询；排查或修正既有录入时可用 `GetInstance` 回读。若查询不到，先补录或调整用户角色，不要改用 `DbaUid` 代替。需要先把 DBA 用户录入 DMS 时见 [DMS 用户录入](knowledge://clouds/aliyun/products/dms/enroll-user.md)；若同栈引用用户资源输出，可考虑 `ALIYUN::DMS::User` 的 `UserId`，但需核对角色与 ID 类型，官方未声明 User 与 Instance2 之间的强制依赖。
- `DbaId` 区别于旧版 `ALIYUN::DMS::Instance` 的 `DbaUid`：前者是 DMS 用户 ID，后者是 DBA 的阿里云 UID。字段名、含义与查询方式不同，不能互相替代或混写。
- 数据库登录使用 `DatabaseUser` 与 `DatabasePassword`；密码经 ROS 参数传入时对参数启用 `NoEcho: true`。这些是连接凭据，不是 DMS 用户、租户或 DBA 标识。

## 管理字段与类型

- 除 `EnvType`、`InstanceSource` 外，官方页另将 `DatabasePassword`、`DatabaseUser`、`DbaId`、`ExportTimeout`、`EnableSellTrust`、`Host`、`InstanceAlias`、`InstanceType`、`NetworkType`、`Port`、`QueryTimeout`、`SafeRule` 设为必填；`NetworkType` 取 `CLASSIC`（经典网络）或 `VPC`（VPC 网络）。
- `EnableSellTrust` 为 String：`Y` 开启安全托管模式；`NULL` 或其他值不开启。它不是布尔值，按官方定义逐字填写。
- `SafeRule` 填写为该实例设置的安全规则集（GroupName）名称；官方示例使用已存在的规则集名称。查询指定安全规则的方式在官方摘要中被截断，需要时查官方资源页，不要凭空推断名称。
- `DdlOnline` 为可选 Integer：`0` 不使用，`1` 原生 Online DDL 优先，`2` DMS 无锁表结构变更优先；官方注明支持 RDS MySQL、PolarDB MySQL 引擎、MyBase MySQL、其他来源 MySQL，其他引擎不要默认开启。
- `ExportTimeout`、`QueryTimeout` 单位为秒；`DbaId`、`ExportTimeout`、`Port`、`QueryTimeout` 等整型属性对应 ROS 参数使用 Number。其他连接、登录与引擎字段按官方资源页核对类型和完整约束，本页不复制属性表。

## 依赖与输出引用

录入前至少确认数据库连接地址与端口、数据库登录账号与密码、DMS 中可担任 DBA 的用户 ID 已经可用。官方可用输出属性为 `Host`、`InstanceId`、`Port`，使用 `Fn::GetAtt` 引用；输出语义以官方资源页为准。需要回传 DMS 实例 ID 时，同样使用 `Fn::GetAtt` 引用 `InstanceId`。`InstanceAlias`、`SafeRule`、`DbaId`、`DataLinkName` 等是输入属性，不是本资源输出。

同栈先录入后查询时，可用最短片段表达依赖：

```json
"Host": { "Fn::GetAtt": ["<实例逻辑ID>", "Host"] },
"Port": { "Fn::GetAtt": ["<实例逻辑ID>", "Port"] }
```

若数据源属性均来自参数，属性引用无法形成依赖，需为数据源添加 `"DependsOn": "<实例逻辑ID>"`。逻辑 ID 与输出名按实际模板声明替换。与 `DATASOURCE::DMS::Database` 组合时保持先录入后查询；新版录入的实例是否适用该数据源，以官方数据源页与实际注册状态为准。输出引用只说明 ROS 可引用的属性，不代表已验证部署结果或运行时健康。

## 失败排查顺序

校验或录入失败时先按以下顺序复核，不要盲目重试，也不要为绕过条件必填而改变业务环境、来源或跨库查询选择：

1. 回读 `EnvType`、`InstanceSource` 与 `UseDsql`，逐字核对是否命中上文枚举，是否与 `InstanceType`、`NetworkType` 混填；来源为 `RDS`、`ECS_OWN`、`GATEWAY` 或 `VPC_IDC` 时确认 `EcsRegion` 已填写且为数据库实例所在地域；`UseDsql` 为 `1` 时确认 `DataLinkName` 已填写且满足仅小写字母与下划线、租户内唯一。
2. 确认 `DbaId` 是已录入 DMS 并具备 DBA 角色的用户 ID：查询用 `ListUsers`，修正既有录入可用 `GetInstance` 回读；不要改用 `DbaUid`、数据库登录账号或 `ALIYUN::DMS::User` 的 `Uid`。
3. 连接或录入仍失败时，先核对实例存量、`Host`、`Port`、数据库登录账号、网络与权限；本资源只建立录入关系，不修复底层实例、网络或账号。
4. 字段在摘录中截断或仍无法判断时，查[官方 `ALIYUN::DMS::Instance2` 页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dms-instance2)或 ROS schema；截断摘录不作为推断依据，也不要把旧版 `Instance` 的条件迁移到 `Instance2`。

## 易错边界

- `InstanceType` 表示数据库引擎类型，`InstanceSource` 表示实例来源，`EnvType` 表示环境分类；不要用 `RDS`、`ECS_OWN` 等来源值填写引擎或环境字段，也不要用 `MySQL` 等引擎值填写来源字段。
- `EnvType` 使用官方小写环境标识，`NetworkType` 使用 `CLASSIC`、`VPC` 等大写枚举；两组枚举大小写不同，不要混用。
- 来源为 `RDS`、`ECS_OWN`、`GATEWAY` 或 `VPC_IDC` 时遗漏 `EcsRegion`，不满足官方条件必填约束；不要因为字段名只看到 `Ecs` 而误判仅 ECS 自建需要。
- `UseDsql` 为 `1` 时遗漏 `DataLinkName`，或名称含大写字母、数字、非下划线字符、租户内重名，都违反官方约束。
- `DbaId` 不是数据库登录账号或密码；登录凭据是 `DatabaseUser` 与 `DatabasePassword`。新版 DBA 标识是 `DbaId`，旧版 `Instance` 才是 `DbaUid`。
- 官方属性摘录在 `EnableSellSitd` 处截断：`EcsInstanceId`、`VpcId`、`Sid`、`UseSsl`、`Tid` 等可选属性的条件与取值不完整（`UseSsl` 允许 `0`、`1`、`-1`，启用前提被截断；`Sid` 出现 `InstanceType` 为 `PostgreSQL` 的必填说明但句子截断）。生成前查官方资源页，不要从旧版 `Instance` 迁移触发值，也不要据此断言官方缺失其余约束。
- 本页不粘贴完整模板或属性表，也不验证网络连通性、数据库凭据、安全规则名称、DMS 用户权限、云端库存或部署结果。

## 官方资料

- `ALIYUN::DMS::Instance2`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dms-instance2
- `ALIYUN::DMS::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dms-instance#concept-1930538
- `ALIYUN::DMS::User`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dms-user#concept-1957117
- 数据管理 DMS：https://help.aliyun.com/zh/dms/
- 返回主入口：knowledge://clouds/aliyun/products/dms/dms.md
