# 无影云电脑便捷账号用户管理（EdsUser）产品入口

无影云电脑企业版（Elastic Desktop Service，EDS）用于快速构建和管理云上桌面办公环境。便捷账号是无影专用的账号体系，适合不希望对接企业 AD 的简单场景；`ALIYUN::EdsUser::User` 在 ROS 模板中创建一个便捷账号终端用户，供后续云电脑分配、授权和登录使用。该资源不创建组织、云电脑、授权策略或用户组，创建用户也不等于分配桌面。产品定位见[无影云电脑企业版文档](https://help.aliyun.com/zh/wuying-workspace/)，字段与输出以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edsuser-user)为准。

## 核心选型

- 采用便捷账号：没有企业 AD/SSO 集成诉求，账号体系简单，目标是模板化创建终端用户并后续分配云电脑。
- 不采用便捷账号：需要企业 AD/SSO、既有身份源或复杂身份治理时，先核对无影终端用户账号体系方案，不要把本资源当作 AD 替代。
- 新建终端用户：声明 `ALIYUN::EdsUser::User`。`EndUserId` 为单独必填属性，联系方式还需满足 `Email` / `Phone` 至少一个；官方摘要未给出对其他 ROS 资源的强制依赖。参数化创建时显式绑定优先：调用方显式绑定的输入直接引用其指定参数，仅其余未绑定输入按默认命名补参，不重复声明同义参数；输出仅 `EndUserId`，引用指向已声明的用户资源。最小声明、参数绑定取舍、输出引用与条件创建见 [`ALIYUN::EdsUser::User` 模板编写与校验](knowledge://clouds/aliyun/products/edsuser/ros-user-authoring.md)。
- 账号开通、激活方式、初始密码、组织归属与管理权限：见[便捷账号开通与账号策略](knowledge://clouds/aliyun/products/edsuser/user-account-operations.md)。

## 关键约束

- `EndUserId` 必填：3~24 个字符，仅允许小写字母、数字、下划线（`_`）；控制台用户名规则（3~25 位、可含短划线等）不要搬进 ROS 模板。
- `Email` 与 `Phone` 至少传入一个，用于接收云电脑分配、登录信息、初始密码或重置密码等通知；国际站不支持 `Phone`，面向国际站优先选 `Email`。
- `OwnerType` 只接受 `Normal`（用户激活）或 `CreateFromManager`（管理员激活），激活方式决定密码与通知路径。
- `Password` 留空时向指定 `Email` 发送密码重置邮件；`PasswordExpireDays` 为字符串，ROS 范围 30~365，未设置时默认长期有效。
- `AutoLockTime` 为字符串，格式 `yyyy-MM-dd HH:mm:ss`；`IsLocalAdmin` 为布尔值，仅在需要本地管理员权限时启用。
- `OrgId` 表示已有组织 ID；组织可选，但选择组织时必须使用已确认存在的 ID，不要虚构。一个用户仅属于一个组织。
- 官方确认的可引用输出只有 `EndUserId`，不要把 `Email`、`OrgId` 等输入属性推断为输出属性。

## 官方资料

入口与专题中的约束已对照下列官方资料核对，编写模板时可直接采用；链接用于溯源与延伸阅读，无需先联网抓取，网络受限时不要反复重试（查找顺序与未覆盖字段的查询入口见模板编写专题）。

- 产品介绍：https://help.aliyun.com/zh/wuying-workspace/
- 便捷账号创建与激活流程：https://help.aliyun.com/zh/wuying-workspace/user-guide/create-a-convenience-user
- ROS 资源定义（中文）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-edsuser-user
- ROS 资源定义（英文，补充字段约束）：https://help.aliyun.com/en/ros/developer-reference/aliyun-edsuser-user
