# 委派管理员能力与边界

产品入口见[产品入口](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)；字段、输出与参数绑定见[字段核对](knowledge://clouds/aliyun/products/resourcemanager/register-delegated-administrator.md)；复用、变更与迁移保护见[迁移保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-delegated-administrator.md)；条件启用与被跳过输出引用处置见[条件启用与引用](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)「委派管理员的条件启用与引用处置」。

## 产品能力

`ALIYUN::ResourceManager::DelegatedAdministrator` 管理的委派由资源目录管理账号把成员设置为可信服务的委派管理员；成员可在该服务中访问资源目录组织和成员信息并做组织范围业务管理，用于分离组织管理与业务管理。见[委派管理员账号](https://help.aliyun.com/zh/resource-management/resource-directory/user-guide/manage-a-delegated-administrator-account)。

## 支持范围与权限

- 仅部分可信服务支持；仅管理账号及其授权 RAM 用户/角色可添加或移除；被委派账号只能是成员，不能是管理账号；数量由各可信服务定义。`ServicePrincipal` 逐值核对，不用账号 ID、服务显示名、ROS 类型名或另一资源输出替代。
- 管理账号可在控制台「可信服务」页核对目标服务的委派管理员账号；添加/移除涉及 `resourcemanager:RegisterDelegatedAdministrator` 与 `resourcemanager:DeregisterDelegatedAdministrator`，具体权限策略以官方说明为准。
- 先核对资源目录已启用且目标账号已是成员；官方摘录未给出本资源与其他资源管理资源的固有栈依赖，不臆造前置关系或输入互换。

## 移除影响

移除委派后，账号不能在该可信服务中访问资源目录组织和成员信息，并可能影响可信服务；删除栈或删除资源的产品侧后果与处置见迁移保护页。
