# 部署容器应用

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。本页覆盖 `ALIYUN::CS::ClusterApplication` 的适用条件、依赖、部署与删除决策及输出引用；字段事实依据[官方 ClusterApplication 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusterapplication)与 [GetResourceType 属性摘要](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusterapplication#concept-ae9c567)。

## 何时采用

- 已有目标集群（同栈新建集群资源，或经 String 参数传入既有集群 ID），需要把 Kubernetes YAML 清单实际部署到该集群时，声明 `ALIYUN::CS::ClusterApplication`。该类型执行容器应用部署，不创建集群或节点池，但默认 `RolePolicy` 会自动创建并绑定管理员角色，授权影响见下文；集群创建选型见[创建集群](knowledge://clouds/aliyun/products/cs/cluster-creation.md)。
- 与 `ALIYUN::ACK::Template` 分工不同：后者只把 YAML 保存为编排模板资产，保存模板不代表已部署，见[管理 Kubernetes 编排模板](knowledge://clouds/aliyun/products/cs/kubernetes-template.md)；需要真正把 YAML 应用到集群时用本类型。
- 与 `ALIYUN::CS::ClusterAddons` 分工不同：后者为集群安装组件（如网络插件、日志服务类 addon），本类型部署业务 YAML 清单；安装或调整集群组件不用本类型，见[安装集群组件](knowledge://clouds/aliyun/products/cs/cluster-addons.md)。
- 已知集群 ID 直接经参数引用；按名称、类型等条件定位集群用列表查询，需要读取集群详情输出时用单集群详情查询，见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。

## 依赖与建栈前定案

- `ClusterId` 与 `YamlContent` 必填，均为 String，官方摘要标注最小长度 1。`YamlContent` 是 Kubernetes 清单的 YAML 字符串（例如一份 ConfigMap 清单），不要把 YAML/JSON 对象直接写成属性值。镜像仓库凭据等敏感值经参数传入，不硬编码进清单明文。
- 同栈新建集群时，`ClusterId` 用 `Ref` 集群资源或 `Fn::GetAtt` 取其 `ClusterId`，引用形成隐式依赖，部署发生在集群创建之后；既有集群 ID 经参数传入时集群在模板外，不重复创建集群，也不能对模板外集群写 `DependsOn`。
- 官方属性表中 `ClusterId`、`DefaultNamespace`、`CreationMode`、`Stage`、`ValidationMode` 不可更新，须在建栈前定案；更换目标集群或默认命名空间不能靠栈更新完成，确需变更时另行规划资源重建，并先按下文删除边界评估既有应用的保留影响。`YamlContent`、`RolePolicy`、`WaitUntil`、`DefaultNamespaceDeletion` 允许更新；`YamlContent` 更新后按新清单应用，实际应用时机仍受 `Stage` 约束。
- `DefaultNamespace` 可选，官方摘要标注默认值 `default`，且 YAML `metadata` 中显式声明的命名空间优先级更高；该规则在摘录中不完整，完整优先规则以官方属性定义为准。

## 部署、授权与删除决策

- `CreationMode`（官方取值 `Normal` / `Apply`）按目标资源是否已存在选择：`Normal` 创建新资源，遇已存在资源直接报错，适合要求全新创建、冲突即失败的场景；`Apply` 类似 `kubectl apply`，不存在则创建、存在则更新，适合复用集群中可能已有同名资源的场景。删除边界不同：删除阶段 ROS 删除新创建的应用，不删除被 `Apply` 更新过的既有应用；接管既有清单前先确认这一点，不能把 `Apply` 当作整体回滚。
- `RolePolicy`（官方取值 `EnsureAdminRoleAndBinding` / `None`）按授权需求选择：默认 `EnsureAdminRoleAndBinding` 自动创建名为 `ros:application-admin:${user-id}`、具管理员权限的角色并绑定到当前用户；`None` 不执行任何操作。部署前检查当前用户角色关联的策略；不希望自动创建并绑定管理员角色时显式写 `None`，并先确认部署身份已具备所需权限。
- `Stage`（官方取值 `All` / `Delete`）按应用时机选择：`All`（默认）在创建、更新、删除阶段都应用 YAML；`Delete` 仅在该资源的删除阶段才把 YAML 应用到集群，创建与更新阶段不会部署，适合仅在删栈时下发清理类清单的场景。
- `DefaultNamespaceDeletion`（Boolean）控制删除时是否删除 `DefaultNamespace` 指定的命名空间；`DefaultNamespace` 属于 `default`、`kube-node-lease`、`kube-public`、`kube-system`、`arms-prom` 时，无论取值是否为 `true`，这些系统命名空间都不会被删除。这是设计约束而非故障，不要依赖它清理系统命名空间。

## 就绪等待与校验

- 需要创建或更新后等待就绪时配置 `WaitUntil`（List，官方摘要标注长度 1~5），等待直到所有条件满足：条件项必填 `Kind`（Kubernetes 资源类型）、`Name`（资源名称）、`Operator`（将值与 JsonPath 表达式结果比较的操作符），`ApiVersion`、`FirstMatch` 可选；其余子属性与 `Operator` 完整取值在摘录中被截断，以官方 WaitUntil 属性定义为准，不据摘录推断完整枚举。
- `ValidationMode`（官方取值 `Basic` / `Strict`）：`Basic` 做基本验证（如集群是否存在）；`Strict` 在基本验证之外还验证 `WaitUntil` 的合法性。配置了 `WaitUntil` 且希望在部署前暴露其配置错误时选 `Strict`。

## 输出引用与易错边界

- 官方可用输出属性为 `ClusterId` 与 `WaitUntilData`。用 `Fn::GetAtt` 取 `ClusterId`，把部署目标集群 ID 传给后续输出或引用方；`WaitUntilData` 的内部结构以官方资源文档为准，不按其他 CS 资源返回列表推断，也不要对官方未列出的属性使用 `Fn::GetAtt`。
- 按环境或模式只在部分场景部署时，为本资源与引用其属性（如 `Fn::GetAtt` 取 `ClusterId`）的输出声明同一 ROS `Condition`：条件不成立时不部署、不输出，避免输出仍引用未创建的资源；条件成立时 `ClusterId`、`YamlContent` 必填要求不变。条件定义与语法见[ROS Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)。
- 本类型不创建集群；`ClusterId` 指向不存在的集群会失败，`Basic` 验证即包含集群存在性检查。
- 模板静态校验通过不代表 YAML 已下发或应用已就绪；镜像可拉取、RBAC、配额与就绪状态需在资源栈执行后结合真实环境确认，就绪条件用 `WaitUntil` 表达。
- 退栈行为由 `CreationMode`、`Stage` 与 `DefaultNamespaceDeletion` 共同决定；删除资源栈前先评估既有应用与命名空间是否会被保留，删栈不会回收 `Apply` 更新过的既有应用，需要完全回收时另行规划。
- 属性完整定义、`WaitUntil` 子属性与可运行示例见[官方 ClusterApplication 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusterapplication)；字段缺口与资料冲突的处理见[字段核对与资料查询](knowledge://clouds/aliyun/products/cs/schema-lookup.md)。

官方依据：[ClusterApplication 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusterapplication)、[GetResourceType 属性摘要](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusterapplication#concept-ae9c567)、[ACK 产品文档](https://help.aliyun.com/zh/ack/)。
