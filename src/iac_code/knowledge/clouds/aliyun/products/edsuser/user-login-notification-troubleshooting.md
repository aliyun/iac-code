# 便捷账号登录与通知故障排查

返回[无影云电脑便捷账号用户管理（EdsUser）产品入口](knowledge://clouds/aliyun/products/edsuser/edsuser.md)

## 何时采用

- 终端用户反馈“无法登录无影终端”，或收不到开通、登录信息、初始密码、密码重置、桌面分配等通知时，先采用本页。
- 本页只覆盖 `ALIYUN::EdsUser::User` 创建的便捷账号用户本身；桌面分配、授权策略、网络接入或终端客户端故障不在本页范围。
- 激活配置、密码规则与组织归属见[便捷账号开通与账号策略](knowledge://clouds/aliyun/products/edsuser/user-account-operations.md)；字段层级、用户名与输出引用见[`ALIYUN::EdsUser::User` 模板编写与输出](knowledge://clouds/aliyun/products/edsuser/ros-user-authoring.md)。

## 排查顺序

按“激活状态 → 密码是否到期 → 是否已到自动锁定日期 → 通知是否可达”逐项核对。上一项命中时先处理命中项，再复核剩余项；不要在定位前直接改字段。顺序颠倒时，容易把通知未送达误判为密码错误，或把到期改密提示误判为账号失效。

### 1. 激活状态与初始凭据

- 症状：首次登录失败、被提示设置密码，或终端用户不知道登录信息。
- 判定条件：`OwnerType=Normal` 为用户激活，终端用户需使用邮箱或手机号收到的登录信息（包括初始密码）登录，并在首次登录时按界面提示设置个人密码；未完成该步骤前，不能把尚未设置的个人密码当作凭据。`OwnerType=CreateFromManager` 为管理员激活，管理员已设置 `Password` 并线下传递，账号创建成功后默认激活，终端用户登录时无需修改密码；先核对初始密码是否传递完成、输入是否正确。
- 官方依据：[`ALIYUN::EdsUser::User` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edsuser-user)将 `OwnerType` 区分为 `Normal`（用户激活）与 `CreateFromManager`（管理员激活）；激活流程见[便捷账号创建与激活指南](https://help.aliyun.com/zh/wuying-workspace/user-guide/create-a-convenience-user)。
- 修复动作：用户激活缺登录信息时进入第 4 步核对通知可达性；管理员激活缺初始密码时先核对线下传递。`OwnerType` 不允许更新，不能用改归属类型切换激活路线；确需变更时先核对产品侧流程及其影响。

### 2. 密码是否到期

- 症状：账号此前可登录，近期登录受阻，或被提示必须先修改密码才能继续登录。
- 判定条件：`PasswordExpireDays` 未设置时密码默认永久有效，可排除到期分支；设置后按 ROS schema 支持 30~365 天，密码到期后终端用户必须先修改密码才能继续登录。此时不要继续按“初始密码错误”排查。
- 官方依据：[`ALIYUN::EdsUser::User` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edsuser-user)对 `PasswordExpireDays` 的默认有效期、范围和到期行为说明；控制台与 ROS 的范围差异见[便捷账号开通与账号策略](knowledge://clouds/aliyun/products/edsuser/user-account-operations.md)。
- 修复动作：先引导终端用户按产品流程修改密码，再重试登录；不要先改邮箱或手机号。`Password` 与 `PasswordExpireDays` 不允许更新，密码或有效期变更不能按模板原地更新处理，先核对产品侧流程。

### 3. 是否已到自动锁定日期

- 症状：账号在某个时间点之前登录正常，之后无法登录。
- 判定条件：`AutoLockTime` 是自动锁定账号的日期，格式为 `yyyy-MM-dd HH:mm:ss`。已设置该值时，先核对当前时间是否已到或超过该日期；已到自动锁定日期的账号按锁定处理。未设置时可排除本分支。
- 官方依据：[`ALIYUN::EdsUser::User` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edsuser-user)说明 `AutoLockTime` 的用途、格式和不允许更新；锁定后的登录影响见[便捷账号创建与激活指南](https://help.aliyun.com/zh/wuying-workspace/user-guide/create-a-convenience-user)。
- 修复动作：先确认该账号是否仍需使用；`AutoLockTime` 不允许更新，不要把修改该字段当作解锁或延期方法，先核对产品侧可用流程及其影响再动手。

### 4. 通知是否可达

- 症状：收不到开通、登录信息、初始密码、密码重置或桌面分配通知；或应代收的管理员收不到登录信息。
- 判定条件：
  - 通知是否本就不应发送：成功创建便捷账号后系统不发送通知；只有为账号分配云电脑或多台共享型云电脑后，才向相应联系方式发送通知。用户反馈“开通后没有收到任何通知”时，先确认是否已完成桌面分配。
  - 联系方式是否正确：`Email` / `Phone` 用于接收云电脑分配、登录信息、初始密码或重置密码等通知，且二选一必填；核对取值是否填写错误。国际站不支持 `Phone`，国际站账号优先核对可收件的 `Email`。
  - 邮件路径是否可用：`Password` 留空时走邮箱密码重置路径，只提供 `Phone` 的账号不能依赖该邮件路径。
  - 接收人是否被改派：管理员激活账号的登录信息、重置密码通知等可改由“用户管理员”的邮箱或手机号接收；用户管理员须为用户激活类型的便捷账号。
- 官方依据：[`ALIYUN::EdsUser::User` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edsuser-user)说明 `Email` / `Phone` 的通知用途、二选一必填、国际站限制和更新能力；通知发送时机、激活流程与用户管理员代收见[便捷账号创建与激活指南](https://help.aliyun.com/zh/wuying-workspace/user-guide/create-a-convenience-user)。
- 修复动作：先确认已触发需要通知的业务动作（例如已分配云电脑），再核对邮箱或手机号可正常收件、未进入垃圾箱，且国际站场景不依赖 `Phone`。联系方式填错时先修正 `Email` 或 `Phone`，再核对对应业务动作的通知。若同时存在登录阻断，回到前三个分支先处理账号状态。

## 修复路径边界

- 可原地更新：schema 将 `Email`、`Phone` 标记为允许更新。联系方式错误或需更换可收件渠道时，可先修正取值，再执行前述核对；执行前仍按目标环境 schema 复核。
- 不可按原地更新处理：schema 将 `EndUserId`、`OrgId`、`OwnerType`、`Password`、`PasswordExpireDays`、`AutoLockTime` 等标记为不允许更新。用户名、账号归属类型、密码、密码有效期、自动锁定时间、组织归属的问题，不能用直接更新这些字段的方式修复；密码相关变更按产品侧密码流程核对，其余先核对目标环境支持的变更方式及其影响；迁移路径决策与迁移前存量核对见[便捷账号配置变更与迁移保护](knowledge://clouds/aliyun/products/edsuser/user-config-migration-protection.md)。
- 官方摘录未给出“必须删除重建”“可直接重置”等结论时不要推断。以[`ALIYUN::EdsUser::User` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edsuser-user)、[便捷账号创建与激活指南](https://help.aliyun.com/zh/wuying-workspace/user-guide/create-a-convenience-user)和目标环境 `GetResourceType` 为查询入口，确认后再执行。
- 本页判定不验证通知实际送达或登录成功；模板校验只覆盖结构、类型和引用关系。

## 常见误判

- 把用户激活账号首次登录失败当成邮箱问题：先确认用户是否收到登录信息并完成首次登录设置个人密码。
- 把密码到期当成密码输错：到期后必须先修改密码才能继续登录，反复输入旧密码无法恢复。
- 把自动锁定当成桌面或权限问题：先核对 `AutoLockTime` 是否已到，锁定影响的是该便捷账号登录。
- 把“创建后无通知”当成通知渠道故障：账号创建成功本身不发送通知，分配云电脑后才向联系方式发送。
- 试图通过更新 `OwnerType`、`Password`、`PasswordExpireDays`、`AutoLockTime` 修复问题：这些字段不允许更新，原地更新不是可选修复路径。

## 官方来源

- [`ALIYUN::EdsUser::User` ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edsuser-user)
- [便捷账号创建与激活指南](https://help.aliyun.com/zh/wuying-workspace/user-guide/create-a-convenience-user)
- [无影云电脑企业版产品指南](https://help.aliyun.com/zh/wuying-workspace/)
