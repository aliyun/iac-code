# 智能媒体服务（ICE）ROS 资源参考

本页地址：`knowledge://clouds/aliyun/products/ice/ice.md`。适用于编写与离线校验涉及智能媒体服务（ICE）资源的阿里云 ROS 原生模板，当前覆盖 `ALIYUN::ICE::Category`（媒资分类）与 `ALIYUN::ICE::MediaInfo`（媒资注册）的用途、必填与可选属性、资源依赖及返回输出。本页约束仅适用于这两个资源类型，模板中其他产品资源不受影响，不得据本页删除既有非目标资源；ICE 其他资源类型使用前应查询官方 ROS 资源目录。字段、枚举、长度约束与返回属性依据官方 ROS 资源文档的离线摘要核实，来源 URL 仅记录出处，无需联网抓取。本页未覆盖的字段、版本差异或摘要描述截断处，应查询目标官方 schema（官方资源文档或 ROS `GetResourceType` 元数据）确认，无法确认时在交付中明确说明，不得写入未经证实的取值。本页结论仅支撑模板生成与离线校验，不代表已验证云端执行、权限、库存或部署结果。

## 导航

- ROS 模板通用写法（条件部署、资源引用、Outputs 约定、常用函数）：[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 本页顺序：资源导航 → 资源关系与依赖 → 分类资源说明 → 媒资资源说明 → 通用引用与命名规则 → 典型场景 → 离线校验清单 → 查询顺序与重试 → 官方来源

## 资源导航

| 资源类型 | 用途 | 必填属性 | 可用输出属性（Fn::GetAtt） |
| --- | --- | --- | --- |
| `ALIYUN::ICE::Category` | 创建媒资分类，支持通过 ParentId 组织层级分类 | `CateName` | `CateId`、`Level`、`ParentId` |
| `ALIYUN::ICE::MediaInfo` | 以其他服务中媒资文件的 URL 注册媒资，URL 与 IMS 中的媒资 ID 关联 | `InputURL` | `MediaId` |

## 资源关系与依赖

- 分类层级：`ALIYUN::ICE::Category` 的 `Properties.ParentId`（integer，可选）填写父分类 ID，父分类必须已存在；可引用同模板中另一个已声明分类资源的 `CateId` 输出，如 `{"Fn::GetAtt": ["<父分类逻辑ID>", "CateId"]}`，也可引用已有分类 ID。
- 媒资挂分类：`ALIYUN::ICE::MediaInfo` 的 `Properties.CateId`（integer，可选）引用分类资源的 `CateId` 输出，如 `{"Fn::GetAtt": ["<分类逻辑ID>", "CateId"]}`；该引用同时建立隐式创建顺序依赖（先创建分类、再注册媒资），通常无需再写 `DependsOn`。
- 仅当隐式引用无法表达顺序关系时才显式声明 `DependsOn`（与 ROS 模板最佳实践页一致）。
- 媒资本体存放在其他服务中，`ALIYUN::ICE::MediaInfo` 只负责注册，不创建媒资文件本身；`Properties.InputURL` 通常由参数或上游资源输出传入。源媒资的存在性与 URL 可达性不属于 ROS 模板离线校验范围。
- 跨资源引用返回属性时，目标资源必须已在同一模板中声明，且所取属性必须位于该资源的官方返回属性列表内。

## ALIYUN::ICE::Category（媒资分类）资源说明

用途：创建媒资分类。以下属性均位于资源的 `Properties` 内；返回属性通过 `Fn::GetAtt` 获取，不是 `Properties` 字段。

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `CateName` | string | 是 | 分类名称；最长 64 字节，必须使用 UTF-8 编码（字节数不等于字符数） |
| `ParentId` | integer | 否 | 父分类 ID，须指向已存在的分类，用于构建层级分类 |
| `Type` | string | 否 | 分类类型；AllowedValues：`default`、`material`；`default`（默认值）对应音频、视频与图片文件，`material` 对应短视频素材 |

返回属性（可用于 `Fn::GetAtt`）：仅 `CateId`、`Level`、`ParentId`；`CateName`、`Type` 等输入属性不可作为 GetAtt 目标。`Level` 等输出的取值细节离线摘要未展开，使用前核对官方文档。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ice-category

## ALIYUN::ICE::MediaInfo（媒资注册）资源说明

用途：将其他服务中的媒资注册到智能媒体服务（IMS）。以下属性均位于资源的 `Properties` 内；返回属性通过 `Fn::GetAtt` 获取，不是 `Properties` 字段。

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `InputURL` | string | 是 | 其他服务中媒资的 URL，注册后与 IMS 媒资 ID 关联；官方说明该 URL 不可修改（完整条件原文在摘要中截断，以官方文档为准） |
| `BusinessType` | string | 否 | 业务类型；AllowedValues：`subtitles`、`watermark`、`opening`、`ending`、`general`；摘要未标注默认值，勿自行假定 |
| `CateId` | integer | 否 | 所属分类 ID；可引用 `ALIYUN::ICE::Category` 的 `CateId` 输出 |
| `CoverURL` | string | 否 | 缩略图 URL；最长 128 字节（Length Max 128），UTF-8 编码 |
| `Description` | string | 否 | 媒资描述；最长 1024 字节（Length Max 1024），UTF-8 编码 |
| `MediaTags` | list | 否 | 标签列表；最多 16 项（Length Max 16），单个标签最长 32 字节；官方描述中「多个标签以逗号（,）分隔」的字样属 API 层表述，不构成把该属性写成单个字符串的依据，ROS 中按 list 填写 |
| `MediaType` | string | 否 | 媒资类型；AllowedValues：`image`、`video`、`audio`、`text`；官方建议按业务需要指定 |
| `Overwrite` | boolean | 否 | 是否覆盖已用相同 URL 注册的媒资；默认值 `false`；`true` 分支的完整语义在摘要中截断，启用前核对官方文档 |
| `ReferenceId` | string | 否 | 自定义 ID；6–64 个字符（Length Min 6、Max 64，按字符计）；仅限字母、数字、连字符（-）与下划线（_）；附加要求原文截断，以官方文档为准 |
| `RegisterConfig` | string | 否 | 注册配置（string 类型，不是嵌套对象）；默认为媒资生成雪碧图（sprite），将内部配置键 `NeedSprite` 设为 `false` 可关闭自动生成；`NeedSprite` 是 `Properties.RegisterConfig` 内容里的键，不是独立顶层 ROS 属性；完整内部结构在摘要中截断，以官方文档为准 |
| `SmartTagTemplateId` | string | 否 | 智能标签模板 ID；AllowedValues：`S00000101-300080`（支持自然语言处理 NLP 的系统模板）、`S00000103-000001`、`S00000103-000002`；各模板能力描述在摘要中截断，选择前核对官方文档 |
| `Title` | string | 否 | 标题；最长 128 字节（Length Max 128）；不指定时按日期自动生成默认标题 |
| `UserData` | map | 否 | 用户数据，可指定自定义回调 URL；最长 1024 字节，UTF-8 编码；具体键名以官方文档为准 |
| `WorkflowId` | string | 否 | 工作流 ID |

返回属性（可用于 `Fn::GetAtt`）：仅 `MediaId`；`InputURL`、`Title` 等输入属性不可作为 GetAtt 目标，不要引用官方文档未列出的输出属性。

层级与易错差异：

- `Properties.MediaTags` 是列表（列表项为标签字符串），`Properties.UserData` 是 map，`Properties.RegisterConfig` 是 string；不得因配置项名称或 API/SDK 参数形态，把 ROS 属性层级推断为嵌套对象或逗号分隔字符串。
- ICE 底层注册 API/SDK 的入参集合与 ROS 资源属性集合不一致，不得凭 API 参数名推断 ROS `Properties` 或输出属性。本文未列出或摘要截断的字段，先查询 ROS `GetResourceType` 元数据或官方资源文档；仍无法确认则在交付说明中注明，不写入未经证实的取值。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ice-mediainfo

## 通用引用与命名规则

- 逻辑 ID 保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页示例一律使用占位符，实际编写时以用户指定或任务要求的 ID 为准。
- `Ref` 的合法目标：模板中已声明的资源、已声明的参数，或 ROS 支持的伪参数。
- `Fn::GetAtt` 的合法目标：仅限已声明资源的文档所列返回属性；参数和伪参数不能作为被取属性的资源。两个运算符的合法目标集合不同，分别适用，不得合并为同一组规则。
- `Fn::GetAtt` 的属性名必须在该资源官方返回属性范围内：`ALIYUN::ICE::Category` 为 `CateId`、`Level`、`ParentId`；`ALIYUN::ICE::MediaInfo` 为 `MediaId`。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如 `Type=default`、`Overwrite=false` 无需显式写入，除非用户明确要求）；本页介绍的可选能力仅在用户需要时启用（如 `Type: material` 仅在需要短视频素材分类时启用），启用前满足其约束并核对截断说明。
- 用户以文字明确指定的引用表达式、资源模式、版本、规格或属性值，逐项落实到对应 ROS 属性；即使指定值等于服务默认值也显式写入，不得用本页示例的另一种有效写法替代用户约束。
- 参数的 `AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，仅按用户指定的字段和值填写。
- 条件部署：在 `Conditions` 中用 `Fn::Equals` 等函数比较参数值与目标值；资源和输出通过 `Condition` 字段关联条件名，写法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- Outputs 遵循 ROS 模板最佳实践页约定：每个输出定义 `Label`。

## 典型场景：创建媒资分类并通过 Outputs 引用返回属性

场景：在 ROS 模板中创建一个媒资分类，并在 `Outputs` 中引用该资源文档所列的返回属性 `CateId`。可验证约束：模板通过 ROS 模板校验（必填属性齐全、引用与依赖写法符合文档）。

最短示例（尖括号为占位符，须替换为调用方指定的实际名称；`CateName` 也可直接填字符串）：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "<CateNameParam>": { "Type": "String" }
  },
  "Resources": {
    "<CategoryLogicalId>": {
      "Type": "ALIYUN::ICE::Category",
      "Properties": {
        "CateName": { "Ref": "<CateNameParam>" }
      }
    }
  },
  "Outputs": {
    "<OutputName>": {
      "Label": "<输出标签>",
      "Value": { "Fn::GetAtt": ["<CategoryLogicalId>", "CateId"] }
    }
  }
}
```

注册媒资并挂到该分类时，媒资资源的局部片段（置于 `Resources` 下）：

```json
{
  "<MediaInfoLogicalId>": {
    "Type": "ALIYUN::ICE::MediaInfo",
    "Properties": {
      "InputURL": { "Ref": "<InputURLParam>" },
      "CateId": { "Fn::GetAtt": ["<CategoryLogicalId>", "CateId"] }
    }
  }
}
```

对应媒资 ID 的输出值为 `{"Fn::GetAtt": ["<MediaInfoLogicalId>", "MediaId"]}`；分类与媒资的创建顺序由上述引用隐式表达。

要点：

- `<CateNameParam>`、`<InputURLParam>` 须在模板 `Parameters` 中声明为 String 参数，取值由调用方提供。
- 示例只写必填属性 `CateName`、`InputURL`；可选属性仅在用户要求或条件必填时补充。
- 分类输出只能取 `CateId`、`Level`、`ParentId`，媒资输出只能取 `MediaId`；取 `CateName` 等输入属性不合法。
- 示例仅证明结构与离线校验（合法 JSON、`Ref` 指向已声明参数、`Fn::GetAtt` 指向已声明资源且属性在官方输出列表内），不代表云端部署或执行结果。

## 离线校验清单

- 模板为合法 JSON，含 `ROSTemplateFormatVersion`（如 `"2015-09-01"`）等必要结构。
- 必填属性齐全：`ALIYUN::ICE::Category` 的 `CateName`、`ALIYUN::ICE::MediaInfo` 的 `InputURL`。
- 逐项核对枚举值（AllowedValues）、长度上限与字符集约束：除 `ReferenceId` 按字符计外，其余长度约束按 UTF-8 字节计；`MediaTags` 另核对列表项数上限。
- 引用目标分别核对：`Ref` 指向已声明资源、已声明参数或支持的 ROS 伪参数；`Fn::GetAtt` 指向已声明资源，且属性在该资源官方输出列表内，不得以参数或伪参数作为被取属性的资源。
- 用户指定的命名（逻辑 ID、参数名、输出名）及未授权改动的部分逐字保留。
- 条件与输出写法符合 ROS 模板最佳实践页约定（输出定义 `Label`）。
- 离线校验通过不等于云端创建已执行或成功；不得把未经证实的参数值、产品范围、部署能力或云端执行结果写入结论。

## 查询顺序与瞬时失败重试

1. 字段与约束优先以本页及随任务提供的离线官方知识为准。
2. 本页未覆盖、存在版本差异或描述截断时，再查询官方 ROS 资源文档或资源元数据（如 ROS `GetResourceType`）。
3. 元数据接口返回「临时不可用」类错误时，短暂等待后对同一调用重试一次；仍失败则按临时故障如实报告，不得据此判定资源类型或 API 不受支持，也不得据此跳过未确认字段的核实。
4. 在线检索因网络/DNS 解析失败时，回退到离线知识完成模板与离线校验，将未确认字段标注为待官方 schema 核实，并注明未完成在线核对，不得虚构未证实字段。

## 官方来源

属性与约束依据下列官方 ROS 资源文档的离线摘要整理（URL 仅记录出处，截断处已在正文标注）：

- `ALIYUN::ICE::Category`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ice-category
- `ALIYUN::ICE::MediaInfo`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ice-mediainfo

通用模板写法（条件部署、DependsOn、Outputs Label）依据知识树既有页面：[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
