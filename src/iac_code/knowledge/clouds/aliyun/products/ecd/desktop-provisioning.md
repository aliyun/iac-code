# 创建个人云桌面（Bundle 与 Desktops）

返回产品入口：[无影云电脑 ECD](knowledge://clouds/aliyun/products/ecd/ecd.md)。

## 何时采用

为固定用户分配长期使用的专属桌面、按台确定规格与授权时，用 `ALIYUN::ECD::Bundle` 定义桌面模板，再用 `ALIYUN::ECD::Desktops` 创建桌面。多用户共享、按会话连接的池化场景改用[云电脑池与用户授权](knowledge://clouds/aliyun/products/ecd/desktop-group.md)。

## 复用与同栈创建

- 复用已有 Bundle：`Desktops.BundleId` 由 String 参数传入已有 ID，无需声明 Bundle。
- 同栈创建：`Desktops.BundleId` 用 `{"Fn::GetAtt": ["<BundleLogicalId>", "BundleId"]}` 引用已声明 Bundle，ROS 自动建立隐式依赖，无需额外 `DependsOn`。
- `OfficeSiteId`、`PolicyGroupId` 须为已有工作区与策略组 ID；Bundle 与 Desktops 不创建它们。需要新建时查询官方 ROS 资源目录确认类型与必填字段。
- 参数承载：ID、`DesktopType`、`ImageId` 用 String；`RootDiskSizeGib` 为 integer，可用 Number 参数且取值须为整数；`UserDiskSizeGib` 为 list，可用 Json 参数经 `Ref` 传入列表。

## Bundle 配置判断

来源：[ALIYUN::ECD::Bundle 官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-bundle)。

- 规格查询：`DesktopType` 须为当前支持的桌面规格，可调用 `DescribeBundles` 查询桌面模板并获取可用规格。
- 规格与镜像匹配：普通镜像不能选择 GPU 规格，GPU 类型镜像只能选择 GPU 规格；选 `ImageId` 时同步核对 `DesktopType`。
- 磁盘大小随规格变化：`RootDiskSizeGib` 与 `UserDiskSizeGib` 单位 GiB，可设大小与所选桌面规格对应，不存在统一固定范围；模板中设置的数据盘大小必须大于镜像中的数据盘大小。
- 数据盘结构：`UserDiskSizeGib` 是列表且最多 1 项（schema `Length` 最大 1），当前仅支持设置 1 块数据盘，勿写成单个整数或与 `RootDiskSizeGib` 混淆。官方示例常用 Json 参数承载单元素列表（如 `[40]`），完整定义见官方页。
- 可选能力按条件启用：`Language` 仅支持系统镜像，常见取值 `zh-CN`、`zh-HK`、`en-US`、`ja-JP`；`RootDiskPerformanceLevel`、`UserDiskPerformanceLevel` 仅图形型或高主频规格可设置，常见取值 `PL0`、`PL1`、`PL2`、`PL3`。完整定义与等级差异见官方页链接的规格/云盘文档。
- 可引用输出为 `BundleId`。

## Desktops 配置判断

来源：[ALIYUN::ECD::Desktops 官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-desktops#concept-7739be1)。

- 数量与计费：`Amount` 1–300，默认 1。`ChargeType` 默认 `PostPaid`，规范值 `PostPaid`/`PrePaid`；schema 还接受 `PayAsYouGo`、`Subscription` 等别名，仅作常见示例，完整取值见官方 schema。`PrePaid` 时 `Period` 必填，常见取值包括 1、2、3、4、5、6、12、24、36、48、60，单位由 `PeriodUnit` 决定（`Month`/`Year`，默认 `Month`）；`AutoRenew` 仅 `PrePaid` 生效。`AutoPay` 的支付条件在摘录中不完整，开启前查官方资源页。
- 命名与批量：`DesktopName` 不超过 64 字符，其余命名规则以官方页为准；批量创建时 `DesktopNameSuffix` 控制是否自动加后缀。`Hostname` 仅支持 AD 工作区下 Windows 云桌面，主机名命名规则查官方页。
- 用户分配：`EndUserId` 为列表，最多 100 项；同一时期一台桌面仅一个用户可使用。`UserAssignMode` 与 `EndUserId` 配合决定分配方式，常见取值包括 `ALL`、`PER_USER`（默认 `ALL`），完整定义与行为以官方资源页为准；未设置 `EndUserId` 时创建的桌面不会分配给用户。
- 桌面组接入：`GroupId` 属性说明标注桌面组功能处于邀测阶段，需提交工单申请开通；池化路径见[云电脑池与用户授权](knowledge://clouds/aliyun/products/ecd/desktop-group.md)。
- 标签与加密：`Tags` 为键/值对列表，每台桌面最多 20 个；`VolumeEncryptionEnabled` 开启磁盘加密，`VolumeEncryptionKey` 为所用 KMS 密钥 ID，可通过 `ListKeys` 查询，与加密开关配套。
- 未开放属性：`DirectoryId`、`UserName`、`VpcId` 不要写入模板，勿与 `OfficeSiteId` 混用。
- 可引用输出为 `DesktopId`、`OrderId`。

## 易错边界

- 普通镜像配 GPU 规格、GPU 镜像配普通规格都不满足官方约束；规格与镜像须成对核对。
- `UserDiskSizeGib` 是列表（最多 1 项）而非整数，且须大于镜像数据盘；系统盘/数据盘可设大小随规格变化，不写死统一范围。
- `Period`、`AutoRenew` 仅在 `ChargeType=PrePaid` 时生效，且 `Period` 在 `PrePaid` 下必填。
- 用 `Condition` 控制是否创建时，条件不放宽属性约束；输出经 `Fn::GetAtt` 引用带条件的资源时，输出应附加相同或逻辑兼容的条件，避免引用未创建的资源。通用条件部署见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
