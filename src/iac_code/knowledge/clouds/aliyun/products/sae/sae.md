# Serverless 应用引擎（SAE）

SAE 是零代码改造、自适应弹性的应用全托管平台：从源代码、代码包或镜像部署应用与 Job 任务，代管计算、自动伸缩并内置日志、监控、负载均衡（[什么是 SAE](https://help.aliyun.com/zh/sae/product-overview/what-is-serverless-app-engine)）。命名空间是逻辑隔离运行环境，每地域自带默认命名空间，不满足隔离需求时才新建自定义命名空间（[管理命名空间](https://help.aliyun.com/zh/sae/manage-namespaces-2-0)）。

## 选型门与资源分流

只给资源短名（如 NlbBinding）时先映射到完整 ROS 类型名再写 `Type`。

- **Secret 选型门**：部署镜像应用并准备仓库凭据时，[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-secret) 列明 `kubernetes.io/dockerconfigjson` 的用途为部署时拉取镜像鉴权、材料为镜像仓库用户名和密码，两项同时匹配才选用 `ALIYUN::SAE::Secret`；任一项不符或说不清即停止套用并核实，不推断可存任意敏感数据或已加密。调用方已点名该类型且无冲突时选型已定，直接接线。该类型由栈在已有命名空间内新建，命名空间须先存在，非只读；仅 `SecretData` 允许更新。必填项、`Data` 包裹、参数接线与输出只读[保密字典配置与排查](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)，新建任务不预读其他 Secret 专题；轮换、改名、改类型、迁移或更新不生效才读[凭据轮换与替换保护](knowledge://clouds/aliyun/products/sae/sae-secret-change-and-replacement.md)；仅用途/材料存疑、不匹配或需超出已列范围时读[镜像鉴权材料形态选型](knowledge://clouds/aliyun/products/sae/sae-secret-image-auth-material-selection.md)。
- `ALIYUN::SAE::ConfigMap`：键值配置由栈在已有命名空间内新建维护，字段与输出见[配置项专题](knowledge://clouds/aliyun/products/sae/sae-configmap-selection-and-change.md)。存量接管、改名或换命名空间：仅 `Data`、`Description` 可原地更新，`Name`、`NamespaceId` 变化须新建替换并先保护旧配置，导入未核实前不得新建同名冒充接管，见[配置项迁入与保护](knowledge://clouds/aliyun/products/sae/sae-configmap-import-and-protection.md)。
- `ALIYUN::SAE::Namespace`：创建并管理命名空间，`NamespaceId` 不允许更新，创建约束见[创建命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。命名空间不是网络隔离边界，网络隔离须分 VPC、跨地域分别规划，见[隔离层级](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-levels.md)；成本治理在隔离边界确定后进行，不为降本牺牲隔离，见[隔离与成本](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-and-cost.md)。仅改 `NamespaceName` 或 `NamespaceDescription` 走栈更新，标识短段变化才走新建/替换，见[约束分流](knowledge://clouds/aliyun/products/sae/sae-namespace-name-id-constraints-and-change.md)。
- 既有命名空间按是否接管分流：
  - 不接管、盘点多目标：`DATASOURCE::SAE::Namespaces` 只读列表；刷新策略生效条件、声明位置与输出写法见[批量盘点](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)。
  - 收敛到单目标：先确认完整标识唯一命中，见[匹配与基数排查](knowledge://clouds/aliyun/products/sae/sae-namespace-list-to-single-target.md)；调用方已限定地域或租户时，唯一命中不等于归属已确认：按详情 `RegionId`、`TenantId` 与权威期望逐项比对后才放行，不一致、缺失或为空即停止绑定，整份列表交付同样逐项比对，见[候选归属复核](knowledge://clouds/aliyun/products/sae/sae-namespace-candidate-ownership-check.md)。
  - 不接管、已定位单目标：`DATASOURCE::SAE::Namespace` 只读查询，不接管生命周期，见[复用与查询](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。
  - 接管且不改 `NamespaceId`：先核实导入支持，可行则导入 `ALIYUN::SAE::Namespace` 并设 `DeletionPolicy: Retain`，不可行转新建替换，见[迁入与保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)；已由栈管理而必须更换 `NamespaceId` 时走新建替换，先核对应用与网络影响并保护旧资源。
- `ALIYUN::SAE::NlbBinding`：为已有 SAE 应用绑定 NLB，不创建应用或 NLB，应用与实例由栈外或同栈供值；官方所列字段均不允许更新，新建见[NLB 绑定约束](knowledge://clouds/aliyun/products/sae/sae-nlb-binding-constraints.md)，存量纳管或替换见[NLB 迁入与替换保护](knowledge://clouds/aliyun/products/sae/sae-nlb-binding-import-and-protection.md)。

其他 SAE 类型先查[官方 ROS 资源目录](https://help.aliyun.com/zh/ros/)与 `GetResourceType`，不凭字段名推断属性或约束。

## 查阅顺序与纠偏

- 按业务命中一条只读该条专题，无报错不预读其他专题；已核实结论直接用，官方链接只作出处，不再抓取核对。本库不含完整模板或题解，不为示例、骨架、答案全库检索，也不跨产品检索模板样例或调用方参数名、逻辑 ID 与业务措辞；按资源定义与调用方约束接线，通用 ROS 语法见官方 ROS 文档。
- 只读列表盘点、下游接受整份列表且调用方未限定地域或租户时，[批量盘点](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)已覆盖全部官方属性、顶层输出与刷新策略生效条件，读完即可接线：「无必填属性」、顶层输出名、刷新枚举与该输入是否写校验都不必再读[字段核对入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)、调用 `GetResourceType` 或联网检索，也不预读匹配与基数、候选归属复核专题。字段未覆盖、摘录截断、出处冲突或报错才升级核对。
- 输入参数或引用报错：Secret 读保密字典专题，命名空间侧读[参数绑定与输出核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)；逐个核对调用方绑定、参数命名与下游引用，不误用另一资源输入。
- 类型或输出错误：先区分创建资源与只读数据源，再按专题核对各自返回属性；专题已给处理规则的出处差异按专题执行，不算未决冲突；字段未覆盖、截断、版本差异或新冲突才读[字段核对入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)，仍不足标未确认。
- 发布单判读写[故障排查](knowledge://clouds/aliyun/products/sae/sae-namespace-troubleshooting.md)；迁入前刷新复核读[运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)；执行导入读[导入操作细节](knowledge://clouds/aliyun/products/sae/sae-namespace-ros-import-procedure.md)；换标识后仍见旧目标读[换标识后旧目标排查](knowledge://clouds/aliyun/products/sae/sae-namespace-old-target-after-id-change.md)。
