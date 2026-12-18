# 更新资源管理角色

产品入口见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)「核心选型」；新建角色见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)。本页判断已部署栈改角色属性时能否原地生效、替换重建的下游影响与处置顺序；栈外存量角色迁入栈管理的分流与保护顺序见[迁移栈外角色进栈与既有角色保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-existing-role.md)。

## 何时采用

改已部署栈的角色属性前，先按[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-role)属性表「允许更新」列判断能否原地生效：允许更新的是 `AssumeRolePolicyDocument` 与 `MaxSessionDuration`（新值仍须 3600–43200 秒）；不允许更新的是 `RoleName` 与 `Description`。只需调整谁能扮演或会话时长时优先改允许更新的属性，避免为改名/改描述触发不必要处置。

## 不允许更新属性的处置

对不允许更新的属性不要直接改模板提交，按序决策：

1. 先经官方定义或 ROS `GetResourceType` 核实实际更新行为：替换重建还是更新被拒绝；均未说明时标注“未核实，需查询官方 schema”，不先行更新。
2. 若替换重建，角色是新建实例，`Arn`、`RoleId` 等输出随之变化；逐项核对经 `Fn::GetAtt` 引用这些属性的 Outputs、其他资源属性、授权策略及外部系统中固化旧 `Arn`/`RoleId` 的位置，先安排引用迁移或同步修改。
3. 确认处置与下游影响可接受后再改模板更新，以栈事件和实际返回核对。

「允许更新」仅表示 ROS 层面可原地变更，云端生效以栈更新结果为准。

依据：[ALIYUN::ResourceManager::Role 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-role)属性表「允许更新」列。
