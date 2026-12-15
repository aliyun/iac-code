# 查询既有集群与节点池

返回[容器服务 Kubernetes 版（ACK / CS）主参考](knowledge://clouds/aliyun/products/cs/cs.md)。本页说明 `DATASOURCE::CS::KubernetesClusters` 与 `DATASOURCE::CS::ClusterNodePools` 的使用时机、依赖与边界；完整过滤字段和返回结构按各自官方数据源文档核对。两者均为只读数据源，不创建或修改资源。

## 何时查询集群列表

`DATASOURCE::CS::KubernetesClusters` 用于按条件定位既有 ACK 集群。已知集群 ID 并由调用方传入时，不需要先声明该数据源；只有按名称、形态、规格等条件定位集群时才使用。已知集群 ID 但需要读取该集群自身的 VPC、交换机、安全组、版本或 Pod 网段等属性时，改用单集群详情查询而不是从列表结果中挑选元素，见[按已知集群 ID 读取单集群详情](knowledge://clouds/aliyun/products/cs/single-cluster-details.md)。

- 官方属性表列出的过滤项为 `ClusterType`、`ClusterSpec`、`Profile`、`Name`、`RefreshOptions`，均为可选。不要添加 `Ids`、`NameRegex` 等官方未列字段。
- `ClusterType` 常见示例包括 `Kubernetes`（专有版）、`ManagedKubernetes`（托管版）、`Ask`（Serverless）、`ExternalKubernetes`（注册集群）；`ClusterSpec` 常见示例包括 `ack.pro.small`、`ack.standard`；`Profile` 常见示例包括 `Default`、`Serverless`、`Edge`。后两者主要用于 `ManagedKubernetes` 场景下细分规格与形态；完整取值和组合条件以[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-kubernetesclusters)为准。
- Serverless 集群可能同时受 `ClusterType` 与 `Profile` 影响，查询前先确认创建时使用的形态值。
- `Name` 过滤常见约束为 1~63 字符，可含数字、汉字、英文字母、短划线，且不能以短划线开头。
- 返回属性为 `ClusterIds`（List）与 `Clusters`（List）。`Clusters` 元素包含集群 ID、名称、状态、类型、规格、形态、VPC、交换机、安全组、版本等常用字段；引用具体字段前按官方返回结构核对，不要使用未列出的 `Names` 等返回属性。

## 何时查询节点池列表

`DATASOURCE::CS::ClusterNodePools` 用于查询单个既有集群下的节点池清单，必须提供 `ClusterId`。它只适用于以节点池管理工作节点的 ACK 集群，不适合 ASK。创建或修改节点池仍使用 `ALIYUN::CS::ClusterNodePool`，字段与条件见[为 ACK 集群创建节点池](knowledge://clouds/aliyun/products/cs/cluster-node-pool.md)。

- `ClusterId` 可以来自调用方参数、本模板集群资源或先用 `DATASOURCE::CS::KubernetesClusters` 查得的集群 ID；只给出名称等筛选条件时先定位集群，不要猜测集群 ID。
- 官方属性表列出 `ClusterId` 与 `RefreshOptions`。`RefreshOptions` 常见示例为 `Never`、`Always`，用于控制栈更新时的数据源刷新；默认行为以目标 schema 为准，仅在需求明确时写入。不要臆造 `Ids`、`NameRegex` 等其他数据源常见的过滤字段。
- 返回属性为 `NodePoolIds`（List）与 `NodePools`（List）。需要单个 ID 时可配合选择函数；`NodePools` 元素字段按官方数据源文档或 `ROS/GetResourceType` 核对，不能按 `ALIYUN::CS::ClusterNodePool` 的属性表推断。不要使用单数 `NodePoolId`，那是节点池资源的返回属性。

## 依赖顺序与易错边界

- 查询既有集群时，集群不在本模板内，不需要为模板外资源添加 `DependsOn`。
- 查询同模板新建集群时，数据源的 `ClusterId` 引用集群资源或其 `ClusterId` 即形成依赖；未直接引用时才显式依赖该集群资源。
- 查询同模板新建节点池时，还必须保证节点池先创建；未直接引用相关节点池资源时显式依赖它们。
- 数据源在资源栈执行时查询。生成模板不能预设集群数量、状态、节点池数量或具体 ID；如需确认，将栈输出与集群详情页或集群 API 的真实返回对照。

## 官方来源

- https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-kubernetesclusters
- https://www.alibabacloud.com/help/en/ros/developer-reference/datasource-cs-kubernetesclusters
- https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusternodepools#concept-c5298c7
- `ROS/GetResourceType`：https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype
