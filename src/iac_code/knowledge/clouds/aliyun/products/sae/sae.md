# Serverless 应用引擎（SAE）

Serverless 应用引擎 SAE（Serverless App Engine）是零代码改造、自适应弹性的应用全托管平台：上传源代码、代码包或 Docker 镜像即可秒级部署任意语言的在线应用与 Job 任务，平台代管底层计算资源，免除 IaaS 和 K8s 运维，实例自动伸缩、按实际用量计费，开箱即用日志、监控、负载均衡等能力。适用于微服务、单体应用、前后端分离、静态网站及 AI 应用（例如部署 Dify）等场景。见[产品首页](https://help.aliyun.com/zh/sae/)与[什么是 Serverless 应用引擎](https://help.aliyun.com/zh/sae/product-overview/what-is-serverless-app-engine)。

命名空间是 SAE 中逻辑隔离的运行环境，从服务调用与分布式配置推送的视角隔离开发、测试、生产等环境（[基本概念](https://help.aliyun.com/zh/sae/product-overview/terms)）。SAE 为每个地域提供一个默认命名空间，无需手动创建；默认命名空间不满足业务隔离需求时才新建自定义命名空间（[管理命名空间](https://help.aliyun.com/zh/sae/manage-namespaces-2-0)）。

本页覆盖命名空间相关的两个 ROS 类型：`ALIYUN::SAE::Namespace`（创建并管理）与 `DATASOURCE::SAE::Namespace`（只读查询已有）。其他 SAE 资源类型不在覆盖范围内，使用前查官方 ROS 资源目录与 `GetResourceType` 资源定义（入口：<https://help.aliyun.com/zh/ros/>），不要凭字段名推断未覆盖的属性或约束。

## 核心选型：新建还是复用命名空间

- **新建自定义命名空间**：需要按环境（如 dev/test/prod）隔离应用、且默认命名空间不够用时，用 `ALIYUN::SAE::Namespace` 纳入栈管理。命名空间 ID 创建后不可修改，标识要在设计期定好。操作与约束见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。
- **复用已有命名空间**：目标命名空间已在栈外存在（含地域默认命名空间），只需读取其标识、网络与运行详情时，用 `DATASOURCE::SAE::Namespace`。数据源只查询、不创建，也不会把已有资源纳入栈的生命周期。见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。
- **同栈先创建、后读取详情**：创建资源仅输出 `NamespaceId`；需要 VPC、应用数、发布单状态等详情时，在同一模板追加数据源，并用 `{"Fn::GetAtt": ["<创建资源逻辑ID>", "NamespaceId"]}` 作为数据源的查询属性，同时建立先创建后查询的依赖。接线方式、刷新策略与按环境条件化查询见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。

## 影响设计的关键约束

- `ALIYUN::SAE::Namespace` 的 `NamespaceId`、`NamespaceName` 必填；`NamespaceId` 不允许更新，短 ID 部分仅小写英文字母或数字。格式与更新行为的细节见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。
- `DATASOURCE::SAE::Namespace` 的查询属性全部可选，官方推荐用不带地域前缀的 `NameSpaceShortId`（注意 `NameSpace` 的大小写）定位；`VpcId`、`VSwitchId`、`AppCount` 等详情只能从数据源输出获取，创建资源不输出这些字段。见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。
- 命名空间与 VPC 的关联在控制台创建时必选，但 ROS 创建资源的属性中没有 VPC 绑定字段；需要在模板中控制网络绑定时先核对官方资源定义，不要臆造属性。边界说明见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。

## 字段查证与通用语法

- 字段未覆盖、摘录截断或存在版本差异时，按[SAE 资源字段核对与查询重试](knowledge://clouds/aliyun/products/sae/schema-lookup.md)的查证顺序与失败处理执行，不臆造取值。
- ROS 模板通用结构、函数、条件部署与资源依赖见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 参数元数据规范（`AssociationProperty`、`Label`、分组）见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
