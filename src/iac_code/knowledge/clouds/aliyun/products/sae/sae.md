# Serverless 应用引擎（SAE）

Serverless 应用引擎 SAE（Serverless App Engine）是零代码改造、自适应弹性的应用全托管平台：上传源代码、代码包或 Docker 镜像即可秒级部署任意语言的在线应用与 Job 任务，平台代管底层计算资源，免除 IaaS 和 K8s 运维，实例自动伸缩、按实际用量计费，开箱即用日志、监控、负载均衡等能力。适用于微服务、单体应用、前后端分离、静态网站及 AI 应用（例如部署 Dify）等场景。见[产品首页](https://help.aliyun.com/zh/sae/)与[什么是 Serverless 应用引擎](https://help.aliyun.com/zh/sae/product-overview/what-is-serverless-app-engine)。

命名空间是 SAE 中逻辑隔离的运行环境，从服务调用与分布式配置推送的视角隔离开发、测试、生产等环境（[基本概念](https://help.aliyun.com/zh/sae/product-overview/terms)）。SAE 为每个地域提供一个默认命名空间，无需手动创建；默认命名空间不满足业务隔离需求时才新建自定义命名空间（[管理命名空间](https://help.aliyun.com/zh/sae/manage-namespaces-2-0)）。

本页覆盖三个 ROS 类型：`ALIYUN::SAE::Namespace`（创建并管理命名空间）、`DATASOURCE::SAE::Namespace`（只读查询已有命名空间）与 `ALIYUN::SAE::Secret`（在命名空间内创建保密字典）。其他 SAE 资源类型不在覆盖范围内，使用前查官方 ROS 资源目录与 `GetResourceType` 资源定义（入口：<https://help.aliyun.com/zh/ros/>），不要凭字段名推断未覆盖的属性或约束。

## 核心选型：命名空间与保密字典

- **按隔离需求选隔离层级**：命名空间只提供服务调用与分布式配置推送层面的逻辑隔离，不是网络隔离边界。无需区分环境时沿用地域默认命名空间；只需区分环境且可共用网络时，在同一 VPC 下新建多个自定义命名空间；需要网络隔离时各环境使用不同 VPC；跨地域按资源栈所在地域分别规划命名空间与标识。先定隔离层级，再决定创建、沿用或只读查询命名空间。组合映射与官方依据见[按隔离需求选择 SAE 命名空间隔离层级](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-levels.md)。
- **新建自定义命名空间**：需要栈管理的环境标识时，用 `ALIYUN::SAE::Namespace` 新建。操作与约束见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。
- **复用已有命名空间**：目标命名空间已在栈外存在（含地域默认命名空间），只需读取其标识、网络与运行详情时，用 `DATASOURCE::SAE::Namespace`。数据源只查询、不创建，也不会把已有资源纳入栈的生命周期。见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。查询成功、建栈成功或 `LastChangeOrderRunning` 显示没有运行中发布单，只说明查询与运行状态，不等于最近一次发布成功；最近结果要整组读 `LastChangeOrderStatus` 与 `LastChangeOrderId` 继续核对，判读顺序见[SAE 命名空间常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-namespace-troubleshooting.md)。
- **同栈先创建、后读取详情**：创建资源仅输出 `NamespaceId`；需要 VPC、应用数、发布单状态等详情时，在同一模板追加数据源，把创建资源的 `NamespaceId` 输出作为数据源的查询属性，同时建立先创建后查询的依赖。接线方式、刷新策略与按环境条件化查询见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。
- **存量命名空间改为栈统一管理**：先在只读引用、资源导入纳管、新建替换中三选一——不接管配置选数据源，接管可更新属性且核实支持导入才走导入，必须更换 `NamespaceId` 只能新建替换；导入模板须设置资源级 `DeletionPolicy`（官方建议 `Retain`）。决策依据与保护机制见[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。
- **命名空间内新建保密字典**：存放私有镜像仓库账号密码、供部署时拉取镜像鉴权时用 `ALIYUN::SAE::Secret`（创建型，不能以只读数据源代替）；依赖目标命名空间已存在，类型当前仅支持 `kubernetes.io/dockerconfigjson`，不是通用配置存储。建栈失败或更新不生效先按[SAE 保密字典常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)判定取值、参数接线与更新替换边界。

## 影响设计的关键约束

- `ALIYUN::SAE::Namespace` 的 `NamespaceId`、`NamespaceName` 必填；`NamespaceId` 不允许更新，短 ID 部分仅小写英文字母或数字。细节见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。
- `DATASOURCE::SAE::Namespace` 的查询属性全部可选，官方推荐用不带地域前缀的 `NameSpaceShortId`（注意 `NameSpace` 的大小写）定位；`VpcId`、`VSwitchId`、`AppCount` 等详情只能从数据源输出获取。见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。
- `ALIYUN::SAE::Secret` 四个属性均必填；仅 `SecretData` 允许原地更新（可轮换凭据），`NamespaceId`、`SecretName`、`SecretType` 变更须按 ROS 更新行为评估替换影响；可用输出仅 `SecretId` 与 `NamespaceId`。名称、数据格式与默认命名空间写法等逐项判定见[SAE 保密字典常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)。
- **参数、属性与输出分属两层**：参数名由调用方自定，属性名与输出名按官方定义固定拼写（数据源短版 ID 为 `NameSpaceShortId`，S 大写）；必填以不设置 `Default` 表达；显式绑定优先，约束落在实际承载取值的输入上，调用方未明确指定取值限制时不自行附加 `AllowedValues` 等校验。逐项清单见[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。
- 命名空间与 VPC 的关联在控制台创建时必选，但 ROS 创建资源的属性中没有 VPC 绑定字段；网络绑定在模板外处理，不要臆造属性。隔离层级与 VPC 组合的选择见[按隔离需求选择 SAE 命名空间隔离层级](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-levels.md)，属性边界见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。

## 专题与官方资料

- 命名空间排查入口：查询是否命中、占用（`AppCount`）与「运行中」的区分、发布单「最近结果」的判读顺序与结果缺失时的处置见[SAE 命名空间常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-namespace-troubleshooting.md)；参数绑定、属性拼写与输出引用越界见[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。
- 字段核对顺序：专题中已标注核实的事实直接使用并引用所记官方链接；字段未覆盖、版本差异、摘录截断或出处冲突时，再按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)查官方资源定义与 `GetResourceType`，抓取失败不重复重试。
- ROS 模板结构、条件与资源依赖见 [ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)、[条件](https://help.aliyun.com/zh/ros/user-guide/conditions)与[资源](https://help.aliyun.com/zh/ros/user-guide/resources)；参数语法与元数据见 [Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)与[AssociationProperty 和 AssociationPropertyMetadata](https://help.aliyun.com/zh/ros/user-guide/associationproperty-and-associationpropertymetadata/)。
