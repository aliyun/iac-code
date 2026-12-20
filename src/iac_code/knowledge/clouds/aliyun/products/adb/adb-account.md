# 为 AnalyticDB 集群创建数据库账号

本页是 [云原生数据仓库 AnalyticDB MySQL 版产品入口](knowledge://clouds/aliyun/products/adb/adb.md) 的账号操作专题，覆盖 `ALIYUN::ADB::Account`（数仓版 MySQL 集群）与 `ALIYUN::ADBLake::Account`（湖仓版集群）。是否适用于目标引擎先确认：产品级生态兼容不等于本页账号资源可跨引擎使用，判定见[确认 AnalyticDB 账号适用边界](knowledge://clouds/aliyun/products/adb/adb-account-scope.md)。字段、必填集合与 `Fn::GetAtt` 输出见本页；集群依赖与输入边界见[关联 AnalyticDB 集群与账号依赖](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)；账号创建后需要与湖仓资源组关联时，绑定是独立资源，判定见[为 AnalyticDB 湖仓账号绑定资源组](knowledge://clouds/aliyun/products/adb/adb-resource-group-account-binding.md)。其他部署模式的条件必选项依对应资源定义核对，不凭摘录推断完整约束。

## 普通账号还是高权限账号

- `AccountType` 合法值只有 `Normal`（普通/标准账号）与 `Super`（特权/超级账号），两类资源的 `AllowedValues` 一致（[数仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)、[湖仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。
- 资源组绑定不改变账号类型选择：官方绑定资源说明数据库普通账号与高权限账号均可作为绑定对象；绑定职责与前置对象见[为 AnalyticDB 湖仓账号绑定资源组](knowledge://clouds/aliyun/products/adb/adb-resource-group-account-binding.md)。
- 高权限账号一个集群只能创建一个，可管理所有普通账号和数据库、断开任意普通账号的连接，相当于 MySQL 的 root；普通账号一个集群最多 256 个，需手动授予指定数据库权限，不能断开其他普通账号的连接（[创建数据库账号](https://help.aliyun.com/zh/analyticdb/analyticdb-for-mysql/user-guide/create-database-accounts)）。业务读写用 `Normal`；需要精细化权限管理时用一个 `Super` 做管理、多个 `Normal` 承载业务并逐一授权，不规划多个高权限账号。
- 同一篇产品文档把高权限账号的创建与管理限定在控制台；数仓版普通账号通过 SQL 创建，企业版、基础版与湖仓版集群可用 SQL 或控制台。用 ROS 编排 `Super` 前先确认目标集群形态与资源文档支持该组合，不据产品文档的渠道说明反推 ROS 能力，也不据 ROS 属性存在就认定云端一定接受。
- 数仓版 `AccountType` 可选，已核实来源未给出服务端默认值，不要假定默认是 `Normal` 或 `Super`，需要确定类型时显式写入；湖仓版必填，漏写会在模板校验阶段失败。

## 账号名与密码

- 账号名以小写字母开头、以小写字母或数字结尾，中间可用小写字母、数字和下划线，长度 2–16。湖仓版 schema 显式给出 `Length` 2–16 与 `AllowedPattern` `^[a-z][a-z0-9_]{0,14}[a-z0-9]$`，文档还列出 `root`、`admin`、`opsadmin` 等保留用户名（[湖仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）：大写字母、连字符、结尾下划线都会被拒。数仓版 ROS 文档页的名称约束栏为「无」，离线 `GetResourceType` 摘录在小写开头/结尾要求处截断；长度与保留名按同一产品账号规则执行，不按湖仓版规则反推。命中保留名的错误通常到部署阶段才暴露。
- 密码长度 8–32，从大写字母、小写字母、数字、特殊字符四类中至少选用三类：湖仓版 schema 显式给出 `Length` 8–32 与「四类取三类」；数仓版文档页给出长度与字符类别，「四类取三类」来自其 `GetResourceType` 描述（[湖仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)、[数仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)）。特殊字符按资源类型分别核对：湖仓版列为 `!@#$%^&*()_+-=`；数仓版文档页逐项列为 `!`、`@`、`#`、`$`、`%`、`^`、`&`、`*`、`_`、`+`、`-`、`=`，页面用全角括号包裹仅为排版，不把 `()` 当作特殊字符，也不要把湖仓版含 `()` 的清单跨版本类比。数仓版 `GetResourceType` 描述中的字符集在离线摘录中被截断，逐项确认以目标资源 `GetResourceType` 或文档页为准，不凭记忆扩充或删减。
- 需要在模板中写入字面账号名/密码或判断其合规时，才按目标资源官方 schema 或 ROS `GetResourceType` 复核完整约束；取值由调用方参数绑定且调用方未要求校验规则时，不必为未触及的约束额外查证。密码由参数传入，参数层写法见集群专题。

## 湖仓版专属：引擎与 RAM 绑定

- `Engine` 必填，合法值只有 `AnalyticDB` 与 `Clickhouse`，大小写须完全一致，并按目标湖仓集群的引擎选择；`ALIYUN::ADB::Account` 没有该属性，不要类比添加，也不要凭记忆或 API/SDK 参数填写其他引擎值（[湖仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。这是资源属性的取值范围，不是参数定义要求。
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

片段中的属性引用按调用方指定；参数定义是否写 `AllowedValues`、长度或字符规则，只由调用方点名决定，取舍见[关联 AnalyticDB 集群与账号依赖](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。

数仓版场景改用 `ALIYUN::ADB::Account`：保留 `AccountName`、`AccountPassword`、`DBClusterId`，去掉 `Engine`，`AccountType` 仅按需填写。

## 描述、更新与输出

- `AccountDescription`（两类资源均可选）不能以 `http://` 或 `https://` 开头，最长 256 字符。
- 允许更新集合按资源类型不同；逐项允许更新矩阵、最小差异保留与逐项核对、替换影响、恢复清单与两条迁移路径见[变更 AnalyticDB 账号配置与换集群迁移](knowledge://clouds/aliyun/products/adb/adb-account-change.md)。
- 已核实 `Fn::GetAtt` 输出：数仓版 `AccountName`、`AccountType`、`DBClusterId`；湖仓版 `AccountName`（[数仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)、[湖仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。需要集群 ID 或账号类型值时，引用集群 ID 参数或已声明的集群资源。输出最短形如 `{"Fn::GetAtt": ["<账号资源逻辑ID>", "AccountName"]}`，两类资源均可取该属性。两类资源 `Ref` 的返回值未在已核实来源中覆盖，需要时查官方资源文档，不按属性名推断。
