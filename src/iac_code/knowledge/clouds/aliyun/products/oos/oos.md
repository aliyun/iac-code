# 系统运维管理 OOS（CloudOps Orchestration Service）ROS 参考

本页地址：`knowledge://clouds/aliyun/products/oos/oos.md`。适用于在阿里云 ROS 模板中创建 OOS 运维模板（`ALIYUN::OOS::Template`），或按名称查询已有 OOS 模板并引用其内容与元数据（`DATASOURCE::OOS::Template`）。本页仅覆盖这两个资源类型；OOS 其他资源类型未在本页核实，使用前应查询官方资源目录或 GetResourceType。字段约束与返回值依据文末官方来源核对；离线摘要截断或未覆盖处已显式标注。本页只支持模板生成与离线校验，不代表云端库存、权限、部署或运行时健康已验证。

## 导航

- 查询顺序与工具选择
- 资源关系与典型场景：先创建模板 → 数据源查询的依赖与一致性验收点
- ALIYUN::OOS::Template（创建）属性与返回值
- DATASOURCE::OOS::Template（查询）属性与返回值
- 通用模板规则：命名保留、最小属性、引用运算、层级归属
- 易错差异、必要校验、官方来源

## 查询顺序与工具选择

1. 先用本页的字段约束、返回值列表与依赖规则；ROS 模板通用规范（函数、条件、Outputs、DependsOn）见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
2. 本页未覆盖或标注截断的字段、以及涉及版本差异时，用 `aliyun_api_doc`（product `ros`，action `GetResourceType`）查询目标资源类型的官方 schema；可用 `aliyun_doc_search`（ROS 类目 `category_id=28850`）辅助定位官方文档。
3. `aliyun_api_doc` 返回「temporarily unavailable」时，稍候对同一调用重试一次；仍失败则按临时故障报告，并改用本页离线知识继续，不得据此认定该 API 不受支持。`aliyun_doc_search` 出现名称解析失败等网络错误同属临时故障，可重试或直接使用官方来源链接。
4. 临时故障不降低正确性要求：未能确认的字段必须显式说明「待官方 schema 确认」，不得凭字段名或 API/SDK 参数猜测填写。

## 资源关系与典型场景

- `ALIYUN::OOS::Template`：在 ROS 栈中创建并管理 OOS 运维模板，模板正文由 `Properties.Content` 提供（JSON 或 YAML 格式文本）。
- `DATASOURCE::OOS::Template`：只读数据源，按 `Properties.TemplateName`（必填）查询云端已存在的 OOS 模板，把模板内容与元数据暴露为输出属性；不创建、不修改模板。离线摘要未列出按 `TemplateId` 查询的输入属性；如需其他查询方式，先核对官方 schema。
- 典型场景：同一 ROS 模板中先创建 OOS 运维模板，再由数据源按名称查询并引用该模板。数据源读取的是云端实际存在的模板，必须保证模板资源创建完成后再查询：
  - 隐式依赖（推荐）：让数据源的 `Properties.TemplateName` 通过 `Fn::GetAtt` 取创建资源的 `TemplateName` 返回值，既保证名称一致，又自动形成创建先后依赖。
  - 显式依赖：数据源的 `TemplateName` 通过 `Ref` 引用参数或取字面量、未引用创建资源时，必须在数据源资源上写 `DependsOn` 指向模板资源，确保创建完成后再查询。
  - 条件一致：若模板资源受 `Condition` 控制而可能不创建，引用它的数据源与相关输出应使用一致的条件，避免查询不存在的模板。
- 创建后一致性验收点：模板通过 ROS 校验并成功创建栈后，数据源输出的 `TemplateId`、`Content` 应与创建资源输出的 `TemplateId` 及写入的 `Content` 一致；数据源输出列表中没有 `TemplateName`，名称一致性应对照创建资源的 `TemplateName` 输出核对。这是创建成功后的验收标准，本页不宣称已验证云端结果。

调用方提供模板名称和符合 OOS 语法的模板正文。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "TemplateContent": {
      "Type": "String"
    },
    "TemplateName": {
      "Type": "String"
    }
  },
  "Resources": {
    "OosTemplate": {
      "Type": "ALIYUN::OOS::Template",
      "Properties": {
        "Content": {
          "Ref": "TemplateContent"
        },
        "TemplateName": {
          "Ref": "TemplateName"
        }
      }
    },
    "OosQuery": {
      "Type": "DATASOURCE::OOS::Template",
      "Properties": {
        "TemplateName": {
          "Fn::GetAtt": [
            "OosTemplate",
            "TemplateName"
          ]
        }
      }
    }
  },
  "Outputs": {
    "NewTemplateId": {
      "Value": {
        "Fn::GetAtt": [
          "OosTemplate",
          "TemplateId"
        ]
      }
    },
    "QueriedTemplateId": {
      "Value": {
        "Fn::GetAtt": [
          "OosQuery",
          "TemplateId"
        ]
      }
    }
  }
}
```

上例中数据源经 `Fn::GetAtt` 引用模板资源，已构成隐式依赖，无需重复 `DependsOn`；两个 `TemplateId` 输出一致即为可核对的一致性约束。场景仅为示例，不构成产品全局限制（并非必须同时使用这两类资源）。

## ALIYUN::OOS::Template（创建）

以下属性均位于该资源的 `Properties` 下：

| 属性 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `Content` | string | 是 | OOS 模板正文，必须为 JSON 或 YAML 格式文本；最大 64 KB（Length 约束 Max 65536）。在 ROS JSON 模板中以字符串提供，可 `Ref` 引用 String 参数，注意字符串转义 |
| `TemplateName` | string | 是 | 长度最多 200 个字符，可用字母、数字、短横线和下划线。避免使用 `ALIYUN`、`ACS`、`ALIBABA`、`ALICLOUD` 前缀。 |
| `IgnoreExisting` | boolean | 否 | 默认 `false`，同名时创建报错。设为 `true` 会跳过同名模板的创建，ROS 也会在更新或删除阶段跳过由外部创建的模板。 |
| `ResourceGroupId` | string | 否 | 资源组 ID |
| `Tags` | map | 否 | 标签键值映射（完整路径 `Properties.Tags`），键数量最多 20（Length 约束 Max 20）；是 map，不是键值对象列表 |

返回值（`Fn::GetAtt` 合法属性）：`ExecutionPolicy`、`TemplateId`、`TemplateName`。`TemplateId` 为所创建模板的 ID，常用于栈输出。

注意：
- `Properties.Content` 是字符串；OOS 模板内部结构属于 OOS 自身格式，不是 ROS Properties 层级，不要把 OOS 模板体展开为 ROS 属性。
- `ExecutionPolicy` 仅出现在返回值列表中，离线摘要未覆盖对应输入属性；不得凭返回值反推同名 `Properties` 字段，需要时查询官方 schema。

## DATASOURCE::OOS::Template（查询）

以下属性均位于该数据源资源的 `Properties` 下：

| 属性 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `TemplateName` | string | 是 | 要查询的 OOS 模板名称；可 `Ref` 引用参数，或 `Fn::GetAtt` 引用同栈模板资源的 `TemplateName` 输出 |
| `RefreshOptions` | string | 否 | `Never`（默认）在栈更新时保留原查询结果，`Always` 在栈更新时重新查询。 |
| `TemplateVersion` | string | 否 | 模板版本，格式为 `"v"+数字`，取值范围 v1–v200；默认查询模板最新版本 |

返回值（`Fn::GetAtt` 合法属性）：`Content`、`CreatedBy`、`CreatedDate`、`Description`、`HasTrigger`、`Hash`、`ResourceGroupId`、`ShareType`、`Tags`、`TemplateFormat`、`TemplateId`、`TemplateType`、`UpdatedBy`、`UpdatedDate`。其中 `Content` 为模板正文，`TemplateFormat` 为模板格式。

注意：
- 返回值列表不含 `TemplateName`：它只是输入属性，不能对数据源用 `Fn::GetAtt` 取该名称；需要输出名称时引用相应参数，或使用创建资源的 `TemplateName` 返回值。
- 离线摘要仅给出返回值属性名；需要具体类型或嵌套结构（如返回值 `Tags`）时查询官方 schema。

## 通用模板规则

- 命名保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的参数名、输出名及未授权改动的内容同样保留。
- 最小属性：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选属性或可选默认值。可选能力（如 `IgnoreExisting`、`ResourceGroupId`、`Tags`、`RefreshOptions`、`TemplateVersion`）仅在用户要求或满足启用条件时写入，启用条件见各字段约束。
- 引用规则（两个运算符的合法目标不同，不得混用或合并表述）：
  - `Ref`：可以引用已声明资源、已声明参数或支持的 ROS 伪参数（伪参数清单以 ROS 官方文档为准）。
  - `Fn::GetAtt`：只能获取已声明资源的合法输出属性，形式为 `{"Fn::GetAtt": ["<资源逻辑ID>", "<属性>"]}`；第一个元素必须是已声明资源的逻辑 ID，属性须在该资源类型的官方返回值列表内（见上文两节）；参数与伪参数不能作为被取属性的资源。
- 参数级元数据：`AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，仅按用户明确指定的字段和值填写。
- 条件部署：仅在特定环境创建或查询时，为资源与相关 `Outputs` 附加 `Condition`，条件用 `Fn::Equals` 比较参数取值与指定值；条件为假时资源不创建、输出不产生。详见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 层级归属：写明字段所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；不得凭字段名或 API/SDK 参数名推断 ROS 属性层级与嵌套关系。任务必需但本页未确认的字段或版本差异，写入前应查询目标资源的官方 schema（GetResourceType 或官方文档）；无法确认时向用户明确说明。

## 易错差异

- 两类资源的 `Fn::GetAtt` 属性集不同：`TemplateName`、`ExecutionPolicy` 仅在 `ALIYUN::OOS::Template` 的返回值列表中；`Content`、`TemplateFormat`、`TemplateType`、`Hash` 等仅在数据源的返回值列表中；`TemplateId` 两者均有。不要对数据源取 `TemplateName`。
- `Content` 在 `ALIYUN::OOS::Template` 中是 `Properties` 输入，在 `DATASOURCE::OOS::Template` 中是输出属性，注意区分方向；其 JSON/YAML 格式要求指 OOS 模板内容字符串本身的格式，与外层 ROS 模板的格式是两回事。
- `Tags` 在模板资源上是输入属性（`Properties.Tags`，键值映射），在数据源上是输出属性（经 `Fn::GetAtt` 获取），层级与方向不同。
- 同名模板冲突：`IgnoreExisting` 为 `False` 时，创建同名模板会因唯一性检查报错。
- `TemplateVersion` 必须为 `v1`–`v200` 形式，不能写裸数字或其他前缀。
- 数据源查询的是云端已存在的模板；同栈创建时必须保证先创建后查询（见上文依赖规则），否则查询目标尚不存在。

## 必要校验

- 离线结构校验：模板为合法 JSON（解析后回读核对）；`ROSTemplateFormatVersion` 为 `"2015-09-01"`；资源类型正确，必填属性齐全（`ALIYUN::OOS::Template` 的 `Content`、`TemplateName`；数据源的 `TemplateName`）。
- 离线约束校验：枚举值合法（`RefreshOptions` ∈ {`Always`, `Never`}）；长度与范围满足约束（`Content` ≤ 64 KB、`TemplateName` ≤ 200 字符、`Tags` ≤ 20 个键、`TemplateVersion` 在 v1–v200）。
- 离线引用与依赖校验：每个 `Ref` 目标是已声明资源、参数或支持的伪参数；每个 `Fn::GetAtt` 目标是已声明资源且属性在其返回值列表内；数据源查询的模板若在同一栈内创建，确认引用或 `DependsOn` 已保证先创建后查询。
- 交付复核：逐项核对用户指定的逻辑 ID、参数名、属性引用与必填元数据是否落实；任务必需但本页未确认的字段，查询目标官方 schema，无法确认时在交付说明中显式说明。
- 云端 ROS 校验（如 ValidateTemplate）、栈创建与数据源输出一致性由执行环境验证，本页不宣称其已通过；本页仅支持模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 官方来源

字段与输出依据官方 ROS 资源目录（GetResourceType 属性摘要）及以下文档核实：

- `ALIYUN::OOS::Template`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-oos-template#concept-2363584
- `DATASOURCE::OOS::Template`：https://help.aliyun.com/zh/ros/developer-reference/datasource-oos-template

需要处理数据源返回的嵌套对象时，以对应 ROS 类型的 schema 为准。
