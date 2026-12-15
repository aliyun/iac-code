# 便捷账号开通与账号策略

返回[无影云电脑便捷账号用户管理（EdsUser）产品入口](knowledge://clouds/aliyun/products/edsuser/edsuser.md)

## 何时采用

- 需要为无影云电脑企业版准备便捷账号终端用户，并把用户名、联系方式、初始密码路径、组织归属或账号生命周期纳入模板化交付时，采用 `ALIYUN::EdsUser::User`。
- 便捷账号适合不希望对接企业 AD 的简单场景；需要企业身份源、SSO 或复杂身份治理时另选账号体系方案。

## 激活方式与初始凭据

`OwnerType` 只接受 `Normal` 与 `CreateFromManager`，不得自造取值；完整枚举以[`ALIYUN::EdsUser::User` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edsuser-user)为准。联系方式取值、国际站渠道和输出引用见[`ALIYUN::EdsUser::User` 模板编写与输出](knowledge://clouds/aliyun/products/edsuser/ros-user-authoring.md)。

- `Normal` 采用用户激活：管理员设置用户名并填写邮箱或手机号，终端用户使用收到的登录信息登录无影终端，首次登录时按界面提示设置个人密码。
- `CreateFromManager` 采用管理员激活：管理员直接设置用户名和密码，创建成功后默认激活，账号密码线下传递，终端用户登录时无需修改密码。
- 管理员激活必须设置用户密码；[产品指南](https://help.aliyun.com/zh/wuying-workspace/user-guide/create-a-convenience-user)要求密码不少于 10 位，且至少包含大写字母、小写字母、数字、特殊符号（不含空格）中的三类。该规则是产品业务约束，ROS schema 未把它写成字段校验；模板仍应传入合规值，且不要硬编码真实密码。
- `Password` 留空时，官方资源摘要说明会向指定邮箱发送密码重置邮件；选择该路径应提供可接收邮件的 `Email`，不要只填 `Phone`。
- 管理员激活账号的登录信息、重置密码通知等可改由“用户管理员”的邮箱或手机号接收；用户管理员须为用户激活类型的便捷账号。该设置属于产品侧操作，不在本资源属性中表达。

激活流程与控制台操作见[便捷账号创建指南](https://help.aliyun.com/zh/wuying-workspace/user-guide/create-a-convenience-user)。

## 组织归属与管理权限

- `OrgId` 表示用户所属组织。组织可以在创建用户时选择，也可以创建后再加入；但加入前必须先创建组织，且一个用户仅属于一个组织，组织为树状结构（见[便捷账号创建指南](https://help.aliyun.com/zh/wuying-workspace/user-guide/create-a-convenience-user)）。
- 复用已有组织时，传入已确认的组织 ID，来源可以是调用方参数或已确认的数据源，不得虚构。同栈创建组织时，先查询官方 ROS 资源目录确认实际资源类型、属性和输出，再接到 `OrgId`；不要按 API/SDK 参数名推断 ROS 类型名或资源层级。
- 用户组是产品侧可选能力，一个用户可加入多个用户组；`ALIYUN::EdsUser::User` 属性中未提供用户组字段，不要在本资源中虚构用户组配置。
- `IsLocalAdmin` 为布尔值。[产品指南](https://help.aliyun.com/zh/wuying-workspace/user-guide/create-a-convenience-user)说明控制台新建便捷账号默认授权本地管理员，本地管理员权限的添加或取消需云电脑重启后生效；模板中仅在需要显式表达该选择时写入，不要为“补全字段”而填写。
- `RealNickName`、`BusinessChannel`、`Remark` 分别用于显示名称、业务渠道和备注，按业务需要填写，不改变上述账号约束。

## 生命周期与更新边界

- `PasswordExpireDays` 为字符串，ROS schema 范围 30~365；不设置则密码长期有效，密码到期后终端用户必须先修改密码才能继续登录（见[便捷账号创建指南](https://help.aliyun.com/zh/wuying-workspace/user-guide/create-a-convenience-user)）。控制台指南写 7~365 天，不要把控制台范围搬进 ROS 模板。
- `AutoLockTime` 为字符串，格式必须为 `yyyy-MM-dd HH:mm:ss`；[产品指南](https://help.aliyun.com/zh/wuying-workspace/user-guide/create-a-convenience-user)将该能力用于管理员激活账号，仅在需要预设自动锁定时间时写入。
- schema 将 `Email`、`Phone` 标记为允许更新，`EndUserId`、`OrgId`、`OwnerType`、`Password` 等标记为不可更新；需要变更不可更新字段时，先核对目标 schema 的更新语义与产品侧流程，不要假设可以原地修改；逐类变更的迁移决策与迁移前存量核对见[便捷账号配置变更与迁移保护](knowledge://clouds/aliyun/products/edsuser/user-config-migration-protection.md)。
- 用户名精确约束、控制台与 ROS 命名差异、联系方式用途和输出属性见[`ALIYUN::EdsUser::User` 模板编写与输出](knowledge://clouds/aliyun/products/edsuser/ros-user-authoring.md)。
- 无法登录、收不到开通或重置通知等运行期问题的症状分支与修复路径见[便捷账号登录与通知故障排查](knowledge://clouds/aliyun/products/edsuser/user-login-notification-troubleshooting.md)。

## 官方来源

- [`ALIYUN::EdsUser::User` ROS 资源定义（中文）](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edsuser-user)
- [`ALIYUN::EdsUser::User` ROS 资源定义（英文）](https://help.aliyun.com/en/ros/developer-reference/aliyun-edsuser-user)
- [便捷账号创建指南](https://help.aliyun.com/zh/wuying-workspace/user-guide/create-a-convenience-user)
- [无影云电脑企业版产品指南](https://help.aliyun.com/zh/wuying-workspace/)
