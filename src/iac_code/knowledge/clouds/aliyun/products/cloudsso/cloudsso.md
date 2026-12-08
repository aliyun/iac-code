# 云SSO（CloudSSO）ROS 资源参考

本页地址：`knowledge://clouds/aliyun/products/cloudsso/cloudsso.md`。适用于阿里云 ROS 原生 JSON 模板（`ROSTemplateFormatVersion: 2015-09-01`）中云SSO用户组与用户的管理场景，覆盖已核实的资源类型 `ALIYUN::CloudSSO::Group` 与 `ALIYUN::CloudSSO::User` 的资源依赖、属性、必填项、取值约束、输出与引用规则。字段依据官方 ROS 资源文档的离线核实摘要整理（见文末来源）；本页仅支撑模板生成与离线校验，不宣称目录库存、账号权限、部署或运行时健康已验证。

## 导航

- 共享 Wiki：[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)（条件部署、常用函数、嵌套栈）、[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)（`AssociationProperty`、`Label`、参数分组）、[产品导航](knowledge://clouds/aliyun/products/index.md)。
- 本页章节：资源关系与依赖 → Group 属性 → User 属性 → 常用约束与易错点 → 模板生成规则 → Ref、Fn::GetAtt 与逻辑 ID 规则 → 典型场景示例 → 校验与重试 → 官方来源。

## 资源关系与依赖

- 两类资源均必填 `Properties.DirectoryId`（string），指向一个已存在的云SSO目录；目录不由这两类资源创建，`DirectoryId` 由调用方提供（通常经 String 参数用 `Ref` 传入）。要在同一目录内管理用户组与用户，两者的 `DirectoryId` 必须一致（通常 `Ref` 同一个参数）。
- `Group` 与 `User` 的 Properties 互不引用，无属性级依赖，可在同一模板中并列声明；经文档核实可验证的依赖是二者共同依赖同一目录 ID。仅声明这两个资源不会建立「用户属于组」的成员关系。
- 目录创建资源、用户组成员绑定资源不在已核实材料覆盖范围内；不得凭字段名或 API/SDK 参数推断其资源类型或 ROS 层级，需要时查询官方 schema（见「校验与重试」）。
- 经文档核实的输出属性：`Group` → `GroupId`；`User` → `UserId`，均通过对已声明资源的 `Fn::GetAtt` 获取，可在 Outputs 中暴露为资源标识。

## ALIYUN::CloudSSO::Group 属性

以下均为资源 `Properties` 顶层属性，平铺字段，无嵌套配置对象或列表项。

| 属性 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `DirectoryId` | string | 是 | 已存在的云SSO目录 ID |
| `GroupName` | string | 是 | 用户组名称；`AllowedPattern: ^[a-zA-Z0-9._-]{1,128}$`；可含字母、数字、下划线（_）、连字符（-）、句点（.），最长 128 字符 |
| `Description` | string | 否 | 描述信息；最长 1024 字符（`Length.Max: 1024`） |

输出属性：`GroupId`（经 `Fn::GetAtt` 获取）。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-group

## ALIYUN::CloudSSO::User 属性

以下均为资源 `Properties` 顶层属性，平铺字段，无嵌套配置对象或列表项。

| 属性 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `DirectoryId` | string | 是 | 已存在的云SSO目录 ID |
| `UserName` | string | 是 | 用户名称；目录内唯一；创建后不可更改；`AllowedPattern: ^[a-zA-Z0-9@._-]{1,64}$`（字母、数字及 `@` `.` `_` `-`，1–64 字符） |
| `Description` | string | 否 | 描述信息；最长 1024 字符（`Length.Max: 1024`） |
| `DisplayName` | string | 否 | 显示名称；最长 256 字符（`Length.Max: 256`） |
| `Email` | string | 否 | 邮箱地址；目录内唯一；最长 128 字符（`Length.Max: 128`） |
| `FirstName` | string | 否 | 名；最长 64 字符（`Length.Max: 64`） |
| `LastName` | string | 否 | 姓；最长 64 字符（`Length.Max: 64`） |
| `Status` | string | 否 | 用户状态；`AllowedValues: Enabled, Disabled`；`Enabled`（启用用户登录）为服务默认值，`Disabled` 禁用登录 |

输出属性：`UserId`（经 `Fn::GetAtt` 获取）。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-user

## 常用约束与易错点

- `UserName` 与 `Email` 在同一目录内必须唯一；`UserName` 创建后不可更改，不要计划通过更新模板修改该属性来改名。
- `GroupName` 与 `UserName` 的字符集与长度上限不同：`GroupName` 允许 `.` `_` `-`、不允许 `@`，最长 128 字符；`UserName` 额外允许 `@`，最长 64 字符。两者正则不得混用。
- 目录必须已存在：两类资源仅引用 `DirectoryId`，不创建目录，不得假设模板可凭空创建目录。

## 模板生成规则

- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选属性及其默认值（如 `Status` 默认 `Enabled`，未被要求时不必显式写入；参数未被要求默认值时不主动添加 `Default`）。用户明确指定的取值即使等于服务默认值，也应显式写入对应 ROS 属性。
- 可选能力（`Description`、`DisplayName`、`Email`、`FirstName`、`LastName`、`Status`）仅在用户要求或场景需要时启用，并满足上表约束；`Status` 仅在用户明确要求启用或禁用登录时写入。
- 条件部署（需要按开关条件创建或跳过资源时）：在 `Conditions` 中定义条件（如用 `Fn::Equals` 比较参数取值），资源挂 `Condition`；依赖该资源的输出应挂相同 `Condition`，避免条件不成立时输出引用未创建的资源。参见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md) 的条件部署章节。
- 本页资源类型与字段约束仅适用于 `ALIYUN::CloudSSO::Group` / `ALIYUN::CloudSSO::User`；不得据此删除或改写模板中既有的其他非目标资源。用户指定的命名及未授权改动的部分必须原样保留。
- 任务必需但未确认的字段，应查询目标官方 schema（ROS `GetResourceType` 元数据或官方资源文档）；仍无法确认时在交付中明确说明，不得凭记忆写入或臆造字段、取值与层级。

## Ref、Fn::GetAtt 与逻辑 ID 规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用本页示例名称替代。本页示例中的名称仅为占位符。
- `Ref` 可以引用：模板中已声明的资源、已声明的参数、支持的 ROS 伪参数（如 `ALIYUN::StackId`）。
- `Fn::GetAtt` 只能获取已声明资源的合法属性（本页已核实：`Group` 的 `GroupId`、`User` 的 `UserId`）；不能把参数或伪参数作为被取属性的资源；属性名必须来自官方 schema，不得臆造。
- 两个运算符的合法目标集合不同，必须分别核对，不得合并为同一组规则。离线摘要未覆盖这两类资源 `Ref` 的返回值，输出资源标识时优先使用文档明确的 `Fn::GetAtt` 属性。

## 典型场景示例（占位符）

在同一模板中声明用户组与用户：以下仅为 `Resources` 与 `Outputs` 的最短局部片段，非完整模板答案。`<...>` 为占位符，生成时须逐字替换为用户指定的逻辑 ID 与参数名；示例仅写必填属性，取值须满足上文约束。本例仅说明离线模板结构，不预设部署能力或云端执行结果。

```json
{
  "Resources": {
    "<GroupLogicalId>": {
      "Type": "ALIYUN::CloudSSO::Group",
      "Properties": {
        "DirectoryId": {"Ref": "<DirectoryIdParameter>"},
        "GroupName": {"Ref": "<GroupNameParameter>"}
      }
    },
    "<UserLogicalId>": {
      "Type": "ALIYUN::CloudSSO::User",
      "Properties": {
        "DirectoryId": {"Ref": "<DirectoryIdParameter>"},
        "UserName": {"Ref": "<UserNameParameter>"}
      }
    }
  },
  "Outputs": {
    "<GroupOutput>": {"Value": {"Fn::GetAtt": ["<GroupLogicalId>", "GroupId"]}},
    "<UserOutput>": {"Value": {"Fn::GetAtt": ["<UserLogicalId>", "UserId"]}}
  }
}
```

两个资源共用同一 `DirectoryId` 来源；`GroupName`、`UserName` 须分别满足各自的 `AllowedPattern` 与唯一性要求。

## 校验与重试

- 查询顺序：优先使用本页已核实的字段与约束；未覆盖字段（含目录创建、用户组成员绑定、其他属性）与版本差异，使用前查询目标官方 schema（ROS `GetResourceType` 元数据或官方帮助文档页）；无法确认时在交付说明中写明。
- 瞬时故障：schema/文档查询返回「temporarily unavailable」等瞬时错误，或出现域名解析失败等瞬时故障时，短暂等待后对同一调用原样重试一次；仍失败则如实报告瞬时故障，改用本页已核实字段并注明未确认部分。不得据此判定 API 或资源类型不受支持，也不得改用猜测值。
- 交付前离线校验：模板可解析为 JSON 且 `ROSTemplateFormatVersion` 为 `2015-09-01`；必填属性 `DirectoryId`、`GroupName` / `UserName` 齐全；取值满足对应 `AllowedPattern`、`AllowedValues` 与长度上限；逐项核对 `Ref` 目标为已声明资源、已声明参数或支持的伪参数，`Fn::GetAtt` 目标为已声明资源及其合法输出属性；`Condition` 名与 `Conditions` 定义一致；用户指定的逻辑 ID、参数名与引用表达式逐字保留。
- 以上均为离线校验项；云端执行结果不在本页验证范围内。

## 官方来源

- 官方 ROS 资源文档（离线核实摘要，URL 记录出处）：
  - ALIYUN::CloudSSO::Group：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-group
  - ALIYUN::CloudSSO::User：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-user
- 通用 ROS 规则：共享 Wiki [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)、[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

类型、必填项、取值约束与输出属性以上述官方 ROS 资源文档为准；未覆盖字段与版本差异以官方线上 schema 为查询目标。