# 阿里云轻量应用服务器（SWAS）产品指南

轻量应用服务器（SWAS）面向单台服务器承载的网站建设、开发测试、小型应用等低负载场景，将 vCPU、内存、系统盘、公网带宽和流量组合成套餐，并提供应用镜像、系统镜像与自定义镜像，用于快速交付应用并降低基础运维成本。SWAS 是独立产品，底层基于 ECS 的计算、存储和网络资源，计算规格适用于低负载应用；OpenAPI 产品标识为 `SWAS-OPEN`，套餐、镜像、数据盘和防火墙使用 SWAS 自己的接口与资源模型，不能与 ECS 镜像 ID、安全组 ID 混用。参见[产品概述](https://help.aliyun.com/zh/simple-application-server/product-overview/what-is-simple-application-server)与[与 ECS 对比](https://help.aliyun.com/zh/simple-application-server/product-overview/comparison-between-simple-application-server-and-ecs)。

## 相关知识

- [适用场景与负载选型](knowledge://clouds/aliyun/products/swas/scenario-selection.md)：新建前判断低负载场景是否适用、何时改选 ECS，以及应用镜像、系统镜像与自定义镜像的选择。
- [套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)：查询目标地域套餐与镜像，核对 `PlanId`、`ImageId`、规格与价格口径。
- [套餐类型与公网 IP 选型](knowledge://clouds/aliyun/products/swas/plan-selection.md)：五类套餐类型的适用条件、多公网 IP 与上一代可购性核实。
- [资源边界与运维操作](knowledge://clouds/aliyun/products/swas/operations.md)：数据盘、防火墙、计费、升级与备份等运维边界。
- [存量实例迁移决策](knowledge://clouds/aliyun/products/swas/migration.md)：数据源输入绑定、查询复核顺序、存量基线、镜像取值与切换处置。
- [实例不可用与公网访问异常排查](knowledge://clouds/aliyun/products/swas/troubleshooting.md)：查询有结果但实例不可用或公网访问异常时的状态分流与排查顺序。
- [栈外处置后的复查与刷新恢复](knowledge://clouds/aliyun/products/swas/refresh-recovery.md)：处置后复查仍见旧状态时，分清旧返回、刷新触发与实例恢复。

## 何时选择 SWAS

- 新建前先按业务负载完成适用性判断：单台服务器即可承载的低负载场景，且希望以套餐获得计算、存储与网络资源、减少环境搭建和日常运维时选 SWAS。镜像类型（应用镜像开箱即用、系统镜像自行安装、自定义镜像复制环境）的判断顺序与易错场景见[适用场景与负载选型](knowledge://clouds/aliyun/products/swas/scenario-selection.md)。
- 需要其他实例类型，或需要较高 CPU 性能负载（例如大型应用、视频编码）时改选云服务器 ECS；GPU、复杂网络、弹性伸缩、更丰富实例规格或多块数据盘同理，不强行用 SWAS 套餐组合实现。
- 业务需要多个公网 IP 时不必直接放弃 SWAS：官方套餐类型存在多公网 IP 型（`MULTI_IP`），先按目标地域套餐查询核实再决策，不凭默认单 IP 表述排除产品；套餐类型创建时定型，升配不能跨类型切换。适用条件与核实顺序见[套餐类型与公网 IP 选型](knowledge://clouds/aliyun/products/swas/plan-selection.md)。
- 已有满足要求的实例且只需读取信息时，用数据源只读查询复用（见下文数据源一节）。

## 套餐、镜像与资源边界

- 套餐与镜像按地域独立提供，先查询目标地域的实际结果再确定 `PlanId` 与 `ImageId`，只使用 `ListImages` 返回的 SWAS `ImageId`。镜像类型选择见[适用场景与负载选型](knowledge://clouds/aliyun/products/swas/scenario-selection.md)，查询方法与价格口径见[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)。
- 套餐已含系统盘、公网带宽和流量；每台实例最多一块单独计费的数据盘；仅支持以套餐为单位升配，不支持降配；访问 VPC 内其他云产品需先建立 VPC 连接。公网 IP 的更换限制、数据盘、防火墙、计费、升级与备份等边界见[资源边界与运维操作](knowledge://clouds/aliyun/products/swas/operations.md)。

## ROS 数据源：只读查询已有实例

`DATASOURCE::SWAS::Instance`（单台，仅 `InstanceId` 必填，`String`）与 `DATASOURCE::SWAS::Instances`（批量）读取指定地域内已有 SWAS 实例的详情，都是只读数据源，不创建、修改或接管实例，两者输入不可混用。批量数据源官方 schema 全部属性为 `InstanceIds`、`InstanceName`、`PlanType`、`ResourceGroupId`、`Status` 五个筛选属性与 `RefreshOptions`，均可选、无必填，按查询需要传入。

- 选型：已知单个实例 ID、只需该实例平铺字段时用 `DATASOURCE::SWAS::Instance`；需要一次读取多台，或按实例名称、状态、资源组、套餐类型圈定存量时用 `DATASOURCE::SWAS::Instances`（不传筛选即查询该地域全部实例）。
- 圈定存量范围显式用 `InstanceIds`（`List`，1–100 个实例 ID）或 `ResourceGroupId`，不依赖无筛选的全地域结果；必须传目标地域实际的 SWAS 实例 ID，不是 ECS 实例 ID。按套餐类型圈定用 `PlanType`，五类类型含义、多公网 IP 判断与上一代可购性核实见[套餐类型与公网 IP 选型](knowledge://clouds/aliyun/products/swas/plan-selection.md)。
- 输入绑定：必填输入用无 `Default` 的外部参数承接，参数名跟随调用方约定、类型随属性类型（列表用 `Json`），未要求的字段不自行补充；单台数据源不接受批量筛选属性。查询无结果或输入报错先按对象形态核对单台/批量、目标地域与实例 ID 或筛选条件，绑定细则与复核顺序见[存量实例迁移决策](knowledge://clouds/aliyun/products/swas/migration.md)。
- 返回属性按类型区分：批量顶层只有 `InstanceIds`（查询结果 ID 列表，与同名筛选输入不同）和 `Instances`（详情列表），套餐、镜像、IP、状态等单机字段在列表元素内；单台直接返回平铺单机字段。输出用 `Fn::GetAtt` 取对应返回属性，不能对批量顶层取单机字段。
- 只读引用不改变旧实例的归属、生命周期与计费，变更、续费与释放仍在栈外；修改筛选只改变查询范围，删除资源栈只移除查询引用，不停机、不释放旧实例。需要栈内统一管理时按查询基线用创建类资源新建；新建不等于认领旧实例，旧实例继续存在并计费。
- 查询有返回不等于实例运行中：`Disabled`（不可用）不能直接当运行中基线，先读 `DisableReason` 再定基线或先在栈外处置；公网异常先核对 `DdosStatus` 与 `BusinessStatus`，不先改套餐或镜像。分流见[实例不可用与公网访问异常排查](knowledge://clouds/aliyun/products/swas/troubleshooting.md)。
- `RefreshOptions` 只规定资源栈更新时是否重查（`Never` 默认更新时不刷新，`Always` 更新时始终刷新），改策略不是修复；需要栈内最新基线时设 `Always` 并触发一次资源栈更新。栈外处置后复查仍见旧状态：默认 `Never` 的旧返回不能证明当前仍故障，先确认是否发生栈更新、该次所用策略与重查时点是否晚于处置完成，再按刷新后同一实例的状态判断恢复，不据此重复处置或改套餐、换镜像；分支与复查步骤见[栈外处置后的复查与刷新恢复](knowledge://clouds/aliyun/products/swas/refresh-recovery.md)。

属性必填性、取值与返回层级以官方 [DATASOURCE::SWAS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instance) 与 [DATASOURCE::SWAS::Instances](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instances) 为准。先读本库入口与专题、按官方 schema 链接核对，仅在未覆盖时检索；检索或网络失败不反复重试，以已核实事实继续。未覆盖细节查官方资源定义，查不到则标注待核实，不凭摘录推断。
