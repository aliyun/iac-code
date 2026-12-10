# 无影云电脑 ECD

阿里云无影云电脑（Elastic Desktop Service，原弹性云桌面，亦称无影云桌面 ECD）提供云上桌面办公环境，用于快速构建和管理安全、灵活的桌面办公体系。产品入口：[无影云电脑企业版](https://help.aliyun.com/zh/wuying-workspace/)。在 ROS 中，桌面模板、个人桌面、云电脑池与用户授权分别由不同资源承担，组合方式取决于固定分配还是共享池化。

## 核心选型

- **固定个人桌面**：用 `ALIYUN::ECD::Bundle` 定义可复用桌面模板，再用 `ALIYUN::ECD::Desktops` 创建一台或多台桌面。配置判断见[创建个人云桌面](knowledge://clouds/aliyun/products/ecd/desktop-provisioning.md)。
- **共享云电脑池**：用 `ALIYUN::ECD::DesktopGroup` 创建池，用 `ALIYUN::ECD::UserDesktopGroupAddition` 为已有池追加用户授权。配置判断见[云电脑池与用户授权](knowledge://clouds/aliyun/products/ecd/desktop-group.md)。
- **复用已有资源还是同栈创建**：已有 Bundle、DesktopGroup、工作区或策略组由参数传入 ID；同栈创建时用 `Fn::GetAtt` 引用上游输出，ROS 依据引用建立隐式依赖。`OfficeSiteId` 与 `PolicyGroupId` 须预先存在，这四类资源不创建工作区或策略组。
- **计费差异**：`Desktops.ChargeType` 可选且默认 `PostPaid`；`DesktopGroup.ChargeType` 必填，且不同计费方式触发不同条件必填项。切换计费方式时须复核配套字段，不能只改 `ChargeType`。

## 资源说明

### ALIYUN::ECD::Bundle

封装桌面规格、镜像与磁盘配置，形成可复用的桌面模板，本身不创建云桌面。`DesktopType`、`ImageId`、`RootDiskSizeGib`、`UserDiskSizeGib` 必填；规格、镜像与磁盘须匹配，数据盘列表最多 1 项。可引用输出为 `BundleId`。详见[创建个人云桌面](knowledge://clouds/aliyun/products/ecd/desktop-provisioning.md)与[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-bundle)。

### ALIYUN::ECD::Desktops

基于 Bundle 创建一台或多台个人云桌面。`BundleId`、`OfficeSiteId`、`PolicyGroupId` 必填；数量、计费、用户分配、命名与加密按条件配置。未设置 `EndUserId` 时，创建的桌面不会分配给用户。可引用输出为 `DesktopId`、`OrderId`。详见[创建个人云桌面](knowledge://clouds/aliyun/products/ecd/desktop-provisioning.md)与[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-desktops#concept-7739be1)。

### ALIYUN::ECD::DesktopGroup

创建共享云电脑池，统一管理一批云电脑并向多个普通用户授权。`BundleId`、`ChargeType`、`OfficeSiteId`、`PolicyGroupId` 必填；`PrePaid` 与 `PostPaid` 分别触发不同条件必填项，会话保留与断连策略会影响未保存数据。可引用输出为 `DesktopGroupId`。详见[云电脑池与用户授权](knowledge://clouds/aliyun/products/ecd/desktop-group.md)与[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-desktopgroup)。

### ALIYUN::ECD::UserDesktopGroupAddition

为已有桌面组追加已有普通用户的授权，不创建桌面组、用户或云桌面。`DesktopGroupId` 与 `EndUserIds` 必填；`DesktopGroupId` 可由参数提供，或引用同栈 `DesktopGroup` 的 `DesktopGroupId` 输出。可引用输出为 `DesktopGroupId`、`EndUserIds`。详见[云电脑池与用户授权](knowledge://clouds/aliyun/products/ecd/desktop-group.md)与[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-userdesktopgroupaddition)。

## 关键边界

- `Desktops` 的 `DirectoryId`、`UserName`、`VpcId` 未开放使用，工作区用 `OfficeSiteId` 表达。
- `Desktops.EndUserId` 与 `DesktopGroup.EndUserIds` / `UserDesktopGroupAddition.EndUserIds` 是不同资源的授权属性，名称、规模与适用场景勿混用。
- 模板静态校验只核对结构、引用与已声明约束，不证明规格/镜像库存、账号权限、真实 ID、部署结果或运行时健康。
- 未覆盖字段、被截断描述或版本差异，查询 ROS `GetResourceType` 或对应官方资源页；不据片段推断完整枚举、范围或嵌套结构。

## 通用规范与查询入口

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：条件部署、函数、输出与嵌套栈等通用规范。
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数元数据、关联属性与分组。
- [产品导航](knowledge://clouds/aliyun/products/index.md)：产品归属不明时查询。
