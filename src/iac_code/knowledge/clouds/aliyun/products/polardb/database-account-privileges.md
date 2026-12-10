# 建库、建账号与授权

返回 [PolarDB 主入口](knowledge://clouds/aliyun/products/polardb/polardb.md)。本页覆盖 `ALIYUN::POLARDB::Database`、`ALIYUN::POLARDB::Account`、`ALIYUN::POLARDB::AccountPrivilege`，三者都通过 `DBClusterId` 依赖集群：同栈集群用 `Fn::GetAtt` 取 `DBClusterId`，已有集群由参数传入。

## 选型

- 需要新账号：`ALIYUN::POLARDB::Account`；账号已存在时不重复创建，只做授权。
- 需要新库：`ALIYUN::POLARDB::Database`（可附带授权）；库已存在、只需授权：`ALIYUN::POLARDB::AccountPrivilege`。
- `Database`/`Account` 内嵌授权与 `AccountPrivilege` 独立授权是两种可选写法，同一账号—数据库组合的授权只在一处表达，避免重复或相互覆盖。建库/建账号顺带授权用内嵌；账号与库已存在、或需独立管理授权生命周期时用 `AccountPrivilege`。

## Account（账号）

在集群内创建数据库账号，必填 `DBClusterId`、`AccountName`、`AccountPassword`（[Account 资源页](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-account)）。

- `AccountType` 可选、不可更新，取值 `Normal`（普通账号）、`Super`（高权限账号），默认 `Super`；高权限账号默认拥有全部库权限，无需另行授权。需要普通账号或库级最小权限授权时必须显式写 `AccountType: Normal`，不能依赖默认值。
- `AccountName` 不可更新，不超过 16 个字符，以小写英文字母开头，可包含小写英文字母、数字和下划线（_）。
- `AccountPassword` 可更新，轮转口令可走栈更新；长度 8–32 个字符并有复杂度要求，完整字符规则见资源页。口令通过 `NoEcho: true` 的参数传入并遮蔽，不写明文，不出现在 `Outputs` 或描述中。
- 也可在建账号时内嵌授权：`DBName`（可逗号分隔多库）+ `AccountPrivilege`（常见示例 `ReadOnly`/`ReadWrite`），或 `PrivForAllDB`（`Yes`/`No`，对当前及未来所有库授权）；仅适用于 PolarDB MySQL 普通账号（[Account 中文资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-account)）。`PrivForAllDB: Yes` 授权面大，最小权限场景慎用。
- 没有 `Fn::GetAtt` 返回属性；需要输出账号名时引用对应输入参数。

## Database（数据库）

必填 `DBClusterId`、`DBName`、`CharacterSetName`，均不可更新；字符集取值需与引擎版本匹配，见资源页链接的字符集表（[Database 资源页](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-database)）。

- `DBName`：以小写字母开头，由小写字母、数字、中划线（-）、下划线（_）组成，以字母或数字结尾，最长 64 个字符。
- 内嵌授权：`AccountName`（只支持普通账号）加 `AccountPrivilege`；不填 `AccountPrivilege` 时默认 `ReadWrite`，仅当 `AccountName` 非空时生效。权限常见示例 `ReadWrite`、`ReadOnly`，完整枚举见官方 Schema。
- **引擎条件必填**：`DBDescription` 在 PolarDB PostgreSQL 版（含兼容 Oracle）集群下必填，MySQL 集群下可选；其余字段的引擎条件约束以官方资源页为准。`DBDescription` 长度 2–256 个字符，不能以 `http://` 或 `https://` 开头，可更新。
- 没有 `Fn::GetAtt` 返回属性；需要输出库名时引用对应输入参数。

## AccountPrivilege（独立授权）

四个属性均为 String、必填且不可更新：`DBClusterId`、`AccountName`、`DBName`、`AccountPrivilege`（取值 `ReadWrite`、`ReadOnly`、`DMLOnly`、`DDLOnly`）；调整授权需替换资源，设计时先确定权限矩阵（[AccountPrivilege 资源页](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-accountprivilege)）。

- `DBName` 可用英文逗号分隔多个库名一次授权多库；`AccountPrivilege` 中的权限个数必须与库名个数一致，并按顺序一一对应。
- 账号与库必须先存在。`AccountName`、`DBName` 是名称字符串：`Account`、`Database` 没有返回属性，填写创建它们时使用的同一参数或用户给定名称，不能对这两个资源写 `Fn::GetAtt`。
- 官方文档未列出该资源可引用的返回属性，不要臆造输出。账号权限是否生效由部署方在云端核对。

## 依赖排序

名称字符串经参数传递不会形成对同栈 `Account`/`Database` 资源的隐式依赖，有时序要求时用 `DependsOn` 显式排序（典型：建库授权与建账号共用同一用户名参数）。最短片段（占位符，逻辑 ID 以用户指定为准）：

```yaml
<数据库逻辑ID>:
  Type: ALIYUN::POLARDB::Database
  DependsOn: <账号逻辑ID>
```
