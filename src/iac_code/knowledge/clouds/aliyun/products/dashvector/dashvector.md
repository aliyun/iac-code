# 向量检索服务 DashVector

本页路径：`knowledge://clouds/aliyun/products/dashvector/dashvector.md`。适用于在阿里云 ROS 模板中编写与复核 `ALIYUN::DashVector::Cluster` 资源，覆盖资源用途、属性约束、输出、引用规则、典型创建场景与必要校验。内容依据官方资源文档与仓库离线实现整理，仅支持模板生成与离线校验，不代表库存、权限、部署或运行时健康已验证。

导航：资源用途与依赖 · 属性与输入约束 · 输出属性 · 模板编写与引用规则 · 典型场景 · 易错点 · 必要校验 · 官方来源与核实指引

通用 ROS 模板语法（常用函数、条件部署、嵌套栈）见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)；本页仅覆盖 DashVector 产品级知识。

集群创建成功后，应用仍需准备集合。首次写入、复用集合或排查数据未入库时，参阅[集合初始化与读写检查](knowledge://clouds/aliyun/products/dashvector/collection-lifecycle.md)。

## 资源用途与依赖

- `ALIYUN::DashVector::Cluster`：创建向量检索服务 DashVector 集群，是该产品的核心 ROS 资源，可独立声明。集群名称、规格类型与副本数由必填属性确定，创建行为可通过可选属性 `IgnoreExisting` 调整。
- 提供的官方 schema 未声明该资源对其他 ROS 资源的强制依赖字段。典型模板中的依赖体现为 `Properties` 对已声明参数的 `Ref` 引用（名称、类型、副本数由调用方提供）；创建后可通过输出属性供调用方或其他资源引用。
- 不得凭 API/SDK 参数名臆造网络类依赖或 ROS 嵌套层级。若任务确需其他资源依赖，应先查询官方 schema 确认对应 ROS 属性后再写入。

## 属性与输入约束

下列字段均为 `ALIYUN::DashVector::Cluster` 的 `Properties` 顶层标量属性，完整属性路径形如 `Properties.ClusterName`；提供的官方 schema 未列出嵌套配置对象或列表项。不得凭字段名或 API/SDK 参数推断 ROS 层级，未覆盖的结构应查询官方 schema。

| 属性（完整路径） | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `Properties.ClusterName` | string | 是 | 集群名称；`AllowedPattern`：`^[-a-zA-Z0-9_]{3,32}$`，即 3–32 位，仅限英文字母、数字、连字符 `-` 与下划线 `_` |
| `Properties.ClusterType` | string | 是 | 集群规格类型；取值必须逐字落在下方 `AllowedValues` 集合内 |
| `Properties.ReplicaCount` | integer | 是 | 副本数量；`Range`：最小 `1`、最大 `5`（含端点）。参数化时常用 `Number` 参数承载，调用方传入值必须是该范围内的整数 |
| `Properties.IgnoreExisting` | boolean | 否 | 是否忽略已存在的 DashVector 集群；仅在需要显式控制集群已存在时的处理行为时设置。取 `False` 时 ROS 执行唯一性检查，若集群已存在则报错；官方摘要在此截断，默认值与其余取值的完整行为未提供，使用前应查询官方 schema 确认 |

`ClusterType` 的 `AllowedValues`（共 15 项，逐字保留）：
`Serverless`、`S.small`、`S.large`、`S.xlarge`、`S.2xlarge`、`S.4xlarge`、`S.8xlarge`、`S.16xlarge`、`P.small`、`P.large`、`P.xlarge`、`P.2xlarge`、`P.4xlarge`、`P.8xlarge`、`P.16xlarge`。

参数化与核实边界：

- 经参数传入时，`ReplicaCount` 用 `Type: Number` 参数承载，取值仍须为 1–5 的整数，参数侧可用 `MinValue`/`MaxValue` 做前置约束；名称参数可设置与资源约束一致的 `AllowedPattern`/`MinLength`/`MaxLength`，规格参数可设置与枚举一致的 `AllowedValues`。参数侧约束不替代资源属性约束。
- 提供的官方 schema 仅列出上述四个 `Properties` 字段，未列出 `VpcId`、`VSwitchId`、`ChargeType`、`EndpointType` 等。ROS 属性名以官方 ROS schema 为准（如 `ClusterName`），不得凭 DashVector OpenAPI/SDK 参数名推断或改写。任务必需但未确认的字段，应查询目标官方 schema，无法确认则在交付说明中明确注明。

## 输出属性

- `Fn::GetAtt` 对该资源可取的合法输出属性为：`ClusterName`、`Endpoint`、`InstanceId`。实例 ID 输出写法 `{"Fn::GetAtt": ["<资源逻辑ID>", "InstanceId"]}`；访问地址输出用 `Endpoint`。
- `Status` 等不在官方输出列表中的属性不得使用；输出属性只能来自已声明的该资源，不能来自参数或伪参数。
- 资源级 `Ref` 的返回值与 `Endpoint` 的语义细节未在离线摘要中提供，需要时应通过 ROS `GetResourceType` 元数据或官方文档查询确认后再使用。

## 模板编写与引用规则

- 用户明确指定的资源逻辑 ID、参数名、条件名与输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。禁止固化测试题 ID 不代表可以忽略当前用户的命名要求。本页示例中的占位符不构成命名建议。
- `Ref` 的合法目标：已声明的资源、已声明的参数，或支持的 ROS 伪参数（以 ROS 官方文档为准）。
- `Fn::GetAtt` 的合法目标：仅限已声明资源的合法属性，写法为 `{"Fn::GetAtt": ["<资源逻辑ID>", "<属性名>"]}`；第一个元素必须是已声明资源的逻辑 ID，参数与伪参数不能作为被取属性的资源。
- 上述两个运算符的合法目标集合不同，不得合并为同一组：参数/伪参数只能作为 `Ref` 的目标，不能出现在 `Fn::GetAtt` 第一个元素位置。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如 `IgnoreExisting`），不添加用户未要求的资源与输出。可以介绍常用可选能力并说明启用条件：`IgnoreExisting` 仅在需要容忍/忽略已存在集群时按任务要求启用。
- 不主动添加用户未要求的参数装饰或元数据字段（如 `Label`、`AssociationProperty`、`Metadata` 参数分组）；确需使用时先查询官方 ROS 模板语法核实，不写入未确认取值。
- 用户明确指定的属性值（含集群类型/规格）应显式写入对应 `Properties`，即使与服务默认值一致。用户要求参数全部由调用方提供时，不为参数写 `Default`；无 `Default` 的参数须由调用方提供。
- 本页资源类型约束仅适用于 `ALIYUN::DashVector::Cluster`；修改既有模板时不得据此删除或改写其他非目标资源，用户指定的命名及未授权改动部分必须保留。
- 场景选择（如参数是否设 `Default`/`AllowedValues`、是否条件创建）不能推广为产品的全局限制；本页给出的枚举/范围/正则是产品级约束，模板参数化方式遵循具体任务规则。

## 典型场景：通过 ROS 模板创建 DashVector 集群

适用：调用方提供集群名称、规格类型与副本数，创建一个 DashVector 集群并输出实例 ID。结构要点（可由官方 schema 与本页字段约束核实）：

1. `Parameters` 声明名称与类型参数（`String`）、副本数参数（`Number`），取值由调用方提供。
2. `Resources` 声明一个 `ALIYUN::DashVector::Cluster`，`Properties` 中三个必填属性分别 `Ref` 对应参数。
3. `Outputs` 通过 `Fn::GetAtt` 输出 `InstanceId`（也可按需输出 `ClusterName`、`Endpoint`）。

最短局部示例（`<...>` 为占位符，实际逻辑 ID 与参数名以用户指定为准，不得照抄示例名）：

```json
{
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "ALIYUN::DashVector::Cluster",
      "Properties": {
        "ClusterName": { "Ref": "<名称参数>" },
        "ClusterType": { "Ref": "<类型参数>" },
        "ReplicaCount": { "Ref": "<副本数参数>" }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Value": { "Fn::GetAtt": ["<资源逻辑ID>", "InstanceId"] }
    }
  }
}
```

条件创建变体（通用 ROS 能力，非 DashVector 产品级限制；语法见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md) 的「条件部署」节）：用选择器参数加条件控制集群是否创建。声明 `String` 选择器参数（`AllowedValues` 按用户指定顺序列出环境值，调用方提供时不写 `Default`）；每个环境值定义一个条件，用 `Fn::Equals` 比较 `{"Ref": "<选择器参数名>"}` 与对应环境字面量；资源通过 `"Condition": "<条件名>"` 绑定条件，输出绑定同一条件。条件为 false 时资源不创建，输出保持一致。最短局部示例：

```json
{
  "Conditions": {
    "<条件名>": {"Fn::Equals": [{"Ref": "<选择器参数名>"}, "<环境值>"]}
  }
}
```

资源与输出分别加 `"Condition": "<条件名>"` 即可；不需要条件创建时，去掉 `Conditions` 与资源、输出上的 `Condition` 绑定，保留“参数—资源—输出”结构。模板须含 `"ROSTemplateFormatVersion": "2015-09-01"`。

## 易错点

- `ClusterType` 必须逐字取自上述枚举，`Serverless` 与 `S.*`、`P.*` 规格是并列合法取值；不得自造规格名、大小写变体或写入未在枚举中的取值（如 `Standard`）。
- `ClusterName` 不匹配 `AllowedPattern`（长度不足或超长、含中文或非法符号）会导致校验失败。
- `ReplicaCount` 是 integer 且限定 1–5；模板参数即使声明为 `Number`，调用方传入值也必须是该范围内的整数。
- 把参数或伪参数当作 `Fn::GetAtt` 的资源、或把 `Ref` 与 `Fn::GetAtt` 的合法目标混用，会导致引用错误。
- 元数据/文档服务临时不可用属于环境故障，不是产品不支持；处理方式见「官方来源与核实指引」。

## 必要校验

- 模板为可解析 JSON，`ROSTemplateFormatVersion` 为 `2015-09-01`。
- 三个必填属性齐全，引用目标均已声明；用户指定的逻辑 ID、参数名、条件名、输出名与引用表达式逐项一致。
- `ClusterName` 匹配 `AllowedPattern`，`ClusterType` 在 `AllowedValues` 内，`ReplicaCount` 为 1–5 的整数。
- `Fn::GetAtt` 第一个元素是已声明资源逻辑 ID，属性名限于 `ClusterName`、`Endpoint`、`InstanceId`。
- 条件创建时，条件定义存在，资源与输出的 `Condition` 名称与 `Conditions` 中的声明一致。
- 未确认字段已查询官方 schema 或在交付说明中注明，未写入臆测值。
- 仅进行模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 官方来源与核实指引

- `ALIYUN::DashVector::Cluster` 资源文档（属性、约束与输出）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster
- 上述字段经官方资源目录与 ROS `GetResourceType` 属性摘要核实；版本差异或本页未覆盖字段应在使用前查询目标官方 schema。
- 查询顺序：先查本页与提供的离线官方知识；任务必需但未确认的字段，再查询官方 ROS `GetResourceType` schema（`ResourceType=ALIYUN::DashVector::Cluster`）或上述官方文档；仍无法确认时明确说明缺口，不臆造。
- 离线摘要未覆盖或截断的内容（如 `IgnoreExisting` 完整行为与默认值、资源级 `Ref` 返回值），应查询确认后再写入模板。
- 临时失败处理：当元数据/文档服务临时不可用（如名称解析失败、`GetResourceType` 元数据暂不可用）时，短等待后对同一调用重试一次；若仍失败，如实报告临时失败而非当作 API 不支持，并回退到提供的离线官方知识核实字段。
