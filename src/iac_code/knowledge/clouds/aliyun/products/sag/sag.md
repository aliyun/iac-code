# 智能接入网关 SAG（ROS 资源参考）

本页覆盖阿里云智能接入网关（Smart Access Gateway，SAG）的 ROS 资源 `ALIYUN::SAG::ACL` 与 `ALIYUN::SAG::App`，适用于生成与复核原生 ROS JSON 模板（`ROSTemplateFormatVersion: "2015-09-01"`）。字段与约束以 ROS 官方资源文档及 `GetResourceType` 属性摘要为准；离线摘要中被截断或未覆盖的内容标注为待核实，使用前查询目标资源的官方 schema，不得臆造参数值。本页仅支撑模板生成与离线校验，不表示云端 `ValidateTemplate`、部署、库存、权限或运行时健康已验证。

## 导航与查询顺序

- 本页路径：`knowledge://clouds/aliyun/products/sag/sag.md`。
- 查询顺序：先用本页官方资源摘要 → 未覆盖字段查询目标资源官方 schema（`GetResourceType` 或对应 ROS 资源文档页）→ 仍无法确认时，在交付说明中明确标注"待核实"，不要猜测取值。
- 离线（无外网）环境中 `aliyun_doc_search`、`aliyun_api_doc`、`web_fetch` 可能因 DNS 解析失败而不可用：同一调用最多重试一次，仍失败则报告临时故障并改用离线官方知识继续，把无法确认的字段标注为待核实；不要把 API 判定为不支持，也不要反复重试同一失败请求。
- `ValidateTemplate` 需要云端 API 可达；离线时以 JSON 解析与结构、引用一致性检查替代，并在交付说明中注明未执行云端校验。

## 资源概览与依赖关系

| 资源类型 | 用途 | 可用输出属性（`Fn::GetAtt`） |
| --- | --- | --- |
| `ALIYUN::SAG::ACL` | SAG 访问控制列表（ACL）实例，访问控制规则的载体 | `AclId` |
| `ALIYUN::SAG::App` | SAG APP 实例，提供客户端账号接入配额与订阅管理，包年包月（预付费）计费 | `OrderId`、`SmartAGId` |

- ACL 规则依赖 ACL 实例：先声明 `ALIYUN::SAG::ACL`，规则资源再引用其 `AclId` 建立关联。规则资源的类型名、必填字段与引用 `AclId` 的属性路径不在本页来源覆盖范围内，生成前必须查询官方 ROS 资源目录或 `GetResourceType` 核实，不得臆造规则属性。
- `ALIYUN::SAG::App` 与 `ALIYUN::SAG::ACL` 之间没有已核实的直接创建依赖，可独立声明；App 已核实属性中没有直接引用 ACL 的字段。ACL 与 App/客户端的绑定方式属待核实项，不得臆造 `App.AclId` 之类属性，核实前不声称访问管控已生效。
- 仅在存在显式引用（`Ref` / `Fn::GetAtt`）或官方关联资源时建立资源间依赖。

## ALIYUN::SAG::ACL（访问控制列表）

用途：声明 SAG 访问控制列表实例，作为访问控制规则的挂载对象。属性均位于资源 `Properties` 下平铺，无嵌套配置对象或列表项。

必填属性：

- `Name`（string，必填）：长度 2–128，首字符为字母或汉字。可包含数字、句点、下划线和短横线。

输出属性：`AclId`（ACL 实例 ID），通过 `{"Fn::GetAtt": ["<ACL资源逻辑ID>", "AclId"]}` 获取。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-acl#concept-263795

## ALIYUN::SAG::App（客户端接入实例）

用途：声明 SAG APP 实例，为客户端账号接入提供订阅时长、账号配额与流量配额管理，涉及订单与账单支付。属性均位于资源 `Properties` 下平铺，无嵌套配置对象或列表项。

必填属性：

- `AutoPay`（boolean，必填）：是否自动支付 SAG APP 实例账单。官方默认值 `false`；`true` 表示自动支付。虽然存在默认值，该字段在 ROS 中仍为必填，须在模板中显式写入，不得省略。参数化时引用 Boolean 参数。
- `DataPlan`（integer，必填）：每个客户端账号的每月免费流量，填 `5`，单位 GB。
- `Period`（integer，必填）：包年包月订阅时长，单位月。有效值：`1~9`、`12`、`24`、`36`。参数化时引用 Number 参数。
- `UserCount`（integer，必填）：客户端账号配额。必须为 5 的正整数倍，如 `5`、`10`、`15`。参数化时引用 Number 参数。

可选属性：

- `ChargeType`（string，可选）：ROS 资源文档列出预付费 `PREPAY`。

输出属性：`OrderId`（订单 ID）、`SmartAGId`（SAG 实例 ID），均通过 `Fn::GetAtt` 获取本资源的对应属性。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-app#concept-93d2d92

## 模板编写通用规则

- 逻辑 ID 逐字保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户明确指定的参数名、条件名与输出名同样逐字保留。本页示例中的逻辑 ID 仅为占位。
- 属性补齐边界：生成或修改业务模板时，仅补充用户明确要求、必填或条件必填的属性，不主动补齐可选默认值；用户明确指定的属性值即使等于服务默认值也应显式写入；用户以文字指定的模式、版本、规格及配套云服务选择要落实到对应 ROS 属性。可选能力（如 `ChargeType`）可以介绍，但须说明启用条件。
- 仅声明用户要求的资源与输出，每个资源显式给出 `Properties`，不擅自增删其他资源。
- 属性层级以 ROS 官方 schema 为准，写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- `Ref`：可以引用已声明资源、已声明参数或支持的 ROS 伪参数。
- `Fn::GetAtt`：只能获取已声明资源的合法属性，格式 `{"Fn::GetAtt": ["<资源逻辑ID>", "<属性名>"]}`，第一个元素必须是已声明资源的逻辑 ID；不能把参数或伪参数作为被取属性的资源；属性名必须来自该资源的官方输出属性列表（ACL：`AclId`；App：`OrderId`、`SmartAGId`）。两个运算符的合法目标集合不同，不得混同。
- 条件部署：在 `Conditions` 中用 `Fn::Equals` 定义条件（第一操作数 `{"Ref": "<参数逻辑ID>"}`，第二操作数为比较字面值），在资源与输出上挂 `Condition` 控制其是否创建；参数用 `AllowedValues` 限定取值，用户给定枚举时其内容、顺序与拼写逐字保留。
- 参数取值来源：用户要求参数值全部由调用方提供时，参数不写 `Default`，必填性按用户要求声明，不替用户猜测或固化取值。
- 用户逐项指定 `Ref` / `Fn::GetAtt` 的引用目标或表达式时，按用户约束输出并逐项核对；即使本页示例使用另一种有效写法，也不得改用示例写法。
- 参数元数据：`AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写。
- `ROSTemplateFormatVersion` 使用 `"2015-09-01"`。
- 未确认字段：任务必需但本页未覆盖的字段，应查询目标官方 schema（`GetResourceType` 或官方资源文档）；无法确认时在交付说明中明确标注，不得臆造参数值。

## 典型场景与最小示例

示例分别声明 ACL 和客户端接入实例。需要启用 ACL 管控时，再配置规则并关联适用的网关实例。`AutoPay: false` 时需完成订单支付才能创建客户端接入实例。

以下模板分别创建访问控制列表与预付费客户端接入实例。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Resources": {
    "SagAcl": {
      "Type": "ALIYUN::SAG::ACL",
      "Properties": { "Name": "ExampleAcl" }
    },
    "SagApp": {
      "Type": "ALIYUN::SAG::App",
      "Properties": {
        "AutoPay": false,
        "DataPlan": 5,
        "Period": 1,
        "UserCount": 5
      }
    }
  },
  "Outputs": {
    "AclIdOutput": { "Value": { "Fn::GetAtt": ["SagAcl", "AclId"] } },
    "OrderIdOutput": { "Value": { "Fn::GetAtt": ["SagApp", "OrderId"] } }
  }
}
```

需要参数化交付时，将上述字面值替换为 `{"Ref": "<参数名>"}`（`Name` 对应 String 参数，`AutoPay` 对应 Boolean 参数，`DataPlan`/`Period`/`UserCount` 对应 Number 参数），并补齐对应 `Parameters` 定义。规则资源因字段待核实未纳入示例，核实后再补充。示例未经云端校验；API 可达时可提交 `ValidateTemplate` 校验，离线时先做 JSON 解析与引用一致性检查。

## 交付前校验清单

- JSON 可解析，`ROSTemplateFormatVersion` 为 `"2015-09-01"`。
- 必填字段齐全：ACL 的 `Name`；App 的 `AutoPay`、`DataPlan`、`Period`、`UserCount`。
- 取值约束：`Name` 长度 2–128 且以字母或中文开头；`Period` 属于 `1~9`、`12`、`24`、`36`；`UserCount` 为 5 的正整数倍；`DataPlan` 为 `5`。
- `Ref` / `Fn::GetAtt` 目标存在且类别正确；`Fn::GetAtt` 属性在该资源官方输出列表内（ACL：`AclId`；App：`OrderId`、`SmartAGId`）。
- 用户指定的逻辑 ID、参数名、条件名、输出名与引用表达式逐项核对、逐字保留；未主动添加可选默认值；要求调用方供值的参数未写 `Default`。
- 校验顺序：先做 JSON 语法与结构检查，再核对资源类型、属性名与层级同官方 schema 一致；环境允许时调用 `ValidateTemplate`，离线交付时注明仅完成离线校验、未执行云端校验。
- 校验通过不等于可部署，也不代表库存、权限或运行时健康已验证；待核实字段已标注。

## 待核实项

- ACL 规则资源的类型与属性（含引用 `AclId` 的属性路径）：离线材料未覆盖，生成前查询官方 ROS 资源目录与对应资源文档。
- ACL 与 App/客户端的绑定方式：查询官方资源目录确认后再写入模板，不臆造关联属性。
- 本页未覆盖的字段与版本差异：使用前查询目标资源的官方 schema（`GetResourceType` 或官方资源文档页）。

## 官方来源

- `ALIYUN::SAG::ACL`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-acl#concept-263795
- `ALIYUN::SAG::App`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-app#concept-93d2d92
