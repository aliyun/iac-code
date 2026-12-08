# 企业级分布式应用服务 EDAS

本页位于 `knowledge://clouds/aliyun/products/edas/edas.md`，适用于在阿里云 ROS 原生模板（`ROSTemplateFormatVersion: "2015-09-01"`）中创建 EDAS 集群（`ALIYUN::EDAS::Cluster`）与查询已有集群（`DATASOURCE::EDAS::Clusters`）的模板生成、修改与离线校验。字段、必填项与取值约束依据官方资源文档的离线 GetResourceType 属性摘要核对（见文末「官方来源」）；本页不记录未经核实的参数默认值、部署能力或云端执行结果。摘要未覆盖的字段、嵌套结构与版本差异，编写时应查询目标官方 schema，无法确认时明确说明，不得猜测。本页仅覆盖模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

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

## 模板编写纪律

- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；用户明确指定的模式、版本或规格即使等于服务默认值，也要显式写入对应 ROS 属性。
- 常用可选能力（如 `VpcId`、`ResourceGroupId`、`OversoldFactor`、`LogicalRegionId`、`RefreshOptions`）可按需启用，但须满足上文启用条件与取值约束。
- 每个资源显式写出 `Properties` 对象；属性名、类型与取值以所属资源的官方文档为准。
- 修改边界：本页资源约束只适用于涉及的 EDAS 资源，不得据此删除或改写既有非目标资源。
- 嵌套字段须写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 参数元数据：`AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，仅在用户明确要求时按指定字段和值填写。
- 条件创建：需要按参数取值决定资源或输出是否创建时，使用 `Conditions`（如 `Fn::Equals` 比较参数引用与目标值），并在对应资源/输出上声明 `Condition`。
- 场景中的取值选择（如某种 `ClusterType` 或 `NetworkMode`）只是该场景的取值，不构成产品全局限制。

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

## 易错点与必要校验

易错点：

- 混淆 `ClusterId`（`ALIYUN::EDAS::Cluster` 输出，单数）与 `ClusterIds`（`DATASOURCE::EDAS::Clusters` 输出，复数列表）；`Fn::GetAtt` 时按所属资源核对，属性名区分大小写。
- `LogicalRegionId` 同时出现在两个资源中，但文档口径不同：集群侧为自定义命名空间 RegionId（格式 `物理地域:自定义命名空间标识`），数据源侧为命名空间 ID；按所属资源文档填写。
- 类型易错：`ClusterType`、`NetworkMode`、`OversoldFactor` 为 integer（JSON 中不加引号），不要当作字符串或用 `String` 参数传值；`RefreshOptions` 为 string 枚举（JSON 中加引号）。
- `NetworkMode=2` 时漏写 `VpcId`：该字段在 schema 中标注可选，但此条件下必填。
- `OversoldFactor`、`RefreshOptions` 填写 AllowedValues 之外的取值会被拒绝。
- 对参数或伪参数使用 `Fn::GetAtt`，或使用不在输出属性列表中的属性名。
- 把数据源查询结果当作同模板新建的单个集群。

必要校验（离线，交付前逐项检查）：

1. 模板为合法 JSON，且含 `ROSTemplateFormatVersion: "2015-09-01"`。
2. 资源类型名、属性名与官方文档一致；必填项齐全，条件依赖（`NetworkMode=2` → `VpcId`）满足。
3. 取值符合文档口径与约束：`ClusterType` 按文档取值 1/2/3，`NetworkMode` 按文档取值 1/2；`OversoldFactor` ∈ {2, 4, 8}、`RefreshOptions` ∈ {Always, Never}（AllowedValues 硬约束）。
4. `Ref` / `Fn::GetAtt` 目标均已声明且合法，属性名在对应资源输出属性列表内。
5. 用户指定的逻辑 ID、参数名与引用表达式逐项核对，未被改名、加后缀或替换。
6. 通过 ROS 模板校验；校验通过仅代表模板结构与引用正确，不代表部署或运行时状态已验证。

## 官方来源

- `ALIYUN::EDAS::Cluster`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-edas-cluster#concept-2454976
- `DATASOURCE::EDAS::Clusters`：https://help.aliyun.com/zh/ros/developer-reference/datasource-edas-clusters#concept-4537355

字段与约束依据上述官方文档的离线属性摘要（GetResourceType）核对；来源 URL 仅记录出处。摘要未覆盖或存在版本差异的字段，以编写时查询的官方 schema 为准。
