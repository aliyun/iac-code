# Serverless 应用引擎（SAE）

Serverless 应用引擎 SAE 是零代码改造、自适应弹性的应用全托管平台：可从源代码、代码包或 Docker 镜像部署应用与 Job 任务，平台代管底层计算资源、自动伸缩并内置日志、监控、负载均衡（[什么是 Serverless 应用引擎](https://help.aliyun.com/zh/sae/product-overview/what-is-serverless-app-engine)）。命名空间是 SAE 的逻辑隔离运行环境，用于区分服务调用与配置推送；每个地域自带默认命名空间，默认不满足隔离需求时才新建自定义命名空间（[管理命名空间](https://help.aliyun.com/zh/sae/manage-namespaces-2-0)）。SAE 也提供配置管理能力，配置项与保密字典的选型在下方分流。

## Namespace 选型与迁入分流

- 命名空间不是网络隔离边界：仅需逻辑区分可同 VPC 多命名空间；需网络隔离必须分 VPC；跨地域分别规划。见[命名空间隔离层级选择](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-levels.md)。
- 成本治理在隔离边界确定后进行：用一键启停、按量计费或资源包降低测试闲置成本，不为降本牺牲隔离。见[隔离与成本分开决策](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-and-cost.md)。
- 输入先分三类：`NamespaceName` 是显示名称，`NamespaceDescription` 是描述，`NamespaceId` 的 `LogicalId` 是标识短段。仅改名称或描述不是换标识；只有标识必须变化才走新建/替换。见[名称、描述与标识短段约束分流](knowledge://clouds/aliyun/products/sae/sae-namespace-name-id-constraints-and-change.md)。

承载既有应用的命名空间只在入口判断：**是否由 ROS 栈接管命名空间资源**；接管时**是否必须更换 `NamespaceId`**，或只是调整名称、描述等可更新属性。命中一行后只读对应专题。

| 入口判断 | 类型与动作 |
|---|---|
| 不接管命名空间，盘点多个目标；列表要给下游单标识 | `DATASOURCE::SAE::Namespaces` 只读列表；见[批量盘点](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)。收敛单目标先按[匹配与基数排查](knowledge://clouds/aliyun/products/sae/sae-namespace-list-to-single-target.md)确认唯一命中。 |
| 不接管命名空间，已定位单目标 | `DATASOURCE::SAE::Namespace` 只读查询；见[复用与查询](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。 |
| 接管既有命名空间，首次纳管且不改 `NamespaceId` | 先核实导入支持；可行则导入 `ALIYUN::SAE::Namespace` 并设 `DeletionPolicy: Retain`，不可行转新建替换。见[迁入与保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。 |
| 栈内管理，仅调整名称或描述 | 保持 `NamespaceId` 不变，按 `NamespaceName`、`NamespaceDescription` 的可更新属性走栈更新；不导入、不新建替换。见[约束分流](knowledge://clouds/aliyun/products/sae/sae-namespace-name-id-constraints-and-change.md)。 |
| 已由栈管理，必须更换 `NamespaceId`（含短段或地域前缀变化） | `NamespaceId` 不允许更新，用 `ALIYUN::SAE::Namespace` 新建替换；先核对应用与网络影响并保护旧资源。见[迁入与保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。 |

## 配置项与保密字典选型

- 已确定目标命名空间，且需要由 ROS 栈创建并持续维护键值配置：用 `ALIYUN::SAE::ConfigMap`；创建必填、命名与更新边界见[配置项专题](knowledge://clouds/aliyun/products/sae/sae-configmap-selection-and-change.md)。
- 承载凭据而非普通配置：转下文 `ALIYUN::SAE::Secret` 分流，先核对用途是否匹配，不互相推断加密与适用范围。
- 只做环境隔离、命名空间查询或盘点：沿用上文 Namespace 分流；命名空间生命周期管理不等于配置管理，返回 `ConfigMapId` 也不代表应用已加载配置。

## 资源导航

- `ALIYUN::SAE::ConfigMap`：命名空间内键值配置实例，依赖已确定的目标命名空间；选型与变更见[配置项专题](knowledge://clouds/aliyun/products/sae/sae-configmap-selection-and-change.md)。
- `ALIYUN::SAE::Namespace`：创建并管理命名空间；`NamespaceId`、`NamespaceName` 必填，仅输出 `NamespaceId`，更新边界见上表。创建约束与名称、描述、标识短段归属见[创建命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)与[约束分流](knowledge://clouds/aliyun/products/sae/sae-namespace-name-id-constraints-and-change.md)。
- `DATASOURCE::SAE::Namespace`：只读查询单个命名空间，不接管生命周期；输出含网络、应用数与发布单状态。见[复用与查询](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。
- `DATASOURCE::SAE::Namespaces`：只读批量盘点，顶层输出为 `NamespaceIds` 与 `Namespaces`；列表转单目标唯一匹配见[匹配与基数排查](knowledge://clouds/aliyun/products/sae/sae-namespace-list-to-single-target.md)。
- `ALIYUN::SAE::Secret`：由栈在已有命名空间内新建保密字典，非只读查询；官方资源页当前仅列出镜像仓库鉴权类型，数据库口令等非镜像凭据用途不匹配即停止选用，不推断可存任意敏感数据或已加密。必填项、逐项更新边界、`Data` 包裹格式、默认命名空间写法与输出见[保密字典用途与变更边界](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)。
- `ALIYUN::SAE::NlbBinding`：为已有 SAE 应用绑定 NLB，不创建应用或 NLB。见[NLB 绑定约束](knowledge://clouds/aliyun/products/sae/sae-nlb-binding-constraints.md)。

其他 SAE 类型先查[官方 ROS 资源目录](https://help.aliyun.com/zh/ros/)与 `GetResourceType`，不凭字段名推断属性或约束。

## 查阅顺序

- 命中入口已列类型后直接打开对应专题：不列目录、不全库检索、不预读其他分支。调用方参数名不是 SAE 字段，不检索参数名，按绑定属性查专题。Secret 单资源任务以[保密字典专题](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)为准，该页自足；命名空间绑定专题只在命名空间资源接线或引用报错时读。
- 需由栈创建或变更命名空间内键值配置时，先读[配置项专题](knowledge://clouds/aliyun/products/sae/sae-configmap-selection-and-change.md)；生成模板前再按其链接读[参数绑定与输出核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)，逐项核对参数绑定与 `Fn::GetAtt`。
- 只改命名空间名称或描述、或需核对名称与标识短段约束归属时，读[约束分流](knowledge://clouds/aliyun/products/sae/sae-namespace-name-id-constraints-and-change.md)；确认必须换标识后才读迁入与保护。
- 已定位单目标读[复用与查询](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)；批量列表转单个 `NamespaceId`，或下游把 `NamespaceIds`、`Namespaces` 当单标识、引用列表项字段报错时，先读[匹配与基数排查](knowledge://clouds/aliyun/products/sae/sae-namespace-list-to-single-target.md)。
- 已核实结论直接使用，官方链接只作出处；字段未覆盖、截断、版本差异或冲突才读[字段核对入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)。同一查询失败一次即止，转本地专题，仍不足标记未确认。
- 需发布单判读写[故障排查](knowledge://clouds/aliyun/products/sae/sae-namespace-troubleshooting.md)；迁入前刷新复核读[运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)；准备执行导入才读[导入操作细节](knowledge://clouds/aliyun/products/sae/sae-namespace-ros-import-procedure.md)；换标识后盘点或查询仍见旧目标读[换标识后旧目标排查](knowledge://clouds/aliyun/products/sae/sae-namespace-old-target-after-id-change.md)。
