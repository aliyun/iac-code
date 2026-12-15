# 无影云电脑便捷账号用户管理（EdsUser）产品入口

无影云电脑企业版（Elastic Desktop Service，EDS）用于快速构建和管理云上桌面办公环境，提供安全、灵活的办公体系。便捷账号是无影的专用账号体系，适合不希望对接企业 AD 的简单场景；`ALIYUN::EdsUser::User` 在 ROS 模板中创建一个便捷账号终端用户，供后续云电脑分配、授权和登录使用。产品定位见[无影云电脑企业版产品指南](https://help.aliyun.com/zh/wuying-workspace/)；模板字段、枚举与输出以[`ALIYUN::EdsUser::User` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edsuser-user)为准。

## 核心选型

- 选用便捷账号：没有企业 AD/SSO 集成诉求，账号体系简单，目标是模板化创建终端用户并交给无影后续分配云电脑。
- 不选用便捷账号：需要企业身份源、SSO 或复杂身份治理时，先核对无影终端用户账号体系方案；`ALIYUN::EdsUser::User` 不是企业 AD 的替代方案。
- 新建终端用户：声明 `ALIYUN::EdsUser::User`。该资源只创建用户，不创建组织、云电脑、授权策略或用户组；创建用户也不等于完成桌面分配。编写或复核模板前，先按[`ALIYUN::EdsUser::User` 模板编写与输出](knowledge://clouds/aliyun/products/edsuser/ros-user-authoring.md)核对字段结构、`Ref` 绑定与输出引用。
- 需要组织归属时，先决定复用已有组织还是同栈创建组织：复用时传入已确认的组织 ID；同栈创建时先核对官方 ROS 组织资源的类型、属性和输出，再把输出接到 `OrgId`。组织取值与边界见[便捷账号开通与账号策略](knowledge://clouds/aliyun/products/edsuser/user-account-operations.md)。
- 变更已上线账号的配置：官方更新权限仅 `Email`、`Phone` 允许原地更新，其余属性变更须先核实 ROS 实际处理方式再决定迁移路径，并保护存量账号与桌面分配，见[便捷账号配置变更与迁移保护](knowledge://clouds/aliyun/products/edsuser/user-config-migration-protection.md)。

## 联系方式与激活路线选择

- `Email` / `Phone` 二选一必填，用于接收云电脑分配、登录与密码相关通知；国际站不支持手机号，国际站方案必须提供可接收邮件的 `Email`。
- `OwnerType` 决定开通路线：需要终端用户自助设置个人密码时选 `Normal`（用户激活）；需要管理员统一掌握初始密码时选 `CreateFromManager`（管理员激活，产品指南要求设置密码）。两条路线的凭据传递、`Password` 留空后的邮箱重置路径、密码有效期与自动锁定见[便捷账号开通与账号策略](knowledge://clouds/aliyun/products/edsuser/user-account-operations.md)。
- 终端用户反馈无法登录或收不到开通、登录信息、重置密码等通知时，先按[便捷账号登录与通知故障排查](knowledge://clouds/aliyun/products/edsuser/user-login-notification-troubleshooting.md)定位，不要在定位前修改字段。

## 按需阅读的专题

- [`ALIYUN::EdsUser::User` 模板编写与输出](knowledge://clouds/aliyun/products/edsuser/ros-user-authoring.md)：用户名 ROS 与控制台命名差异、联系方式用途、字段层级与参数必填语义（必填=无 `Default`，`Required` 仅影响控制台表单显示）、可引用输出、不应推断为输出的字段和条件创建。
- [便捷账号开通与账号策略](knowledge://clouds/aliyun/products/edsuser/user-account-operations.md)：激活枚举、密码重置与有效期、自动锁定时间格式、本地管理员属性类型、组织归属与更新边界。
- [便捷账号登录与通知故障排查](knowledge://clouds/aliyun/products/edsuser/user-login-notification-troubleshooting.md)：终端用户无法登录或收不到开通、重置等通知时，按激活状态、密码有效期、自动锁定日期、通知可达性逐项排查，并区分可原地更新与不可原地更新的字段。
- [便捷账号配置变更与迁移保护](knowledge://clouds/aliyun/products/edsuser/user-config-migration-protection.md)：按官方更新权限逐类回答“可原地更新”或“不可原地更新、需先核实再迁移”，含迁移前置核对清单与存量账号保护。

## 官方资料

- [`ALIYUN::EdsUser::User` ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edsuser-user)
- [便捷账号创建与激活指南](https://help.aliyun.com/zh/wuying-workspace/user-guide/create-a-convenience-user)
- [无影云电脑企业版产品指南](https://help.aliyun.com/zh/wuying-workspace/)
