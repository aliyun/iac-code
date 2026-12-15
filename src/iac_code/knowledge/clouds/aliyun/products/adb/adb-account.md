# 为 AnalyticDB 集群创建数据库账号

本页是 [AnalyticDB MySQL 版产品入口](knowledge://clouds/aliyun/products/adb/adb.md) 的账号操作专题，覆盖 `ALIYUN::ADB::Account`（数仓版）与 `ALIYUN::ADBLake::Account`（湖仓版）。资源选型见主入口；账号与集群的依赖写法、参数层校验与配置故障排查见[关联 AnalyticDB 集群并核对账号配置](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。

## 普通账号还是高权限账号

- `AccountType` 合法值只有 `Normal`（普通/标准账号）与 `Super`（特权/超级账号），两类资源的 `AllowedValues` 一致（[数仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)、[湖仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。
- 高权限账号一个集群只能创建一个，可管理所有普通账号和数据库、断开任意普通账号的连接，相当于 MySQL 的 root；普通账号一个集群最多 256 个，需手动授予指定数据库权限，不能断开其他普通账号的连接（[创建数据库账号](https://help.aliyun.com/zh/analyticdb/analyticdb-for-mysql/user-guide/create-database-accounts)）。
- 业务读写用 `Normal`；需要精细化权限管理时，用一个 `Super` 做管理、多个 `Normal` 承载业务并逐一授权，不要规划多个高权限账号。
- 同一篇产品文档把高权限账号的创建与管理限定在控制台，数仓版普通账号通过 SQL 创建，企业版、基础版与湖仓版集群可用 SQL 或控制台。用 ROS 编排 `Super` 前先确认目标集群形态与资源文档支持该组合，不要据产品文档的渠道说明反推 ROS 能力，也不要据 ROS 属性存在就认定云端一定接受。
- 数仓版 `AccountType` 可选，已核实来源未给出服务端默认值，不要假定默认是 `Normal` 或 `Super`，需要确定类型时显式写入；湖仓版必填，漏写会在模板校验阶段失败。

## 账号名怎么起

- 以小写字母开头、以小写字母或数字结尾，中间可用小写字母、数字和下划线，长度 2–16。
- 湖仓版 schema 显式给出 `Length` 2–16 与 `AllowedPattern` `^[a-z][a-z0-9_]{0,14}[a-z0-9]$`，文档描述还列出 `root`、`admin`、`opsadmin` 等保留用户名（[湖仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）：大写字母、连字符、结尾下划线都会被拒。
- 数仓版 ROS 文档页的名称约束栏为「无」，离线 `GetResourceType` 摘录在小写开头/结尾要求处截断；长度与保留名按同一产品账号规则执行，交付前用 `GetResourceType` 复核完整约束，不按湖仓版规则反推。命中保留名的错误通常到部署阶段才暴露。

## 密码怎么定

- `ALIYUN::ADBLake::Account` 的密码长度为 8–32，从大写字母、小写字母、数字、特殊字符四类中至少选用三类；schema 显式给出 `Length` 8–32，官方资源文档同时说明类别要求（[湖仓版官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。
- 湖仓版的特殊符号按官方列出的 `!@#$%^&*()_+-=` 选取；为企业密码策略生成密码时，不把未列出标点默认计入特殊字符类。
- `ALIYUN::ADB::Account` 的已核实离线摘要可确认「四类取三类」，但密码描述在特殊字符处截断；其长度与特殊符号集合须按[数仓版官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)单独核实，不把湖仓版的 8–32 位或符号集合直接套用过去。
- 密码由调用方参数传入，不硬编码、不经输出回显，参数层写法见集群专题。

### 湖仓版密码不合规：按顺序排查

适用于为 `ALIYUN::ADBLake::Account` 按企业密码策略生成密码、参数层只设置 `MinLength: 8` 与 `MaxLength: 32` 的场景。长度校验通过不代表密码符合资源侧全部约束。依据[湖仓版官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)，交付前按以下顺序核对，三项均通过后再交付：

1. **长度**：确认密码为 8–32 个字符；资源 schema 的 `Length` 或参数 `MinLength` / `MaxLength` 只覆盖这一项。
2. **字符类别**：分别识别大写字母、小写字母、数字和特殊字符，至少覆盖三类；特殊字符是否有效由下一步确认。
3. **特殊符号集合**：特殊字符从 `!@#$%^&*()_+-=` 中选取，未列出的标点不默认计入特殊字符类；排除这些标点后重新计算类别数，仍达到三类才通过类别核对。企业生成器可能产生其他标点时，将特殊字符候选限制为官方集合，或核实更新后的官方资源定义，不推测未列出符号必被接受或拒绝。

以下输入仅用于检查规则，不是真实凭据或安全强度建议：

- `Aa!aaaaa`：长度为 8，包含大写字母、小写字母、特殊字符三类，`!` 在官方集合内，三项核对均通过。
- `Aa?aaaaa`：长度同样为 8，但 `?` 未列出，不能默认计为特殊字符；按已核实规则只能确认大写字母、小写字母两类，长度通过仍不能判定合规或据此交付，应改用集合内符号后重新核对。

## 湖仓版专属：引擎与 RAM 绑定

- `Engine` 必填，合法值只有 `AnalyticDB` / `Clickhouse`，大小写须完全一致；`ALIYUN::ADB::Account` 没有该属性，不要类比添加，也不要凭记忆或 API/SDK 参数填写其他引擎值。
- `RamUser` 可选，把 RAM 用户的账号 ID 绑定到集群数据库普通账号；取值格式及与账号类型的组合限制已核实来源未覆盖，需要时查 schema。

## 可选描述什么时候写

- `AccountDescription`（两类资源均可选）不能以 `http://` 或 `https://` 开头，最长 256 字符；仅在用户要求时写入，不作为默认补充项。

## 更新行为：密码轮转还是重建

- 数仓版只有 `AccountPassword` 允许更新，`AccountName`、`DBClusterId`、`AccountType`、`AccountDescription` 均不允许更新（[数仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)）。
- 湖仓版 `AccountPassword`、`AccountDescription`、`RamUser` 允许更新，`AccountName`、`AccountType`、`DBClusterId`、`Engine` 不允许更新（[湖仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。
- 密码轮转可直接更新栈；改账号名、类型、引擎或所属集群不能原地更新，数仓版改描述同样如此，操作前按官方文档评估替换重建对业务连接与授权的影响。

## 账号能被引用出什么

- 数仓版可用 `Fn::GetAtt` 输出：`AccountName`、`AccountType`、`DBClusterId`。
- 湖仓版可用 `Fn::GetAtt` 输出仅 `AccountName`；对其取 `DBClusterId` 或 `AccountType` 不合法，需要这些值时引用集群 ID 参数或已声明的集群资源。
- 两类资源 `Ref` 的返回值未在已核实来源中覆盖；需要 `Ref` 返回值时查官方资源文档，不要按属性名推断。
