# 大数据计算服务 MaxCompute ROS 资源参考

本页地址：`knowledge://clouds/aliyun/products/maxcompute/maxcompute.md`。适用于在阿里云 ROS JSON 模板（`ROSTemplateFormatVersion` 为 `2015-09-01`）中编写与核对 `ALIYUN::MaxCompute::Project`、`ALIYUN::MaxCompute::Role` 资源。字段名、类型、必填性、枚举、约束与输出仅收录官方文档可核实的内容，不臆造参数值、默认值或部署能力。本页未覆盖的嵌套结构或版本差异，编写模板前查询目标官方 schema（见「查询顺序与重试」）；无法确认时在交付说明中注明。

## 导航

- 资源关系与典型场景
- ALIYUN::MaxCompute::Project 属性与输出
- ALIYUN::MaxCompute::Role 属性与输出
- 命名与引用通用规则
- 最短结构示例（占位符）
- 校验与易错点
- 查询顺序与重试
- 官方来源

## 资源关系与典型场景

- `ALIYUN::MaxCompute::Project` 创建 MaxCompute 项目；`ALIYUN::MaxCompute::Role` 在指定项目内定义角色并承载授权。Role 的必填属性 `ProjectName`（string）须与目标项目的 `Name` 一致；Role 没有直接指向 Project 资源 ID 的属性，仅通过项目名关联项目。
- 项目已存在、不在本模板创建时：`ProjectName` 直接传项目名字符串，或 `Ref` 已声明的 String 参数。
- 项目在同一模板创建并为该项目定义角色授权时：`ProjectName` 使用 `{"Fn::GetAtt": ["<项目逻辑ID>", "Name"]}`，`Name` 是 Project 文档明确支持的输出属性；该引用同时建立隐式依赖，ROS 先创建项目再创建角色。也可让 Role 的 `ProjectName` 与 Project 的 `Name` 引用同一个已声明的 String 参数，但该写法只保证名称一致，不在两个资源之间建立创建顺序依赖；需要保证先创建项目再创建角色时，使用上述 `Fn::GetAtt` 引用。
- 离线官方摘要未给出对项目资源使用 `Ref` 的返回值语义，不要假设 `Ref` 项目资源即返回项目名；如需以 `Ref` 直取项目名，先经官方 schema 确认。
- 授权内容按所选方式填写 `Acl` 或 `Policy`（条件规则见 Role 属性说明）。
- 文档明确支持的输出属性（`Outputs` 核对依据，`Fn::GetAtt` 只取这些属性）：Project 仅 `Name`；Role 为 `ProjectName`、`RoleName`。需要其他属性时先查官方 schema 确认，不得获取未列出的属性。

## ALIYUN::MaxCompute::Project 属性与输出

用途：创建 MaxCompute 项目。下表属性路径相对资源级 `Properties` 对象，完整前缀为 `Resources.<逻辑ID>.Properties`。

| 属性路径 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Properties.Name` | string | 是 | 项目名。以小写字母开头，仅含小写字母、数字、下划线（_）；`AllowedPattern` 为 `^[a-z][a-z0-9_]{2,27}$`，即总长 3–28 个字符 |
| `Properties.ChargeType` | string | 否 | 配额（Quota）付费类型。官方说明支持 `PayAsYouGo`、`Subscription`；完整 `AllowedValues`（含等价别名）见下方原文 |
| `Properties.Comment` | string | 否 | 项目备注 |
| `Properties.DefaultQuota` | string | 否 | 默认计算资源组（Quota） |
| `Properties.IpWhiteList` | map | 否 | IP 白名单；内部子字段未在离线摘要展开，使用前查询官方 schema |
| `Properties.Properties` | map | 否 | 项目基础属性配置对象。注意这是名为 `Properties` 的属性，完整路径 `Resources.<逻辑ID>.Properties.Properties`，勿与资源级 `Properties` 对象混淆；子字段查询官方 schema |
| `Properties.SupportSchemaLevels` | boolean | 否 | 是否支持 schema 层级。官方默认 `False`；仅在用户要求时显式写入（需要 schema 层级时设为 `true`） |

`ChargeType` 的 `AllowedValues`（原文）：
`["PayAsYouGo", "PostPaid", "PayOnDemand", "Postpaid", "PostPay", "Postpay", "POSTPAY", "POST", "Subscription", "PrePaid", "Prepaid", "PrePay", "Prepay", "PREPAY", "PRE"]`

输出属性（供 `Fn::GetAtt` 使用）：仅 `Name`。

## ALIYUN::MaxCompute::Role 属性与输出

用途：在 MaxCompute 项目内创建角色并定义授权。下表属性路径相对资源级 `Properties` 对象。

| 属性路径 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Properties.ProjectName` | string | 是 | 目标 MaxCompute 项目名，须与项目 `Name` 一致；引用方式见「资源关系与典型场景」 |
| `Properties.RoleName` | string | 是 | 项目内角色名。离线摘要未给出命名 pattern，需确认约束时查询官方 schema |
| `Properties.Type` | string | 是 | 角色类型。`AllowedValues`：`Admin`（管理员角色，可授予管理相关权限）、`Resource`（资源角色） |
| `Properties.Acl` | map | 否 | 访问控制列表（ACL）。官方说明：使用 `Policy` 授权时该属性非必填；子字段查询官方 schema |
| `Properties.Policy` | map | 否 | 权限策略文档。官方说明：使用 `Acl` 授权时该属性非必填；子字段查询官方 schema |

条件规则：`Acl` 与 `Policy` 在 schema 中均为可选，摘要口径为「用其一可不填另一」，按所选授权方式填写；不得夸大为互斥或必填其一。

map 类属性（含 Project 的 `IpWhiteList`、`Properties.Properties` 与 Role 的 `Acl`、`Policy`）内部子字段未在离线摘要展开，需要时查询官方 schema，不得凭字段名或 API/SDK 参数推断 ROS 嵌套层级。

输出属性（供 `Fn::GetAtt` 使用）：`ProjectName`、`RoleName`。Role 没有 `Name` 输出，不得使用未列出的属性。

## 命名与引用通用规则

- 用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页示例中的名称均为占位符。用户指定的命名及未授权改动的部分必须保留。
- `Ref` 的合法目标：已声明的资源、已声明的参数、支持的 ROS 伪参数（具体清单以官方文档为准）。
- `Fn::GetAtt` 的合法目标：仅已声明资源的合法输出属性，且属性必须在该资源类型文档的输出列表中；参数与伪参数不能作为被取属性的对象。
- 两个运算符的合法目标集合不同，不得合并表述或混用。
- 条件创建：在 `Conditions` 中定义条件（如 `Fn::Equals` 比较 `Ref` 参数取值与期望值），资源与输出通过 `Condition` 字段关联条件；引用条件资源属性的输出应挂与该资源相同的条件，避免条件不成立时取不到属性。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选属性的默认值；不添加用户未要求的额外资源、输出或元数据。常用可选能力（如 `ChargeType`、`DefaultQuota`、`IpWhiteList`、`SupportSchemaLevels`、`Acl`/`Policy`）可介绍并说明启用条件，由用户选择后再写入。
- 用户以文字明确指定的资源模式、版本、规格或配套云服务选择等取值，必须落实到对应 ROS 属性，即使等于服务默认值也显式写入。
- `AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，仅按用户指定的字段和值填写。
- 参数值由调用方提供时，模板只声明参数，不固化取值。
- 任务必需但本页未确认的字段，查询目标资源的官方 schema（ROS `GetResourceType` 或官方文档页）；无法确认时明确说明。

## 最短结构示例（占位符）

一份模板创建 MaxCompute 项目，并通过 Role 资源为该项目定义角色授权。以下为占位符最短局部示例，不是完整模板答案；`<项目名参数>`、`<角色名参数>` 代表模板 `Parameters` 中已声明的 String 参数，值由调用方提供；实际逻辑 ID、参数名与输出名以用户指定为准：

```json
{
  "Resources": {
    "<项目逻辑ID>": {
      "Type": "ALIYUN::MaxCompute::Project",
      "Properties": { "Name": { "Ref": "<项目名参数>" } }
    },
    "<角色逻辑ID>": {
      "Type": "ALIYUN::MaxCompute::Role",
      "Properties": {
        "ProjectName": { "Fn::GetAtt": ["<项目逻辑ID>", "Name"] },
        "RoleName": { "Ref": "<角色名参数>" },
        "Type": "<AdminOrResource>"
      }
    }
  }
}
```

- Role 通过 `Fn::GetAtt` 引用 Project 的 `Name` 输出，依赖关系由该引用建立；`Type` 按用户要求在 `Admin`、`Resource` 中选择。
- 按所选授权方式补充 `Acl` 或 `Policy`；仅创建项目时不需要 Role 资源。
- 输出项只使用文档明确支持的属性：Project 的 `Name`，Role 的 `ProjectName`、`RoleName`。

## 校验与易错点

- 交付前确认 JSON 可解析、`ROSTemplateFormatVersion` 为 `2015-09-01`；逐项核对资源类型、必填属性（Project 的 `Name`；Role 的 `ProjectName`、`RoleName`、`Type`）、枚举与 `AllowedPattern`。
- `Name` 违反 `^[a-z][a-z0-9_]{2,27}$`（如大写开头、含连字符、长度不足或超限）是常见校验失败原因；`ChargeType` 与 `Type` 只能取各自 `AllowedValues` 中列出的值。
- 引用逐项核对：`Ref` 目标为已声明资源/参数/伪参数；`Fn::GetAtt` 目标为已声明资源，且属性在其文档输出列表内（Project：`Name`；Role：`ProjectName`、`RoleName`）；对参数或伪参数取属性是非法表达式。
- 逐项回读核对用户指定的逻辑 ID、参数名、`Ref` / `Fn::GetAtt` 目标与输出表达式与题面一致，未被示例名称替代；即使本页示例使用另一种有效写法，也按用户当前任务的明确约束输出。
- ROS 模板校验：在线 `ValidateTemplate` 仅在环境可用时执行；网络受限时做离线结构核对，并如实说明未执行在线校验。
- 本页知识仅覆盖模板生成与离线校验，不代表库存、权限、部署或运行时健康已验证。

## 查询顺序与重试

1. 先查本页离线官方摘要；字段足够时直接生成模板。
2. 需要未覆盖字段或核对约束时，用 ROS `GetResourceType` 查询目标资源类型 schema，辅以官方文档页。
3. 工具报「临时不可用」或网络/DNS 解析失败时：短暂等待后原样重试同一调用一次；仍失败则如实报告临时故障，改用本页离线官方知识与来源链接，不得把临时失败当作 API 不受支持，不反复重试网络查询，也不臆造字段。

## 官方来源

- `ALIYUN::MaxCompute::Project`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-maxcompute-project
- `ALIYUN::MaxCompute::Role`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-maxcompute-role
- 字段与约束摘自随任务提供的离线官方知识（ROS 资源目录与 `GetResourceType` 属性摘要），已按资源分别核对；URL 仅记录出处，离线环境不访问网络。
