# 云电脑池与用户授权

返回产品入口：[无影云电脑 ECD](knowledge://clouds/aliyun/products/ecd/ecd.md)。

## 何时采用

多名用户共享一批云电脑、按会话连接使用时，用 `ALIYUN::ECD::DesktopGroup` 创建云电脑池；调用方已持有桌面组、只需追加授权用户时，仅声明 `ALIYUN::ECD::UserDesktopGroupAddition`。固定用户绑定固定桌面的场景改用[创建个人云桌面](knowledge://clouds/aliyun/products/ecd/desktop-provisioning.md)。通过 `Desktops.GroupId` 接入桌面组时，该属性说明标注功能处于邀测阶段，需提交工单申请开通（见 [Desktops 官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-desktops#concept-7739be1)），采用前先确认账号已开通。

## 创建云电脑池（DesktopGroup）

来源：[ALIYUN::ECD::DesktopGroup 官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-desktopgroup)。

- 依赖：`BundleId` 复用桌面模板，可引用同栈 Bundle 的 `BundleId` 输出或由参数提供；`OfficeSiteId`、`PolicyGroupId` 须为已有工作区与策略组 ID，本资源不创建它们。
- 计费必填：`ChargeType` 必填且无默认值，勿套用 Desktops 中可选、默认 `PostPaid` 的结论。`PrePaid` 时 `AllowAutoSetup`（是否允许自动创建云电脑）、`MinDesktopsCount`、`Period` 才生效且必填；`MinDesktopsCount` 官方描述为包年包月池内自动创建云电脑的上限，默认 1，取值 0–500。`PostPaid` 时 `AllowBufferCount`（池内允许预留的云电脑数量）才生效且必填。
- 数量语义：`MaxDesktopsCount` 为池容量上限，0–500；`BuyDesktopsCount` 0–200，包年包月池为购买数量，按量付费池为最小创建数量；`DefaultInitDesktopCount` 为建池时初始生成数量，默认 1。
- 会话与数据保留（单位毫秒）：`ConnectDuration` 900000–345600000，达到即自动断开；`IdleDisconnectDuration` 360000–3600000，断连前 30 秒提示保存数据；`KeepDuration` 180000–345600000，0 表示始终保留。保留期内未重连则会话注销、未保存数据销毁；重连成功可恢复原会话。
- 命名与授权：`DesktopGroupName` 不超过 30 字符，须以字母或中文开头，不能以 `http://`、`https://` 开头。建池时可用可选 `EndUserIds` 一次性授权；后续增量追加用 UserDesktopGroupAddition，不要为加用户重建池。
- 重置与加密：`ResetType` 常见取值 0 不重置、1 只重置系统盘、2 只重置用户磁盘、3 重置系统盘和用户磁盘；`VolumeEncryptionEnabled` 与 `VolumeEncryptionKey` 配套，密钥为 KMS 密钥 ID。
- 可引用输出为 `DesktopGroupId`。`GroupVersion`、`PeriodUnit` 完整取值等未展开字段以官方 schema 为准。

## 追加授权用户（UserDesktopGroupAddition）

来源：[ALIYUN::ECD::UserDesktopGroupAddition 官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-userdesktopgroupaddition)。

- 用途与依赖：把一批已有普通用户追加授权到已有云电脑池；本资源不创建池、用户或云桌面。`DesktopGroupId` 与 `EndUserIds` 必填。
- `DesktopGroupId`：复用已有池时由 String 参数传入；同栈建池时用 `{"Fn::GetAtt": ["<DesktopGroupLogicalId>", "DesktopGroupId"]}` 引用，隐式依赖自动建立创建顺序。
- `EndUserIds`：待授权用户 ID 列表，可用 Json 参数承载数组并经 `Ref` 传入。官方示例对该 Json 参数设置 `MinLength: 1`、`MaxLength: 10000`，属常见示例规模；资源属性表未列出长度约束，严格校验时以当前官方 schema 或 ROS `GetResourceType` 为准。
- 可引用输出为 `DesktopGroupId`、`EndUserIds`。用户 ID 列表属敏感业务数据时，参数与输出可按 ROS 语法用 `NoEcho` 遮盖（[ROS 输出语法](https://help.aliyun.com/zh/ros/user-guide/outputs)）。

## 易错边界

- 改 `ChargeType` 时须同步复核条件必填项：`PrePaid` 的 `AllowAutoSetup`/`MinDesktopsCount`/`Period` 与 `PostPaid` 的 `AllowBufferCount`，不能只改计费类型。
- `DesktopGroup.EndUserIds` / `UserDesktopGroupAddition.EndUserIds` 与 `Desktops.EndUserId`（最多 100 项）是不同资源的授权属性，名称与规模勿混用。
- UserDesktopGroupAddition 只追加授权，`DesktopGroupId` 须指向已有桌面组，用户须已存在；模板静态校验不验证池或用户 ID 的真实存在性。
- 输出各不相同：DesktopGroup 仅 `DesktopGroupId`；UserDesktopGroupAddition 为 `DesktopGroupId`、`EndUserIds`；Desktops 为 `DesktopId`、`OrderId`，`Fn::GetAtt` 属性名勿混用。
