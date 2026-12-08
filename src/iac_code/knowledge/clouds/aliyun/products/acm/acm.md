# 应用配置管理 ACM（ROS 资源参考）

本页 Wiki 地址：`knowledge://clouds/aliyun/products/acm/acm.md`。

适用范围：在阿里云 ROS 原生模板中创建 ACM 命名空间（`ALIYUN::ACM::Namespace`）与查询命名空间列表（`DATASOURCE::ACM::Namespaces`）的模板编写与离线语法校验。字段、必填性、枚举与返回值仅采用 ROS 官方资源文档的离线摘要；未覆盖字段或版本差异须先查询目标官方 schema，无法确认时向用户说明，不得臆造。本页仅覆盖上述两个资源类型，其他 ACM 资源类型未核实，需要时查询 ROS 官方资源目录，不得据此删除或限制模板中既有的其他资源。本页仅支撑模板生成与离线校验层面的结论，不宣称云端库存、权限、部署或运行时健康已验证。

## 导航

- ROS 通用模板最佳实践（条件部署、`DependsOn`、常用函数、Outputs 与 Label 规范）：[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 模板参数规范（Label、AssociationProperty 等）：[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- 产品知识与专题导航：[index.md](knowledge://clouds/aliyun/products/index.md)

| 资源类型 | 用途 |
| --- | --- |
| `ALIYUN::ACM::Namespace` | 创建 ACM 命名空间 |
| `DATASOURCE::ACM::Namespaces` | 查询 ACM 命名空间列表；数据源类型，不创建或修改命名空间 |

典型组合：同一堆栈内先创建命名空间、后查询列表，见下文典型场景。

## 资源关系与依赖

- 数据源可独立查询已有命名空间。查询或引用已有命名空间时，无需再声明创建资源。该数据源没有按名称或 ID 查询的入参，输出是命名空间列表。
- 同一模板先创建命名空间再查询列表时，为数据源资源声明对命名空间资源的显式 `DependsOn`，保证创建先于查询（ROS 通用模板能力，见 ros-template.md，非 ACM 专有核实字段）。`DependsOn` 仅保证执行顺序，查询实际返回内容取决于云端执行，本页不验证运行时结果，也不承诺查询结果的即时一致性。
- 按环境控制资源是否创建或查询时，可在 `Conditions` 中用 `Fn::Equals` 比较参数与环境值。受条件控制的资源与引用它的输出应使用同一 `Condition`。如果数据源使用 `DependsOn` 等待同栈创建的命名空间，两个资源也应使用兼容的条件。

## 命名空间资源 ALIYUN::ACM::Namespace

用途：创建 ACM 命名空间，按环境隔离应用配置，例如为生产与测试环境分别创建命名空间。

Properties（离线官方摘要覆盖的字段）：

| 属性路径 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Properties.Name` | String | 是 | 命名空间名称。长度、字符集等命名约束离线材料未提供，需要时查询官方 schema，不得臆造限制或取值。 |

`Fn::GetAtt` 可用输出属性：

- `NamespaceId`：命名空间 ID。
- `Endpoint`：命名空间接入点（端点）。

对该资源使用 `Ref` 的返回值语义未核实；需要输出时优先用 `Fn::GetAtt` 获取上述已核实属性，或查询官方 schema 确认后再使用 `Ref`。`Name` 可由字面量或 `Ref` 引用已声明 String 参数提供，取值由调用方给出。

## 命名空间列表数据源 DATASOURCE::ACM::Namespaces

用途：查询 ACM 命名空间列表。

Properties（离线官方摘要覆盖的字段）：

| 属性路径 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `Properties.RefreshOptions` | String | 否 | 资源栈更新时数据源资源的刷新策略。`Always` 表示每次栈更新均刷新，`Never` 表示栈更新时不刷新，默认 `Never`。 |

- `RefreshOptions` 可直接写枚举字符串，也可用 `{"Ref": "<String 参数>"}` 由调用方传值；无论哪种方式，实际取值必须落在 `Always` / `Never` 内。
- 该属性可选，是否写入遵循下文「属性最小化」规则，不主动补默认值；仅当用户要求控制资源栈更新时的刷新行为再启用。

`Fn::GetAtt` 可用输出属性：

- `NamespaceIds`：命名空间 ID 列表，常用于 Outputs。
- `Namespaces`：命名空间详情列表。列表项字段为 `NamespaceId`、`NamespaceName`（字符串），以及 `Type`、`Quota`、`ConfigCount`（整数）。`Type=1` 表示默认命名空间，`Type=2` 表示自定义命名空间。`Quota` 是配置数上限，`ConfigCount` 是当前配置数。这些字段属于列表项，通过 `Fn::GetAtt` 先获取 `Namespaces`，再读取列表项。

离线摘要未列出名称过滤等其他查询入参字段；不要凭记忆添加未核实的查询参数。

## 易错差异

- 单数 `ALIYUN::ACM::Namespace`（创建）与复数 `DATASOURCE::ACM::Namespaces`（查询）是不同资源类型，前缀 `ALIYUN::` 与 `DATASOURCE::` 不可混用。
- 属性归属：`NamespaceId`（单值）与 `Endpoint` 仅属于命名空间资源；`NamespaceIds`（列表）与 `Namespaces` 仅属于数据源。`Fn::GetAtt` 的属性名必须来自被取属性资源的已核实输出列表。
- `RefreshOptions` 只影响资源栈更新时的刷新行为，不是创建时的查询开关。
- 必填参数通过不设 `Default` 表达，由调用方提供取值；每个参数按共享规范添加中英文 `Label`（`{"en": ..., "zh-cn": ...}`，见 template-parameters.md），可选参数规范见 ros-template.md 与 template-parameters.md。
- 共享参数规范要求为参数添加 `AssociationProperty`，但其高频参考表无 ACM 条目，离线官方摘要也未提供已核实的 ACM 命名空间名称关联属性。需要时按共享规范检索 ROS 官方文档确认；检索不可用或无法确认时，按「未覆盖字段与查询时机」如实说明，不得臆造关联属性取值。

## 模板编写通用规则

- 逻辑 ID 保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页示例中的逻辑 ID、参数名与输出名均为通用占位符。
- `Ref` 的合法目标：已声明资源、已声明参数、支持的 ROS 伪参数（伪参数清单以官方文档为准）。
- `Fn::GetAtt` 的合法目标：仅已声明资源的合法输出属性，属性名须在该资源官方返回属性列表内；参数与伪参数不能作为被取属性的资源。两个运算符的合法目标集合不同，须分别核对，不得合并或混用。
- 属性最小化：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如 `RefreshOptions`）；可以介绍常用可选能力及其启用条件，但是否写入模板以用户要求为准。
- 模板范围遵循用户要求，不擅自增删资源、参数或输出；用户指定的命名及未授权改动的部分必须保留。
- 未确认字段：任务必需但离线材料未确认的字段，先查询目标官方 schema（ROS `GetResourceType` 或官方资源文档）；仍无法确认时在交付说明中明示，不得凭记忆写入，不得臆造参数取值、产品范围或部署能力。
- ROS 层级以资源 schema 为准：区分 `Properties`、配置对象与列表项，写明所属资源与完整属性路径；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 本页资源约束仅适用于 `ALIYUN::ACM::Namespace` 与 `DATASOURCE::ACM::Namespaces`；修改既有模板时不得据此删除既有非目标资源。

## 典型场景：创建命名空间后查询列表

模板示例：先创建命名空间，再用数据源查询命名空间列表，输出新建命名空间 ID 与查询到的 ID 列表。以下逻辑 ID、参数名、输出名均为通用占位符，禁止固化到业务模板；实际生成时必须逐字使用用户指定的名称。该场景仅为示例，不构成产品全局限制。示例中每个资源显式声明 `Properties`（无待写属性时为空对象），参数按共享规范定义中英文 `Label`（见 template-parameters.md），输出按共享规范定义 `Label`（见 ros-template.md）。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "NamespaceNameParam": {
      "Type": "String",
      "Label": {"en": "Namespace Name", "zh-cn": "命名空间名称"}
    }
  },
  "Resources": {
    "AcmNamespace": {
      "Type": "ALIYUN::ACM::Namespace",
      "Properties": {"Name": {"Ref": "NamespaceNameParam"}}
    },
    "AcmNamespaceQuery": {
      "Type": "DATASOURCE::ACM::Namespaces",
      "DependsOn": "AcmNamespace",
      "Properties": {}
    }
  },
  "Outputs": {
    "CreatedNamespaceId": {
      "Label": "新建命名空间 ID",
      "Value": {"Fn::GetAtt": ["AcmNamespace", "NamespaceId"]}
    },
    "QueriedNamespaceIds": {
      "Label": "命名空间 ID 列表",
      "Value": {"Fn::GetAtt": ["AcmNamespaceQuery", "NamespaceIds"]}
    }
  }
}
```

要点：

- `Name` 通过 `Ref` 引用已声明 String 参数，取值由调用方提供，不固化业务名或示例取值。
- 数据源示例省略全部可选属性（含 `RefreshOptions`），遵循属性最小化原则；仅当用户要求控制资源栈更新时的刷新行为，再按启用条件补充。
- 输出仅使用官方可核实属性 `NamespaceId`、`NamespaceIds`。

## 未覆盖字段与查询时机

离线官方摘要未覆盖以下内容，生成模板需要用到时，先查询对应官方文档或 ROS `GetResourceType`；无法确认时明确说明，不得猜测：

- 两类资源 `Ref` 的返回值。
- `Properties.Name` 的命名约束（长度、字符集等）。
- ACM 命名空间名称参数已核实的 `AssociationProperty` 取值（共享规范要求添加，离线材料未覆盖）。
- 摘要未列出的其他 Properties 或输出属性（含数据源过滤类查询参数）。

查询顺序与临时故障重试：

1. 优先使用本 reference 与随任务提供的离线官方产品知识。
2. 字段未覆盖或存在版本差异时，用 ROS `GetResourceType` 查询目标资源官方 schema，官方文档检索作为补充。
3. 遇到元数据 “temporarily unavailable”、DNS 解析失败等临时错误：短暂等待后对同一调用重试一次；仍失败则如实报告临时故障，回退到已核实的离线知识继续生成并说明未核实项，不得把临时故障当作 API 不支持，也不得据此臆造字段。

## 必要校验（离线）

- 模板为合法 JSON（写盘后用程序解析）；包含 `ROSTemplateFormatVersion`（`2015-09-01`）；资源 `Type` 拼写逐字正确；必填属性明示于 `Properties`（如 `ALIYUN::ACM::Namespace` 的 `Properties.Name`）。
- 枚举属性取值在 `AllowedValues` 内。
- 所有 `Ref` / `Fn::GetAtt` 目标均已声明且符合上文分别表述的规则；`Fn::GetAtt` 属性名在对应资源官方返回值列表内；`DependsOn` 目标为已声明资源；引用受条件控制资源的输出声明相同条件；参数与输出按共享规范定义 `Label`；用户指定的逻辑 ID 逐字保留。
- 交付前完成 JSON 解析与 ROS 模板语法离线校验。云端校验（如 `ValidateTemplate`）、库存、权限、部署与运行时健康不在离线证明范围内，不得宣称已验证。

## 官方来源

- `ALIYUN::ACM::Namespace`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-acm-namespace#concept-2473472
- `DATASOURCE::ACM::Namespaces`：https://help.aliyun.com/zh/ros/developer-reference/datasource-acm-namespaces#concept-086dee7
- 默认刷新行为和顶层输出以 ROS `GetResourceType` 为准。详情列表项结构见数据源官方文档。
