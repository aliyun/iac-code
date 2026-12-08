# 云原生数据仓库 AnalyticDB MySQL 版（AnalyticDB for MySQL）ROS 参考

本页路径：`knowledge://clouds/aliyun/products/adb/adb.md`。适用于为 AnalyticDB MySQL 版数据库账号生成或修改原生 ROS JSON 模板（`ROSTemplateFormatVersion: "2015-09-01"`）时，核对资源依赖、输入约束与返回值。核心资源：`ALIYUN::ADB::Account` 与 `ALIYUN::ADBLake::Account`。本页只约束账号相关资源及其引用规则，不构成对产品其他资源的限制，也不据此删除模板中既有的非目标资源；本页未覆盖的 ADB 其他资源类型（如集群实例），使用前应查询目标资源类型的官方 schema。字段结论以官方来源为准（见文末）；离线摘要中被截断的约束已逐处标注，使用前须查询官方文档或 ROS `GetResourceType` 确认，不得臆造。

## 相关页面

- [ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- [产品知识导航](knowledge://clouds/aliyun/products/index.md)

## 资源关系与依赖

- 资源选择：`ALIYUN::ADB::Account` 为 AnalyticDB MySQL 版集群创建数据库账号；`ALIYUN::ADBLake::Account` 为 ADB 湖仓版（Lake）集群创建账号，额外必填 `Engine` 指定引擎。按目标集群形态选择，两者必填字段与可用输出不同，不得混用或凭资源名相近推断。
- 两类账号资源都通过必填属性 `Properties.DBClusterId`（string）依附于一个已存在的集群，自身不创建集群，账号不能脱离集群独立创建。
- 集群已在模板外存在时，`DBClusterId` 用 `{"Ref": "<集群ID参数>"}` 引用调用方提供的 String 参数，调用方须保证集群已存在；集群在同一模板中声明时，引用其已核实的集群 ID，ROS 据此形成隐式依赖。集群资源的类型与输出属性本页未覆盖，使用前查询官方 schema，不虚构资源类型名。
- 两个资源的属性均为 `Properties` 下的平铺 string 字段，无嵌套配置对象或列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 账号资源及其输出可按需用 `Condition` 条件创建：条件在 `Conditions` 中用 `Fn::Equals` 等函数声明，资源与对应输出引用同一条件名。这是 ROS 通用能力（见 ros-template.md），不是产品限制。

## ALIYUN::ADB::Account 字段与约束

属性均位于资源的 `Properties` 下：

| 属性 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `AccountName` | string | 是 | 长度 2–16，以小写字母开头、小写字母或数字结尾，中间可含小写字母、数字和下划线。避开 `root`、`admin`、`opsadmin` 等保留用户名 |
| `AccountPassword` | string | 是 | 长度 8–32，从大写字母、小写字母、数字和特殊字符四类中选用至少三类。特殊字符见表后说明 |
| `DBClusterId` | string | 是 | 账号所属 AnalyticDB MySQL 集群的 ID |
| `AccountDescription` | string | 否 | 不能以 `http://` 或 `https://` 开头；最长 256 字符 |
| `AccountType` | string | 否 | `Normal`（标准账号）、`Super`（特权账号）；AllowedValues 为 `["Normal", "Super"]` |

可用输出属性（`Fn::GetAtt`）：`AccountName`、`AccountType`、`DBClusterId`。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543

账号密码支持的特殊字符为 `!@#$%^&*()_+-=`。

## ALIYUN::ADBLake::Account 字段与约束

属性均位于资源的 `Properties` 下：

| 属性 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `AccountName` | string | 是 | 长度 2–16，`AllowedPattern` 为 `^[a-z][a-z0-9_]{0,14}[a-z0-9]$`。避开 `root`、`admin`、`opsadmin` 等保留用户名 |
| `AccountPassword` | string | 是 | 长度 8–32，字符类别与特殊字符集同上节 |
| `AccountType` | string | 是 | `Normal`（普通账号）、`Super`（超级账号）；AllowedValues 为 `["Normal", "Super"]`；此处必填，与 `ALIYUN::ADB::Account` 不同 |
| `DBClusterId` | string | 是 | ADB Lake 集群的 ID |
| `Engine` | string | 是 | 账号引擎；AllowedValues 为 `["Clickhouse", "AnalyticDB"]`，合法值仅 `AnalyticDB` / `Clickhouse`，须与枚举完全一致（含大小写） |
| `AccountDescription` | string | 否 | 不能以 `http://` 或 `https://` 开头；最长 256 字符 |
| `RamUser` | string | 否 | 绑定到数据库普通账号的 RAM 用户账号 ID，按需填写 |

可用输出属性（`Fn::GetAtt`）：来源仅列出 `AccountName`。不要假定其他属性（如 `AccountType`、`DBClusterId`）可取；需要这些值时引用原参数或已声明资源，确需其他输出时先核对官方 schema。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account

## 易错差异

- `AccountType`：在 `ALIYUN::ADB::Account` 中可选，在 `ALIYUN::ADBLake::Account` 中必填，不要混用两资源的必填性。
- `Engine`、`RamUser` 仅存在于 `ALIYUN::ADBLake::Account`（`Engine` 必填），不得给 `ALIYUN::ADB::Account` 类比添加 `Engine`；引擎合法值只有 `AnalyticDB` / `Clickhouse`，不要凭记忆或 API/SDK 参数填写其他引擎值。
- 两类账号的命名与密码约束见各自的 `GetResourceType` 描述。Lake 的 schema 还显式提供名称的 `Length`、`AllowedPattern`，以及密码的 `Length`。
- 输出属性集合不同：`ALIYUN::ADB::Account` 可取 `AccountName` / `AccountType` / `DBClusterId`；`ALIYUN::ADBLake::Account` 仅 `AccountName`，对其 `Fn::GetAtt` `DBClusterId` 或 `AccountType` 不合法。
- 两资源 `Ref` 的返回值未在已核实来源中覆盖；需要 `Ref` 返回值时查询官方资源文档，不要按属性名推断。

## 引用与命名通用规则

- 用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的命名及未授权改动的部分必须保留。
- `Ref` 的合法目标：已声明的资源、已声明的参数，或支持的 ROS 伪参数（如 `ALIYUN::StackId`、`ALIYUN::Region`，以官方文档列出的伪参数为准）。
- `Fn::GetAtt` 只能获取已声明资源的合法输出属性，写作 `{"Fn::GetAtt": ["<已声明资源逻辑ID>", "<属性名>"]}`，且属性必须在该资源的可用输出属性列表中；参数和伪参数不能作为被取属性的资源。
- 以上两个运算符的合法目标集合分别适用，不得合并为同一组规则。
- 用户以文字指定的资源模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入。

## 模板生成纪律

- 生成或修改业务模板时，仅补充用户明确要求、必填或条件必填的属性，不主动补齐可选默认值（如 `AccountDescription`、ADB 的 `AccountType`、`RamUser`）。可选能力（如特权账号 `AccountType: "Super"`、Lake 的 `RamUser` 绑定）可按需介绍并说明启用条件，按用户要求启用。
- 账号密码等敏感参数设置 `NoEcho: true`，避免明文回显（共享规范见 template-parameters.md）。
- `Label`、`AssociationProperty` 等参数规范遵循 template-parameters.md；离线高频参考表未覆盖 ADB 账号类参数（账号名、密码、集群 ID、引擎等）的已核实 `AssociationProperty` 取值，不得臆造，需要时按该页指引查询官方文档，无法确认时在交付说明中写明。
- 只操作目标资源，不据本页约束删除模板中其他既有资源，不主动添加用户未要求的资源、参数或输出。
- 任务必需但本页未覆盖或未确认的字段，查询目标资源类型的官方 schema（ROS `GetResourceType` 或官方资源文档）；仍无法确认时在交付说明中写明，不得臆造属性名、枚举值、参数值、产品范围或云端部署结果。

## 典型场景：为已有 AnalyticDB MySQL 集群创建数据库账号

集群须已存在。集群 ID、账号名和密码由调用方提供。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "ClusterId": {"Type": "String", "Label": {"en": "Cluster ID", "zh-cn": "集群 ID"}},
    "AccountName": {"Type": "String", "Label": {"en": "Account name", "zh-cn": "账号名称"}},
    "AccountPassword": {
      "Type": "String",
      "NoEcho": true,
      "Label": {"en": "Account password", "zh-cn": "账号密码"}
    }
  },
  "Resources": {
    "DatabaseAccount": {
      "Type": "ALIYUN::ADB::Account",
      "Properties": {
        "AccountName": {"Ref": "AccountName"},
        "AccountPassword": {"Ref": "AccountPassword"},
        "DBClusterId": {"Ref": "ClusterId"}
      }
    }
  },
  "Outputs": {
    "ClusterId": {"Label": "集群 ID", "Value": {"Fn::GetAtt": ["DatabaseAccount", "DBClusterId"]}}
  }
}
```

- 依赖关系：账号资源经必填 `DBClusterId` 依附已有集群；集群不在模板内声明时，由 String 参数传入其 ID；集群在同一模板内声明时，使用该集群资源经确认可返回集群 ID 的 `Ref` 或 `Fn::GetAtt` 表达式，建立隐式依赖。
- 示例中三个属性均为必填；密码参数设置 `NoEcho: true`。
- 可引用输出：`ALIYUN::ADB::Account` 的 `AccountName` / `AccountType` / `DBClusterId`；上例 `Fn::GetAtt` `DBClusterId` 仅对该资源类型合法，输出属性须逐项核对可用输出列表。
- 湖仓版场景改用 `ALIYUN::ADBLake::Account`，补齐必填的 `AccountType` 与 `Engine`（`Engine` 可引用参数，也可按用户要求写字面枚举值），输出仅 `AccountName` 可取。

## 离线校验与查询时机

- 离线校验清单：JSON 可解析；`ROSTemplateFormatVersion` 为 `"2015-09-01"`；资源类型正确；必填属性齐全；枚举值在 AllowedValues 内（`AccountType`：`Normal` / `Super`；`Engine`：`AnalyticDB` / `Clickhouse`）；`AccountName`、`AccountPassword` 满足对应资源的长度与字符规则；`Ref` 目标为已声明资源、已声明参数或支持的 ROS 伪参数；`Fn::GetAtt` 目标为已声明资源且属性在其可用输出列表内；资源与输出引用的 `Condition` 已声明；用户指定的逻辑 ID 与引用表达式逐字一致；密码类参数设置 `NoEcho: true`。
- 查询顺序：先查本页字段表、差异说明与随任务提供的离线官方知识；未覆盖或截断的字段、版本差异或条件必填不确定时，用 ROS `GetResourceType` 元数据（如 `aliyun_api_doc` 工具）核实目标资源类型；再退回官方帮助文档搜索（如 `aliyun_doc_search`）或官方资源文档页。
- 临时故障处理：`GetResourceType` 元数据临时不可用（如 "temporarily unavailable" 类错误）时，短暂等待后原样重试同一调用一次；仍失败则按临时故障如实报告，不得据此认定 API 或资源类型不受支持，也不得臆造字段。文档搜索出现 DNS 解析失败（如 `Errno -3 Temporary failure in name resolution`）属临时网络故障，可重试或改用离线知识，不视为产品能力缺失。
- 仍无法官方确认时，在交付中明确说明不确定性，不猜测属性名、约束或产品范围。
- 适用边界：本页仅支撑模板生成与离线校验，不宣称云端库存、权限、部署结果或运行时健康已验证。

## 官方来源

- `ALIYUN::ADB::Account`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543
- `ALIYUN::ADBLake::Account`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account
- 两类账号的名称与密码约束，以及 Lake 的引擎枚举和必填性，以各自的 ROS `GetResourceType` 为准。
