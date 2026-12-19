# Serverless 应用引擎（SAE）

Serverless 应用引擎 SAE 是零代码改造、自适应弹性的应用全托管平台：可从源代码、代码包或 Docker 镜像部署应用与 Job 任务，平台代管底层计算资源、自动伸缩并内置日志、监控、负载均衡（[什么是 Serverless 应用引擎](https://help.aliyun.com/zh/sae/product-overview/what-is-serverless-app-engine)）。命名空间是 SAE 的逻辑隔离运行环境，用于区分服务调用与配置推送；每个地域自带默认命名空间，默认不满足隔离需求时才新建自定义命名空间（[管理命名空间](https://help.aliyun.com/zh/sae/manage-namespaces-2-0)）。SAE 也提供配置管理能力，键值配置项是否由资源栈创建与维护在下方分流。

## Namespace 选型与迁入分流

- 命名空间不是网络隔离边界：仅需逻辑区分可同 VPC 多命名空间；需网络隔离必须分 VPC；跨地域分别规划。见[按隔离需求选择 SAE 命名空间隔离层级](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-levels.md)。
- 成本治理在隔离边界确定后进行：用一键启停、按量计费或资源包降低测试闲置成本，不为降本牺牲隔离。见[SAE 开发测试多环境规划：隔离与成本分开决策](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-and-cost.md)。
- 输入先分三类：`NamespaceName` 是显示名称，`NamespaceDescription` 是描述，`NamespaceId` 的 `LogicalId` 是标识短段。仅改名称或描述不是换标识；只有标识必须变化才走新建/替换。见[SAE 命名空间名称、描述与标识短段约束分流](knowledge://clouds/aliyun/products/sae/sae-namespace-name-id-constraints-and-change.md)。

承载既有应用的命名空间只在入口判断：**是否由 ROS 栈接管命名空间资源**；接管时**是否必须更换 `NamespaceId`**，或只是调整名称、描述等可更新属性。命中一行后只读对应专题，不预读其他分支。

| 入口判断 | 类型与动作 |
|---|---|
| 不接管命名空间，盘点多个目标；列表要给下游单标识 | `DATASOURCE::SAE::Namespaces` 只读列表；见[批量盘点](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)。收敛单目标先按[匹配与基数排查](knowledge://clouds/aliyun/products/sae/sae-namespace-list-to-single-target.md)确认唯一命中。 |
| 不接管命名空间，已定位单目标 | `DATASOURCE::SAE::Namespace` 只读查询；见[复用与查询](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。 |
| 接管既有命名空间，首次纳管且不改 `NamespaceId` | 先核实导入支持；可行则导入 `ALIYUN::SAE::Namespace` 并设 `DeletionPolicy: Retain`，不可行转新建替换。见[迁入与保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。 |
| 栈内管理，仅调整名称或描述 | 保持 `NamespaceId` 不变，按 `NamespaceName`、`NamespaceDescription` 的可更新属性走栈更新；不导入、不新建替换。见[名称、描述与标识短段约束分流](knowledge://clouds/aliyun/products/sae/sae-namespace-name-id-constraints-and-change.md)。 |
| 已由栈管理，必须更换 `NamespaceId`（含短段或地域前缀变化） | `NamespaceId` 不允许更新，用 `ALIYUN::SAE::Namespace` 新建替换；先核对应用与网络影响并保护旧资源。见[迁入与保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。 |

## ConfigMap 选型条件

- 已确定目标命名空间，且需要由 ROS 栈创建并持续维护键值配置：用 `ALIYUN::SAE::ConfigMap`；创建必填、命名与更新边界见[SAE 命名空间配置项：选型与变更条件](knowledge://clouds/aliyun/products/sae/sae-configmap-selection-and-change.md)。
- 只做环境隔离、命名空间查询或盘点：沿用上文 Namespace 分流；命名空间生命周期管理不等于配置管理，返回 `ConfigMapId` 也不代表应用已加载配置。

## 资源导航

- `ALIYUN::SAE::ConfigMap`：在指定命名空间内创建并维护键值配置实例，依赖已确定的目标命名空间；选型与变更条件见[SAE 命名空间配置项：选型与变更条件](knowledge://clouds/aliyun/products/sae/sae-configmap-selection-and-change.md)。
- `ALIYUN::SAE::Namespace`：创建并管理命名空间；`NamespaceId`、`NamespaceName` 必填，`NamespaceId` 不可更新，`NamespaceName`、`NamespaceDescription` 可更新，仅输出 `NamespaceId`。名称、描述与标识短段的约束归属及变更分流见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)与[约束分流](knowledge://clouds/aliyun/products/sae/sae-namespace-name-id-constraints-and-change.md)。换标识后盘点仍见旧目标读[条件排查](knowledge://clouds/aliyun/products/sae/sae-namespace-old-target-after-id-change.md)。
- `DATASOURCE::SAE::Namespace`：只读查询单个命名空间，不接管生命周期；输出含网络、应用数与发布单状态。见[复用与查询](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。
- `DATASOURCE::SAE::Namespaces`：只读批量盘点，顶层输出为 `NamespaceIds` 与 `Namespaces`；列表转单目标唯一匹配见[匹配与基数排查](knowledge://clouds/aliyun/products/sae/sae-namespace-list-to-single-target.md)。
- `ALIYUN::SAE::Secret`：在命名空间内创建保密字典，常用于私有镜像仓库鉴权。见[保密字典排查](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)。
- `ALIYUN::SAE::NlbBinding`：为已有 SAE 应用绑定 NLB，不创建应用或 NLB。见[NLB 绑定约束](knowledge://clouds/aliyun/products/sae/sae-nlb-binding-constraints.md)。

其他 SAE 类型先查[官方 ROS 资源目录](https://help.aliyun.com/zh/ros/)与 `GetResourceType`，不凭字段名推断属性或约束。

## 查阅顺序

- 需由栈创建或变更命名空间内键值配置时，先读[SAE 命名空间配置项：选型与变更条件](knowledge://clouds/aliyun/products/sae/sae-configmap-selection-and-change.md)；生成模板前再按其链接读[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)，逐项核对参数绑定与 `Fn::GetAtt`。
- 环境标签只改命名空间名称或描述、或需核对名称与标识短段约束归属时，读[SAE 命名空间名称、描述与标识短段约束分流](knowledge://clouds/aliyun/products/sae/sae-namespace-name-id-constraints-and-change.md)；确认必须换标识后才读迁入与保护。
- 已定位单目标读[复用与查询](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)；批量列表转单个 `NamespaceId`，或下游把 `NamespaceIds`、`Namespaces` 当单标识、引用列表项字段而报错时，先读[匹配与基数排查](knowledge://clouds/aliyun/products/sae/sae-namespace-list-to-single-target.md)；均不预读导入、运行态、排障或字段核对专题。
- 参数校验、属性接线或引用报错时才读[参数绑定与输出核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)；正常接线以命中专题为准。
- 已核实结论直接使用；字段未覆盖、截断、版本差异或冲突才读[字段核对入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)。抓取失败不重试，仍不足标记未确认。
- 需发布单判读写[故障排查](knowledge://clouds/aliyun/products/sae/sae-namespace-troubleshooting.md)；迁入前刷新复核读[运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)；准备执行导入才读[导入操作细节](knowledge://clouds/aliyun/products/sae/sae-namespace-ros-import-procedure.md)。换标识后盘点或查询仍见旧目标读[换标识后旧目标排查](knowledge://clouds/aliyun/products/sae/sae-namespace-old-target-after-id-change.md)。
