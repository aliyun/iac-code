# 无影云电脑（ECD）

无影云电脑（Elastic Desktop Service，原产品名弹性云桌面，融合无影产品技术后更名升级）提供易用、安全、高效的云上桌面服务，用于快速构建并集中管理桌面办公环境（[产品指南](https://help.aliyun.com/zh/wuying-workspace/)）。ROS 资源类型仍沿用 `ECD` 前缀，本页覆盖两层资源：

- `ALIYUN::ECD::Bundle`：桌面套餐（桌面模板），把桌面规格、镜像与系统盘/数据盘配置固化为可复用的 `BundleId`，本身不产生桌面，也不承载计费属性。
- `ALIYUN::ECD::Desktops`：基于套餐在指定工作区内批量创建云桌面，承载计费、用户分配与安全配置决策。

## 核心选型

- **复用已有套餐还是同栈新建**：已有满足规格/镜像/磁盘要求的套餐时，由调用方把 `BundleId` 传给 Desktops，不必在栈内重建；需要沉淀新的规格/镜像/磁盘组合，或希望套餐与桌面同生命周期管理时，才同栈声明 Bundle。规格与镜像匹配、磁盘取值判断见[选择与创建桌面套餐](knowledge://clouds/aliyun/products/ecd/bundle-design.md)。
- **工作区与策略组是外部前提**：Desktops 必填 `BundleId`、`OfficeSiteId`、`PolicyGroupId`，三者都指向已有对象；Bundle 与 Desktops 都不创建工作区或策略组。需要新建时先查官方 ROS 资源目录确认对应资源类型与必填字段，或由调用方提供已有 ID。批量数量、命名、用户分配与磁盘加密等创建期决策见[创建与分配云桌面](knowledge://clouds/aliyun/products/ecd/desktop-provisioning.md)。
- **企业版云电脑上网**需区分地域。中国内地可使用基础带宽。海外及中国港澳台地域（含中国香港）默认不能上网，仅有基础带宽或打开互联网访问开关都不够。在这些地域访问公网须完成企业实名认证，开通公网精品带宽并绑定到目标办公网络，确认公网访问控制允许目标云电脑上网。仅用内网无需购买。
- **估算公网费用**时先核实已有出口的绑定和权限，可复用时不重复购买。需要新购时，在候选方案中说清联网前提，将精品带宽列为必要费用，价格未核实就单列待询价，桌面价不能当作联网总价。[网络 FAQ](https://help.aliyun.com/zh/wuying-workspace/user-guide/network-faq) · [创建与计费](https://help.aliyun.com/zh/wuying-workspace/user-guide/create-a-cloud-computer-3)
- **计费方式**：默认按量付费 `PostPaid`；包年包月 `PrePaid` 会引入购买时长、支付与续费决策，见[计费、购买时长与续费](knowledge://clouds/aliyun/products/ecd/desktop-billing.md)。

## 资源关系与关键约束

- 依赖方向为 Bundle → Desktops：同栈时 Desktops 的 `Properties.BundleId` 用 `Fn::GetAtt` 引用 Bundle 的输出 `BundleId`，ROS 据此自动建立创建顺序（隐式依赖，无需额外 `DependsOn`）；跨栈复用时直接传入已有 ID。
- 必备输入：Bundle 的 `DesktopType`、`ImageId`、`RootDiskSizeGib`、`UserDiskSizeGib`；Desktops 的 `BundleId`、`OfficeSiteId`、`PolicyGroupId`。其他部署模式的条件必选项依据对应资源定义核对。
- 可引用输出：Bundle 仅 `BundleId`；Desktops 为 `DesktopId`、`OrderId`。`Fn::GetAtt` 的属性名须与官方输出一致。
- 给资源或输出附加 `Condition` 控制是否创建，属通用 ROS 能力而非 ECD 产品限制，写法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 约束不确定时的查询入口

本页与专题只保留影响设计、配置与排查结论的字段；完整属性、枚举与输出以官方资源 schema 为准：[ALIYUN::ECD::Bundle](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-bundle)、[ALIYUN::ECD::Desktops](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-desktops)。字段未覆盖、摘录截断或版本存疑时，经 ROS `GetResourceType` 查询目标资源的官方 schema，不要把截断的枚举、范围或嵌套结构推断成完整约束。规格与镜像库存、账号权限和部署运行状况不在文档可验证范围内。

## 共享规范

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：常用函数、条件部署（Conditions + Fn::Equals）、嵌套栈与 Outputs 规范。
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：AssociationProperty、AssociationPropertyMetadata、参数分组与 Label。
- [产品导航](knowledge://clouds/aliyun/products/index.md)：产品归属不明时先查此页。
