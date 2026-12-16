# 为 AnalyticDB 集群创建数据库账号

本页是 [AnalyticDB MySQL 版产品入口](knowledge://clouds/aliyun/products/adb/adb.md) 的账号专题，覆盖 `ALIYUN::ADB::Account` 与 `ALIYUN::ADBLake::Account`。集群形态与类型选择见主入口；集群绑定、条件与参数写法见[关联 AnalyticDB 集群并核对账号配置](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。

## 普通账号还是高权限账号

- `AccountType` 合法值为 `Normal` 与 `Super`，两类资源取值一致（[数仓版](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)、[湖仓版](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account) schema）。业务读写用 `Normal`；用一个 `Super` 做统一管理，多个 `Normal` 承载业务并逐库授权，不规划多个高权限账号。
- 高权限账号一个集群只能创建一个，可管理所有普通账号和数据库、断开任意普通账号连接，相当于 MySQL 的 root；普通账号一个集群最多 256 个，需手动授权，不能断开其他普通账号连接（[创建数据库账号](https://help.aliyun.com/zh/analyticdb/analyticdb-for-mysql/user-guide/create-database-accounts)）。
- 产品文档把高权限账号的创建与管理限定在控制台，数仓版普通账号可用 SQL，企业版、基础版与湖仓版可用 SQL 或控制台。用 ROS 编排 `Super` 前先确认目标集群形态与资源支持，不据渠道说明反推 ROS 能力，也不据属性存在认定云端必接受。
- 数仓版 `AccountType` 可选且已核实来源未给默认值，需要确定类型时显式写入，不假定默认 `Normal` 或 `Super`。

## 必填字段与输出

- 湖仓版必填 `AccountName`、`AccountPassword`、`AccountType`、`DBClusterId`、`Engine`，`AccountDescription`、`RamUser` 可选；可用 `Fn::GetAtt` 仅取 `AccountName`（[湖仓版资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。
- 数仓版必填 `AccountName`、`AccountPassword`、`DBClusterId`，`AccountType`、`AccountDescription` 可选；可用 `Fn::GetAtt` 取 `AccountName`、`AccountType`、`DBClusterId`（[数仓版资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)）。
- 只补必填、条件必填与调用方明确要求的字段；`AccountDescription`、`RamUser` 等可选项不默认补齐。
- 需要账号资源不返回的值时，回到对应输入参数或集群资源，不强行向账号资源 `Fn::GetAtt`；`Ref` 的返回值未在已核实来源覆盖，需用时查官方资源文档。
- 修改既有模板时，只修正已确认错误的类型、参数类型、属性绑定或条件引用；其余参数、属性、条件、输出与同栈资源保持原配置。

## 账号名与密码

- 湖仓版账号名以小写字母开头、以小写字母或数字结尾，由小写字母、数字或下划线组成，长度 2–16；schema 给出 `^[a-z][a-z0-9_]{0,14}[a-z0-9]$`，并保留 `root`、`admin`、`opsadmin` 等用户名（[湖仓版资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。
- 数仓版资源文档的名称约束栏为「无」，`GetResourceType` 摘录在小写开头/结尾处截断；交付前复核完整约束，不按湖仓版规则反推，也不据「无」认定任意名称可用。保留名错误常到部署期才暴露。
- 密码长度 8–32，从大写字母、小写字母、数字、特殊字符四类中至少选三类；特殊符号按官方集合 `!@#$%^&*()_+-=`（[数仓版](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)、[湖仓版](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。
- 参数层仅设置 `MinLength` / `MaxLength` 时只拦截长度，不拦截字符类别；未列出的标点不默认计入特殊字符，生成器可能产生其他标点时先限制为官方集合或复核更新后的官方定义。

## 湖仓版引擎与 RAM

- `Engine` 必填且大小写完全一致：`AnalyticDB` 对应 AnalyticDB MySQL 引擎，`Clickhouse` 对应宽表引擎。官方将 `AnalyticDB` 标为默认值，但 ROS 模板仍须显式传入；`ALIYUN::ADB::Account` 没有该属性，不类比添加（[湖仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。
- `RamUser` 可选，用于把 RAM 用户账号 ID 绑定到集群数据库普通账号；取值格式及组合限制未核实，需时查 schema。

## 账号描述创建前校验与更新

- `AccountDescription` 在两类资源中均可选，不默认补齐；仅调用方明确要求时写入。模板顶层与参数的 `Description` 是模板元数据，同样不默认补齐，也不与账号描述约束互相推断。
- 写入前对最终提交的描述逐项核对两个已核实约束：不能以 `http://` 或 `https://` 开头，长度不超过 256 个字符（[数仓版](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)、[湖仓版](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account) schema）。按“字符”计数，不采用 UTF-8 字节数或 255 边界；以任一前缀开头即不合规，即使总长度很短；恰好 256 个字符且不以这两种前缀开头则合规（“不超过”包含 256），可保留；超过 256 个字符则不合规，需删减后复检。
- 常见改写：工单链接放在描述开头时，先用「工单：」「用途：」等文字引出并把链接移到后文，或改为保留工单号、用途、负责人等关键信息的短文本；粘贴的长段说明压缩到不超过 256 个字符，必要时把链接与长背景移回工单系统，不能只截断到 256 而丢失关键语义。改写后对同一最终值复检开头前缀与总长度。
- 数仓版 `AccountDescription` 不可原地更新，校验放在创建前；湖仓版描述可更新，但已知违规值不应先提交再等更新。
- 这两项为已核实约束；官方摘录未列出其他描述限制时，不据此断言完整校验清单，遇到额外报错回查目标资源 schema。
- 可更新字段：数仓版仅 `AccountPassword`；湖仓版为 `AccountPassword`、`AccountDescription`、`RamUser`；账号名、类型、集群 ID、引擎及数仓版描述不可原地更新（[数仓版](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)、[湖仓版](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account) schema）。
- 密码轮转可直接更新栈；改不可更新字段前按官方文档评估替换重建对业务连接和授权的影响。
