# 访问控制 RAM（ROS 资源参考）

本页地址：`knowledge://clouds/aliyun/products/ram/ram.md`。覆盖 ROS 资源 `ALIYUN::RAM::Role`（创建 RAM 角色）与 `DATASOURCE::RAM::Role`（查询已存在的 RAM 角色）。典型场景：创建供可信服务扮演的 RAM 角色，再通过数据源查询该角色信息，并经输出暴露 `RoleName`、`RoleId`、`Arn` 等属性。属性名、类型、必填性、取值约束与输出均以文末官方资源定义为准；本页约束仅适用于这两个资源类型，不影响模板中的其他资源，也不据此删除既有非目标资源。本页仅支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 导航

- 查询顺序与工具选择
- 资源关系与典型场景
- ALIYUN::RAM::Role 字段与约束
- DATASOURCE::RAM::Role 字段与约束
- 通用模板规则
- 易错差异
- 必要校验
- 官方来源

相关页面（生成模板前按技能要求阅读）：

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：模板结构、条件部署、资源引用与常用函数。
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数化要求、`AssociationProperty` 高频表、`Label`、`NoEcho` 与 `ParameterGroups`。

## 查询顺序与工具选择

1. 先查本页字段表（官方离线知识已并入本页），获取已核实的字段、必填性与输出属性。
2. 本页未覆盖、存疑的字段、嵌套结构或版本差异：先确认当前工具列表确实提供相应工具，再用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<完整资源类型名>"})` 核对目标资源官方 schema；用法、示例与 `AssociationProperty` 取值可用 `aliyun_doc_search`（ROS 传 `category_id=28850`）检索官方文档。不得调用工具列表中不存在的工具，也不得凭字段名或 API/SDK 参数名推断 ROS 属性层级。
3. 工具瞬时失败（如 API 元数据暂不可用、DNS 解析失败）：短暂等待后对同一调用至多重试一次；仍失败则如实报告临时故障，改用已核实的离线知识继续，不反复尝试网络调用。不得据此认定 API 不受支持或字段不存在，也不得凭记忆补写字段；离线环境下直接依据本页与相关页面完成模板生成和离线校验。
4. 任务必需但无法确认的字段：在交付中明确说明未确认，并指出应查询的官方 schema，不引入未经验证的取值。

## 资源关系与典型场景

- `ALIYUN::RAM::Role` 创建供可信实体（云账号、云服务等）扮演的角色；信任策略由必填属性 `AssumeRolePolicyDocument` 指定，创建时必须同时提供 `RoleName` 与 `AssumeRolePolicyDocument`（均为必填）。
- `DATASOURCE::RAM::Role` 为只读查询，不创建、不修改角色；查询依赖目标角色已存在（同栈先创建或账号中已有），查询不存在的角色会失败。两者通过角色名称关联：数据源的 `Properties.RoleName` 指向目标角色的名称；查询指定角色时应显式提供 `RoleName`。
- 依赖方向：角色由同一模板创建时，数据源必须依赖角色资源——将数据源的 `Properties.RoleName` 设为 `{"Fn::GetAtt": ["<角色逻辑ID>", "RoleName"]}` 形成隐式依赖，或用 `DependsOn` 显式声明依赖，确保先创建后查询；角色在栈外已存在时，按名称直接查询即可。
- `AssumeRolePolicyDocument` 类型为 map（JSON 对象）而非字符串：可直接内联，或经 `Ref` 引用 Type 为 `Json` 的参数传入，参数可设 `NoEcho: true` 脱敏；策略内容由调用方提供。信任策略内部语句结构（可信实体写法等）未在离线来源中展开，填写前按 RAM 官方信任策略语法核对。

最短局部示例（尖括号均为占位符，非完整模板；逻辑 ID 以用户指定为准）：

```json
{
  "Resources": {
    "<角色逻辑ID>": {
      "Type": "ALIYUN::RAM::Role",
      "Properties": {
        "RoleName": {"Ref": "<角色名参数>"},
        "AssumeRolePolicyDocument": {"Ref": "<信任策略Json参数>"}
      }
    },
    "<数据源逻辑ID>": {
      "Type": "DATASOURCE::RAM::Role",
      "Properties": {
        "RoleName": {"Fn::GetAtt": ["<角色逻辑ID>", "RoleName"]}
      }
    }
  },
  "Outputs": {
    "<输出名>": {"Value": {"Fn::GetAtt": ["<数据源逻辑ID>", "RoleId"]}}
  }
}
```

## ALIYUN::RAM::Role 字段与约束

属性均位于 `Resources.<逻辑ID>.Properties` 下，完整路径为 `Properties.<属性名>`：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| AssumeRolePolicyDocument | map | 是 | 信任策略，指定允许扮演该角色的一个或多个可信实体（如云账号、云服务）；JSON 对象结构，可内联或经 `Ref` 引用 Json 类型参数传入 |
| RoleName | string | 是 | 角色名称，最长 64 字符；另受自定义约束 `ram.role.name` 校验，具体命名规则以官方 schema 为准 |
| DeletionForce | boolean | 否 | 删除角色时是否强制解绑已附加的策略；默认 `false` |
| Description | string | 否 | 备注信息，最长 1024 字符 |
| IgnoreExisting | boolean | 否 | 是否忽略已存在的角色；为 `false` 时 ROS 执行同名唯一性检查，已存在同名角色则报错；默认值未在离线来源中给出，依赖默认行为前核对官方 schema |
| MaxSessionDuration | integer | 否 | 最大会话时长，取值 3600–43200，单位秒，默认 3600 |
| Policies | list | 否 | 内联权限策略，描述允许对哪些资源执行哪些操作；列表项嵌套结构未在离线来源中给出，使用前查询官方 schema |
| PolicyAttachments | map | 否 | 按名称附加系统策略与自定义策略；内部键结构未在离线来源中给出，使用前查询官方 schema |
| Tags | list | 否 | 当前 ROS `GetResourceType` 已返回此字段，若用于其他环境须核对目标 schema。创建时最多 20 个标签；列表项含 `Key`（必填）与 `Value` 两个属性，完整路径 `Properties.Tags[].Key`、`Properties.Tags[].Value` |

输出属性（`Fn::GetAtt` 可取）：`Arn`、`RoleId`、`RoleName`。

## DATASOURCE::RAM::Role 字段与约束

属性均位于 `Resources.<逻辑ID>.Properties` 下；离线官方摘要中无必填属性：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| RoleName | string | 否 | 要查询的 RAM 角色名称；官方描述：未指定时使用当前 RAM 角色。查询指定角色必须显式提供，且依赖该角色已存在 |
| RefreshOptions | string | 否 | 栈更新时数据源的刷新策略，枚举 `Always` / `Never`；`Never` 表示栈更新时从不刷新数据源资源；`Always` 的具体行为与默认值未在离线来源中展开，需要时核对官方 schema |

输出属性（`Fn::GetAtt` 可取）：`Arn`、`CreateDate`、`Description`、`MaxSessionDuration`、`RoleId`、`RoleName`、`UpdateDate`。

## 通用模板规则

- 逻辑 ID 保留：用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页示例中的占位符不代表命名要求。
- `Ref` 的合法目标：已声明的资源、已声明的参数，或支持的 ROS 伪参数。`ALIYUN::RAM::Role` 的 Ref 返回值未在离线来源中给出，需要时核对官方 schema。
- `Fn::GetAtt` 的合法目标：仅限已声明资源的合法输出属性（即上文对应资源的官方输出属性列表）；参数与伪参数不能作为被取属性的资源。两条规则分别适用，不得合并或混用。
- 属性填充边界：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选属性或其默认值（如 `DeletionForce`、`MaxSessionDuration`、`Tags`、`RefreshOptions`）。常用可选能力可按需介绍并说明启用条件，仅在用户要求或场景明确需要时写入。
- 参数元信息：角色名、信任策略等参数的编写遵循 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)（敏感参数 `NoEcho: true`、`Label`、`AssociationProperty`、`ParameterGroups`）。离线高频表未给出 RAM 专用 `AssociationProperty` 取值，通用类型取值也未经离线来源核实；网络工具可用时按该页指引检索官方文档核实，不可用或无法确认时不得臆造任何未经核实的取值（包括通用类型取值），应省略无法确认的 `AssociationProperty` 并在交付中说明应查询的官方 schema。
- 条件模式：可在 `Conditions` 中用 `Fn::Equals` 等函数定义条件，例如 `{"Fn::Equals": [{"Ref": "<参数名>"}, "<取值>"]}`；资源与输出可通过 `Condition` 挂接同一条件联动启停，条件为假时不创建该资源、不输出该值。字符串参数可用 `AllowedValues` 限定取值范围。条件取值与命名由用户任务决定，不构成产品全局限制。
- 嵌套层级：区分资源 `Properties`、其中的配置对象与列表项；常用嵌套字段写明所属资源与完整属性路径，不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 未覆盖字段：本页未列出的属性、嵌套键或版本差异，编写前查询目标资源的官方 schema（ROS `GetResourceType` 或官方资源文档）确认；无法确认时在交付中说明，不得臆造。

## 易错差异

- 同名属性必填性不同：`RoleName` 在 `ALIYUN::RAM::Role` 中必填（最长 64 字符），在 `DATASOURCE::RAM::Role` 中可选（未指定时使用当前 RAM 角色），不可互相套用。
- 信任策略与权限策略用途不同：`AssumeRolePolicyDocument` 决定谁能扮演角色，`Policies` / `PolicyAttachments` 决定角色能做什么，不可互相替代；`Policies` 为 list（策略内容），`PolicyAttachments` 为 map（按名称附加），类型与用途均不同。
- 存在性方向相反：创建时 `IgnoreExisting` 为 `false` 会因同名角色已存在而报错；数据源查询则要求角色已存在。同栈新建角色必须建立隐式或显式依赖，否则查询可能先于创建执行。
- 输出集合不同：数据源比角色资源多 `CreateDate`、`Description`、`MaxSessionDuration`、`UpdateDate`；`Fn::GetAtt` 属性名必须属于对应资源类型的官方输出列表，跨资源套用会失败。

## 必要校验

- 模板为合法 JSON 且可解析，`ROSTemplateFormatVersion` 为 `"2015-09-01"`；生成后执行离线解析与约束检查。
- `ALIYUN::RAM::Role` 的 `Properties` 含 `RoleName` 与 `AssumeRolePolicyDocument`；数据源查询指定角色时显式提供 `RoleName`。
- 字面量约束：`RoleName` 不超过 64 字符；`Description` 不超过 1024 字符；如写 `MaxSessionDuration`，取值在 3600–43200；如写 `Tags`，不超过 20 项且每项含 `Key`；`RefreshOptions` 取值在 `Always` / `Never` 内。
- `Ref` / `Fn::GetAtt` 目标均已声明且合法，逻辑 ID 与用户指定逐字一致；`Fn::GetAtt` 属性名属于目标资源官方输出列表。
- 同栈查询新建角色时，数据源对角色资源存在隐式或显式依赖；资源与输出挂接的 `Condition` 均已在 `Conditions` 中定义。
- 参数元信息遵循参数规范页：敏感参数（如信任策略）设 `NoEcho: true`，参数配 `Label` 并归入 `ParameterGroups`；`AssociationProperty` 仅写入已核实取值，无法确认的已省略并如实说明查询目标，未臆造。
- 属性名、必填性、取值范围与输出逐项对照官方资源定义。离线校验通过不等于部署成功，不宣称库存、权限、部署或运行时状态已验证。

## 官方来源

- ALIYUN::RAM::Role：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role#concept-48369-zh
- DATASOURCE::RAM::Role：https://help.aliyun.com/zh/ros/developer-reference/datasource-ram-role

本页字段摘要依据上述官方资源定义（ROS 资源目录与 `GetResourceType` 属性摘要）核对；URL 仅记录出处，离线编写时不需访问网络。
