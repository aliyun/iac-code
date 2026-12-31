# ROS 资源栈组的成员账号变动

## 账号移动是否触发自动部署

- 先用 `GetStackGroup` 核对服务管理权限模式（`SERVICE_MANAGED`）、目标资源夹 `RdFolderIds` 和 `AutoDeployment.Enabled`。关闭自动部署时，成员变动不会触发自动增删。
- 只选一个根资源夹时，账号在其子夹之间移动，前后仍在同一目标内，不会因此删旧建新或替换栈内角色。不要套用分别设置两个目标资源夹的示例。
- 开启自动部署后，从范围外移入目标资源夹会在指定地域触发部署。移出部署范围才看 `RetainStacksOnAccountRemoval`。设为 `true` 时保留栈和资源并脱离栈组，设为 `false` 时请求删除栈。
- 栈实例的 `RdFolderId` 不等于栈组的部署目标。字段为空不代表自动部署失效，不要为跟随移动而重建正常栈。手动重建成功也不能证明自动部署会重建。

## 手动调整实例归属

- 若明确要求统一实例归属，先核对现有实例、目标账号及地域，评估中断和同名资源冲突。需要重建时先确认影响和授权。
- 手动调用 `DeleteStackInstances` 时由 `RetainStacks` 决定是否保留栈，独立于自动移出设置。`true` 保留栈但解除关联，不能直接重新关联。`false` 请求删除栈。

参考 [自动部署](https://help.aliyun.com/zh/ros/user-guide/enable-automatic-deployment-for-stacks)、[栈组详情](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getstackgroup)、[删除栈实例](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-deletestackinstances)。
