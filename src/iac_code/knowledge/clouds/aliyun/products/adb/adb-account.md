# 为 AnalyticDB 集群创建数据库账号

本页是 [AnalyticDB MySQL 版产品入口](knowledge://clouds/aliyun/products/adb/adb.md) 的账号操作专题，覆盖 `ALIYUN::ADB::Account`（数仓版）与 `ALIYUN::ADBLake::Account`（湖仓版）。资源选型见主入口；账号与集群的依赖写法、参数层校验与交付核对见[关联 AnalyticDB 集群并核对账号配置](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。

## 逐项必填与可选字段

- `ALIYUN::ADB::Account`：必填 `AccountName`、`AccountPassword`、`DBClusterId`；可选 `AccountDescription`、`AccountType`（[数仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)）。
- `ALIYUN::ADBLake::Account`：必填 `AccountName`、`AccountPassword`、`AccountType`、`DBClusterId`、`Engine`；可选 `AccountDescription`、`RamUser`（[湖仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。
- 其他部署模式的条件必选项依据对应资源定义核对，不凭摘录推断完整约束；属性的平铺结构与引用写法见集群专题。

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

- 长度 8–32，从大写字母、小写字母、数字、特殊字符四类中至少选用三类：湖仓版 schema 显式给出 `Length` 8–32 与「四类取三类」；数仓版文档页给出长度 8–32 与字符类别，「四类取三类」来自其 `GetResourceType` 描述（[湖仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)、[数仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)）。
- 特殊字符集两份文档实为同一组 `!@#$%^&*()_+-=`：湖仓版文档直接列出该串；数仓版文档页以全角括号逐项包裹，`()` 显示为 `（()）`，不要误读为未列圆括号（[数仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)）。数仓版 `GetResourceType` 描述中的字符集在离线摘录中被截断，逐项确认以目标资源 `GetResourceType` 或文档页为准，不凭记忆扩充或删减。
- 密码由调用方参数传入，不硬编码、不经输出回显，参数层写法见集群专题。

## 湖仓版专属：引擎与 RAM 绑定

- `Engine` 必填，`AllowedValues` 为 `["Clickhouse", "AnalyticDB"]`，合法值只有 `AnalyticDB` / `Clickhouse`，大小写须完全一致；`ALIYUN::ADB::Account` 没有该属性，不要类比添加，也不要凭记忆或 API/SDK 参数填写其他引擎值（[湖仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。
- `RamUser` 可选，把 RAM 用户的账号 ID 绑定到集群数据库普通账号；取值格式及与账号类型的组合限制已核实来源未覆盖，需要时查 schema。

湖仓版五个必填项的最短属性片段（均可引用参数，也可按用户要求写字面枚举值；参数名仅为示例，以任务指定为准）：

```json
"Properties": {
  "AccountName": {"Ref": "AccountName"},
  "AccountPassword": {"Ref": "AccountPassword"},
  "AccountType": {"Ref": "AccountType"},
  "DBClusterId": {"Ref": "ClusterId"},
  "Engine": {"Ref": "Engine"}
}
```

数仓版场景改用 `ALIYUN::ADB::Account`：保留 `AccountName`、`AccountPassword`、`DBClusterId`，去掉 `Engine`，`AccountType` 仅按需填写。

## 可选描述什么时候写

- `AccountDescription`（两类资源均可选）不能以 `http://` 或 `https://` 开头，最长 256 字符；仅在用户要求时写入，不作为默认补充项。

## 更新行为：密码轮转还是重建

- 数仓版只有 `AccountPassword` 允许更新，`AccountName`、`DBClusterId`、`AccountType`、`AccountDescription` 均不允许更新（[数仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)）。
- 湖仓版 `AccountPassword`、`AccountDescription`、`RamUser` 允许更新，`AccountName`、`AccountType`、`DBClusterId`、`Engine` 不允许更新（[湖仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。
- 密码轮转可直接更新栈；改账号名、类型、引擎或所属集群不能原地更新，数仓版改描述同样如此。
- 存量集群上触发替换的变更与换集群迁移涉及旧账号删除、手动授权与业务连接恢复，路径取舍、恢复清单、变更前核对项与未核实行为的查证口径见[变更 AnalyticDB 账号配置与换集群迁移](knowledge://clouds/aliyun/products/adb/adb-account-change.md)。

## 账号能被引用出什么

- 数仓版可用 `Fn::GetAtt` 输出：`AccountName`、`AccountType`、`DBClusterId`。
- 湖仓版可用 `Fn::GetAtt` 输出仅 `AccountName`；对其取 `DBClusterId` 或 `AccountType` 不合法，需要这些值时引用集群 ID 参数或已声明的集群资源。输出最短形如 `{"Fn::GetAtt": ["<账号资源逻辑ID>", "AccountName"]}`，两类资源均可取该属性。
- 两类资源 `Ref` 的返回值未在已核实来源中覆盖；需要 `Ref` 返回值时查官方资源文档，不要按属性名推断。
