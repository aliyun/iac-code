# 阿里云轻量应用服务器（SWAS）产品指南

轻量应用服务器（SWAS）面向个人网站、开发测试、小型 Web 与单机应用，把 vCPU、内存、系统盘、公网带宽和流量组合成套餐，并提供常用应用镜像，用于降低单实例交付与基础运维成本。SWAS 是独立产品，底层复用 ECS 的计算、存储和网络资源；OpenAPI 产品标识为 `SWAS-OPEN`，套餐、镜像、数据盘和防火墙使用 SWAS 自己的接口与资源模型，不能与 ECS 镜像 ID、安全组 ID 混用。参见[产品概述](https://help.aliyun.com/zh/simple-application-server/product-overview/what-is-simple-application-server)与[与 ECS 对比](https://help.aliyun.com/zh/simple-application-server/product-overview/comparison-between-simple-application-server-and-ecs)。

## 何时选择 SWAS

- 一台服务器即可承载业务、希望减少环境搭建和日常运维时，优先选择 SWAS；标准应用或容器环境优先复用应用镜像，例如 WordPress、Docker。
- 需要 GPU、复杂网络、弹性伸缩、更丰富实例规格或多块数据盘时，选择 ECS，不强行用 SWAS 组合实现。
- 套餐内公网带宽是出、入方向的峰值上限，不等于公网质量保障；对公网质量或固定公网带宽计费有强诉求时，评估 ECS。参见[使用限制](https://help.aliyun.com/zh/simple-application-server/product-overview/limits)。
- 复制已配置环境时，优先使用 SWAS 自定义镜像，减少手工部署差异；镜像选择见[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)。
- 已有满足要求的实例且只需读取信息时，复用实例并用数据源查询；需要资源栈统一创建、变更和释放实例时，选择创建类资源，数据源不能替代创建资源。

## 套餐与资源边界概要

- 套餐与镜像按地域独立提供。先查询目标地域实际结果，再确定 `PlanId` 与 `ImageId`；不按 ID 猜测配置，也不直接复用其他地域的选择。字段解析、`OriginPrice`、`SupportPlatform`、`Flow` 与镜像筛选规则见[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)。
- 套餐已包含系统盘、公网带宽和流量能力，不要为同一能力重复配置 ECS 系统盘或 EIP。流量计价、超额流量、套餐价格比较和数据盘费用口径见[套餐计费与选型比较](knowledge://clouds/aliyun/products/swas/billing-and-plan-selection.md)。
- 数据超过系统盘容量时，先判断是数据盘需求还是系统盘需求；每台实例最多一块数据盘，套餐升配仅以套餐为单位且会重启。购买、续费、扩容与升配边界见[数据盘与套餐升配](knowledge://clouds/aliyun/products/swas/disk-and-upgrades.md)。
- 入方向流量由 SWAS 防火墙控制，出方向默认允许；公网 IP、默认端口、防火墙配额、内网互通与 VPC 连接前提见[防火墙与网络互通](knowledge://clouds/aliyun/products/swas/firewall-and-network.md)。
- 重要数据先备份再执行高风险操作；快照数量与保留边界、系统重置影响见[备份、快照与系统重置](knowledge://clouds/aliyun/products/swas/backup-and-reset.md)。

## ROS 资源：查询已有实例

`DATASOURCE::SWAS::Instance` 是只读数据源，按必填的 `Properties.InstanceId` 读取部署地域中单台已有轻量应用服务器的详情，不创建或修改实例；已确定单台实例、需要引用其状态、IP、套餐、镜像或资源归属信息时选用。输入约束、返回字段、`RefreshOptions` 刷新选择与条件化写法见[查询已有轻量应用服务器实例](knowledge://clouds/aliyun/products/swas/query-existing-instance.md)。

## ROS 资源：批量筛选已有实例

`DATASOURCE::SWAS::Instances` 同为只读数据源，按实例 ID 列表、名称、套餐类型、资源组与实例状态批量筛选部署地域中的已有实例，不创建或修改实例；需要圈定多台实例并把查询结果交给输出或下游资源引用时选用。返回 `Instances` 详情列表与 `InstanceIds` ID 列表两类输出；`Properties.RefreshOptions` 默认 `Never`（栈更新不重新查询），更新后依赖栈外最新实例信息时显式设为 `Always`。筛选合法取值、两类输出的引用示例与刷新时机判断见[按条件批量查询已有实例](knowledge://clouds/aliyun/products/swas/batch-query-instances.md)。

## 官方参考

- [产品概述](https://help.aliyun.com/zh/simple-application-server/product-overview/what-is-simple-application-server)
- [与 ECS 对比](https://help.aliyun.com/zh/simple-application-server/product-overview/comparison-between-simple-application-server-and-ecs)
- [使用限制](https://help.aliyun.com/zh/simple-application-server/product-overview/limits)
- [计费项](https://help.aliyun.com/zh/simple-application-server/product-overview/billable-items)
- [DATASOURCE::SWAS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instance)
- [DATASOURCE::SWAS::Instances](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instances)
