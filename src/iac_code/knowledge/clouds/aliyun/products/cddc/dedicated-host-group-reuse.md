# 复用与查询已有专属主机组

本页覆盖 `DATASOURCE::CDDC::DedicatedHostGroup` 的查询与复用判断，字段与输出以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-cddc-dedicatedhostgroup)及其 `GetResourceType` schema 为准。

## 什么时候用它

该数据源按 ID 读取**已存在**的专属主机组，是只读资源，不会创建主机组；ID 不存在时查询失败，不会自动建组。按场景取舍：

- 巡检与容量判断（主机数、实例数、CPU/内存/磁盘分配与使用率），或为主机下单提供取值来源（主机组 ID、VPC、可用区、引擎）：声明数据源，配合 `ALIYUN::CDDC::MyBase` 使用，见[规划主机下单与计费](knowledge://clouds/aliyun/products/cddc/mybase-ordering.md)。只想读取信息时不必声明 MyBase。
- 主机组由本栈其他资源创建：直接引用该资源的 ID 输出或写 `DependsOn` 即可保证顺序，不必再挂数据源。
- 只需把一个已知 ID 传给主机资源：可以只用 `String` 参数加 `Ref`。数据源的额外价值是取回 `VpcId`、`ZoneIdList`、`Engine` 等派生信息，并让主机组是否存在在查询时暴露出来。

## 查询输入与刷新策略

`Properties.DedicatedHostGroupId` 必填（string），是要查询的已有主机组 ID，通常用 `Ref` 绑定调用方提供的字符串参数。可选的 `Properties.RefreshOptions` 控制栈更新时的刷新策略，合法值 `Always`、`Never`：`Always` 每次刷新，`Never` 表示栈更新时从不刷新该数据源；默认值未在官方摘要中给出（待确认）。依赖主机组最新网络或容量数据做决策时用 `Always`；希望更新行为稳定、避免外部变更引起下游被动漂移时用 `Never`；需要确定行为时显式写入。需要按环境开关查询时，可在该资源上挂 `Condition`，见下方片段二。

## 输出能用来做什么

`Fn::GetAtt` 的输出名必须逐字使用官方拼写，按决策用途分组：

- **标识与归属**：`DedicatedHostGroupId`、`VpcId`、`Engine`、`ZoneIdList`。下单时最常引用的是 `DedicatedHostGroupId`（回传 MyBase）与 `VpcId`（保持网络一致）；`Engine` 与主机的 `Engine` 对齐，避免主机组与新建主机引擎不一致。
- **规模与水位**：`HostNumber`、`InstanceNumber`、按主机类型统计的 `DedicatedHostCountGroupByHostType`，以及 CPU/内存/磁盘各自的分配率、已分配量与使用率指标，可据此判断是否继续向该主机组投放实例；这类输出用于选型和容量核对，不是主机资源的输入。
- **运维策略**：`AllocationPolicy`、`DeployType`、`HostReplacePolicy`、`OpenPermission`、`BastionInstanceId`，反映主机组的分配策略、部署方式、主机替换策略、开放权限与堡垒机配置；下单前核对这些策略是否符合预期，避免主机加入后运维行为与设想不一致。

完整输出清单（含 `DedicatedHostGroupDesc`、`Category`、`CreateTime`、`Text` 等描述性输出）见官方定义页，取值前逐字对照，不要凭记忆增删属性名。

## 挂载依赖的两种表达

只有挂载已有主机组时才存在顺序要求：主机组必须已存在，或由同一模板中的其他资源先行创建。`DedicatedHostGroupId` 在 MyBase 中是可选属性，不挂载时无此依赖，数据源也不是 MyBase 的必配资源。

- **引用传递**：把主机组 ID（参数或数据源输出）写进 MyBase 的 `Properties.DedicatedHostGroupId`，`Ref` / `Fn::GetAtt` 引用同模板已声明资源会自动形成隐式依赖，ROS 先解析被引用方，见下方片段一；已有引用传递时不必重复添加 `DependsOn`。
- **显式 `DependsOn`**：没有属性引用但存在创建顺序要求时（例如主机组由模板内其他资源创建），在 MyBase 上写指向该资源的 `DependsOn`。创建型主机组的资源类型未在提供的官方摘要中覆盖（待确认），需要同栈新建主机组时先查 ROS 资源目录与 `GetResourceType` 确认类型与属性，不要凭名称臆造。

## 类型匹配与易错命名

- 数据源输出的类型未在摘要中给出（待确认）。`ZoneIdList` 按名称推断为列表，而 MyBase 的 `Properties.ZoneId` 是单个字符串，**不能整体直传**；选取单个可用区须用官方支持的列表选取函数，用法以官方文档为准。其余输出与目标属性的类型也须逐项核对。
- `VpcId` 在 MyBase 中是必填**输入属性**，在数据源中是**输出属性**；名称相同不代表层级或角色相同。
- 数据源输出 `DedicatedHostGroupDesc` 与 MyBase 输入属性 `DedicatedHostGroupDescription` 是两个不同字段，不可混用。
- 数据源输出同时存在 `CpuAllocateRation` 与 `CpuAllocationRatio`、`MemAllocateRation` 与 `MemAllocationRatio`、`DiskAllocateRation` 与 `DiskAllocationRatio`：均为合法输出名，拼写相近但不可互换，不得自行“纠正”成看起来更规范的那个，必须逐字对照官方列表。

## 最短局部片段

片段一：引用传递形成隐式依赖（MyBase 的其余必填属性仍需补齐）。

```json
{
  "<数据源逻辑ID>": {
    "Type": "DATASOURCE::CDDC::DedicatedHostGroup",
    "Properties": {"DedicatedHostGroupId": {"Ref": "<参数名>"}}
  },
  "<集群逻辑ID>": {
    "Type": "ALIYUN::CDDC::MyBase",
    "Properties": {
      "DedicatedHostGroupId": {"Fn::GetAtt": ["<数据源逻辑ID>", "DedicatedHostGroupId"]}
    }
  }
}
```

片段二：按参数值开关查询与输出。条件用 `Fn::Equals`，第一个操作数是 `{"Ref": "<参数名>"}`，第二个是允许值字面量；参数用 `AllowedValues` 限定取值；引用带条件资源的输出也要挂同一条件，避免无条件引用。需要同时购买主机时，把 `ALIYUN::CDDC::MyBase` 资源挂同一条件，并用数据源输出回填 `DedicatedHostGroupId`、`VpcId` 等属性，主机仍须补齐全部必填输入。

```json
{
  "Conditions": {"<条件名>": {"Fn::Equals": [{"Ref": "<参数名>"}, "<允许值>"]}},
  "Resources": {
    "<数据源逻辑ID>": {
      "Type": "DATASOURCE::CDDC::DedicatedHostGroup",
      "Condition": "<条件名>",
      "Properties": {"DedicatedHostGroupId": {"Ref": "<主机组ID参数名>"}}
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": {"Fn::GetAtt": ["<数据源逻辑ID>", "VpcId"]}
    }
  }
}
```

两例都是非完整模板的占位符片段，其中的逻辑 ID、参数名、条件名与输出名不得固化到业务模板。
