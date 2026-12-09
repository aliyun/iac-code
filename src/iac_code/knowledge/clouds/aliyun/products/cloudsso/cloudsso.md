# 云SSO（CloudSSO）ROS 资源参考

本页地址：`knowledge://clouds/aliyun/products/cloudsso/cloudsso.md`。适用于阿里云 ROS 原生 JSON 模板（`ROSTemplateFormatVersion: 2015-09-01`）中云SSO用户组与用户的管理场景，覆盖已核实的资源类型 `ALIYUN::CloudSSO::Group` 与 `ALIYUN::CloudSSO::User` 的资源依赖、属性、必填项、取值约束、输出与引用规则。字段依据官方 ROS 资源文档的离线核实摘要整理（见文末来源）；本页仅支撑模板生成与离线校验，不宣称目录库存、账号权限、部署或运行时健康已验证。

本页同时覆盖目录创建资源 `ALIYUN::CloudSSO::Directory`，见「ALIYUN::CloudSSO::Directory 属性」与完整示例。

## 导航

- 共享 Wiki：[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)（条件部署、常用函数、嵌套栈）、[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)（`AssociationProperty`、`Label`、参数分组）、[产品导航](knowledge://clouds/aliyun/products/index.md)。
- 本页章节：资源关系与依赖 → Group 属性 → User 属性 → 常用约束与易错点 → 模板生成规则 → Ref、Fn::GetAtt 与逻辑 ID 规则 → 典型场景示例 → 校验与重试 → 官方来源。
- 目录资源章节：ALIYUN::CloudSSO::Directory 属性 → ALIYUN::CloudSSO::Directory 完整示例（原生 ROS JSON）→ 最小条件控制与输出引用片段（占位符）。

## 资源关系与依赖

- `Group` 与 `User` 均必填 `Properties.DirectoryId`（string），在同一目录内管理时，两个资源应引用同一个目录 ID。
- `Group` 与 `User` 的 Properties 互不引用，无属性级依赖，可在同一模板中并列声明；经文档核实可验证的依赖是二者共同依赖同一目录 ID。仅声明这两个资源不会建立「用户属于组」的成员关系。
- 需要管理用户组成员绑定时，请查询对应资源的官方 schema（见「校验与重试」）。
- 经文档核实的输出属性：`Group` → `GroupId`；`User` → `UserId`，均通过对已声明资源的 `Fn::GetAtt` 获取，可在 Outputs 中暴露为资源标识。
- `ALIYUN::CloudSSO::Directory` 用于创建云SSO目录，不依赖 `Group` / `User`；已核实属性中无必填项（`DirectoryName` 为可选 string），输出属性 `DirectoryId` 经 `Fn::GetAtt` 获取。
- `Group` / `User` 的 `Properties.DirectoryId` 有两种已核实来源：目录已存在时，引用调用方提供的 String 参数（`Ref`）；目录随模板创建时，引用同模板已声明 Directory 资源的 `{"Fn::GetAtt": ["<DirectoryLogicalId>", "DirectoryId"]}`。后者使 ROS 依据属性引用自动建立 Group/User 对 Directory 的创建顺序依赖。
- 条件创建目录时的依赖链：若 `ALIYUN::CloudSSO::Directory` 资源挂了 `Condition`，则经 `{"Fn::GetAtt": ["<DirectoryLogicalId>", "DirectoryId"]}` 取其目录 ID 的 `Group` / `User` 必须挂同一 `Condition`（或与之等价成立的条件），否则条件不成立时这些资源会引用未创建资源的属性；条件不成立的分支若仍需管理组/用户，该分支资源的 `Properties.DirectoryId` 只能由调用方提供的既有目录 ID 参数经 `Ref` 传入，并按用户要求为其声明互斥条件。
- 条件只决定资源与输出是否创建，不放宽属性本身的约束：条件成立时 `DirectoryName`、`GroupName`、`UserName` 等仍须满足各自的字符集、长度与唯一性要求；`Group` / `User` 的必填 `DirectoryId`、`GroupName` / `UserName` 也不因条件而变为可选。

## ALIYUN::CloudSSO::Directory 属性

本资源用于创建一个云SSO目录。以下均为资源 `Properties` 顶层属性，平铺字段，无嵌套配置对象或列表项。

| 属性 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `DirectoryName` | string | 否 | 目录名称，全局唯一，长度为 2–64 个字符，只能使用小写字母、数字与连字符。连字符不能出现在开头或结尾，不能连续出现，名称也不能以 `d-` 开头 |

- 用户指定目录名时填写 `DirectoryName`。省略时，系统自动生成目录名。

输出属性：`DirectoryId`（经 `Fn::GetAtt` 获取），可作为同模板 `Group`/`User` 的 `Properties.DirectoryId` 来源（ROS 据此建立资源依赖），或在 Outputs 中暴露为目录标识；目录已存在时仍可由调用方经 String 参数用 `Ref` 传入。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-directory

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
- 每个阿里云账号只能创建一个目录。已有目录的账号可直接传入目录 ID。参见 [CloudSSO 基本概念](https://help.aliyun.com/en/cloudsso/product-overview/terms)。
- `DirectoryName` 采用上文目录名称约束；不得套用 `GroupName`（允许大写字母及 `.` `_`，最长 128 字符）或 `UserName`（额外允许 `@`，最长 64 字符）的正则、长度上限与唯一性范围。

## 模板生成规则

- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选属性及其默认值（如 `Status` 默认 `Enabled`，未被要求时不必显式写入；参数未被要求默认值时不主动添加 `Default`）。用户明确指定的取值即使等于服务默认值，也应显式写入对应 ROS 属性。
- 可选能力（`Description`、`DisplayName`、`Email`、`FirstName`、`LastName`、`Status`）仅在用户要求或场景需要时启用，并满足上表约束；`Status` 仅在用户明确要求启用或禁用登录时写入。
- 条件部署（需要按开关条件创建或跳过资源时）：在 `Conditions` 中定义条件（如用 `Fn::Equals` 比较参数取值），资源挂 `Condition`；依赖该资源的输出应挂相同 `Condition`，避免条件不成立时输出引用未创建的资源。参见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md) 的条件部署章节。
- 本页资源类型与字段约束仅适用于 `ALIYUN::CloudSSO::Group` / `ALIYUN::CloudSSO::User`；不得据此删除或改写模板中既有的其他非目标资源。用户指定的命名及未授权改动的部分必须原样保留。
- 覆盖更新：本页约束现同时覆盖 `ALIYUN::CloudSSO::Directory`（已核实 `DirectoryName` 与输出 `DirectoryId`）；该类型的约束同样只适用于此资源，不得据此删除或改写既有非目标资源。三类资源的字段约束各自独立，不得互相套用，也不得把场景选择推广为产品全局限制。
- 任务必需但未确认的字段，应查询目标官方 schema（ROS `GetResourceType` 元数据或官方资源文档）；仍无法确认时在交付中明确说明，不得凭记忆写入或臆造字段、取值与层级。
- 参数元数据层级与按需填写：`AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内（完整路径 `Parameters.<参数名>.AssociationProperty` / `Parameters.<参数名>.AssociationPropertyMetadata`，与 `Type`、`AllowedValues`、`Default` 同级），不属于资源 `Properties`，不得凭字段名或 API/SDK 参数推断其他层级；仅在用户明确指定时按给定的字段和值逐项写入，不主动添加未要求的元数据。更多参数元数据用法见共享 Wiki [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## Ref、Fn::GetAtt 与逻辑 ID 规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用本页示例名称替代。本页示例中的名称仅为占位符。
- `Ref` 可以引用：模板中已声明的资源、已声明的参数、支持的 ROS 伪参数（如 `ALIYUN::StackId`）。
- `Fn::GetAtt` 只能获取已声明资源的合法属性（本页已核实：`Group` 的 `GroupId`、`User` 的 `UserId`）；不能把参数或伪参数作为被取属性的资源；属性名必须来自官方 schema，不得臆造。
- 两个运算符的合法目标集合不同，必须分别核对，不得合并为同一组规则。离线摘要未覆盖这两类资源 `Ref` 的返回值，输出资源标识时优先使用文档明确的 `Fn::GetAtt` 属性。
- 补充核实：`Directory` 的 `DirectoryId` 也是已核实的 `Fn::GetAtt` 合法属性；离线摘要未覆盖 `Ref` 对 `Directory` 资源的返回值，输出目录标识时使用 `{"Fn::GetAtt": ["<DirectoryLogicalId>", "DirectoryId"]}`。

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

## ALIYUN::CloudSSO::Directory 完整示例（原生 ROS JSON）

适用场景：账号尚无云SSO目录，需要创建目录并输出其目录 ID。目录名由调用方通过 String 参数提供，模板不设默认值、不添加未要求的可选属性。本例为完整 ROS JSON 模板；逻辑 ID `Primary`、参数 `PrimaryDirectoryName`、输出 `PrimaryResult` 为任务指定命名，使用时须逐字保留，不得改名、加后缀或用其他示例名称替代：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryDirectoryName": {
      "Type": "String"
    }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::CloudSSO::Directory",
      "Properties": {
        "DirectoryName": {"Ref": "PrimaryDirectoryName"}
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {"Fn::GetAtt": ["Primary", "DirectoryId"]}
    }
  }
}
```

- 输入：`PrimaryDirectoryName`（`Type: String`，无 `Default`，值由调用方提供），取值须满足上文 `DirectoryName` 的唯一性、长度与字符限制。
- 资源：`Primary` 显式声明 `Properties`，仅含 `DirectoryName`，经 `Ref` 引用已声明参数 `PrimaryDirectoryName`；不写入未要求的可选属性。
- 输出：`PrimaryResult` 经 `{"Fn::GetAtt": ["Primary", "DirectoryId"]}` 获取已声明资源 `Primary` 的合法输出属性 `DirectoryId`。
- 示例中的逻辑 ID、参数名与输出名为本示例专用；生成其他模板时仍须逐字使用用户指定的命名，不得套用本例名称。本例仅覆盖模板生成与离线校验，不宣称目录库存、账号权限、部署或运行时健康已验证。

## 最小条件控制与输出引用片段（占位符）

适用场景：需要按开关参数决定是否创建目录并输出其 ID 时。以下为最小局部片段（非完整模板答案），`<...>` 为占位符，生成时须逐字替换为用户指定的逻辑 ID、参数名、条件名与输出名。`Conditions` 用 `Fn::Equals` 比较 String 参数取值；资源与依赖它的输出挂同一 `Condition`，条件不成立时两者均不创建，避免输出引用未创建的资源：

```json
{
  "Conditions": {
    "<CreateDirectoryCondition>": {"Fn::Equals": [{"Ref": "<CreateDirectoryFlag>"}, "true"]}
  },
  "Resources": {
    "<DirectoryLogicalId>": {
      "Type": "ALIYUN::CloudSSO::Directory",
      "Condition": "<CreateDirectoryCondition>",
      "Properties": {
        "DirectoryName": {"Ref": "<DirectoryNameParameter>"}
      }
    }
  },
  "Outputs": {
    "<DirectoryOutput>": {
      "Condition": "<CreateDirectoryCondition>",
      "Value": {"Fn::GetAtt": ["<DirectoryLogicalId>", "DirectoryId"]}
    }
  }
}
```

- `<CreateDirectoryFlag>` 为调用方提供的 String 参数（可按需配 `AllowedValues: ["true", "false"]`）；`Fn::Equals` 的操作数顺序与比较取值按用户要求逐项核对写入。
- 用户要求为每个候选取值逐项声明条件时，即使某条件未被任何资源或输出引用，也须在 `Conditions` 中逐项写入；未被要求的取值不主动添加条件。
- 资源与输出上的 `Condition` 名必须与 `Conditions` 中的定义一致；依赖该资源的其他资源或输出也应挂相同条件，或另行处理条件不成立的分支。
- 无条件创建需求时不要主动添加 `Conditions`/`Condition`；条件部署通用规则参见共享 Wiki [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md) 的条件部署章节。
- 枚举模式变体：当用户要求用一个必填 String 参数在多个候选取值中选择模式/环境时，沿用本片段结构，仅替换参数名、取值、条件名与输出名；`AllowedValues` 的取值与顺序按用户指定逐项写入，不排序、不增删，未被要求时不添加 `Default`。
- 条件模式的输入核对：模式/环境参数为必填 String（用户未要求默认值时不写 `Default`），目录名参数仍为 String 且由调用方提供；条件表达式只比较参数取值，不参与属性取值，目录名等属性仍经 `Ref` 引用对应参数。

## 校验与重试

- 查询顺序：优先使用本页已核实的字段与约束；未覆盖字段（如用户组成员绑定）与版本差异，使用前查询目标官方 schema（ROS `GetResourceType` 元数据或官方帮助文档页）；无法确认时在交付说明中写明。
- 瞬时故障：schema/文档查询返回「temporarily unavailable」等瞬时错误，或出现域名解析失败等瞬时故障时，短暂等待后对同一调用原样重试一次；仍失败则如实报告瞬时故障，改用本页已核实字段并注明未确认部分。不得据此判定 API 或资源类型不受支持，也不得改用猜测值。
- 交付前离线校验：模板可解析为 JSON 且 `ROSTemplateFormatVersion` 为 `2015-09-01`；必填属性 `DirectoryId`、`GroupName` / `UserName` 齐全；取值满足对应 `AllowedPattern`、`AllowedValues` 与长度上限；逐项核对 `Ref` 目标为已声明资源、已声明参数或支持的伪参数，`Fn::GetAtt` 目标为已声明资源及其合法输出属性；`Condition` 名与 `Conditions` 定义一致；用户指定的逻辑 ID、参数名与引用表达式逐字保留。
- 涉及 `ALIYUN::CloudSSO::Directory` 时补充核对：`DirectoryName` 按需填写，写入时满足上文的唯一性、长度与字符限制；`Fn::GetAtt` 取 `DirectoryId` 的目标为已声明的 Directory 资源；条件创建目录时，资源与依赖它的输出挂同一 `Condition`。
- 参数元数据核对：用户明确指定的 `AssociationProperty` / `AssociationPropertyMetadata` 已逐个参数写入 `Parameters` 下对应参数定义内，字段与值与题面逐字一致，未添加未要求的元数据，也未误放到资源 `Properties` 或其他层级。
- 以上均为离线校验项；云端执行结果不在本页验证范围内。

## 官方来源

- 官方 ROS 资源文档（离线核实摘要，URL 记录出处）：
  - ALIYUN::CloudSSO::Directory：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-directory
  - ALIYUN::CloudSSO::Group：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-group
  - ALIYUN::CloudSSO::User：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-user
- 通用 ROS 规则：共享 Wiki [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)、[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

类型、必填项、取值约束与输出属性以上述官方 ROS 资源文档为准；未覆盖字段与版本差异以官方线上 schema 为查询目标。
