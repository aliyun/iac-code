# 套餐与镜像查询

相关入口：[轻量应用服务器产品指南](knowledge://clouds/aliyun/products/swas/swas.md)。

## 何时采用

创建或变更轻量应用服务器前，先查询目标地域实际提供的套餐与镜像，再确定 `PlanId` 与 `ImageId`。套餐与镜像按地域独立提供，不同地域的规格、平台与价格可能不同；不按套餐 ID 猜测配置，不直接复用其他地域的选择，也不把教程中的旧版本或示例 ID 当成当前可用值。为配置迁移复核目标地域套餐与镜像时，迁移决策顺序见[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/swas/config-migration.md)。

## 查询目标地域的套餐

调用 `SWAS-OPEN` 的 `ListPlans`，按目标地域返回套餐列表。筛选会影响设计或成本的配置，并保留对应的 `PlanId`、价格及币种：

- 计算：`Core`（vCPU）、`Memory`（GiB），满足应用及同机运行服务的 CPU、内存需求。
- 存储：`DiskSize`（GiB）、`DiskType`，覆盖系统、应用与数据所需容量及磁盘类型；数据超过系统盘容量时评估数据盘或升配。
- 网络：`Bandwidth`（Mbps）、`Flow`（GB/月），分别对应峰值带宽与每月流量配额，结合访问量选择。
- 平台与价格：`SupportPlatform`、`OriginPrice`、`Currency`，确认套餐平台与包月参考价。

字段解析与易错点：

- `OriginPrice` 返回字符串金额，计算费用时按数值处理，并核对 `Currency` 币种；它是包月参考价，费用口径见[套餐计费与选型比较](knowledge://clouds/aliyun/products/swas/billing-and-plan-selection.md)。
- `SupportPlatform` 是 JSON 数组形式的字符串，常见示例为 `["Linux","Windows"]`；先解析数组再匹配平台，不能当作普通字符串直接比较。
- `Flow` 可能缺失，不将缺失值直接解释为零流量或无限流量；结合当前套餐说明判断，信息不足时保留未知。
- 套餐列表描述规格和参考价格，不代表已经完成库存或创建可行性检查。

## 查询目标地域的镜像

调用 `SWAS-OPEN` 的 `ListImages` 时，可用 `ImageType` 缩小查询范围。常见取值包括 `system`（系统镜像）、`app`（应用镜像）或 `custom`（自定义镜像）；完整定义以 [ListImages](https://help.aliyun.com/zh/simple-application-server/developer-reference/api-swas-open-2020-06-01-listimages) 为准。根据镜像的 `Platform`、名称和描述匹配套餐平台与应用依赖。

镜像选择判断：

- 标准应用或容器环境：优先匹配应用镜像，例如 WordPress、Docker；核对镜像描述中的系统与组件版本是否适配应用。
- 自定义技术栈：选择兼容的系统镜像，自行安装运行环境。
- 复制已有环境：使用轻量应用服务器的自定义镜像，减少手工部署差异。
- 只使用 `ListImages` 返回的 SWAS `ImageId`，不要直接使用 ECS 镜像 ID，也不要把教程中的旧版本或示例 ID 当成当前可用值。
- 镜像列表可能包含旧版本，优先选择仍受维护且满足应用依赖的版本，不按返回顺序直接取第一项。

完整字段以 [ListPlans](https://help.aliyun.com/zh/simple-application-server/developer-reference/api-swas-open-2020-06-01-listplans) 与 [ListImages](https://help.aliyun.com/zh/simple-application-server/developer-reference/api-swas-open-2020-06-01-listimages) 为准。
