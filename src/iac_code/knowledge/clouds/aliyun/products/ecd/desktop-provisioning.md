# 创建与分配云桌面

本页对应 `ALIYUN::ECD::Desktops`，完整属性与输出见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-desktops)。

## 前提依赖

- 三个必填 ID（均 string，位于 `Properties` 下）：`BundleId`（桌面套餐）、`OfficeSiteId`（工作区）、`PolicyGroupId`（策略组），均须指向已有资源。同栈新建套餐时用 `Fn::GetAtt` 引用其 `BundleId` 输出，见[选择与创建桌面套餐](knowledge://clouds/aliyun/products/ecd/bundle-design.md)。
- 本资源不创建工作区或策略组；缺少前提 ID 时先补齐外部资源或由调用方提供，需要新建时查官方 ROS 资源目录确认对应类型与必填字段。
- `DirectoryId`、`UserName`、`VpcId` 未开放使用（schema 标注 not open for use），不要写入模板；尤其勿把 `DirectoryId`、`VpcId` 当作 `OfficeSiteId` 的替代。排查引用错误时先核对属性名与 ID 来源。

## 批量数量与命名

- `Amount`：创建数量，schema `Range` 1–300，默认 1。
- `DesktopName`：schema 摘要要求长度不超过 64 字符（官方页面该属性约束栏为「无」，不据此推断冲突）；起始字符等其余命名规则摘录不完整，以官方文档为准。
- `DesktopNameSuffix`：批量创建多台桌面时是否自动为名称追加后缀，用于避免重名。
- `Hostname`：自定义主机名仅支持 AD 工作区下、操作系统类型为 Windows 的云桌面；设置单台与多台桌面时命名规则不同，细则见官方资源文档。

## 用户分配

- `EndUserId`（list）：授权使用桌面的用户 ID，可设 1–100 个（schema `Length` 最大 100）；同一时期一台桌面仅一个用户可使用。
- 未设置 `EndUserId` 时，创建的云桌面不会分配给用户（官方 `UserAssignMode` 说明）。
- `UserAssignMode`：分配模式，schema `AllowedValues` 为 `ALL`（默认）、`PER_USER`，与 `EndUserId` 配合生效；两种模式的行为细节在摘录中被截断，以官方文档为准。

## 标签、加密与邀测功能

- `Tags`：键/值对标签，每台桌面最多 20 个（schema `Length` 最大 20）；列表项为 `Key`（必填）、`Value`（可选）的对象（官方 Tags 属性节）。
- `VolumeEncryptionEnabled` + `VolumeEncryptionKey`：需要落盘加密时开启前者，并用后者指定 KMS 密钥 ID，密钥可通过 KMS `ListKeys` 接口查询；两者须配合使用。
- `GroupId`：桌面组功能处于邀测阶段（schema 说明），需提交工单申请开通后再使用。

## 输出与易错边界

- 可引用输出为 `DesktopId`（云桌面 ID）与 `OrderId`（订单 ID），`Fn::GetAtt` 属性名须与官方输出一致，不要引用 schema 未列出的属性。
- `OfficeSiteId`、`PolicyGroupId` 缺失或填入不存在的 ID 是最常见的失败原因；两者必须是已有资源，且不由本资源创建。
- `EndUserId`、`Tags` 是 `Properties` 下的列表，不是标量；层级不确定时查目标资源 schema，不要凭 API/SDK 参数名推断 ROS 属性层级。
- 计费相关字段（`ChargeType`、`Period`、`PeriodUnit`、`AutoPay`、`AutoRenew`）的决策与生效条件见[计费、购买时长与续费](knowledge://clouds/aliyun/products/ecd/desktop-billing.md)。
- 本页约束不构成对库存、账号权限或桌面运行状况的验证。
