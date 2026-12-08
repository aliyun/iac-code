# PAI 特征平台（PAI-FeatureStore）ROS 知识

本页地址：`knowledge://clouds/aliyun/products/paifeaturestore/paifeaturestore.md`。适用于以阿里云原生 ROS JSON 模板（`ROSTemplateFormatVersion: 2015-09-01`）声明 PAI 特征平台数据源，当前覆盖核心资源 `ALIYUN::PaiFeatureStore::Datasource`。字段、类型、枚举、必填项与输出以下方「官方来源」的 ROS 资源文档为准；离线材料未覆盖的字段或版本差异，须先查询目标官方 schema 再写入，无法确认则在交付中说明，不得臆造部署能力或云端结果。本页结论仅支持模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 导航与适用范围

- 相关可复用指引：[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)（ROS 原生模板最佳实践：条件部署、常用函数、Outputs 规范等）、[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)（参数规范：AssociationProperty、Label、分组）；产品与专题导航见 [index.md](knowledge://clouds/aliyun/products/index.md)。
- 本页只证明模板生成与离线校验（JSON 可解析、模板语法校验、Outputs 引用合法返回值）；产品资源类型约束只适用于本页涉及的资源，不据此删除既有非目标资源。

## 资源关系与依赖

`ALIYUN::PaiFeatureStore::Datasource` 把一个数据源注册到 PAI-FeatureStore 实例，依赖以下上游对象（均以既有 ID 传入，本资源不会自动创建它们）：

- `InstanceId`（必填）：已存在的 PAI-FeatureStore 实例 ID，可经 `ListInstances` 接口获取。
- `WorkspaceId`（必填）：PAI 工作空间 ID，可经 `ListWorkspaces` 接口获取。

这两个 ID 通常由调用方以参数传入（用 `Ref` 引用），不要求在本模板内声明实例或工作空间资源。离线材料未提供 FeatureStore 实例与 PAI 工作空间本身的 ROS 资源类型；若确需在同一模板内声明上游资源，应先查询 ROS 官方资源目录与 `GetResourceType` 确认资源类型与属性，不得凭字段名或 API/SDK 参数推断 ROS 资源类型或属性层级，不得臆造依赖关系。

`Type` 决定数据源对接的引擎类别，`Uri` 须为对应引擎的资源地址；各类型的具体 Uri 格式与引擎侧连接配置细节未在离线材料中展开，填写前应查询官方资源文档核实。

典型场景（仅示意，不构成产品全局限制）：数据源字段经参数传入，按需以 `Conditions` 控制数据源是否创建，`Outputs` 通过 `Fn::GetAtt` 返回资源属性。

## 属性与约束

完整属性路径为 `Resources.<逻辑ID>.Properties.<属性>`；下表均为 `ALIYUN::PaiFeatureStore::Datasource` 的 `Properties` 直属属性：

| 属性路径 | 类型 | 必填 | 约束 / 枚举 | 说明 |
| --- | --- | --- | --- | --- |
| `Properties.DatasourceName` | string | 是 | 以字母或数字开头；仅含字母、数字、下划线；长度 ≤ 63 | 数据源名称 |
| `Properties.InstanceId` | string | 是 | — | FeatureStore 实例 ID（经 `ListInstances` 获取） |
| `Properties.Type` | string | 是 | `AllowedValues`：`Hologres` / `GraphCompute` / `FeatureDB` / `MaxCompute` | 数据源类型，枚举而非自由字符串 |
| `Properties.Uri` | string | 是 | 长度 ≤ 64 | 数据源资源地址，须与 `Type` 对应 |
| `Properties.WorkspaceId` | string | 是 | — | PAI 工作空间 ID（经 `ListWorkspaces` 获取） |
| `Properties.Config` | map | 否 | 传入配置对象 | 配置键按数据源类型确定。返回属性 `Config` 在官方文档中描述为 JSON 文本。 |

条件约束与易错点：

- 五个必填属性缺一不可；`Type` 只能取上述枚举值，拼写与大小写须完全一致。
- `DatasourceName` 不能以下划线开头，不能包含连字符、点号等其他字符；`Uri` 超过 64 个字符不合法。
- `Config` 只在所选数据源需要额外配置时提供。凭据通过相应的密钥管理机制处理，避免在模板或栈输出中公开连接配置。
- `WorkspaceId` 既是必填输入属性，也是可用输出属性：输入来自参数或上游，输出经 `Fn::GetAtt` 获取，二者不要混淆。

## 输出属性（Fn::GetAtt）

`ALIYUN::PaiFeatureStore::Datasource` 可用返回属性：`Config`、`CreateTime`、`DatasourceId`、`DatasourceName`、`Type`、`Uri`、`WorkspaceId`。

- `DatasourceId`、`CreateTime` 仅是输出属性（创建后生成），不是输入属性，不能写入 `Properties`；`InstanceId` 仅是输入属性，不在返回属性列表内。
- `Config`、`DatasourceName`、`Type`、`Uri`、`WorkspaceId` 既是输入属性也是输出属性。
- `Fn::GetAtt` 的属性名必须来自上述列表，不得使用未列出的名称；获取创建后的数据源 ID 使用 `DatasourceId`。
- 输出元数据以用户约束优先：用户限定资源/输出范围、要求严格按指定字段生成或要求最小模板时，只写用户要求的 `Value` 等内容，不添加 `Label`、`Description` 等未要求的元数据，避免先加后删的返工。仅当用户未作此类限定时，按共享最佳实践为输出定义 `Label`（见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)「Outputs」节）；`Label` 属于输出元数据，不算新增输出。
## 条件创建（可选能力）

通过 `Conditions` 控制是否创建数据源。当输出引用条件化资源时，使用同一个条件。下面示例声明五个必填属性，由调用方提供数据源实例、工作空间与连接地址。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "Environment": {
      "Type": "String"
    },
    "DatasourceName": {
      "Type": "String"
    },
    "DatasourceType": {
      "Type": "String",
      "AllowedValues": [
        "Hologres",
        "GraphCompute",
        "FeatureDB",
        "MaxCompute"
      ]
    },
    "InstanceId": {
      "Type": "String"
    },
    "WorkspaceId": {
      "Type": "String"
    },
    "DatasourceUri": {
      "Type": "String"
    }
  },
  "Conditions": {
    "IsProduction": {
      "Fn::Equals": [
        {
          "Ref": "Environment"
        },
        "prod"
      ]
    }
  },
  "Resources": {
    "FeatureDatasource": {
      "Type": "ALIYUN::PaiFeatureStore::Datasource",
      "Condition": "IsProduction",
      "Properties": {
        "DatasourceName": {
          "Ref": "DatasourceName"
        },
        "Type": {
          "Ref": "DatasourceType"
        },
        "InstanceId": {
          "Ref": "InstanceId"
        },
        "WorkspaceId": {
          "Ref": "WorkspaceId"
        },
        "Uri": {
          "Ref": "DatasourceUri"
        }
      }
    }
  },
  "Outputs": {
    "DatasourceId": {
      "Condition": "IsProduction",
      "Value": {
        "Fn::GetAtt": [
          "FeatureDatasource",
          "DatasourceId"
        ]
      }
    }
  }
}
```

## 模板编写与引用规则

- 用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代；用户指定的参数名、输出名、引用目标及未授权改动的部分同样必须保留。
- `Ref` 可以引用：已声明资源、已声明参数或支持的 ROS 伪参数；常用于把参数值传入 `Properties`。
- `Fn::GetAtt` 只能获取已声明资源的合法属性，第一个元素必须是已声明资源的逻辑 ID，不能把参数或伪参数作为被取属性的资源。两个运算符的合法目标集合不同，不得合并为同一组目标或混用。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如 `Config`）；可选能力可以介绍，但须说明启用条件。
- 用户以文字明确指定的资源模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入；按用户指定范围声明资源与输出，明示每个资源的 `Properties`，不擅自增删。
- 用户明确指定了 `Ref`、`Fn::GetAtt` 或特定引用目标时，逐项核对表达式；即使本页示例使用另一种有效写法，也按用户约束输出。
- 参数元数据（如 `AssociationProperty`、`AssociationPropertyMetadata`）位于 `Parameters.<参数名>` 对应参数定义内，只按用户指定的字段和值填写，不放在模板顶层或资源层；参数规范见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 参数全部由调用方提供时，参数定义不设置 `Default`；`AllowedValues`、`Description`、`AssociationProperty`、`AssociationPropertyMetadata` 等参数元数据与约束只在用户明确指定时按其字段、取值与顺序填写，用户未指定时不主动添加（资源属性的 `AllowedValues` 枚举不等同于要求给对应 String 参数添加 `AllowedValues`）。
- 任务必需但未确认的字段，先查询目标官方 schema（官方 ROS 资源文档或 `GetResourceType`）；仍无法确认时在交付中说明，不得臆造。
## schema 查询与校验

查询顺序：

1. 先读本产品知识页与 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，了解选型与模板最佳实践；涉及参数元数据时读 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
2. 需核实资源字段时查询官方 schema：`aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "ALIYUN::PaiFeatureStore::Datasource"})`。ROS 的模板、资源类型、模块是全局资源，任意地域查询结果相同，只需查一个地域，不要遍历地域列表。注意区分：元数据工具 `aliyun_api_doc(product="ros", action="GetResourceType", detail="full")` 只返回该 API 自身的入参/响应契约（不接受 `ResourceType` 入参），不能替代上述资源 schema 查询。先核对当前会话实际提供的工具列表：技能或文档提及的工具名不代表当前环境可用（例如 `aliyun_api`、`ros_validate_template`、`web_fetch` 可能未提供）。工具不在列表时不要调用、不要重试，直接改用离线来源（本页已核实字段、下方离线资源索引）并在交付中说明未确认项；工具已提供但调用临时失败时按下方降级规则重试。
3. 需查官方文档细节（如 `Config` 内部键值、各类型 `Uri` 格式）时用 `aliyun_doc_search`（ROS 传 `category_id=28850`）；摘要不够再 `web_fetch` 获取完整官方文档。
4. 元数据接口不可用时，iac_code 自带的离线官方资源索引 `iac_code/tools/cloud/aliyun/ros_validation/data/ros_official_resource_index.json` 含本资源条目及官方文档 URL，可作为离线核实来源。
5. 模板语法校验：调用 `aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": <工作目录内本地模板路径>})`，或环境提供的专用校验工具 `ros_validate_template`（入参 `template_url`）；二者均支持当前工作目录内的本地文件路径，工具自动读取内容，避免把大模板内容直接作为参数传递。核对资源类型、必填属性与枚举取值。无校验工具可用时按下方降级规则处理。

临时故障与降级：

- 所需工具未在当前工具列表提供：不尝试调用、不重试，直接用本页已核实的离线知识与离线校验，交付中说明未确认项与未执行的云端校验。
- 工具已提供但调用临时失败（如 DNS 解析失败、元数据暂时不可用）：短暂等待后对同一调用重试一次；仍失败则按临时故障报告，改用本页已核实的离线知识并说明未确认项，不得据此认定该 API 不受支持，也不得臆造字段。
- 模板语法校验失败（非临时故障）时：分析错误原因 → 必要时查 `GetResourceType` schema → 修复模板 → 重新校验，最多 5 轮；仍失败则如实报告错误，不得宣称校验通过。
- 云端语法校验无法执行时，用 `python3` 的 `json` 模块等做离线结构校验：模板可解析、资源/参数/输出集合与用户要求一致、必填属性齐全、枚举与长度合规、`Ref`/`Fn::GetAtt` 目标与属性名合法；如实说明仅完成离线校验，不宣称云端校验通过。

校验要点：

- 模板须可解析为 JSON；资源类型、必填属性与枚举取值须通过模板语法校验。
- 必填字段齐全；`Type` 取值在枚举内；`DatasourceName` 长度不超过 63 且字符集合规；`Uri` 长度不超过 64。
- Outputs 中 `Fn::GetAtt` 的属性名必须在上文可用返回属性列表内，且目标必须是已声明资源的逻辑 ID；条件输出与被引用资源使用同一 `Condition`。

## 官方来源

- `ALIYUN::PaiFeatureStore::Datasource` 资源文档（属性类型、必填项、枚举、长度约束与返回属性均据此核实）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-paifeaturestore-datasource
- 权威 schema 查询：ROS `GetResourceType`；涉及未覆盖字段（如 `Config` 内部结构、各类型 Uri 格式、上游实例/工作空间的 ROS 资源类型）或版本差异时先查询再写入。
- 上游 ID 查询接口：`ListInstances`（FeatureStore 实例）、`ListWorkspaces`（PAI 工作空间）。
