# 阿里云轻量应用服务器（SWAS）产品指南

轻量应用服务器（SWAS）面向个人网站、开发测试、小型 Web 与单机应用，将 vCPU、内存、系统盘、公网带宽和流量组合成套餐，并提供常用应用镜像，用于降低单实例交付与基础运维成本。SWAS 是独立产品，底层复用 ECS 的计算、存储和网络资源；OpenAPI 产品标识为 `SWAS-OPEN`，套餐、镜像、数据盘和防火墙使用 SWAS 自己的接口与资源模型，不能与 ECS 镜像 ID、安全组 ID 混用。参见[产品概述](https://help.aliyun.com/zh/simple-application-server/product-overview/what-is-simple-application-server)与[与 ECS 对比](https://help.aliyun.com/zh/simple-application-server/product-overview/comparison-between-simple-application-server-and-ecs)。

## 相关知识

- [套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)
- [套餐类型与公网 IP 选型](knowledge://clouds/aliyun/products/swas/plan-selection.md)：五类套餐类型的适用条件、多公网 IP 与上一代可购性核实。
- [应用接入 OSS](knowledge://clouds/aliyun/products/oss/application-integration.md)：根据应用和运行环境落实存储身份、上传与访问配置。
- [WordPress 部署与媒体存储](knowledge://common/applications/wordpress.md)：站点地址、媒体存储接入、初始化与验证。

## 何时选择 SWAS

- 一台服务器即可承载业务、希望减少环境搭建和日常运维时优先 SWAS；需要 GPU、复杂网络、弹性伸缩、更丰富实例规格或多块数据盘时选择 ECS，不强行用 SWAS 组合实现。
- 业务需要多个公网 IP 时不必直接放弃 SWAS：官方套餐类型中存在多公网 IP 型（`MULTI_IP`），先按目标地域套餐查询核实其提供情况再决策，不凭「默认配置一个固定公网 IP」的表述排除产品；五类套餐类型的适用条件见[套餐类型与公网 IP 选型](knowledge://clouds/aliyun/products/swas/plan-selection.md)。
- 已有满足要求的实例且只需读取信息时，用数据源只读查询复用（见下文数据源一节）。

## 套餐、镜像与资源边界

- 套餐与镜像按地域独立提供，先查询目标地域的实际结果再确定 `PlanId` 与 `ImageId`，只使用 `ListImages` 返回的 SWAS `ImageId`。镜像类型选择、查询方法与价格口径见[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)。
- 套餐已含系统盘、公网带宽和流量；每台实例最多一块单独计费的数据盘；仅支持以套餐为单位升配，不支持降配；访问 VPC 内其他云产品需先建立 VPC 连接。公网 IP 的更换限制、数据盘、防火墙、计费、升级与备份等边界见[资源边界与运维操作](knowledge://clouds/aliyun/products/swas/operations.md)。

## ROS 数据源：只读查询已有实例

`DATASOURCE::SWAS::Instance`（单台，仅 `InstanceId` 必填，`String`）与 `DATASOURCE::SWAS::Instances`（批量，无必填属性，筛选属性均可选、可组合，按查询需要传入即可）读取指定地域内已有 SWAS 实例的详情，都是只读数据源，不创建、修改或接管实例，两者输入不可混用。

- 选型：已知单个实例 ID、只需该实例平铺字段时用 `DATASOURCE::SWAS::Instance`；需要一次读取多台，或按实例名称、状态、资源组、套餐类型圈定存量时用 `DATASOURCE::SWAS::Instances`（不传筛选即查询该地域全部实例）。
- 只读引用不改变旧实例的归属、生命周期与计费，变更、续费与释放仍在栈外；修改筛选只改变查询范围，删除资源栈只移除查询引用，不停机、不释放旧实例。需要栈内统一管理时按查询基线用创建类资源新建；新建不等于认领旧实例，旧实例继续存在并计费。
- 返回属性按类型区分：批量顶层只有 `InstanceIds`（官方描述「轻量应用服务器 ID 列表」，是查询结果，与同名筛选输入不同）和 `Instances`（官方描述「轻量应用服务器详情信息组成列表」），套餐、镜像、IP 等单机字段在列表元素内；单台直接返回平铺单机字段（`PlanType`、`PlanId`、`PublicIpAddress`、`Image` 等）。输出用 `Fn::GetAtt` 取对应返回属性，不能对批量顶层取单机字段；需求或文档中的中文属性描述不是属性名，按语义对应到上述英文返回属性名再写 `Fn::GetAtt`。
- `RefreshOptions` 默认 `Never`，栈更新不刷新查询结果；迁移期需要最新基线时显式设 `Always`，避免按过期数据决策。
- 圈定存量范围显式用 `InstanceIds`（`List`，1–100 个实例 ID）或 `ResourceGroupId`，不依赖无筛选的全地域结果；必须传目标地域实际的 SWAS 实例 ID，不是 ECS 实例 ID。
- 按套餐类型圈定存量用 `PlanType` 筛选；五类类型含义、多公网 IP 判断与上一代可购性核实见[套餐类型与公网 IP 选型](knowledge://clouds/aliyun/products/swas/plan-selection.md)。

需要输入参数绑定与必填语义、`Condition` 成对设置、`Fn::GetAtt` 结果层级、筛选属性完整名称与取值、配置基线步骤、镜像取值细则或切换处置时，读[存量实例迁移决策](knowledge://clouds/aliyun/products/swas/migration.md)。必填性、筛选取值与返回属性名以官方 [DATASOURCE::SWAS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instance) 与 [DATASOURCE::SWAS::Instances](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instances) 为准，未列出的细节查官方资源定义；目标地域实际可购的套餐与镜像按[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)核实。
