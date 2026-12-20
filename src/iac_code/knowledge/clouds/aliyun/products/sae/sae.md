# Serverless 应用引擎（SAE）

Serverless 应用引擎 SAE 是零代码改造、自适应弹性的应用全托管平台：可从源代码、代码包或 Docker 镜像部署应用与 Job 任务，平台代管底层计算资源、自动伸缩并内置日志、监控、负载均衡（[什么是 Serverless 应用引擎](https://help.aliyun.com/zh/sae/product-overview/what-is-serverless-app-engine)）。命名空间是 SAE 的逻辑隔离运行环境，用于区分服务调用与配置推送；每个地域自带默认命名空间，默认不满足隔离需求时才新建自定义命名空间（[管理命名空间](https://help.aliyun.com/zh/sae/manage-namespaces-2-0)）。

## Namespace 选型与迁入分流

- 命名空间不是网络隔离边界：仅需逻辑区分可同 VPC 多命名空间；需网络隔离必须分 VPC；跨地域分别规划。见[命名空间隔离层级选择](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-levels.md)。
- 成本治理在隔离边界确定后进行：用一键启停、按量计费或资源包降低测试闲置成本，不为降本牺牲隔离。见[隔离与成本分开决策](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-and-cost.md)。
- 输入先分三类：`NamespaceName` 是显示名称，`NamespaceDescription` 是描述，`NamespaceId` 的 `LogicalId` 是标识短段。仅改名称或描述不是换标识；标识必须变化才走新建/替换。见[名称、描述与标识短段约束分流](knowledge://clouds/aliyun/products/sae/sae-namespace-name-id-constraints-and-change.md)。

承载既有应用的命名空间先判断是否由栈接管，再按命中行读专题。

| 入口判断 | 类型与动作 |
|---|---|
| 不接管命名空间，盘点多个目标；列表要给下游单标识 | `DATASOURCE::SAE::Namespaces` 只读列表；见[批量盘点](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)。收敛单目标先确认唯一命中。 |
| 不接管命名空间，已定位单目标 | `DATASOURCE::SAE::Namespace` 只读查询；见[复用与查询](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。 |
| 接管既有命名空间，首次纳管且不改 `NamespaceId` | 先核实导入支持；可行则导入 `ALIYUN::SAE::Namespace` 并设 `DeletionPolicy: Retain`，不可行转新建替换。见[迁入与保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。 |
| 栈内管理，仅调整名称或描述 | 保持 `NamespaceId` 不变，按 `NamespaceName`、`NamespaceDescription` 走栈更新；不导入、不新建替换。见[约束分流](knowledge://clouds/aliyun/products/sae/sae-namespace-name-id-constraints-and-change.md)。 |
| 已由栈管理，必须更换 `NamespaceId`（含短段或地域前缀变化） | `NamespaceId` 不允许更新，用 `ALIYUN::SAE::Namespace` 新建替换；先核对应用与网络影响并保护旧资源。见[迁入与保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。 |

## 配置项与保密字典选型

- 目标命名空间已定、键值配置需由栈新建并维护：用 `ALIYUN::SAE::ConfigMap`；新建字段、依赖与输出见[配置项专题](knowledge://clouds/aliyun/products/sae/sae-configmap-selection-and-change.md)。
- 目标实例已存在的接管、改名或换命名空间：仅 `Data`、`Description` 可原地更新，`Name`、`NamespaceId` 变化须新建或替换；先保护旧配置项并核对应用引用，导入未核实前不得新建同名资源冒充接管。见[迁入与保护](knowledge://clouds/aliyun/products/sae/sae-configmap-import-and-protection.md)。
- 部署镜像应用并准备仓库凭据：先核对用途是否为部署拉取镜像鉴权、材料是否为[官方已列](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-secret)的仓库用户名和密码；双匹配才选用 `ALIYUN::SAE::Secret`，非用户名/密码材料即使同属镜像鉴权也停止套用并核实，不推断加密或任意敏感数据支持。见[镜像鉴权材料形态选型](knowledge://clouds/aliyun/products/sae/sae-secret-image-auth-material-selection.md)。
- 只做环境隔离、查询或盘点：沿用上文 Namespace 分流。

## 资源导航

下列条目为完整 ROS 类型名；只给资源短名（如 NlbBinding）时，先映射到对应全名再写入 `Type`。

- `ALIYUN::SAE::ConfigMap`：在目标命名空间内创建并维护键值配置实例；新建、存量接管与输出见上节。
- `ALIYUN::SAE::Namespace`：创建并管理命名空间；`NamespaceId`、`NamespaceName` 必填，仅输出 `NamespaceId`。创建约束见[创建命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)，更新边界与名称、描述、标识短段归属见上表。
- `DATASOURCE::SAE::Namespace`：只读查询单个命名空间，不接管生命周期；输出含网络、应用数与发布单状态。见[复用与查询](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。
- `DATASOURCE::SAE::Namespaces`：只读批量盘点，顶层输出为 `NamespaceIds` 与 `Namespaces`；列表转单目标唯一匹配见[匹配与基数排查](knowledge://clouds/aliyun/products/sae/sae-namespace-list-to-single-target.md)。
- `ALIYUN::SAE::Secret`：由栈在已有目标命名空间内新建保密字典，非只读；选型门与判定表见上节；必填项、参数声明与取值限制、`Data` 包裹、默认命名空间写法、更新边界与输出见[保密字典配置与排查](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)。
- `ALIYUN::SAE::NlbBinding`：为已有 SAE 应用绑定 NLB，不创建应用或 NLB；应用与实例由栈外或同栈供值。新建必填、取值与输出见[NLB 绑定约束](knowledge://clouds/aliyun/products/sae/sae-nlb-binding-constraints.md)。官方所列字段均不允许更新：零差异纳管先核实导入，任一差异只能规划替换；未核实处停止，见[既有绑定迁入与替换保护](knowledge://clouds/aliyun/products/sae/sae-nlb-binding-import-and-protection.md)。

其他 SAE 类型先查[官方 ROS 资源目录](https://help.aliyun.com/zh/ros/)与 `GetResourceType`，不凭字段名推断属性或约束。

## 查阅顺序与纠偏

- 先按业务诉求命中一个分支，只读该分支对应专题；无输入、引用或字段报错时不预读字段核对、参数绑定或其他资源专题。入口与专题标注已核实的属性、输出与更新边界直接使用，官方链接只作出处，不为「再确认一遍」抓取页面或检索。调用方参数名不是 SAE 字段，按绑定属性查专题。
- 输入参数或引用报错：Secret 读保密字典专题，命名空间侧读[参数绑定与输出核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)，逐个核对调用方绑定、参数命名与下游引用，不误用另一资源的输入。
- 类型或输出错误：先区分创建资源与只读数据源，再按对应专题核对各自支持的返回属性；字段未覆盖、截断、版本差异或冲突读[字段核对入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)，仍不足即标记未确认。
- 列表转单个 `NamespaceId`，或把 `NamespaceIds`、`Namespaces` 当单标识、引用列表项字段报错时，先读[匹配与基数排查](knowledge://clouds/aliyun/products/sae/sae-namespace-list-to-single-target.md)。
- 新建、改绑或条件复用 NLB 绑定读 NLB 绑定约束专题；存量接入纳管或替换才读迁入与替换保护专题。
- 发布单判读写[故障排查](knowledge://clouds/aliyun/products/sae/sae-namespace-troubleshooting.md)；迁入前刷新复核读[运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)；执行导入才读[导入操作细节](knowledge://clouds/aliyun/products/sae/sae-namespace-ros-import-procedure.md)；换标识后仍见旧目标读[换标识后旧目标排查](knowledge://clouds/aliyun/products/sae/sae-namespace-old-target-after-id-change.md)。
