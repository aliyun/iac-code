# 阿里云轻量应用服务器（SWAS）产品指南

轻量应用服务器（SWAS）面向个人网站、开发测试、小型 Web 与单机应用，将 vCPU、内存、系统盘、公网带宽和流量组合成套餐，并提供常用应用镜像，用于降低单实例交付与基础运维成本。SWAS 是独立产品，底层复用 ECS 的计算、存储和网络资源；OpenAPI 产品标识为 `SWAS-OPEN`，套餐、镜像、数据盘和防火墙使用 SWAS 自己的接口与资源模型，不能与 ECS 镜像 ID、安全组 ID 混用。参见[产品概述](https://help.aliyun.com/zh/simple-application-server/product-overview/what-is-simple-application-server)与[与 ECS 对比](https://help.aliyun.com/zh/simple-application-server/product-overview/comparison-between-simple-application-server-and-ecs)。

## 相关知识

- [套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)
- [应用接入 OSS](knowledge://clouds/aliyun/products/oss/application-integration.md)：根据应用和运行环境落实存储身份、上传与访问配置。
- [WordPress 部署与媒体存储](knowledge://common/applications/wordpress.md)：站点地址、媒体存储接入、初始化与验证。

## 何时选择 SWAS

- 一台服务器即可承载业务、希望减少环境搭建和日常运维时，优先选择 SWAS。
- 需要 GPU、复杂网络、弹性伸缩、更丰富实例规格或多块数据盘时，选择 ECS，不强行用 SWAS 组合实现。
- 已有满足要求的实例且只需读取信息时，复用实例并用数据源查询；需要资源栈统一创建、变更和释放实例时，选择创建类资源，数据源不能替代创建资源。
- 复制已配置环境时，优先使用 SWAS 自定义镜像，减少手工部署差异。

## 套餐与镜像

- 套餐与镜像按地域独立提供，先查询目标地域的实际结果，再确定 `PlanId` 与 `ImageId`，不按 ID 猜测配置，也不直接复用其他地域的选择。
- 比较套餐时关注 `Core`、`Memory`、`DiskSize`、`DiskType`、`Bandwidth`、`Flow`、`SupportPlatform`、`OriginPrice`。`OriginPrice` 是字符串金额，`SupportPlatform` 是 JSON 数组形式的字符串；`Flow` 缺失时不推断为零流量或无限流量，结合当前套餐说明判断。
- 标准应用或容器环境优先选择应用镜像，例如 WordPress、Docker；自定义技术栈选择兼容的系统镜像；复制环境使用自定义镜像。核对镜像描述中的系统与组件版本，不按返回顺序取第一项。
- 只使用 `ListImages` 返回的 SWAS `ImageId`，不要直接使用 ECS 镜像 ID，也不要把教程中的旧版本或示例 ID 当成当前可用值。

查询方法与字段解读见[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)，完整字段以[ListPlans](https://help.aliyun.com/zh/simple-application-server/developer-reference/api-swas-open-2020-06-01-listplans)与[ListImages](https://help.aliyun.com/zh/simple-application-server/developer-reference/api-swas-open-2020-06-01-listimages)为准。

## 资源边界与操作

- 套餐已包含系统盘、公网带宽和流量能力，不要为同一能力重复配置 ECS 系统盘或 EIP；实例默认有一个公网 IP，不能更改，到期释放后不保留。
- 每台实例最多挂载一块单独计费的数据盘；数据盘与实例绑定，不能卸载，到期时间相同，续费需一起处理。创建实例时已同时购买数据盘的，后续只能扩容这块盘，不能再新增第二块；数据盘不能合并到系统分区，需要更大系统盘时升级套餐。
- 实例使用 SWAS 防火墙控制入方向流量，出方向默认允许。默认放行端口随操作系统不同：Linux 为 TCP 22、80、443；Windows 为 TCP 3389、80、443；ICMP 默认放行。最多可创建 50 条规则，25 端口默认禁用，发邮件优先使用 465。按最小授权原则配置业务端口与来源地址，不套用 ECS 安全组。
- 套餐和数据盘按包年包月购买，适用的超额公网流量按量计费。套餐可能为固定流量配额或流量不限，判断以当前套餐与计费说明为准，不凭峰值带宽推断流量无限。
- `ListPlans.OriginPrice` 是套餐包月参考价，不等于最终总价；年付折扣、活动优惠和额外数据盘会改变费用。比较价格时保持地域、套餐、购买时长、数量与费用范围一致。
- 套餐仅支持以套餐为单位升配，不支持单独升级 CPU、内存、系统盘或带宽，也不支持降配。升级会引起重启，公网/私网 IP、操作系统、防火墙、快照、自定义镜像和到期时间保持不变。
- 同账号同地域的实例默认内网互通；如需访问 VPC 内的 ECS 或数据库等其他云产品，需先建立 VPC 连接。
- 重要数据保留备份；重置系统前备份系统盘数据，重置会清除原有系统盘内容。快照创建免费，但数量与保留策略受产品限制，不能导出。

资源限制见[使用限制](https://help.aliyun.com/zh/simple-application-server/product-overview/limits)，数据盘操作见[挂载数据盘](https://help.aliyun.com/zh/simple-application-server/user-guide/attach-a-data-disk)，防火墙规则见[管理防火墙](https://help.aliyun.com/zh/simple-application-server/user-guide/manage-the-firewall-of-a-server)，计费口径见[计费项](https://help.aliyun.com/zh/simple-application-server/product-overview/billable-items)，升级限制见[升级套餐配置](https://help.aliyun.com/zh/simple-application-server/user-guide/upgrade-a-simple-application-server)。

## ROS 数据源查询单台实例

`DATASOURCE::SWAS::Instance` 用于读取指定地域中单台已有轻量应用服务器的详情，是只读数据源，不创建或修改实例。适用场景是资源栈需要引用已有实例的状态、IP、套餐、镜像或资源归属信息。

- `Properties.InstanceId`：必填 `String`，传入 SWAS 实例 ID；可引用调用方提供的 `String` 参数，不把示例或旧教程中的实例 ID 当成当前可用值。
- `Properties.RefreshOptions`：可选 `String`，控制资源栈更新时是否重新查询。有效值为 `Never`（默认值）与 `Always`；更新后需要实例最新状态时显式配置 `Always`。
- 常用返回属性包括 `InstanceId`、`InstanceName`、`Status`、`BusinessStatus`、`PublicIpAddress`、`InnerIpAddress`、`RegionId`、`PlanId`、`ImageId`、`Disks`、`NetworkAttributes`、`ResourceSpec`、`ResourceGroupId` 与 `Tags`；完整列表以资源定义为准。
- 传入的必须是 SWAS 实例 ID，不是 ECS 实例 ID；实例必须已在指定地域存在。
- 需要按环境决定是否查询时，在数据源资源定义和引用该数据源的输出上设置同一个 `Condition`，让资源与输出同时启用或跳过。

完整属性、返回值与条件语义见[DATASOURCE::SWAS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instance)。

## 官方参考

- [产品概述](https://help.aliyun.com/zh/simple-application-server/product-overview/what-is-simple-application-server)
- [与 ECS 对比](https://help.aliyun.com/zh/simple-application-server/product-overview/comparison-between-simple-application-server-and-ecs)
- [使用限制](https://help.aliyun.com/zh/simple-application-server/product-overview/limits)
- [计费项](https://help.aliyun.com/zh/simple-application-server/product-overview/billable-items)
- [挂载数据盘](https://help.aliyun.com/zh/simple-application-server/user-guide/attach-a-data-disk)
- [管理防火墙](https://help.aliyun.com/zh/simple-application-server/user-guide/manage-the-firewall-of-a-server)
- [升级套餐配置](https://help.aliyun.com/zh/simple-application-server/user-guide/upgrade-a-simple-application-server)
- [DATASOURCE::SWAS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instance)
