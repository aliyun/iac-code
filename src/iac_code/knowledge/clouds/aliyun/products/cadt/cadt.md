# 云速搭 CADT（BPStudio）ROS 资源参考

本页 Wiki 地址：`knowledge://clouds/aliyun/products/cadt/cadt.md`。适用于为云速搭 CADT（BPStudio）生成或修改 ROS 原生模板（`ROSTemplateFormatVersion: "2015-09-01"`）并做离线静态校验的场景，覆盖 `ALIYUN::BPStudio::Application`（创建应用）与 `DATASOURCE::BPStudio::Template`（查询模板）。本页仅支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 导航与查找顺序

- 章节导航：资源关系与典型场景 → 属性与返回值 → 通用规则 → 易错差异 → 必要校验与工具重试指引 → 官方来源。
- `knowledge://` 是 Wiki 逻辑地址，不是文件系统路径。用文件工具读取时，改用 iac_code 源码树内 `src/iac_code/knowledge/` 下的真实路径（本页对应 `src/iac_code/knowledge/clouds/aliyun/products/cadt/cadt.md`）；把 `knowledge://` 直接拼进磁盘路径会得到 `Path not found`。
- 字段查找顺序：本页字段表 → 涉及未覆盖字段、嵌套结构或版本差异时，查询目标资源的官方 schema（ROS `GetResourceType`，输入完整资源类型名）或文末官方文档链接 → 仍无法确认时，在交付中明确说明未确认，不得凭字段名或 API/SDK 参数推断 ROS 层级与取值。
- 官方来源 URL 仅记录出处，离线环境无需联网访问。

## 资源关系与典型场景

- `ALIYUN::BPStudio::Application` 依据已有 CADT 模板创建应用：必填 `TemplateId` 指向一个已存在的 CADT 模板，是应用对模板标识的依赖；`TopoUrl`、`ImageUrl` 分别指向 OSS 中的拓扑文件与架构图片。
- `DATASOURCE::BPStudio::Template` 按 `TemplateId` 只读查询已有模板的详情，返回模板元数据（含 `TemplateId`、`TemplateName`、`ImageUrl`、`TopoUrl` 等），不创建云资源。
- 查询资源的输入 `Properties.TemplateId` 与输出属性 `TemplateId` 同名但含义不同：前者是必填查询条件，后者是查询结果，可用作应用的模板标识来源。

两种取值方式均有效，按用户要求选择，不要把某种场景选择推广为产品全局限制：

1. 调用方直接提供：应用的三个必填属性分别 `Ref` 已声明的 String 参数，无需引入数据源。
2. 先查询后创建：数据源查询模板，应用通过 `Fn::GetAtt` 引用数据源输出，建立对模板标识及其 OSS 文件的依赖。

### 示例：先查询模板再创建应用

示例仅含必填属性；`TemplateIdParam`、`TemplateQuery`、`App`、`AppId`、`AppTemplateId` 均为占位符，交付时以用户指定的名称逐字替换；参数值由调用方提供，不预设默认值。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "TemplateIdParam": { "Type": "String" }
  },
  "Resources": {
    "TemplateQuery": {
      "Type": "DATASOURCE::BPStudio::Template",
      "Properties": {
        "TemplateId": { "Ref": "TemplateIdParam" }
      }
    },
    "App": {
      "Type": "ALIYUN::BPStudio::Application",
      "Properties": {
        "TemplateId": { "Fn::GetAtt": ["TemplateQuery", "TemplateId"] },
        "ImageUrl": { "Fn::GetAtt": ["TemplateQuery", "ImageUrl"] },
        "TopoUrl": { "Fn::GetAtt": ["TemplateQuery", "TopoUrl"] }
      }
    }
  },
  "Outputs": {
    "AppId": { "Value": { "Fn::GetAtt": ["App", "ApplicationId"] } },
    "AppTemplateId": { "Value": { "Fn::GetAtt": ["App", "TemplateId"] } }
  }
}
```

依赖与输出要点：

- 应用对模板标识的依赖体现为 `{"Fn::GetAtt": ["TemplateQuery", "TemplateId"]}`；`ImageUrl`、`TopoUrl` 同样取自数据源的同名输出属性，即该模板在 OSS 中的图片与拓扑地址，无需硬编码。
- 可验证输出：应用 ID 用 `{"Fn::GetAtt": ["App", "ApplicationId"]}`；模板 ID 用 `{"Fn::GetAtt": ["App", "TemplateId"]}` 或数据源的 `TemplateId` 输出。被取属性必须出现在对应资源的输出属性列表中。
- 若用户要求属性直接 `Ref` 参数，则按用户表达式逐项写入，不套用本示例的数据源写法。
- 示例可通过离线结构校验（JSON 可解析、引用目标已声明、必填属性齐全）；云端校验需另行通过 ROS `ValidateTemplate` 执行。

## 属性与返回值

以下字段均为 `Resources.<逻辑ID>.Properties` 的直接属性，类型均为 String 标量；这两个资源没有嵌套配置对象或列表项。不得凭字段名或 API/SDK 参数推断 ROS 层级。

### 应用资源 ALIYUN::BPStudio::Application

| 属性 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `TemplateId` | String | 是 | 应用所依赖的 CADT 模板 ID |
| `ImageUrl` | String | 是 | 应用架构图片的 OSS 存储地址 |
| `TopoUrl` | String | 是 | 拓扑文件（Topo.json）的 OSS 地址 |
| `ApplicationName` | String | 否 | 应用（资源）名称；仅在用户要求命名时填写 |
| `ResourceGroupId` | String | 否 | 资源组 ID；仅在用户指定资源组时填写 |

`Fn::GetAtt` 可用输出属性：`ApplicationId`、`ApplicationName`、`ImageUrl`、`ResourceGroupId`、`TemplateId`。注意：本资源没有 `TopoUrl` 输出；需要回读拓扑地址时，从数据源的 `TopoUrl` 输出获取。

官方来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-bpstudio-application

### 模板数据源 DATASOURCE::BPStudio::Template

| 属性 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `TemplateId` | String | 是 | 要查询的 CADT 模板 ID |
| `RefreshOptions` | String | 否 | 栈更新时数据源的刷新策略，AllowedValues：`Always`、`Never`；`Never` 表示更新栈时不刷新数据源；仅在需要显式控制刷新行为时设置 |

`RefreshOptions` 的默认值与 `Always` 的完整语义未在离线官方材料中给出；需要依赖默认行为时，先查询官方 schema 或下方文档确认，不得臆断取值。

`Fn::GetAtt` 可用输出属性：`CreateTime`、`Description`、`ImageUrl`、`ResourceGroupId`、`TemplateId`、`TemplateName`、`TopoUrl`。

官方来源：https://help.aliyun.com/zh/ros/developer-reference/datasource-bpstudio-template

## 通用规则

- 用户明确指定的资源逻辑 ID、参数名、输出名与属性引用必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用本页示例名称替代。禁止固化具体场景 ID，不等于可以忽略当前用户的命名要求；本页示例名称均为占位符，不构成命名建议。
- `Ref` 的合法目标：已声明资源、已声明参数或支持的 ROS 伪参数（伪参数清单以 ROS 官方文档为准）。
- `Fn::GetAtt` 只能获取已声明资源的合法输出属性：第一个元素为资源逻辑 ID，第二个元素必须在该资源的输出属性列表内；不得把参数或伪参数作为被取属性的资源。两个运算符的合法目标集合不同，不得合并为同一组或混用。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选属性或默认值。可选能力可以介绍，但仅在用户要求或启用条件满足时写入：`ApplicationName`（需要自定义应用名称时）、`ResourceGroupId`（需要归入指定资源组时）、`RefreshOptions`（需要控制栈更新时的数据源刷新行为时）。
- 用户以文字指定的资源模式、版本或规格应落实到对应 ROS 属性并显式写入，即使取值等于服务默认值。
- 需要环境或分支切换时，可用 String 参数加 `AllowedValues`、`Conditions` 中 `Fn::Equals`（第一操作数 `Ref` 该参数，第二操作数为对应取值）以及资源/输出上的 `Condition` 绑定实现；条件名、参数名与取值以用户指定为准。输出引用带条件的资源时，应给输出绑定相同条件，避免条件不成立时引用未创建的资源。此为通用模板指导，不是产品级限制。
- 每个资源显式给出 `Properties`。遇到新的嵌套字段，先查官方 schema，再写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项。
- 修改既有模板时，保留用户指定的命名与未授权改动的部分；本页资源约束只适用于涉及的资源类型，不得据此删除既有非目标资源。
- 任务必需但本页未覆盖的字段（含默认值、枚举完整语义、版本差异），先通过 ROS `GetResourceType` 或官方文档页查询目标 schema；无法确认时在交付说明中注明，不得编造取值或能力。

## 易错差异

- 两个资源都有 `TemplateId` 属性与输出，但含义不同：数据源的 `TemplateId` 输入是查询条件，应用的 `TemplateId` 是创建依赖；引用时必须写清目标资源逻辑 ID。
- 两个资源的 `Fn::GetAtt` 输出列表不可互换：应用没有 `TopoUrl`、`TemplateName`、`CreateTime`、`Description` 输出；数据源没有 `ApplicationId`、`ApplicationName` 输出。
- `ImageUrl`/`TopoUrl` 是 OSS 地址字符串；本页不验证 OSS 对象存在性与访问权限，模板中不得虚构地址取值。
- 必填属性缺失不满足 schema 约束：应用缺 `ImageUrl`、`TemplateId`、`TopoUrl` 任一项，或数据源缺 `TemplateId`，均不合规。
- 把参数或伪参数当作 `Fn::GetAtt` 的目标资源；给可选属性主动补默认值；把 `RefreshOptions` 写成 `Always`/`Never` 之外的值；用本页示例占位符名替代用户指定的逻辑 ID。

## 必要校验与工具重试指引

离线校验清单（交付前读回模板文件）：

- 模板为合法 JSON，含 `ROSTemplateFormatVersion: "2015-09-01"`。
- 仅声明用户要求的资源、参数与输出；资源类型拼写正确。
- 必填属性齐全、类型正确（本页字段均为 String）；枚举取值在允许范围内；使用的 `Condition` 已在 `Conditions` 中声明。
- `Ref` 目标均已声明；`Fn::GetAtt` 的资源与属性名在对应输出列表内；引用表达式逐项符合用户要求。
- 用户指定的逻辑 ID、参数名、输出名与模板逐字一致。
- 校验通过不代表部署、库存或权限已验证。云端校验在环境提供 ROS API 工具时用 `ValidateTemplate` 执行；离线环境只能完成本地结构校验，不得宣称已通过云端校验。

工具重试指引：

- ROS `GetResourceType` 元数据返回 `temporarily unavailable` 类临时错误时：短暂等待后对同一调用重试一次；仍失败则报告临时失败并改用本页离线字段，不得把该 API 判定为不支持，也不要循环重试。
- 文档搜索出现 DNS 解析失败（如 `Errno -3 Temporary failure in name resolution`）说明当前环境无法联网：停止重复尝试网络类工具，直接使用本页与随附离线资料；来源 URL 无需实际访问。
- 读取知识页出现 `Path not found` 且路径含 `knowledge:` 时，是误把 Wiki 地址当磁盘路径；改用 `src/iac_code/knowledge/` 下的真实路径重试一次。

## 官方来源

- ALIYUN::BPStudio::Application：https://help.aliyun.com/zh/ros/developer-reference/aliyun-bpstudio-application
- DATASOURCE::BPStudio::Template：https://help.aliyun.com/zh/ros/developer-reference/datasource-bpstudio-template
- 字段摘要另经 ROS 资源目录与 `GetResourceType` 属性摘要核对；来源 URL 仅记录出处，离线使用时不需要联网抓取。
