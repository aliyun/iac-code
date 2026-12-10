# 查询 E-HPC 集群节点

返回 [弹性高性能计算 E-HPC 产品入口](knowledge://clouds/aliyun/products/ehpc/ehpc.md)。本专题说明 `DATASOURCE::EHPC::Nodes` 的适用场景、集群依赖、过滤条件与输出边界；完整属性与最新约束以[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-ehpc-nodes#concept-a5e8377)为准。

## 何时采用

需要在 ROS 模板中获取指定 E-HPC 集群的节点 ID 或节点详情，例如把节点清单输出给后续流程、核对集群创建后的节点角色或按节点属性筛选时，采用本数据源。它只读查询，不创建节点、不修改节点数量、不触发扩缩容；需要变更节点规模时回到[创建 E-HPC 集群](knowledge://clouds/aliyun/products/ehpc/create-cluster.md)的节点数量（如 `EcsOrderComputeCount`）或弹性伸缩相关属性。节点本身随集群资源创建。

## 集群依赖与查询条件

- **查询同栈创建的集群**：`ClusterId` 使用 `{"Fn::GetAtt": ["<集群逻辑ID>", "ClusterId"]}`，引用集群资源输出并建立隐式依赖，ROS 先完成集群创建再查询节点，无需额外 `DependsOn`。
- **查询已有集群**：不声明集群资源，调用方通过 `String` 参数传入真实集群 ID，数据源 `ClusterId` 直接 `Ref` 该参数。查询目标必须是集群 ID，不要把用户资源的 `Ref` 结果、集群名称或节点 ID 当作 `ClusterId`。
- **筛选不能代替依赖**：过滤条件只缩小查询结果，`ClusterId` 仍必须指向真实存在的集群；没有筛选要求时仅提供 `ClusterId`，不要为了“更像查询”而添加空过滤值。
- **可选过滤**（均为数据源 `Properties` 顶层字段，不是节点配置）：`Role` 可取 `Manager`（管控节点）、`Login`（登录节点）、`Compute`（计算节点）；`HostName` 支持模糊查询与 MySQL 正则；`HostNamePrefix`、`HostNameSuffix` 按主机名前后缀过滤；`PrivateIpAddress` 按节点私网 IP 过滤。只需要某一类节点时先用 `Role` 过滤，再叠加主机名或 IP 条件，避免查询全部节点后在模板外自行筛选导致结果集与目标不一致。
- **刷新策略**：`RefreshOptions` 控制栈更新时数据源资源的刷新策略，可取 `Always` 或 `Never`；`Never` 表示栈更新时不刷新该数据源，`Always` 的完整语义与默认值以官方文档为准。节点拓扑在栈更新过程中可能变化时应显式选择刷新策略，不要依赖默认行为。

## 输出与后续使用

`Fn::GetAtt` 可获取：

- `NodeIds`：节点 ID 列表，适合作为模板输出或传给外部流程的精简标识。
- `Nodes`：节点详情列表；列表项内部字段未在离线摘要中给出，引用具体子字段前必须核对官方资源文档或目标 schema，不能按 API/SDK 返回参数推断 ROS 层级。

## 易错边界

- 数据源只读：不能用它新增、修改或删除节点，也不能替代扩缩容；把 `NodeIds`、`Nodes` 当作创建节点的手段是常见误用。
- 节点为空通常应先核对集群 ID、集群状态、节点角色和过滤条件，而不是把数据源当作修复动作。
- `NodeIds` 是 ID 列表、`Nodes` 是详情列表，两者不要混用；`Nodes` 是列表输出，不是对象或字符串。
- 使用 `HostName` 正则前，先按目标文档确认正则方言与转义规则，避免把通配符或前缀条件误写成另一类匹配。
- 本数据源只反映查询结果，不证明节点健康、作业可运行或网络连通。

## 官方资料

- [`DATASOURCE::EHPC::Nodes` 数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-ehpc-nodes#concept-a5e8377)
- [`ALIYUN::EHPC::Cluster` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ehpc-cluster#concept-2427604)
