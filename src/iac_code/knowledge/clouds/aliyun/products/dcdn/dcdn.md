# 全站加速 DCDN

本页位于 `knowledge://clouds/aliyun/products/dcdn/dcdn.md`，覆盖在阿里云 ROS 原生模板（`ROSTemplateFormatVersion: 2015-09-01`）中声明全站加速 DCDN 加速域名的可复用知识，核心资源为 `ALIYUN::DCDN::Domain`，适用于“在 ROS 模板中声明一个 DCDN 加速域名并引用其输出”的典型场景。属性约束与输出属性已逐条对照官方资源文档的离线核对摘要（见文末「来源」）；摘要未覆盖的字段使用前须查询官方 schema，不得凭字段名或 DCDN OpenAPI/SDK 参数推断 ROS 层级。本页只支撑模板生成与离线校验，不代表库存、权限、部署或运行时健康已验证。

## 导航与查询顺序

- 属性速查与条件约束：见「属性（Properties）」与「约束与条件规则」。
- 输出获取与引用表达式：见「返回值与引用规则」。
- 环境切换、按需创建：见「条件创建模式」。
- 交付校验与临时失败重试：见「易错点与必要校验」。
- ROS 模板通用结构、资源引用、条件部署与内建函数：[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 参数规范（AssociationProperty、Label、NoEcho 等）：[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 建议查询顺序：本页与离线官方摘要 → ROS `GetResourceType`（`ResourceType=ALIYUN::DCDN::Domain`）或官方资源文档 → 文档搜索补充。

## 资源关系与典型场景

- `ALIYUN::DCDN::Domain`：添加一个全站加速 DCDN 加速域名，为域名提供动静态内容加速；将加速域名（`DomainName`）与源站列表（`Sources`）绑定，域名与回源配置由调用方提供。
- 典型场景：声明一个加速域名，将域名与源站信息参数化，并在 `Outputs` 中通过 `Fn::GetAtt` 引用其输出属性（如 `Arn`）。
- 必填输入仅 `DomainName` 与 `Sources`；官方属性摘要未列出必须同时声明的其他 ROS 资源，源站由 `Sources` 自身描述。

## 属性（Properties）

以下均为 `ALIYUN::DCDN::Domain` 的 `Properties` 下一级属性：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `DomainName` | string | 必填 | 加速域名。支持以 `.` 开头的泛域名，官方示例：`.a.com`。 |
| `Sources` | list | 必填 | 源站 URL 列表（回源配置），最多 20 项（`Length.Max = 20`）。列表项嵌套结构未被离线摘要覆盖，见下方约束。 |
| `CheckUrl` | string | 可选 | 健康检查 URL。 |
| `ResourceGroupId` | string | 可选 | 资源组 ID；留空时系统自动填入默认资源组 ID。 |
| `Scope` | string | 可选 | 加速区域。枚举：`domestic`、`overseas`、`global`；默认 `domestic`。官方文档对该设置附有适用账号限制（离线摘要文本不完整），启用非默认值前须核对官方文档。 |
| `Tags` | list | 可选 | 标签列表，创建时最多 20 个（`Length.Max = 20`）；每项含 `Key` 与 `Value` 两个属性，其中 `Key` 必填；`Value` 的约束在离线摘要中不完整，以官方文档为准。 |
| `TopLevelDomain` | string | 可选 | 顶级域名，仅白名单用户可配置。 |

### 约束与条件规则

- `DomainName` 与 `Sources` 均为必填，须显式提供，可用 `Ref` 引用调用方参数。
- `Sources` 列表项数量上限 20。离线摘要未给出列表项的嵌套字段 schema；填写嵌套项前必须查询官方 schema（`GetResourceType` 或官方资源文档），无法确认时在交付说明中明确标注，不得用 API/SDK 的回源参数拼凑 ROS 层级。
- `Sources` 可整体通过 `Type: Json` 的参数以 `{"Ref": "<Json 参数名>"}` 传入，内容由调用方提供，必须是符合官方 schema 的合法 JSON 数组；敏感回源配置可配合参数 `NoEcho: true`。
- `Tags` 的完整属性路径为 `Properties.Tags[*].Key` 与 `Properties.Tags[*].Value`，注意区分列表项与资源一级属性。
- `TopLevelDomain` 仅白名单用户可用，普通账号不要写入。

## 返回值与引用规则

可用输出属性（通过 `Fn::GetAtt` 从已声明资源获取）：

| 输出属性 | 含义 |
| --- | --- |
| `Arn` | 加速域名的资源 ARN。 |
| `Cname` | DCDN 为加速域名分配的 CNAME 地址。 |
| `DomainName` | 加速域名。 |

写法：`{"Fn::GetAtt": ["<资源逻辑 ID>", "<输出属性>"]}`。第一个元素只能是已声明资源的逻辑 ID，第二个元素必须是上述合法属性之一。

引用规则（两个运算符的合法目标集合不同，不得合并为同一组目标使用）：

- `Ref`：可以引用已声明资源、已声明参数或支持的 ROS 伪参数（如 `ALIYUN::StackId`）。
- `Fn::GetAtt`：只能获取已声明资源的合法属性（本资源仅 `Arn`、`Cname`、`DomainName`），不能把参数或伪参数作为被取属性的资源。
- 用户明确指定引用表达式或输出属性时，逐项按用户指定执行，即使知识库示例使用另一种同样有效的写法。

## 命名与保留规则（通用）

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的参数名、输出名及引用表达式同样逐字保留。
- 修改既有模板时只调整用户授权的部分；本页的资源类型约束仅适用于本次涉及的资源，不得据此删除或改名其他既有非目标资源。

## 模板填写约束

- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（例如未要求时不显式写入 `Scope: domestic` 或 `ResourceGroupId`）。
- 用户以文字明确指定的资源模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入。
- 常用可选能力按需启用并核对适用条件：健康检查（`CheckUrl`）、标签（`Tags`）、资源组（`ResourceGroupId`）、加速范围（`Scope`，注意账号限制）、顶级域名（`TopLevelDomain`，仅白名单用户）。
- 参数由调用方提供时不设置默认值；敏感输入（如源站信息）可按需使用 `NoEcho: true` 避免回显。
- 任务必需但未确认的字段应查询目标官方 schema；无法确认时在交付中说明，不虚构取值。

## 条件创建模式

需要环境切换或按需创建时的通用组合：

- 用一个 String 参数携带 `AllowedValues` 枚举环境值，参数值由调用方提供。
- 每个环境定义一个条件：`Fn::Equals` 的第一个操作数 `Ref` 该参数，第二个操作数为对应环境字面量。
- 资源上设置 `"Condition": "<条件名>"`；引用该资源属性的输出也应设置相同 `Condition`，避免条件不成立时引用不存在的资源。
- 条件部署与内建函数的通用用法见导航中的 ROS 模板最佳实践页。

## 最短局部示例（占位符）

以下为结构示意，不是完整模板；`<...>` 占位符必须替换为用户指定的实际名称并逐字保留。

```json
{
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "ALIYUN::DCDN::Domain",
      "Properties": {
        "DomainName": { "Ref": "<域名参数名>" },
        "Sources": { "Ref": "<源站Json参数名>" }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Value": { "Fn::GetAtt": ["<资源逻辑ID>", "Arn"] }
    }
  }
}
```

`DomainName` 对应参数类型为 `String`；`Sources` 为 list，整体经 Json 参数以 `Ref` 传入（见上方约束）。

## 易错点与必要校验

- `Sources` 超过 20 项，或 Json 参数内容不是合法数组，违反类型与 `Length.Max = 20` 约束。
- 泛域名按官方确认格式以 `.` 开头（官方示例 `.a.com`）；其他写法未经核实，使用前查询官方文档。
- `Scope` 与 `TopLevelDomain` 存在账号/白名单限制，启用前确认账号适用。
- 离线校验：模板必须是合法 JSON，包含 `ROSTemplateFormatVersion: "2015-09-01"`，每个资源显式给出 `Properties`；逐项核对必填属性 `DomainName`、`Sources` 齐备、`Ref` / `Fn::GetAtt` 目标存在且合法、输出属性在已确认列表内。
- 在线校验（可用时）：用 ROS `ValidateTemplate` 校验模板，用 `GetResourceType` 核对资源属性与输出属性。
- 校验通过仅证明模板结构与离线合法性，不代表云端部署、库存、权限或运行时健康已验证。
- 临时失败重试：`GetResourceType` 返回“临时不可用”或文档搜索遇到 DNS 解析失败等临时网络错误时，短暂等待后对同一调用重试一次；仍失败则按临时故障如实报告，回退到本页已核实内容并标注未确认字段，不得把临时失败当作 API 不受支持，也不得宣称校验已通过。

## 来源

- 官方资源文档（离线提供，无需网络访问）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain
- 本页字段、约束与输出属性逐条对照上述官方文档的离线摘要（ROS 资源目录与 `GetResourceType` 属性摘要）核对。
- 已知缺口：`Sources` 列表项嵌套 schema、`Tags` 的 `Value` 约束、`Scope` 适用账号的完整说明；涉及这些字段或版本差异时，以官方文档或 `GetResourceType` 实时核对为准。