# Serverless 应用引擎（SAE）

Serverless 应用引擎 SAE（Serverless App Engine）是零代码改造、自适应弹性的应用全托管平台：上传源代码、代码包或 Docker 镜像即可秒级部署任意语言的在线应用与 Job 任务，平台代管底层计算资源，免除 IaaS 和 K8s 运维，实例自动伸缩、按实际用量计费，开箱即用日志、监控、负载均衡等能力。适用于微服务、单体应用、前后端分离、静态网站及 AI 应用（例如部署 Dify）等场景。见[产品首页](https://help.aliyun.com/zh/sae/)与[什么是 Serverless 应用引擎](https://help.aliyun.com/zh/sae/product-overview/what-is-serverless-app-engine)。

命名空间是 SAE 中逻辑隔离的运行环境，从服务调用与分布式配置推送的视角隔离开发、测试、生产等环境；每个地域自带一个默认命名空间，无需手动创建，默认不满足业务隔离需求时才新建自定义命名空间（[基本概念](https://help.aliyun.com/zh/sae/product-overview/terms)、[管理命名空间](https://help.aliyun.com/zh/sae/manage-namespaces-2-0)）。

本入口覆盖五个 ROS 类型：`ALIYUN::SAE::Namespace`（创建并管理命名空间）、`DATASOURCE::SAE::Namespace`（只读查询单个命名空间）、`DATASOURCE::SAE::Namespaces`（只读批量盘点命名空间）、`ALIYUN::SAE::Secret`（在命名空间内创建保密字典）与 `ALIYUN::SAE::NlbBinding`（为已有 SAE 应用绑定 NLB）。其他 SAE 资源类型使用前查官方 ROS 资源目录与 `GetResourceType` 定义（入口：<https://help.aliyun.com/zh/ros/>），不要凭字段名推断未覆盖的属性或约束。

## 核心选型：命名空间、保密字典与 NLB 绑定

- **按隔离需求选隔离层级**：命名空间只提供服务调用与分布式配置推送层面的逻辑隔离，不是网络隔离边界。无需区分环境时沿用地域默认命名空间；只需区分环境且可共用网络时，在同一 VPC 下新建多个自定义命名空间；需要网络隔离时各环境使用不同 VPC；跨地域按资源栈所在地域分别规划命名空间与标识。先定隔离层级，再决定创建、沿用或只读查询命名空间。组合映射与官方依据见[按隔离需求选择 SAE 命名空间隔离层级](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-levels.md)。
- **多环境先隔离、后成本**：开发、测试、生产多环境规划先按服务调用与配置隔离需求定命名空间与网络组合，再把测试环境闲置成本交给官方「一键启停开发测试环境」与按量计费、资源包等计费模式；命名空间划分不消除闲置费用，不要为降本牺牲隔离；启停作用对象是应用，命名空间是批量选择范围。见[SAE 开发测试多环境规划：隔离与成本分开决策](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-and-cost.md)。
- **新建自定义命名空间**：需要栈管理的环境标识时，用 `ALIYUN::SAE::Namespace` 新建。操作与约束见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。
- **复用已有命名空间**：目标命名空间已在栈外存在（含地域默认命名空间），只需读取标识、网络与运行详情时，用 `DATASOURCE::SAE::Namespace`；它只查询、不创建、不纳管。见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)，发布单判读见[命名空间排查](knowledge://clouds/aliyun/products/sae/sae-namespace-troubleshooting.md)。
- **同栈先创建、后读取详情**：创建资源仅输出 `NamespaceId`；需要 VPC、应用数、发布单状态等详情时同栈追加数据源，用创建资源的 `NamespaceId` 输出作为查询属性，形成先建后查依赖。
- **存量命名空间批量盘点与迁入**：迁入栈前用 `DATASOURCE::SAE::Namespaces` 只读盘点：`NamespaceIds` 稳定匹配，`Namespaces` 只核对官方已列标识、名称、描述、租户、主机服务地址、地域，网络与运行详情转单项 `DATASOURCE::SAE::Namespace` 核实；列表不创建、不纳管。每个目标按三选一：不接管配置选只读引用，接管可更新属性且核实导入支持才导入，必须换 `NamespaceId` 才新建替换；导入模板设资源级 `DeletionPolicy: Retain`。见[批量盘点与迁入分流](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)、[迁入保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。
- **命名空间内新建保密字典**：存放私有镜像仓库账号密码、供部署时拉取镜像鉴权时用 `ALIYUN::SAE::Secret`（创建型，不能以只读数据源代替）；依赖目标命名空间已存在，类型当前仅支持 `kubernetes.io/dockerconfigjson`，不是通用配置存储。建栈失败或更新不生效先按[SAE 保密字典常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)判定取值、参数接线与更新替换边界。
- **已有应用绑定 NLB**：已有 SAE 应用与 NLB 实例、由栈建立绑定时用 `ALIYUN::SAE::NlbBinding`（创建/配置型，不能只查询，也不创建应用或 NLB 本身）；`AppId`、`NlbId`、`Listeners` 三项必填，`Listeners` 为列表且最多一项，所列字段均不允许更新，变更不按原地更新设计。约束清单与变更分流见[SAE 应用绑定 NLB：配置约束与变更条件](knowledge://clouds/aliyun/products/sae/sae-nlb-binding-constraints.md)。

## 影响设计的关键约束

- `ALIYUN::SAE::Namespace` 的 `NamespaceId`、`NamespaceName` 必填；`NamespaceId` 不允许更新，短 ID 部分仅小写英文字母或数字。细节见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。
- `DATASOURCE::SAE::Namespace` 的查询属性全部可选，官方推荐用不带地域前缀的 `NameSpaceShortId`（注意 `NameSpace` 的大小写）定位；`VpcId`、`VSwitchId`、`AppCount` 等详情只能从数据源输出获取。
- `ALIYUN::SAE::Secret` 四个属性均必填；仅 `SecretData` 允许原地更新（可轮换凭据），`NamespaceId`、`SecretName`、`SecretType` 变更须按 ROS 更新行为评估替换影响；可用输出仅 `SecretId` 与 `NamespaceId`。名称、数据格式与默认命名空间写法见[SAE 保密字典常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)。
- **参数、属性与输出分属两层**：参数名由调用方自定，属性名与输出名按官方定义固定拼写（数据源短版 ID 为 `NameSpaceShortId`，S 大写）；必填以不设置 `Default` 表达；显式绑定优先；约束落在实际承载取值的输入上，只写调用方明确指定的限制，资源定义的枚举不算指定。逐项清单见[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。
- 命名空间与 VPC 的关联在控制台创建时必选，但 ROS 创建资源的属性中没有 VPC 绑定字段；网络绑定在模板外处理，不要臆造属性。属性边界见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。

## 专题与官方资料

- 字段核对：已核实事实直接用官方链接；字段未覆盖、版本差异、摘录截断或冲突时按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)查官方定义与 `GetResourceType`，抓取失败不重试。
- ROS 模板结构、条件、资源与参数语法见 [模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)、[条件](https://help.aliyun.com/zh/ros/user-guide/conditions)、[资源](https://help.aliyun.com/zh/ros/user-guide/resources)、[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)与[AssociationProperty 和 AssociationPropertyMetadata](https://help.aliyun.com/zh/ros/user-guide/associationproperty-and-associationpropertymetadata/)。
