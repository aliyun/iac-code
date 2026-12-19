# Serverless 应用引擎（SAE）

Serverless 应用引擎 SAE（Serverless App Engine）是零代码改造、自适应弹性的应用全托管平台：上传源代码、代码包或 Docker 镜像即可秒级部署任意语言的在线应用与 Job 任务，平台代管底层计算资源，实例自动伸缩、按实际用量计费，并内置日志、监控、负载均衡等能力。适用于微服务、单体应用、前后端分离、静态网站及 AI 应用等场景。见[产品首页](https://help.aliyun.com/zh/sae/)与[什么是 Serverless 应用引擎](https://help.aliyun.com/zh/sae/product-overview/what-is-serverless-app-engine)。

命名空间是 SAE 中逻辑隔离的运行环境，从服务调用与分布式配置推送的视角隔离开发、测试、生产等环境；每个地域自带默认命名空间，无需手动创建，默认不满足业务隔离需求时才新建自定义命名空间（[基本概念](https://help.aliyun.com/zh/sae/product-overview/terms)、[管理命名空间](https://help.aliyun.com/zh/sae/manage-namespaces-2-0)）。

本入口覆盖五个 ROS 类型：`ALIYUN::SAE::Namespace`（创建并管理命名空间）、`DATASOURCE::SAE::Namespace`（只读查询单个命名空间）、`DATASOURCE::SAE::Namespaces`（只读批量盘点命名空间）、`ALIYUN::SAE::Secret`（在命名空间内创建保密字典）与 `ALIYUN::SAE::NlbBinding`（为已有 SAE 应用绑定 NLB）。其他 SAE 类型先查[官方 ROS 资源目录](https://help.aliyun.com/zh/ros/)与 `GetResourceType`，不凭字段名推断属性或约束。

## 核心选型与查阅顺序

批量盘点且无未列字段时，本入口加[批量盘点与迁入分流](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)确认字段与输出后即停止；参数、命名或输出冲突才读[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)；纳管或替换才读[迁入保护专题](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。

- **存量命名空间：先按管理目标分流，再按所需信息选查询，不要先读字段和刷新规则**。按决策先后四选一：
   1. 盘点多个环境或命名空间、暂不接管配置 → `DATASOURCE::SAE::Namespaces`（[官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespaces)）：无必填属性，顶层输出仅 `NamespaceIds`（标识列表）与 `Namespaces`（基础字段列表）。
   2. 已定位单目标，需要网络、应用数或发布单状态 → `DATASOURCE::SAE::Namespace`。
   3. 目标承载既有应用、可能纳管或替换 → 先读[迁入保护专题](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)的三选一与保护机制，前置检查按[查询刷新与运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)，再配置资源。
   4. 全新规划、栈内新建环境标识 → `ALIYUN::SAE::Namespace`，不经存量查询。
   只需标识和基础字段时停在列表输出，不逐项查详情；需要列表未列出的网络或运行详情，再从 `NamespaceIds` 定位后转单项查询。列表查询依赖存量命名空间已存在，只读、不等同纳管或保护；只读盘点不必先读迁入专题。

- **隔离层级**：命名空间仅提供服务调用与配置推送的逻辑隔离，不是网络隔离边界：无需区分环境用默认；可共用网络的多环境同 VPC 多命名空间；需网络隔离分 VPC；跨地域分别规划。先定隔离层级，再选创建、沿用或只读。见[按隔离需求选择 SAE 命名空间隔离层级](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-levels.md)。

- **多环境成本**：先满足隔离与配置边界，再用一键启停、按量计费或资源包降低测试闲置成本；启停对象是应用，命名空间只是选择范围，不为降本牺牲隔离。见[SAE 开发测试多环境规划：隔离与成本分开决策](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-and-cost.md)。

- **复用已有命名空间**：栈外已有目标（含默认），只需读标识、网络或运行详情用 `DATASOURCE::SAE::Namespace`；同栈创建后补读详情也用数据源。见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)与[命名空间排查](knowledge://clouds/aliyun/products/sae/sae-namespace-troubleshooting.md)。

- **新建自定义命名空间**：需要栈管理的环境标识用 `ALIYUN::SAE::Namespace`；创建资源仅输出 `NamespaceId`，同栈要读 VPC、应用数、发布单状态等详情时追加数据源并引用该输出。见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。

- **保密字典**：私有镜像仓库账号密码供拉取镜像鉴权用 `ALIYUN::SAE::Secret`；创建型资源依赖命名空间存在，仅支持 `kubernetes.io/dockerconfigjson`，不是通用配置存储。见[SAE 保密字典常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)。

- **绑定 NLB**：已有 SAE 应用与 NLB 实例、由栈建立绑定时用 `ALIYUN::SAE::NlbBinding`；不创建应用或 NLB，`AppId`、`NlbId`、`Listeners` 必填，`Listeners` 最多一项且字段不允许更新，变更不按原地更新设计。见[SAE 应用绑定 NLB：配置约束与变更条件](knowledge://clouds/aliyun/products/sae/sae-nlb-binding-constraints.md)。

## 影响设计的关键约束

- `ALIYUN::SAE::Namespace` 的 `NamespaceId`、`NamespaceName` 必填；`NamespaceId` 不允许更新，短 ID 部分仅小写英文字母或数字。控制台创建命名空间需关联 VPC，但 ROS 创建资源属性中没有 VPC 绑定字段，网络绑定在模板外处理，不要臆造属性。见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。
- `DATASOURCE::SAE::Namespace` 查询属性全部可选，官方推荐用不带地域前缀的 `NameSpaceShortId`（注意 `NameSpace` 大小写）定位；`VpcId`、`VSwitchId`、`AppCount` 等详情只能从数据源输出获取。`RefreshOptions` 默认 `Never`，栈更新不重查；前置检查何时设 `Always` 或重查见[查询刷新与运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)。
- `ALIYUN::SAE::Secret` 四个属性均必填；仅 `SecretData` 允许原地更新，其余标识类属性变更须评估替换影响；可用输出仅 `SecretId` 与 `NamespaceId`。见[SAE 保密字典常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)。
- 外部传入的属性值建参数并 `Ref` 绑定；调用方要求必填的输入不设 `Default`。参数类型跟随属性：字符串用 `String`，列表或对象用 `Json`，整数用 `Number`。资源枚举（如 `RefreshOptions` 的 `Always`/`Never`）约束属性取值，不是参数限制，未明确要求不补 `AllowedValues`。参数名可自定，属性与输出名按官方定义拼写，显式绑定优先。

## 专题与官方资料

- 已对照官方定义的结论（含 `DATASOURCE::SAE::Namespaces` 属性与输出）直接使用；不为同一结论换专题、跨产品检索、调用 `GetResourceType` 或抓取页面。字段未覆盖、版本差异、摘录截断或冲突才按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)核对；抓取失败不重试，仍不足标记未确认。
- ROS 模板语法见[模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)、[条件](https://help.aliyun.com/zh/ros/user-guide/conditions)、[资源](https://help.aliyun.com/zh/ros/user-guide/resources)、[Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)与[AssociationProperty 和 AssociationPropertyMetadata](https://help.aliyun.com/zh/ros/user-guide/associationproperty-and-associationpropertymetadata/)。
