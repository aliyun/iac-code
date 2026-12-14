# 查询既有集群与节点池（DATASOURCE::CS::KubernetesClusters / DATASOURCE::CS::ClusterNodePools）

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。

两个数据源都只读，不创建、修改或删除资源。已知集群 ID 或要求以参数传入时直接声明参数并 `Ref`，不追加多余查询；只给出名称、形态等筛选条件、需要先定位既有集群时用 `DATASOURCE::CS::KubernetesClusters`；要列出某个集群下的节点池时用 `DATASOURCE::CS::ClusterNodePools`，它必须先取得 `ClusterId`，查询范围限定在单个集群内。创建与管理节点池仍用 [ALIYUN::CS::ClusterNodePool](knowledge://clouds/aliyun/products/cs/cluster-node-pool.md)，资源与数据源的属性集和返回结构不得混用。

## 定位既有集群：KubernetesClusters

- 全部属性均为可选过滤项（String，可更新），且仅有 `ClusterType`、`ClusterSpec`、`Profile`、`Name`、`RefreshOptions` 五个；没有 `Ids` / `NameRegex` 之类属性，不要按其他数据源的惯例臆造过滤字段。
- `ClusterType` 取 `Kubernetes`（专有版）/ `ManagedKubernetes`（托管版，含 Serverless、边缘）/ `Ask`（Serverless）/ `ExternalKubernetes`（注册集群）；查询 Serverless 集群时取值取决于创建时指定的类型。
- `ClusterSpec` 仅在 `ClusterType` 为 `ManagedKubernetes` 时区分规格（`ack.pro.small` / `ack.standard`），`Profile` 仅在同一条件下区分形态（`Default` / `Serverless` / `Edge`）；留空（默认）不按该维度过滤。
- `Name` 为集群名过滤：1~63 字符，可含数字、汉字、英文字母、短划线（-），不能以短划线开头。`RefreshOptions` 取 `Never`（默认）/ `Always`。
- 返回 `ClusterIds`（List，可配合 `Fn::Select` 取出单个集群 ID 供后续引用）与 `Clusters`（List，元素含 `ClusterId`、`Name`、`RegionId`、`State`、`ClusterType`、`ClusterSpec`、`Profile`、`VpcId`、`VSwitchId`、`SecurityGroupId`、`CurrentVersion`、`DeletionProtection` 等字段，完整字段以官方文档为准）。
- 该数据源没有 `Names` 返回值，不得对官方未列出的属性使用 `Fn::GetAtt`。如需按 ID 查询单个集群详情，先查官方数据源列表确认对应类型与字段，不凭惯例臆造类型名。

## 列出节点池：ClusterNodePools

- 适用于以节点池管理工作节点的 ACK 集群。ASK / Serverless 形态不管理 ECS 工作节点、不需要节点池，不要把该查询当作 ASK 的节点信息来源。
- 官方属性表仅两项：`ClusterId`（String，必填）与 `RefreshOptions`（`Never` 不刷新 / `Always` 刷新，仅在用户明确要求时写入，默认行为以目标官方 schema 为准）；同样不要臆造 `Ids` / `NameRegex` 之类过滤字段。
- 集群 ID 的取得顺序：已给出 ID 或要求参数传入时直接 `Ref` 参数；只给出名称等条件时先经 `KubernetesClusters` 查得集群 ID 再引用，不臆造 ID；同栈新建集群时 `Ref` 集群资源或 `Fn::GetAtt` 取其 `ClusterId`，引用即形成隐式依赖，未直接引用时须显式 `DependsOn`。集群 ID 来自参数时集群不在本模板内，不需要也不能写 `DependsOn`。
- 查询需覆盖同栈新建的节点池时，查询必须发生在节点池创建之后：未直接引用节点池资源时，显式 `DependsOn` 指向相应节点池资源。
- 返回 `NodePoolIds`（List，可配合 `Fn::Select` 取出单个节点池 ID）与 `NodePools`（List，详情元素的嵌套字段未逐项列出，需要时查官方数据源文档或 `ROS/GetResourceType` 核实字段名与层级，不得凭 `ALIYUN::CS::ClusterNodePool` 的 `Properties` 或 API/SDK 参数推断返回结构）。
- 不得对官方未列出的返回属性（如单数 `NodePoolId` 或 `Names`）使用 `Fn::GetAtt`；单数 `NodePoolId` 是节点池资源的返回属性，属不同 schema。
- 查询发生在资源栈执行时，仅生成模板与离线校验不代表已取得列表，不预设节点池数量、状态或具体 ID。部署后如需核对，将栈输出与集群详情页或节点池列表 API 的实际返回对照，该步属真实环境确认。

## 官方资料

- https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-kubernetesclusters （英文：https://www.alibabacloud.com/help/en/ros/developer-reference/datasource-cs-kubernetesclusters ）
- https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusternodepools#concept-c5298c7
