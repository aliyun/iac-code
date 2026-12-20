# 委派管理员配置迁移与既有委派保护

产品入口见[产品入口](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)；字段、输出与参数绑定见[字段核对](knowledge://clouds/aliyun/products/resourcemanager/register-delegated-administrator.md)；支持范围、权限与移除影响见[能力边界](knowledge://clouds/aliyun/products/resourcemanager/delegated-administrator-capabilities.md)。

## 何时采用

只在「成员账号＋可信服务」的委派已在产品侧生效后迁入栈管理，或防止既有委派被误接管、误替换、误删除时读本页；模板字段、输出与栈内新增走字段核对页。关键字段事实：`AccountId` 与 `ServicePrincipal` 均为 String、必填且不可更新；涉及条件启用、预期跳过与下游引用时，按[条件启用与引用](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)「委派管理员的条件启用与引用处置」核对。

## 迁移保护顺序

1. **盘点冻结**：记录成员账号、可信服务、启用时间（如可得）、登记途径、依赖业务与下游引用；迁移窗口内不改同一组合。
2. **按分流落地**：既有不变走复用，不声明 `ALIYUN::ResourceManager::DelegatedAdministrator`；确需新增且由栈创建、管理才声明；换成员或换服务是换目标组合，按新增处理并切换引用，不作原地换值。`AccountId` 与 `ServicePrincipal` 分别绑定核实后的专用输入。
3. **验证后切换**：新增后用栈事件与实际返回核对 `AccountId`、`ServicePrincipal`、`DelegationEnabledTime`，并按可信服务要求验证业务能力；确需引用新组合时改为新资源返回值或对应专用参数，旧委派仍被引用时保留旧声明或栈外管理。
4. **退役前核实**：确认无残留旧引用后，再核实删除旧 ROS 资源或删栈是否解除产品侧委派；未证实前不执行删除，也不把删栈当回滚。

## 未核实边界

栈外委派导入/纳管、同组合已存在时栈内声明结果、删栈或删资源是否解除委派、`DelegationEnabledTime` 是否变化、不可更新字段的实际更新行为、`ServicePrincipal` 清单与格式、目标账号入目录校验及栈外核实/调用 API 细节均未核实。同值声明不推定接管或幂等；无结论时保持复用或栈外管理，不删旧腾位，不据此换值。查询入口为[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-delegatedadministrator)与 ROS `GetResourceType`。
