# 便捷账号配置变更与迁移保护

返回[无影云电脑便捷账号用户管理（EdsUser）产品入口](knowledge://clouds/aliyun/products/edsuser/edsuser.md)

## 何时采用

- 已上线的便捷账号需要调整联系方式、用户名、组织归属、激活方式、密码与有效期、自动锁定时间或本地管理员等配置，或要把既有便捷账号纳入 ROS 模板化管理时，先按本页做变更决策与迁移前核对。
- 无法登录或收不到通知属于运行期故障，先按[便捷账号登录与通知故障排查](knowledge://clouds/aliyun/products/edsuser/user-login-notification-troubleshooting.md)定位；本页只回答“这类变更能否原地更新，不能时如何保护存量账号”。字段类型、必填性与完整定义见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edsuser-user)；激活与密码策略见[便捷账号开通与账号策略](knowledge://clouds/aliyun/products/edsuser/user-account-operations.md)。

## 逐类变更决策

[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edsuser-user)逐项给出更新权限：`Email`、`Phone` 允许更新；`EndUserId`、`OrgId`、`OwnerType`、`Password`、`PasswordExpireDays`、`AutoLockTime`、`IsLocalAdmin`、`RealNickName`、`BusinessChannel`、`Remark` 均不允许更新。执行任何变更前，先确认目标字段属于哪一类，并以目标环境 schema 或 `GetResourceType` 复核。

### 可原地更新：Email、Phone

- 联系方式填错或更换可收件渠道，且账号确由本模板管理（见下方清单）时，可修改模板取值后执行栈更新，不需要迁移账号。
- 更新前核对：变更后邮箱和手机号至少保留一个且可接收通知；国际站不支持 `Phone`，不要把唯一联系方式改成手机号。
- 属性更新成功不等于通知已重新发送：账号创建成功本身不发送通知，更新后用实际业务动作（如分配云电脑）验证通知可达。

### 不可原地更新、需先核实再迁移：其余字段

- `EndUserId`、`OrgId`、`OwnerType`、`Password`、`PasswordExpireDays`、`AutoLockTime`、`IsLocalAdmin`、`RealNickName`、`BusinessChannel`、`Remark` 均标记为不允许更新，修改模板中的这些取值不能当作对既有账号原地生效。
- 官方定义只标注更新权限，未给出修改不可更新属性时 ROS 的实际处理结论（拒绝、忽略还是替换重建）。执行前先通过目标环境的变更集/变更预览、`GetResourceType` 或官方文档核实实际行为，再决定迁移路径；不要推断“必然删除重建”，也不要默认“静默生效”。
- 逐类变更的业务语义与核对方向：
  - 用户名（`EndUserId`）：用户名是账号标识，改用户名不等于给既有账号改名。模板里写入新用户名对应的是新账号，原账号及其云电脑分配不会随之自动迁移。若诉求只是改显示名，对应属性是 `RealNickName`（同样不允许更新，先核实产品侧修改方式）；确需更换用户名时，先核实产品侧支持的方式与对存量分配的影响，再决定是否新建账号并重新分配。
  - 组织归属（`OrgId`）：改模板不等于完成既有账号的组织调动。产品侧支持用户创建后再加入组织，且一个用户仅属于一个组织（见[便捷账号创建指南](https://help.aliyun.com/zh/wuying-workspace/user-guide/create-a-convenience-user)）；存量账号调动按产品侧流程核实，不依赖更新该字段。
  - 激活方式与密码（`OwnerType`、`Password`、`PasswordExpireDays`）：不能原地切换用户激活与管理员激活，也不能靠模板更新重置密码或调整有效期；密码相关变更按产品侧密码流程核对，见[便捷账号开通与账号策略](knowledge://clouds/aliyun/products/edsuser/user-account-operations.md)。
  - 自动锁定（`AutoLockTime`）：修改该字段不是解锁或延期方法；先确认账号是否仍需使用及产品侧可用流程。
  - 本地管理员（`IsLocalAdmin`）：产品侧添加或取消本地管理员权限需云电脑重启后生效（见[便捷账号创建指南](https://help.aliyun.com/zh/wuying-workspace/user-guide/create-a-convenience-user)）；存量账号的权限调整按产品侧操作核实，不靠模板更新。
  - 显示名、渠道、备注（`RealNickName`、`BusinessChannel`、`Remark`）：同样不允许更新，不要当作可随手修改的说明性字段，变更需求同样先核实再处理。

## 迁移前置核对清单

执行任何涉及既有账号的迁移、替换或删栈前，逐项确认：

1. 目标账号是否已由模板管理：确认账号由本栈创建，还是控制台或其他渠道创建。非栈管理的存量账号不会因模板写入资源而自动纳管；需核实以同一 `EndUserId` 创建是否会因账号已存在而冲突，换用新用户名则会另建一个新账号，造成重复建号。
2. 既有账号与云电脑分配：该资源只创建用户，不管理云电脑分配与授权。确认账号当前分配了哪些云电脑及授权，评估替换重建或删栈是否影响这些分配与用户数据，并确认重新分配与通知方案后再动手；删栈对账号和分配的影响范围以目标环境核实为准，不要假设“删栈只删模板记录”。
3. 下游引用：该资源官方确认的输出属性只有 `EndUserId`（`Fn::GetAtt`）。账号迁移后，同步核对引用旧用户名的下游模板输出、参数或业务系统记录。
4. 新账号通知路径：迁移需要新建账号时，确保 `Email` 或 `Phone` 可接收激活与分配通知，并按 `OwnerType` 选择激活路线，见[便捷账号开通与账号策略](knowledge://clouds/aliyun/products/edsuser/user-account-operations.md)。
5. 回退与并行期：新账号可用且分配完成前，不要急于删除旧账号；保留可验证的回退路径。

## 常见误判

- 在模板里改 `EndUserId` 后执行更新，以为完成改名：用户名不允许更新，改用户名不是改名。
- 改模板中的 `OrgId` 以为完成既有账号调动：组织不允许更新，调动按产品侧流程核实。
- 把“不允许更新”直接当成“删除重建即可”：未核实替换影响前动手，可能危及存量账号及其桌面分配。
- 未核实账号归属就把控制台存量账号写进模板，导致重复建号或误动存量账号。

## 官方来源

- [`ALIYUN::EdsUser::User` ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edsuser-user)（逐项更新权限与 `EndUserId` 输出）
- [便捷账号创建与激活指南](https://help.aliyun.com/zh/wuying-workspace/user-guide/create-a-convenience-user)（组织加入、本地管理员重启生效、密码流程）
- [无影云电脑企业版产品指南](https://help.aliyun.com/zh/wuying-workspace/)
