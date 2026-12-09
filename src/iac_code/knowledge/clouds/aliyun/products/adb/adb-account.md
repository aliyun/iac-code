# 为 AnalyticDB 集群创建数据库账号

本页是 [AnalyticDB MySQL 版产品入口](knowledge://clouds/aliyun/products/adb/adb.md) 的账号操作专题，覆盖 `ALIYUN::ADB::Account`（数仓版）与 `ALIYUN::ADBLake::Account`（湖仓版）。资源选型见主入口；账号与集群的依赖写法、参数层校验与交付前核对见[关联 AnalyticDB 集群并核对账号配置](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。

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

- 长度 8–32，从大写字母、小写字母、数字、特殊字符四类中至少选用三类；湖仓版 schema 显式给出 `Length` 8–32 与「四类取三类」，数仓版离线摘要同为三类（[湖仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)、[数仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)）。
- 特殊字符集按湖仓版文档为 `!@#$%^&*()_+-=`；数仓版文档列出的符号集合略有出入，使用该集合之外的符号前先核对目标资源 schema。
- 密码由调用方参数传入，不硬编码、不经输出回显，参数层写法见集群专题。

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
