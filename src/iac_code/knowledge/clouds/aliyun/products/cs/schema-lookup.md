# 字段核对与资料查询

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。本页用于处理 CS 与 ACK Template 的字段缺口、部分取值和官方资料冲突；不用于验证云端部署结果。

## 查询顺序

1. 先确认目标 ROS 类型；集群、节点池、授权与数据源的 schema 相互独立，不跨类型套用。
2. 再读取本产品对应专题。已覆盖且未标注版本或地域差异的判断可直接采用，无需为这些结论联网抓取官方原文；来源 URL 仅用于追溯出处。
3. 专题未覆盖、标注随版本或地域变化、或存在冲突的字段，查目标资源官方 ROS 文档，重点核对必填、条件必填、类型、枚举、嵌套路径与返回属性。
4. 文档仍不明确时，用 `ROS/GetResourceType` 查询目标类型元数据；它适合确认字段名、层级和返回值，不是云端部署结果验证。
5. 仍无法确认时说明缺口，不猜测字段、默认值或部署能力。

## 冲突与部分取值处理

- 官方资源文档适合确认语义与条件；`GetResourceType` 适合确认机器可读的 schema 细节。两者冲突时，以当前目标资源类型定义与同页示例共同核对，不要只按 API/SDK 参数名推断 ROS 属性。
- 官方样例只给出部分取值时，称为常见示例并链接官方完整定义，不能写成完整枚举或校验白名单。例如 `AnyCluster.ClusterConfig` 内部键、节点池磁盘类型、授权角色名和数据源筛选值都应按目标 schema 处理。
- 已知文档差异保留“先核对目标资源定义”的处理方式，不臆测统一结论：`ClusterNodePool.InternetMaxBandwidthOut` 属性表标注 1~100 而同页示例使用 `0`；`GrantPermissions.UserId` 的 RAM 用户/角色表述不一致；`AssociationPropertyMetadata.KubernetesVersion` 的自动选择键在取值表与示例中存在拼写差异。
- 资料接口（如 `ROS/GetResourceType`）或官方文档页抓取出现临时不可用、名称解析失败等网络错误时，先短暂等待后原样重试同一查询或 URL 一次；仍失败再改用另一官方入口或本知识库已核对的离线结论继续，并如实报告临时失败，不据此判定接口不受支持或文档、资源、字段不存在，也不反复重试同一失败请求。确定性字段错误应先修正查询对象本身，而不是反复重试。
- 字段核对通过只证明静态结构与引用关系符合资料，不代表云端资源已创建、权限已生效、库存可用或应用已部署。

## 参数必填性与字段取舍

- 参数的必填由不设置 `Default` 表达：无默认值的参数在创建资源栈时必须提供取值。官方 `Parameters` 语法中的 `Required` 字段仅影响控制台前端展示，不参与校验；调用方未明确要求时不要把 `Required` 写入参数定义，也不要把写了 `Required: true` 当作参数必填的必要条件。见[ROS 参数（Parameters）语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
- 参数定义只保留调用方明确要求的字段（类型、取值约束、遮蔽与元数据等），不追加未要求的展示类字段。出现输入参数问题时，先逐个资源核对属性的实际绑定、参数类型与下游引用，确认没有误用另一资源的输入，再检查是否多写了未要求的字段；确定性字段错误修正模板本身，不反复重试。

## 资料入口

- [ROS GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)
- [ManagedKubernetesCluster](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-managedkubernetescluster)
- [ManagedEdgeKubernetesCluster](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-managededgekubernetescluster)
- [ClusterNodePool](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusternodepool)
- [ASKCluster](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-askcluster)
- [AnyCluster](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-anycluster#concept-2493842)
- [GrantPermissions](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-grantpermissions)
- [ClusterUserKubeconfig](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusteruserkubeconfig)
- [KubernetesClusters](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-kubernetesclusters)
- [KubernetesCluster 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-kubernetescluster)
- [ClusterNodePools](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusternodepools#concept-c5298c7)
- [ClusterApplicationResources](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusterapplicationresources)
- [ClusterApplication](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusterapplication)
- [ApplicationDeployment](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-applicationdeployment)
- [ClusterHelmApplication](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusterhelmapplication)
- [ClusterAddons](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusteraddons)
- [AssociationProperty 取值表](https://help.aliyun.com/zh/ros/cs-resources)
