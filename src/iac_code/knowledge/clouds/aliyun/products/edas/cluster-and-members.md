# EDAS 集群创建、查询与 ECS 导入

本页覆盖 `ALIYUN::EDAS::Cluster`、`ALIYUN::EDAS::ClusterMember`、`DATASOURCE::EDAS::Clusters` 的选型、约束与易错边界；属性均位于 `Resources.<逻辑ID>.Properties` 下，输出经 `Fn::GetAtt` 获取。

## 创建集群：ALIYUN::EDAS::Cluster

- 必填：`ClusterName`（string）、`ClusterType`（integer，文档取值 `1`=Swarm、`2`=ECS、`3`=Kubernetes）、`NetworkMode`（integer，`1`=经典网络、`2`=VPC）；`NetworkMode=2` 时 `VpcId` 必填。
- 可选：`LogicalRegionId`（自定义命名空间 RegionId，格式 `物理地域:自定义命名空间标识`，命名空间须已存在）、`OversoldFactor`（AllowedValues `[2, 4, 8]`，对应 1:2、1:4、1:8；原文仅适用于 Docker CPU 集群超卖，其他集群类型的适用性以官方文档核实）、`ResourceGroupId`。
- `ClusterType`、`NetworkMode` 摘要未给出 AllowedValues 硬约束，取值口径以官方文档为准；integer 属性用 `Number` 参数、string 属性用 `String` 参数，不要把数字写成字符串。
- 可用输出仅限：`ClusterId`、`ClusterName`、`ClusterType`、`IaasProvider`。
- 摘要未给出各属性默认值，不得写入臆造默认值。

## 导入 ECS：ALIYUN::EDAS::ClusterMember

只把 `InstanceIds` 指定的已有 ECS 实例导入 `ClusterId` 指定的已有集群；不创建集群，也不创建或购买实例。

- 必填：`ClusterId`（string）、`InstanceIds`（list，约束 `{"Length": {"Min": 1}}`，空数组会被拒绝；用 `Json` 参数承载 JSON 数组，不要用 `String` 参数或逗号拼接字符串代替）、`Password`（string）。`Password` 官方描述提及已购 ECS 的设置可继续沿用，但摘要标注必填，能否在特定条件下省略未确认，不得默认可省略。
- `ClusterId` 可引用同模板集群资源的 `ClusterId` 输出（形成隐式依赖），或由调用方经 `String` 参数提供；不得填入 `AppId` 或数据源的 `ClusterIds` 列表。
- 可用输出仅限：`ClusterId`、`ClusterMemberIds`、`EcuIds`、`InstanceIds`；`EcuIds` 与 `ClusterMemberIds` 是不同属性，不得自造名称（如 `MemberIds`）。输出列表项的嵌套结构未展开，引用内部字段前查官方 schema。
- 引用受条件控制的集群时，成员资源与回传其输出的输出项须声明同一 `Condition`；集群 ID 经参数提供时，成员资源可独立受条件控制。条件不放宽必填性，条件为真时三个必填项仍须齐全。
- 摘要未说明 Swarm/ECS/Kubernetes 集群导入 ECS 的支持差异，也未给出实例与集群的地域、网络匹配要求；选型时查官方文档，不得假定所有集群类型都支持导入。
- 最小片段（占位符按用户指定命名替换）：

```json
"Properties": {
  "ClusterId": { "Fn::GetAtt": ["<集群逻辑ID>", "ClusterId"] },
  "InstanceIds": { "Ref": "<实例列表Json参数>" },
  "Password": { "Ref": "<密码String参数>" }
}
```

## 查询集群清单：DATASOURCE::EDAS::Clusters

只查询不创建。查询条件全部可选，最小 `Properties` 为空对象。

- 已确认的过滤条件：`LogicalRegionId`（命名空间 ID）、`ResourceGroupId`（资源组 ID）；摘要未列出按集群名或集群 ID 过滤，不能假定结果只含某个特定集群。
- `RefreshOptions`（string，可选）：堆栈更新时的刷新策略，AllowedValues `Always`、`Never`；`Never` 表示更新时不刷新；默认值与 `Always` 的完整语义未确认，查官方 schema。
- 输出：`ClusterIds`（ID 列表）、`Clusters`（详情列表）；`Clusters` 列表项子字段未展开，引用前查官方文档确认完整属性路径。
- 与新建集群无引用关系时不形成隐式依赖；需要查询晚于集群创建时用 `DependsOn` 显式声明。

## 参数要点与易错边界

- 敏感输入（如 `Password`）仅在用户要求时于对应参数定义内、与 `Type` 同级写 `"NoEcho": true`，不改变必填性与取值约束。
- `Required` 仅影响控制台前端必填展示，不参与参数校验；实际必填性由未设 `Default` 保证。两者语义见[官方模板参数文档](https://help.aliyun.com/zh/ros/user-guide/parameters)。
- 混淆 `ClusterId`（单值）与 `ClusterIds`（列表）；`LogicalRegionId` 在集群侧为自定义命名空间 RegionId、数据源侧为命名空间 ID，按所属资源口径填写。
- `NetworkMode=2` 漏写 `VpcId`；`OversoldFactor`、`RefreshOptions` 超出 AllowedValues 的取值会被拒绝。
- `Fn::GetAtt` 只能取已声明资源的合法输出属性，不能对参数或伪参数使用；`Ref` 目标是已声明资源、参数或支持的伪参数，两者不得混用。

## 官方来源

- [ALIYUN::EDAS::Cluster](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edas-cluster#concept-2454976)
- [ALIYUN::EDAS::ClusterMember](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edas-clustermember#concept-2454966)
- [DATASOURCE::EDAS::Clusters](https://help.aliyun.com/zh/ros/developer-reference/datasource-edas-clusters#concept-4537355)

字段依据上述官方文档的离线 GetResourceType 属性摘要核对；未覆盖字段以编写时查询的官方 schema 为准。
