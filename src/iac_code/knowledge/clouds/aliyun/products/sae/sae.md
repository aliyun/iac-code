# Serverless 应用引擎（SAE）

Serverless 应用引擎 SAE（Serverless App Engine）是零代码改造、自适应弹性的应用全托管平台：上传源代码、代码包或 Docker 镜像即可秒级部署任意语言的在线应用与 Job 任务，平台代管底层计算资源，免除 IaaS 和 K8s 运维，实例自动伸缩、按实际用量计费，开箱即用日志、监控、负载均衡等能力。适用于微服务、单体应用、前后端分离、静态网站及 AI 应用（例如部署 Dify）等场景。见[产品首页](https://help.aliyun.com/zh/sae/)与[什么是 Serverless 应用引擎](https://help.aliyun.com/zh/sae/product-overview/what-is-serverless-app-engine)。

命名空间是 SAE 中逻辑隔离的运行环境，从服务调用与分布式配置推送的视角隔离开发、测试、生产等环境（[基本概念](https://help.aliyun.com/zh/sae/product-overview/terms)）。SAE 为每个地域提供一个默认命名空间，无需手动创建；默认命名空间不满足业务隔离需求时才新建自定义命名空间（[管理命名空间](https://help.aliyun.com/zh/sae/manage-namespaces-2-0)）。

本页覆盖命名空间相关的两个 ROS 类型：`ALIYUN::SAE::Namespace`（创建并管理）与 `DATASOURCE::SAE::Namespace`（只读查询已有）。其他 SAE 资源类型不在覆盖范围内，使用前查官方 ROS 资源目录与 `GetResourceType` 资源定义（入口：<https://help.aliyun.com/zh/ros/>），不要凭字段名推断未覆盖的属性或约束。

## 核心选型：新建、复用还是纳管存量命名空间

- **新建自定义命名空间**：需要按环境（如 dev/test/prod）隔离应用、且默认命名空间不够用时，用 `ALIYUN::SAE::Namespace` 纳入栈管理。命名空间 ID 创建后不可修改，标识要在设计期定好。操作与约束见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。
- **复用已有命名空间**：目标命名空间已在栈外存在（含地域默认命名空间），只需读取其标识、网络与运行详情时，用 `DATASOURCE::SAE::Namespace`。数据源只查询、不创建，也不会把已有资源纳入栈的生命周期。见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。
- **同栈先创建、后读取详情**：创建资源仅输出 `NamespaceId`；需要 VPC、应用数、发布单状态等详情时，在同一模板追加数据源，并用 `{"Fn::GetAtt": ["<创建资源逻辑ID>", "NamespaceId"]}` 作为数据源的查询属性，同时建立先创建后查询的依赖。接线方式、刷新策略与按环境条件化查询见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。
- **存量命名空间改为栈统一管理**：命名空间已在控制台创建并承载应用，希望模板接管其配置时，先在只读引用、资源导入纳管、新建替换中三选一：不需要模板管理配置就选数据源；需要接管名称、描述等可更新属性且确认支持导入才走导入；必须更换 `NamespaceId` 只能新建替换。导入支持与标识符属性先经 ROS 官方导入文档或 `GetResourceType` 核实；导入模板须设置资源级 `DeletionPolicy`（官方建议 `Retain`），并按需启用资源栈删除保护。决策依据与保护机制见[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)；导入与删除保护官方入口见[资源导入概览](https://help.aliyun.com/zh/ros/user-guide/overview-6)与[启用删除保护](https://help.aliyun.com/zh/ros/user-guide/enable-deletion-protection)。

## 影响设计的关键约束

- `ALIYUN::SAE::Namespace` 的 `NamespaceId`、`NamespaceName` 必填；`NamespaceId` 不允许更新，短 ID 部分仅小写英文字母或数字。格式与更新行为的细节见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。
- `DATASOURCE::SAE::Namespace` 的查询属性全部可选，官方推荐用不带地域前缀的 `NameSpaceShortId`（注意 `NameSpace` 的大小写）定位；`VpcId`、`VSwitchId`、`AppCount` 等详情只能从数据源输出获取，创建资源不输出这些字段。见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。
- **参数与属性、输出分属两层**：参数名由调用方自定，资源属性名与输出名固定按官方定义拼写（数据源短版 ID 为 `NameSpaceShortId`，S 大写）；必填输入以不设置 `Default` 表达，`Required` 仅影响前端展示、不参与校验；显式绑定优先，仅对其余输入用默认命名，同一输入不得重复生成默认参数；需求中出现的属性名只指明要绑定的资源属性，不等于调用方已指定参数名；短版 ID 的长度与字符约束不得加到完整 ID 参数上；创建资源仅输出 `NamespaceId`，详情引用一律取自数据源输出列表。逐项核对清单见[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。
- 命名空间与 VPC 的关联在控制台创建时必选，但 ROS 创建资源的属性中没有 VPC 绑定字段；需要在模板中控制网络绑定时先核对官方资源定义，不要臆造属性。边界说明见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。

## 字段查证与通用语法

- **按场景取页**：只读查询已有并输出详情，读[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)（定位属性、完整输出列表、同栈接线、刷新策略）加[参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)（参数声明、约束落点、引用边界）；新建读[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)加同一核对专题；纳管存量读[迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。本页已索引全部专题，不必再列目录探索；只有这些专题未覆盖的字段才查[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)。
- **已覆盖字段离线可用**：拼写、可选性、约束与输出列表已对照官方定义核实，直接采用，不要为“再确认一次”发起联网抓取。遇到名称解析或网络错误（离线环境常见）时不重试同一 URL、也不改用其他 URL 试探，按已核实规则继续；未覆盖字段保留官方入口待查，不臆造取值。
- ROS 模板通用结构、条件与资源依赖见 [ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)、[条件](https://help.aliyun.com/zh/ros/user-guide/conditions)与[资源](https://help.aliyun.com/zh/ros/user-guide/resources)。
- 参数元数据规范（`AssociationProperty`、`AssociationPropertyMetadata`、`Label`）见 [Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)与[AssociationProperty 和 AssociationPropertyMetadata](https://help.aliyun.com/zh/ros/user-guide/associationproperty-and-associationpropertymetadata/)。
