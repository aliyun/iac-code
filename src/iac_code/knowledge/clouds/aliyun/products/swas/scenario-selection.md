# 适用场景与负载选型

产品入口：[轻量应用服务器产品指南](knowledge://clouds/aliyun/products/swas/swas.md)。本页处理新建轻量应用服务器前的业务适用性判断：按单台承载能力与 CPU 负载决定选 SWAS 还是云服务器 ECS，并在确定使用 SWAS 后区分应用镜像、系统镜像与自定义镜像。多公网 IP、套餐类型与上一代可购性见[套餐类型与公网 IP 选型](knowledge://clouds/aliyun/products/swas/plan-selection.md)；套餐与镜像的地域查询方法见[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)；数据盘、升配等资源边界见[资源边界与运维操作](knowledge://clouds/aliyun/products/swas/operations.md)。

## 何时采用 SWAS

- 官方定位：轻量应用服务器面向单台服务器的网站建设、开发测试、小型应用等轻量应用场景，提供一键部署应用、一站式域名解析、安全管理和运维监控等服务；正在了解云计算的入门用户，以及要在单台服务器部署简单应用的个人开发者、中小企业推荐选择（[轻量应用服务器](https://help.aliyun.com/zh/simple-application-server/)、[什么是轻量应用服务器](https://help.aliyun.com/zh/simple-application-server/product-overview/what-is-simple-application-server)；适用人群对比见[与 ECS 对比](https://help.aliyun.com/zh/simple-application-server/product-overview/comparison-between-simple-application-server-and-ecs)）。
- 判断条件：一台服务器即可承载业务，负载属于网站建设、开发测试、小型 Web 应用等低负载场景，且希望以套餐形式获得计算、存储与网络资源、减少环境搭建和基础运维时，采用 SWAS。
- 计算资源基于 ECS 实例规格，但官方口径是「适用于低负载应用场景」；不要把「基于 ECS」读成 SWAS 提供 ECS 完整规格族与高 CPU 性能。

## 何时改选 ECS

- 官方明确：需要选择其他实例类型，或需要具有较高 CPU 性能负载的实例（例如大型应用、视频编码等）时，使用云服务器 ECS（[什么是轻量应用服务器](https://help.aliyun.com/zh/simple-application-server/product-overview/what-is-simple-application-server)）。
- [与 ECS 对比](https://help.aliyun.com/zh/simple-application-server/product-overview/comparison-between-simple-application-server-and-ecs)补充典型改选形态：需要更丰富的实例类型，例如通用型、计算型、大数据型、弹性裸金属服务器、GPU/FPGA/NPU 异构计算型等（常见示例，非完整清单）；或业务属高并发网站、视频编解码、大型游戏、复杂分布式集群应用等场景。ECS 还支持自行规划和维护网络，镜像种类与计费方式也更丰富；复杂网络、弹性伸缩或多块数据盘不用 SWAS 套餐组合强行实现（边界细节见[资源边界与运维操作](knowledge://clouds/aliyun/products/swas/operations.md)）。
- 判断顺序：先按负载与场景定型产品，再选套餐与镜像。SWAS 仅支持以套餐为单位升配、不支持降配，也不支持单独升级 CPU、内存、系统盘或带宽，还不能跨实例规格族或跨云盘类型升级，不能用套餐升配替代实例类型选择（[升级套餐配置](https://help.aliyun.com/zh/simple-application-server/user-guide/upgrade-a-simple-application-server)）。
- 官方未给出「较高 CPU 性能负载」的量化阈值，不推断数值边界：命中大型应用、视频编码等示例时改选 ECS；负载特征不明时先核实业务的 CPU 峰值与持续负载再决策。

## 新建前判断顺序

1. 单台可承载性：业务需要多实例协同、弹性伸缩或集群化部署时，选择云服务器 ECS 等产品，不拆成多台 SWAS 模拟；「单台服务器」是场景定位，不构成对负载类型的豁免。
2. 负载类型：需要其他实例类型，或需要较高 CPU 性能负载（例如大型应用、视频编码）时，按官方概述改用云服务器 ECS，不通过叠加多台 SWAS 或更高套餐逼近 ECS 的规格与性能。
3. 场景匹配：网站建设、开发测试、小型应用等单台可承载的低负载场景选择 SWAS，随后按「镜像选择」确定环境搭建方式。
4. 边界情况：结合目标地域套餐查询与业务容量评估判断（[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)）；套餐价格优势不能替代负载适用性判断，容量需求不确定时先按更高负载对比 ECS 再定。
5. 落地取值：产品与镜像类型定型后，查询目标地域套餐与镜像，把选择落到 `PlanId` 与 `ImageId`（查询方法见[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)）；顺序不能倒置，不先用价格或套餐规格反推产品适用性。

## 镜像选择

- 应用镜像：包含应用及相关初始化数据、应用所需的运行环境与操作系统，创建服务器后可直接使用预置应用程序并按业务自定义配置，开箱即用；适合 WordPress、Docker 等常见应用或容器环境，完整可选镜像以目标地域查询结果为准。
- 系统镜像：仅包含初始操作系统，不含应用数据与环境配置，创建后是纯净操作系统环境，需按业务自行安装应用与依赖；适合自定义技术栈、指定版本组合或需要掌控安装过程的场景。
- 自定义镜像：用于复制已配置环境，优先用于迁移或复用既有环境，并自行验证数据与环境完整性。官方对比明确 SWAS 仅支持应用镜像、系统镜像，以及通过轻量应用服务器生成的自定义镜像，ECS 公共镜像或镜像市场镜像 ID 不直接作为 SWAS 镜像使用（[与 ECS 对比](https://help.aliyun.com/zh/simple-application-server/product-overview/comparison-between-simple-application-server-and-ecs)）。
- 镜像与套餐按地域独立提供：确定类型后仍在目标地域查询可用镜像，用返回的 SWAS `ImageId` 落地，并核对描述中的系统与组件版本，不按返回顺序取第一项（查询方法见[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)）。

## 与存量实例查询的关系

- 新建或迁移前可先用只读数据源核对存量：已知单台实例 ID 用 `DATASOURCE::SWAS::Instance`；批量读取或按实例名称、状态、资源组、套餐类型圈定用 `DATASOURCE::SWAS::Instances`。两者只读查询，不创建、修改或接管实例；单台数据源不接受批量的筛选属性。
- 单台返回的 `ResourceSpec`、`PlanId`、`Image` 等字段可核对存量规格与镜像基线；两类数据源的返回属性与层级见[产品指南](knowledge://clouds/aliyun/products/swas/swas.md)，输入绑定、配置基线与迁移步骤见[存量实例迁移决策](knowledge://clouds/aliyun/products/swas/migration.md)。

## 易错边界

- 漏读「低负载」适用条件，把大型应用、视频编码等高 CPU 负载业务默认放入 SWAS。
- 把「计算资源基于 ECS 实例规格」当成 ECS 全部实例规格与高性能可用。
- 用套餐升配弥补实例类型差异；升配以套餐为单位、会引起重启且不支持降配，不能替代改选 ECS。
- 需要多个公网 IP、GPU、弹性伸缩等能力时不先核实能力并对比 ECS，直接凭默认配置或价格下结论；多公网 IP 型套餐的核实路径见[套餐类型与公网 IP 选型](knowledge://clouds/aliyun/products/swas/plan-selection.md)。
- 镜像误选：需要开箱即用却选系统镜像，增加安装环节；需要纯净环境自行安装或指定版本却选应用镜像，后续重装或改造。
- 只比较套餐价格或规格字段，未先完成场景与负载适用性判断。
