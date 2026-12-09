# 企业级分布式应用服务 EDAS

本页位于 `knowledge://clouds/aliyun/products/edas/edas.md`，适用于在阿里云 ROS 原生模板（`ROSTemplateFormatVersion: "2015-09-01"`）中创建 EDAS 集群（`ALIYUN::EDAS::Cluster`）与查询已有集群（`DATASOURCE::EDAS::Clusters`）的模板生成、修改与离线校验。字段、必填项与取值约束依据官方资源文档的离线 GetResourceType 属性摘要核对（见文末「官方来源」）；本页不记录未经核实的参数默认值、部署能力或云端执行结果。摘要未覆盖的字段、嵌套结构与版本差异，编写时应查询目标官方 schema，无法确认时明确说明，不得猜测。本页仅覆盖模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

本页同时覆盖 `ALIYUN::EDAS::DeployGroup`（在 EDAS 的 ECS 集群应用下创建部署分组）的属性约束、输出与最小参数化示例；其字段同样依据离线官方 GetResourceType 属性摘要核对（见文末「官方来源」）。

## 导航

- [产品导航](knowledge://clouds/aliyun/products/index.md)：产品归属不明时先查此页。
- [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)：ROS 原生模板最佳实践（常用函数、条件部署、依赖声明等），生成模板前必读。
- [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)：模板参数规范（AssociationProperty、Label、分组）。

## 资源关系与依赖

- `ALIYUN::EDAS::Cluster`：创建一个 EDAS 集群，创建后可通过 `Fn::GetAtt` 获取 `ClusterId` 等输出属性。
- `DATASOURCE::EDAS::Clusters`：数据源资源，只查询不创建；按可选条件过滤集群，返回 `ClusterIds` 与 `Clusters`。
- 条件依赖：`NetworkMode` 为 `2`（VPC）时，`VpcId` 必填；`NetworkMode` 为 `1`（经典网络）时不需要 `VpcId`。
- 两类资源可同模板使用：获取同模板新建集群的确定标识，应直接对该集群资源使用 `Fn::GetAtt`（如 `ClusterId`）；数据源返回的是按查询条件过滤、查询/刷新时刻的集群清单，不等价于单个新建集群。官方摘要未列出按集群名或集群 ID 过滤的条件，不能假定查询结果只包含某个特定集群。
- 数据源与新建集群之间无引用关系时不会形成隐式依赖；需要查询晚于集群创建时，用 ROS 通用的 `DependsOn` 显式声明顺序，具体查询与刷新时序以官方文档核实为准。
- `ALIYUN::EDAS::DeployGroup`：在 `AppId` 指定的 EDAS ECS 集群应用下创建部署分组，必填 `AppId`、`GroupName`，取值由调用方提供（如引用 `String` 参数）；创建后可用 `Fn::GetAtt` 获取 `Id`（部署分组 ID）、`AppId`、`GroupName`。应用本身不由该资源创建。
- 部署分组通过 `AppId` 关联应用。可以通过 String 参数传入已有 ECS 集群应用 ID，或用 `Fn::GetAtt` 引用同栈 `ALIYUN::EDAS::Application` 资源的 `AppId`。 [ECS 集群应用资源](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edas-application)

## ALIYUN::EDAS::Cluster（创建集群）

属性均位于 `Resources.<逻辑ID>.Properties` 下；输出属性通过 `Fn::GetAtt` 获取，不属于 `Properties`。

| 属性路径 | 类型 | 必填性 | 约束与说明 |
| --- | --- | --- | --- |
| `Properties.ClusterName` | string | 必填 | 集群名称。 |
| `Properties.ClusterType` | integer | 必填 | 集群类型，文档取值：`1`=Swarm 集群，`2`=ECS 集群，`3`=Kubernetes 集群。 |
| `Properties.NetworkMode` | integer | 必填 | 网络类型，文档取值：`1`=经典网络，`2`=VPC。 |
| `Properties.VpcId` | string | 条件必填 | VPC 网络 ID；`NetworkMode=2` 时必须提供。 |
| `Properties.LogicalRegionId` | string | 可选 | 自定义命名空间 RegionId，格式为 `物理地域:自定义命名空间标识`。 |
| `Properties.OversoldFactor` | integer | 可选 | Docker CPU 集群超卖比例，AllowedValues 为 `[2, 4, 8]`，分别对应 1:2、1:4、1:8。 |
| `Properties.ResourceGroupId` | string | 可选 | 资源组 ID。 |

- 可用输出属性（`Fn::GetAtt`）仅限：`ClusterId`、`ClusterName`、`ClusterType`、`IaasProvider`；不得获取未列出的属性。
- `ClusterType`、`NetworkMode` 为整型，按上述文档取值填写，不要写成字符串；摘要未对二者给出 AllowedValues 硬约束，取值口径以官方文档为准。`OversoldFactor` 有明确 AllowedValues，超出 `[2, 4, 8]` 会被拒绝；其仅按原文适用于 Docker CPU 集群超卖场景，其他集群类型下的适用性以官方文档为准。
- 通过参数传值时，integer 属性（`ClusterType`、`NetworkMode`、`OversoldFactor`）对应 `Type` 为 `Number` 的参数，string 属性对应 `String` 参数。
- 官方摘要未给出各属性默认值；未经官方 schema 核实，不得在模板或说明中写入臆造的默认值。

## ALIYUN::EDAS::DeployGroup（创建部署分组）

在 `AppId` 指定的 EDAS ECS 集群应用下创建一个部署分组。EDAS 的应用分组能力仅适用于 ECS 集群。输入位于 `Resources.<逻辑ID>.Properties` 下，输出可通过 `Fn::GetAtt` 获取。 [EDAS 部署环境能力对照](https://help.aliyun.com/zh/edas/getting-started/select-an-environment-to-deploy-applications)

| 属性路径 | 类型 | 必填性 | 约束与说明 |
| --- | --- | --- | --- |
| `Properties.AppId` | string | 必填 | 部署分组所属的 EDAS 应用 ID（Application ID），由调用方提供；是应用标识，不是集群 ID（`ClusterId`）；摘要未列出额外取值约束。 |
| `Properties.GroupName` | string | 必填 | 部署分组名称，长度约束为 `{"Length": {"Max": 64, "Min": 1}}`，即 1～64 个字符。 |

- 可用输出属性（`Fn::GetAtt`）仅限：`AppId`、`GroupName`、`Id`；`Id` 为新建部署分组的标识，`AppId` 为所属应用 ID，二者含义不同，不得互换或改写为摘要未列出的属性名（如 `DeployGroupId`）；不得获取未列出的属性。
- 两个属性均为 string，参数化时对应 `Type` 为 `String` 的参数；不要用 `Number` 参数传值，也不要在 JSON 中写成数字。
- 前提条件：`AppId` 须指向有效的 EDAS ECS 集群应用；离线校验只能核对结构与引用，不能验证应用是否存在、分组是否创建成功。
- 摘要仅覆盖 `AppId`、`GroupName` 两个属性；其他部署模式的条件必选项、嵌套结构、默认值与 `GroupName` 的字符集限制均未确认，需要时查询目标官方 schema（ROS `GetResourceType` 或官方资源文档），无法确认时明确标注未确认，不得凭字段名或 API/SDK 参数推断。
- 官方摘要未给出各属性默认值；未经官方 schema 核实，不得写入臆造的默认值；除用户要求、必填或条件必填的属性外，不主动补齐可选属性。

## DATASOURCE::EDAS::Clusters（查询集群清单）

数据源资源，用于查询 EDAS 集群清单，不创建集群。查询条件均位于 `Resources.<逻辑ID>.Properties` 下，全部可选，最小写法 `Properties` 为空对象：

| 属性路径 | 类型 | 必填性 | 约束与说明 |
| --- | --- | --- | --- |
| `Properties.LogicalRegionId` | string | 可选 | 命名空间 ID，按命名空间过滤。 |
| `Properties.ResourceGroupId` | string | 可选 | 资源组 ID，按资源组过滤。 |
| `Properties.RefreshOptions` | string | 可选 | 堆栈更新时数据源的刷新策略，AllowedValues 为 `Always`、`Never`；`Never` 表示更新时不刷新数据源。默认值与 `Always` 的完整语义未在来源中确认，需要时查询官方 schema，不得写入未经核实的默认值。 |

- 可用返回属性（`Fn::GetAtt`）：`ClusterIds`（集群 ID 列表）、`Clusters`（集群详情列表）。
- 离线摘要未展开 `Clusters` 列表项的子字段；需要引用列表项内部字段时，先查询官方数据源文档或 ROS GetResourceType schema 确认完整属性路径，不得凭字段名推断层级。

## 引用与命名规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的命名及未授权改动的部分一律保留。
- `Ref` 的合法目标：已声明的资源、已声明的参数，或支持的 ROS 伪参数。
- `Fn::GetAtt` 的合法目标：只能是已声明资源的合法输出属性；参数与伪参数不能作为被取属性的目标。两个运算符的合法目标集合不同，不得合并或混用。
- `Fn::GetAtt` 的属性名必须来自对应资源的输出属性列表：集群资源用 `ClusterId` 等，数据源用 `ClusterIds` / `Clusters`。
- 部署分组资源（`ALIYUN::EDAS::DeployGroup`）的输出属性用 `AppId` / `GroupName` / `Id`，同样不得获取未列出的属性。

## 模板编写纪律

- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；用户明确指定的模式、版本或规格即使等于服务默认值，也要显式写入对应 ROS 属性。
- 常用可选能力（如 `VpcId`、`ResourceGroupId`、`OversoldFactor`、`LogicalRegionId`、`RefreshOptions`）可按需启用，但须满足上文启用条件与取值约束。
- 每个资源显式写出 `Properties` 对象；属性名、类型与取值以所属资源的官方文档为准。
- 修改边界：本页资源约束只适用于涉及的 EDAS 资源，不得据此删除或改写既有非目标资源。
- 嵌套字段须写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 参数元数据：`AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，仅在用户明确要求时按指定字段和值填写。
- 条件创建：需要按参数取值决定资源或输出是否创建时，使用 `Conditions`（如 `Fn::Equals` 比较参数引用与目标值），并在对应资源/输出上声明 `Condition`。
- 场景中的取值选择（如某种 `ClusterType` 或 `NetworkMode`）只是该场景的取值，不构成产品全局限制。
- 最小条件控制与输出引用写法（尖括号占位符不代表实际命名，交付时逐字使用用户指定的名称）：顶层声明 `"Conditions": {"<条件名>": {"Fn::Equals": [{"Ref": "<选择参数>"}, "<目标值>"]}}`；受控资源在与 `Type`、`Properties` 同级处写 `"Condition": "<条件名>"`；引用该资源的输出在与 `Value` 同级处写同一个 `"Condition": "<条件名>"`，其 `Value` 写 `{"Fn::GetAtt": ["<资源逻辑ID>", "<该资源的输出属性>"]}`。
- 输出引用受条件控制的资源时，必须为输出声明与该资源一致的条件：条件为假时资源不创建，其 `Fn::GetAtt` 结果不可用，未声明条件的输出会引用不存在的资源。
- 用户要求声明的每个条件都应逐项写入 `Conditions`，即使暂未被任何资源或输出引用；`Fn::Equals` 的操作数顺序按用户要求逐项保留（常见写法为第一个操作数是参数引用、第二个是待比较值），不得自行调换。
- 条件只决定是否创建/输出，不放宽属性必填性与取值约束：条件为真时，该资源的必填项与条件必填项仍须齐全。
- 用户未要求条件控制时不要主动添加 `Conditions`；可用条件函数与嵌套写法以 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md) 与目标官方 schema 为准。

### 最小条件控制与输出引用骨架（结构示意）

适用条件：调用方用一个 `String` 选择参数在若干候选取值中挑选环境或模式，仅在选中时创建受控资源并回传其输出。下例是上文「最小条件控制与输出引用写法」的结构展开，仅示意层级与引用写法，不引入新的取值约束；尖括号占位符不代表实际命名，交付时逐字使用用户指定的逻辑 ID、参数名、条件名、输出名与候选取值，不得用占位符或本页示例名称替代。`<资源类型>` 可为本页任一资源类型：以 `ALIYUN::EDAS::DeployGroup` 为例时，`Properties` 须补齐必填的 `AppId`、`GroupName`（均为 string，对应 `String` 参数，`GroupName` 长度 1～64），条件为真时必填性与取值约束不变。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "<选择参数>": {
      "Type": "String",
      "AllowedValues": ["<取值A>", "<取值B>"]
    },
    "<属性参数>": { "Type": "String" }
  },
  "Conditions": {
    "<条件名A>": { "Fn::Equals": [{ "Ref": "<选择参数>" }, "<取值A>"] },
    "<条件名B>": { "Fn::Equals": [{ "Ref": "<选择参数>" }, "<取值B>"] }
  },
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "<资源类型>",
      "Condition": "<条件名A>",
      "Properties": {
        "<必填属性>": { "Ref": "<属性参数>" }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名A>",
      "Value": { "Fn::GetAtt": ["<资源逻辑ID>", "<该资源的输出属性>"] }
    }
  }
}
```

- 层级示意：`Conditions` 位于模板顶层，与 `Parameters`、`Resources`、`Outputs` 同级；受控资源的 `Condition` 与 `Type`、`Properties` 同级，输出的 `Condition` 与 `Value` 同级。`<条件名B>` 示意用户要求为每个候选取值声明条件时，即使暂未被任何资源或输出引用也须逐项写入；未被引用的条件不会创建资源。
- `AllowedValues` 是参数级取值白名单，取值与排列顺序按用户指定逐字保留；它限制调用方输入，不代替 `Conditions`，也不改变资源属性的必填性。
- `<属性参数>` 先声明后引用，其 `Type` 按所填属性的类型对应（string 属性用 `String`，integer 属性用 `Number`）；`Properties` 仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值。
- `Fn::GetAtt` 第一个元素只能是已声明资源的逻辑 ID（此处为 `<资源逻辑ID>`），属性名须在该资源输出属性列表内（如部署分组的 `AppId` / `GroupName` / `Id`）；`Ref` 与 `Fn::GetAtt` 的合法目标集合不同，见上文「引用与命名规则」。
- 条件函数与嵌套写法以 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md) 与目标官方 schema 为准；本骨架仅用于模板生成与离线校验，不代表应用存在性、权限、部署或运行时健康已验证。

## 查询顺序与重试

1. 先读本页与随附离线官方产品知识（如有）。
2. 仍缺字段或约束时，查目标资源官方 schema（ROS `GetResourceType` 或官方资源文档）。
3. API 元数据返回「暂时不可用」时，稍候对同一调用重试一次；仍失败则如实报告临时故障，不得将该 API 判定为不支持。
4. 在线检索出现 DNS 解析失败等网络问题时，属临时网络故障，改用离线来源，不要反复重试同一在线检索；无法确认的字段在交付中明确标注未确认，不得臆造。

## 典型场景：创建集群并查询集群信息

在 ROS 模板中创建一个 EDAS 集群，并通过 `DATASOURCE::EDAS::Clusters` 查询集群信息。下例为最短结构示意，尖括号占位符不代表实际命名，交付时一律使用用户指定的逻辑 ID 与参数名：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "<集群名称参数>": { "Type": "String" },
    "<集群类型参数>": { "Type": "Number" },
    "<网络模式参数>": { "Type": "Number" }
  },
  "Resources": {
    "<集群逻辑ID>": {
      "Type": "ALIYUN::EDAS::Cluster",
      "Properties": {
        "ClusterName": { "Ref": "<集群名称参数>" },
        "ClusterType": { "Ref": "<集群类型参数>" },
        "NetworkMode": { "Ref": "<网络模式参数>" }
      }
    },
    "<集群查询逻辑ID>": {
      "Type": "DATASOURCE::EDAS::Clusters",
      "Properties": {},
      "DependsOn": "<集群逻辑ID>"
    }
  },
  "Outputs": {
    "<集群ID输出>": {
      "Value": { "Fn::GetAtt": ["<集群逻辑ID>", "ClusterId"] }
    },
    "<集群列表输出>": {
      "Value": { "Fn::GetAtt": ["<集群查询逻辑ID>", "ClusterIds"] }
    }
  }
}
```

- 示例引用的参数须在 `Parameters` 中声明，值由调用方提供；integer 属性（`ClusterType`、`NetworkMode`）对应 `Type` 为 `Number` 的参数，string 属性对应 `String` 参数。
- 选择 VPC 网络（`NetworkMode=2`）时，须按条件依赖在集群 `Properties` 中补充 `VpcId`；示例未预填，避免主动补齐可选默认值。
- 数据源查询条件全部可选，`Properties` 可为空对象；需要按命名空间或资源组过滤时补充 `LogicalRegionId` 或 `ResourceGroupId`，需要刷新策略时补充 `RefreshOptions`（取值限 `Always` / `Never`）。
- `DependsOn` 用于显式声明先创建集群再执行查询，仅在需要该顺序时声明。
- 可验证性：示例中的资源类型名与属性名均与上文官方字段一致；交付前按下文清单完成离线校验并通过 ROS 模板校验。

## 典型场景：参数化创建部署分组（最小完整模板）

适用条件：目标 EDAS ECS 集群应用已存在，调用方能提供其应用 ID 与期望的分组名称，模板只需创建一个部署分组并回传分组标识；本例不涉及集群创建或数据源查询。下例的逻辑 ID、参数名与输出名为本示例指定命名；业务模板交付时若用户另有指定，按用户命名逐字保留并同步所有引用，不得用示例名称替代。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryAppId": { "Type": "String" },
    "PrimaryGroupName": { "Type": "String" }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::EDAS::DeployGroup",
      "Properties": {
        "AppId": { "Ref": "PrimaryAppId" },
        "GroupName": { "Ref": "PrimaryGroupName" }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": { "Fn::GetAtt": ["Primary", "Id"] }
    }
  }
}
```

- 输入说明：`PrimaryAppId`（`String`）提供 `Properties.AppId`，即 EDAS 应用 ID；`PrimaryGroupName`（`String`）提供 `Properties.GroupName`，长度须在 1～64 个字符之间，空字符串或超长值会被拒绝。两个参数均无默认值，全部由调用方在调用时提供。
- 资源 `Primary` 显式写出 `Properties`，且只含 `AppId`、`GroupName` 两个必填属性，未添加可选属性、`DependsOn` 或条件。
- 输出说明：`PrimaryResult` 用 `{"Fn::GetAtt": ["Primary", "Id"]}` 取部署分组标识；`Id` 在该资源可用输出属性列表内，被取属性的目标必须是已声明资源 `Primary`，不能改为参数或伪参数；`Ref` 目标均为已声明参数。
- 需要同时输出所属应用 ID 或分组名时，可增加输出项，分别取该资源的 `AppId`、`GroupName`；需要条件创建时按「模板编写纪律」为资源与输出声明同一 `Condition`，不要改动本例已指定的名称与表达式。
- 可验证性：示例中的类型名、属性名与输出名均与上文官方字段一致；示例仅完成模板生成与离线校验，不代表应用存在性、库存、权限、部署或运行时健康已验证。

## 易错点与必要校验

易错点：

- 混淆 `ClusterId`（`ALIYUN::EDAS::Cluster` 输出，单数）与 `ClusterIds`（`DATASOURCE::EDAS::Clusters` 输出，复数列表）；`Fn::GetAtt` 时按所属资源核对，属性名区分大小写。
- `LogicalRegionId` 同时出现在两个资源中，但文档口径不同：集群侧为自定义命名空间 RegionId（格式 `物理地域:自定义命名空间标识`），数据源侧为命名空间 ID；按所属资源文档填写。
- 类型易错：`ClusterType`、`NetworkMode`、`OversoldFactor` 为 integer（JSON 中不加引号），不要当作字符串或用 `String` 参数传值；`RefreshOptions` 为 string 枚举（JSON 中加引号）。
- `NetworkMode=2` 时漏写 `VpcId`：该字段在 schema 中标注可选，但此条件下必填。
- `OversoldFactor`、`RefreshOptions` 填写 AllowedValues 之外的取值会被拒绝。
- 对参数或伪参数使用 `Fn::GetAtt`，或使用不在输出属性列表中的属性名。
- 把数据源查询结果当作同模板新建的单个集群。
- `ALIYUN::EDAS::DeployGroup` 的 `GroupName` 为空或超过 64 个字符会被长度约束拒绝；`AppId`、`GroupName` 是 string，误用 `Number` 参数或数字字面量会类型不匹配。
- 混用部署分组的输出 `Id`（分组标识）与 `AppId`（所属应用 ID），或把集群 `ClusterId` / `ClusterIds` 当作 `AppId` 填入；部署分组 ID 的输出属性名是 `Id`，不要使用摘要未列出的自造名称（如 `DeployGroupId`）。
- 输出引用了受条件控制的资源，却未给输出声明一致的条件。

必要校验（离线，交付前逐项检查）：

1. 模板为合法 JSON，且含 `ROSTemplateFormatVersion: "2015-09-01"`。
2. 资源类型名、属性名与官方文档一致；必填项齐全，条件依赖（`NetworkMode=2` → `VpcId`）满足。
3. 取值符合文档口径与约束：`ClusterType` 按文档取值 1/2/3，`NetworkMode` 按文档取值 1/2；`OversoldFactor` ∈ {2, 4, 8}、`RefreshOptions` ∈ {Always, Never}（AllowedValues 硬约束）。
4. `Ref` / `Fn::GetAtt` 目标均已声明且合法，属性名在对应资源输出属性列表内。
5. 用户指定的逻辑 ID、参数名与引用表达式逐项核对，未被改名、加后缀或替换。
6. 通过 ROS 模板校验；校验通过仅代表模板结构与引用正确，不代表部署或运行时状态已验证。
7. 涉及 `ALIYUN::EDAS::DeployGroup` 时，`AppId`、`GroupName` 均已提供且为 string（对应 `String` 参数），`GroupName` 长度在 1～64 之间，`Fn::GetAtt` 属性取自 `AppId` / `GroupName` / `Id`。
8. 声明了 `Conditions` 时，用户要求的每个条件均已逐项写入；受控资源与引用它的输出使用同一 `Condition` 且指向已声明条件，条件表达式的函数与操作数顺序与用户要求逐项一致。

## 官方来源

- `ALIYUN::EDAS::Cluster`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-edas-cluster#concept-2454976
- `DATASOURCE::EDAS::Clusters`：https://help.aliyun.com/zh/ros/developer-reference/datasource-edas-clusters#concept-4537355
- `ALIYUN::EDAS::DeployGroup`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-edas-deploygroup#concept-2454932

字段与约束依据上述官方文档的离线属性摘要（GetResourceType）核对；来源 URL 仅记录出处。摘要未覆盖或存在版本差异的字段，以编写时查询的官方 schema 为准。
