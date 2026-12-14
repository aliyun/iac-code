# ASK 集群配置迁移与既有资源保护

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。本页覆盖 `ALIYUN::CS::ASKCluster` 的两类变更场景：把线上 ACK Serverless 集群纳入 ROS 栈管理，以及经栈更新调整既有集群配置。创建期选型、网络成对约束与 `ZoneId` 自动建网见[创建集群](knowledge://clouds/aliyun/products/cs/cluster-creation.md)，本页不重复。字段事实依据[官方 ASKCluster 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-askcluster)的逐属性「允许更新」标注。

## 何时采用与纳管前提

- 栈负责新建或配置 Serverless 集群时用 `ALIYUN::CS::ASKCluster` 资源本身；只需定位集群、读取运行详情或凭证时用只读数据源，见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。只补装组件、部署应用时不要改动集群资源，分别见[安装集群组件](knowledge://clouds/aliyun/products/cs/cluster-addons.md)与[部署容器应用](knowledge://clouds/aliyun/products/cs/cluster-application.md)。
- 纳管后模板即成为该集群配置的变更入口。纳管前先核对模板声明与集群实际配置一致（名称、可用区、交换机、安全组、公网访问开关等）：不可更新属性上的差异不会被栈更新「纠正」，而会在下次更新时触发资源替换。先消除模板与现实的偏差，再提交栈操作。
- 复用既有网络纳管时按集群实际网络填写 `VpcId` 与 `VSwitchIds`，不试图经栈更新换网；成对约束与自动建网条件见[创建集群](knowledge://clouds/aliyun/products/cs/cluster-creation.md)。

## 原地更新与重建的分界

官方属性表逐属性标注「允许更新」，迁移中最常触碰的属性分为两类：

- 可原地更新，栈更新直接生效、不替换集群：`KubernetesVersion`（集群版本）、`ResourceGroupId`（资源组）、`Tags`（标签）、`DeleteOptions`（集群关联资源的删除选项），官方属性表对以上各项均标注「允许更新」。`DeletionProtection`（删除保护开关）的标注存在快照差异：本页依据的官方摘录标注「允许更新」，而[当前中文官方页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-askcluster)将其标为不可更新；执行前以当时的属性表或 `ROS/GetResourceType` 复核，无法确认时按不可更新兜底，不经栈更新改动该值，见下文删除保护一节。
- 不可更新，修改会触发资源重建：`Name`、`ZoneId`、`VSwitchIds`、`SecurityGroupId`、`EndpointPublicAccess`（公网 API Server 访问开关）、`TimeZone`、`Addons`（建群初始组件）、`ServiceDiscoveryTypes`（服务发现方式）；同表还标注 `ClusterSpec`、`EncryptionProviderKey`、`VpcId`、`ServiceCidr`（描述明确创建成功后不能修改）、`SnatEntry`、`PrivateZone` 不可更新。
- 文档页语法未列出、仅出现在类型摘要中的属性（如 `IpStack`、`MaintenanceWindow`）按目标类型定义单独核对，不据文档页缺失断定属性不存在。以上均为部分清单，不构成完整结论；执行变更前按[字段核对与资料查询](knowledge://clouds/aliyun/products/cs/schema-lookup.md)复核当前官方属性表或 `ROS/GetResourceType`，不凭记忆断言可否原地更新。官方文档页快照可能滞后或存在行缺失：执行时看到的标记与本页分类不一致时，以当时的属性表或 `ROS/GetResourceType` 结果为准，涉及生产集群的变更先按替换风险兜底评估再提交。

由此得到的变更路径判断：

- 只改可更新项：直接走栈更新。版本升级用 `KubernetesVersion` 原地完成，升级前确认目标版本与在用组件兼容。
- 修改任一不可更新项都会让 ROS 先删除再重建集群：新 `ClusterId`、集群内应用与数据迁移、下游引用与凭证重指向、业务停机窗口都要先评估。这类改动不能当作普通栈更新提交；确需变更时优先走新建目标配置集群、迁移业务、再下线旧集群的路径，而不是原地改属性触发替换。
- 网络项（`ZoneId`、`VSwitchIds`、`SecurityGroupId`）与公网入口开关（`EndpointPublicAccess`）都不可更新，须在建群或纳管前定案，之后不能经栈更新换网或开关公网入口。纳管既有集群时按集群实际的公网开关填写，省略属性会按官方默认值生效、不能代替实际配置（ASK 默认 `true`，见[创建集群](knowledge://clouds/aliyun/products/cs/cluster-creation.md)）；想收敛既有集群的公网 API Server 暴露面，不能靠一次栈更新完成，须按上面的替换风险与迁移路径评估；集群侧能否单独调整公网端点，从[ACK 产品文档](https://help.aliyun.com/zh/ack/)的集群访问相关操作文档核对，本页不推断。
- `Addons` 只承载建群时的初始组件；建群后补装或调整组件用 `ALIYUN::CS::ClusterAddons`，见[安装集群组件](knowledge://clouds/aliyun/products/cs/cluster-addons.md)，不要为此回改集群资源触发重建。`ServiceDiscoveryTypes` 的服务发现方式同理须在建栈前定案。
- 规格切换（`ClusterSpec`，标准版与 ACK Pro 之间）同样不可原地更新，按替换风险与迁移路径评估，不能视为一次普通升配。
- 托管版、边缘托管版与 ASK 的可更新集合不同，跨类型不套用本页清单，按各自官方属性表核对，见[创建集群](knowledge://clouds/aliyun/products/cs/cluster-creation.md)与[创建边缘托管版集群](knowledge://clouds/aliyun/products/cs/edge-cluster-creation.md)。

## 删除保护与关联资源去留

- `DeletionProtection` 写在集群资源的 `Properties` 内，默认 `false`，即默认允许通过控制台或 API 删除集群。纳管既有生产集群时显式置 `true`（可经参数传入），防止经控制台或 API 误删；开启后不能通过控制台或 API 删除集群。该属性的「允许更新」标注存在快照差异（见上文分界一节）：执行时属性表或 `ROS/GetResourceType` 标注可更新时，纳管后补开、下线前关闭可经栈更新原地完成，不替换集群；标注不可更新或无法确认时，开关保护改经控制台或集群 API 完成，模板取值与集群实际保持一致且不再经栈更新改动该值，避免触发替换。仍建议随纳管模板一次性写入保护开关，不要把生产集群的保护留到后续更新再补。
- 计划内下线（含删栈）时先关闭保护再执行删除：按当时属性表确认该项可原地更新时，经一次栈更新把 `DeletionProtection` 改回 `false`（不替换集群），再执行删栈；标注不可更新或无法确认时，先经控制台或 API 关闭保护后删栈，不经栈更新改动该值。保护开启时直接删栈会失败，不要绕过保护操作。
- `DeleteOptions`（List，允许更新）只在删除集群资源时生效，逐项声明关联资源随删还是保留。每项两个子属性：`ResourceType` 指定资源类别，`DeleteMode` 取 `delete`（随集群删除）或 `retain`（保留）。
- 官方 ASK 文档列出的类别与默认行为并不统一：`SLB`（由 Service 创建的 SLB）默认删除、可改保留；`ALB`（ALB Ingress Controller 创建的 ALB）、`SLS_Data`（集群日志 Project）、`SLS_ControlPlane`（控制平面日志 Project）、`PrivateZone`（ASK 创建的 PrivateZone）默认保留、可改删除。这些是文档列出的类别，不是完整校验白名单，新增类别与默认值以[官方 DeleteOptions 属性定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-askcluster)为准。
- 由此产生的两类风险都要在纳管或建群时定案，不留到删栈时临时决定：`SLB` 默认随删会连带回收线上 Service 的对外入口，仍被业务使用的入口必须显式写 `retain`；默认保留的类别则可能留下无人管理、继续计费的残留资源，需要保留的资源要另行接管或清理。对每一类显式写 `DeleteMode`，不依赖默认行为。最短写法：

```json
"DeleteOptions": [{"ResourceType": "SLB", "DeleteMode": "retain"}]
```

## 栈更新前核对清单

1. 逐项比对本次模板改动与上文可更新/不可更新分类；命中不可更新项即停下，先完成替换风险评估与迁移方案，不混入常规更新。
2. 核对参数绑定确实作用于目标集群属性、未误用另一资源的输入，排查方法见[字段核对与资料查询](knowledge://clouds/aliyun/products/cs/schema-lookup.md)。
3. 确认纳管的生产集群已显式设置 `DeletionProtection: true`；尚未开启时，先确认执行时属性表标注可更新，再经本次栈更新原地补开；标注不可更新或无法确认时经控制台或 API 开启，模板取值与实际一致。
4. 确认 `DeleteOptions` 未被顺带改动，每类关联资源的 `DeleteMode` 与既定方案一致，尤其确认默认随删的 `SLB` 是否需要改为 `retain`。
5. 若已接受替换路径，确认下游应用、授权与 kubeconfig 数据源使用的 `ClusterId` 将同步重指向新集群。

## 删栈前核对清单

1. 确认集群内业务已迁移或可下线，应用与数据的备份或迁移已完成；删栈删除集群并按选项处理关联资源，不等于应用已安全下线。
2. 按 `DeleteOptions` 逐类复核保留/删除决定：未声明的类别按官方默认行为处理（`SLB` 默认随删），确认没有仍被依赖的入口或资源被连带删除；已删除的关联资源无法在删栈后补救恢复。选择保留的资源在集群删除后不再由本栈管理，安排好接管或清理。
3. 先关闭 `DeletionProtection`（见上文），再执行删除。
4. 确认下游资源栈、输出与脚本不再依赖该集群的 `ClusterId` 或凭证类返回值；复用既有网络、安全组时确认这些资源不属于本栈、删栈不会连带回收，同栈创建的网络资源按各自资源的删除策略处理。

出现类型或输出错误时，分别核对创建资源与只读查询各自支持的返回属性：`ASKCluster` 常用返回为 `ClusterId`、`TaskId`（经 `Fn::GetAtt` 读取，不以 `Ref` 引用资源自身代替），完整返回清单见[创建集群](knowledge://clouds/aliyun/products/cs/cluster-creation.md)；运行详情由 `DATASOURCE::CS::KubernetesCluster` 提供，两类返回属性不互相套用，见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。

官方依据：[ASKCluster 资源定义（含逐属性「允许更新」标记与 DeleteOptions 属性）](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-askcluster)、[ACK 产品文档](https://help.aliyun.com/zh/ack/)。
