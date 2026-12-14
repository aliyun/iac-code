# 字段核对与资料查询

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。本页用于处理 CS 与 ACK Template 的字段缺口、部分取值和官方资料冲突；不用于验证云端部署结果。

## 查询顺序

1. 先确认目标 ROS 类型；集群、节点池、授权与数据源的 schema 相互独立，不跨类型套用。
2. 按场景读取对应专题：新建集群读创建专题，纳管既有集群或经栈更新改配置读变更专题，字段缺口才读本页，不必为一次配置通读全部专题。专题已覆盖且未标注版本或地域差异的判断可直接采用，无需为这些结论联网抓取官方原文；来源 URL 仅用于追溯出处。
3. 专题未覆盖、标注随版本或地域变化、或存在冲突的字段，查目标资源官方 ROS 文档，重点核对必填、条件必填、类型、枚举、嵌套路径与返回属性。联网检索只用暴露的文档检索或网页抓取工具，按目标 ROS 类型名精确检索，一次查询解决一个字段问题。
4. 文档仍不明确时，用 `ROS/GetResourceType` 查询目标类型元数据；它适合确认字段名、层级和返回值，不是云端部署结果验证。
5. 仍无法确认时说明缺口，不猜测字段、默认值或部署能力。

## 冲突与部分取值处理

- 官方资源文档适合确认语义与条件；`GetResourceType` 适合确认机器可读的 schema 细节。两者冲突时，以当前目标资源类型定义与同页示例共同核对，不要只按 API/SDK 参数名推断 ROS 属性。
- 官方样例只给出部分取值时，称为常见示例并链接官方完整定义，不能写成完整枚举或校验白名单。例如 `AnyCluster.ClusterConfig` 内部键、节点池磁盘类型、授权角色名和数据源筛选值都应按目标 schema 处理。
- 已知文档差异保留“先核对目标资源定义”的处理方式，不臆测统一结论：`ClusterNodePool.InternetMaxBandwidthOut` 属性表标注 1~100 而同页示例使用 `0`；`GrantPermissions.UserId` 的 RAM 用户/角色表述不一致；`AssociationPropertyMetadata.KubernetesVersion` 的自动选择键在取值表与示例中存在拼写差异。
- 资料接口（如 `ROS/GetResourceType`）或官方文档页抓取出现临时不可用、名称解析失败等网络错误时，先短暂等待后原样重试同一查询或 URL 一次；仍失败即以本知识库已核对的离线结论继续（只在怀疑单页问题时换一次官方入口），并如实报告临时失败，不据此判定接口不受支持或文档、资源、字段不存在，也不反复重试同一失败请求。确定性字段错误应先修正查询对象本身，而不是反复重试。
- 联网失败不是全盘搜索的理由。名称解析失败通常是整个外网入口不可用，换一个 URL 多半同样失败：重试一次后即停止联网尝试，用本页与对应专题已核对的结论加调用方明确给出的属性完成配置，把仍未确认的字段写成已知缺口。不要在运行环境里做 `find /`、跨目录 `grep` 或逐层 `ls` 去找“本地 schema 数据库”，也不要读取校验数据、流水线内部文件或本任务之外的输入；它们不是产品资料来源，既不能替代官方定义，又会显著拉长运行时间。
- 字段核对通过只证明静态结构与引用关系符合资料，不代表云端资源已创建、权限已生效、库存可用或应用已部署。

## 参数必填性与字段取舍

- 参数的必填由不设置 `Default` 表达：无默认值的参数在创建资源栈时必须提供取值。官方 `Parameters` 语法中的 `Required` 字段仅影响控制台前端展示，不参与校验；调用方未明确要求时不要把 `Required` 写入参数定义，也不要把写了 `Required: true` 当作参数必填的必要条件。见[ROS 参数（Parameters）语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
- 参数定义只保留调用方明确要求的字段（类型、取值约束、遮蔽与元数据等），不追加未要求的展示类字段。出现输入参数问题时，先逐个资源核对调用方明确给出的绑定与命名，再核对其余参数的命名规则、参数类型与下游引用，确认没有误用另一资源的输入，然后检查是否多写了未要求的字段；确定性字段错误修正模板本身，不反复重试。
- 调用方给出参数命名约定时，约定覆盖全部外部输入参数，包括未被单独点名的属性；只核对显式点名的参数会漏掉其余参数。资源属性绑定与输出中的下游引用须使用同一组参数名，避免约定名与属性原名混用。参数命名与参数类型是两项独立核对，类型按资源定义的属性类型与调用方约定分别确认。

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
