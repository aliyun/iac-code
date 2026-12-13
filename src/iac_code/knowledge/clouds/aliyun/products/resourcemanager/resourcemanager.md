# 阿里云资源管理（Resource Management）

阿里云资源管理是一系列企业 IT 治理产品和服务的集合，主要包括资源目录、资源组、标签、资源共享和资源中心：用资源目录在云上构建企业业务组织关系，用资源组和标签分层次管理云上资源，用资源共享在企业成员之间共享云上资源，用资源中心跨账号、跨产品、跨地域搜索资源。见[什么是资源管理](https://help.aliyun.com/zh/resource-management/product-overview/what-is-resource-management)与[资源管理产品指南](https://help.aliyun.com/zh/resource-management/)。

本入口面向 ROS 模板编写与离线核对，覆盖 `ALIYUN::ResourceManager::Role`（创建资源管理角色）与 `DATASOURCE::ResourceManager::ResourceGroup`（查询已有资源组）。资源是否存在、权限是否满足、模板能否部署，仍需云端验证。

## 核心选型

- 新建角色并随栈管理生命周期：用 `ALIYUN::ResourceManager::Role`。调用方须给出 `RoleName` 与 `AssumeRolePolicyDocument`；只是引用已有角色时，传入其标识即可，无需声明本资源。配置判断见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)。
- 复用已有资源组的名称、所属账号、状态、标签等信息：用 `DATASOURCE::ResourceManager::ResourceGroup` 只读查询。它不创建、不修改、不删除资源组；同栈新建资源组应选用创建类资源并核对官方定义。见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)。
- 两者没有固有依赖，可独立声明或组合使用。典型组合是新建角色并查询既有资源组，分别引用角色与资源组输出。
- 同一模板按环境参数选择性启用角色或资源组查询：见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)。

## 关键约束与操作判断

- 只写必填属性和调用方明确要求的属性，不主动补齐其他可选属性或参数 `Default`；明确指定的值即使等于服务默认值，也显式写入对应 ROS 属性。
- 属性、必填项、枚举与输出字段以官方资源定义为准，不得凭 RAM API/SDK 字段名推断 ROS 属性层级或输出。未覆盖字段用 ROS `GetResourceType` 查询目标资源类型 schema，或查专题链接的官方定义；无法确认时标注“未核实，需查询官方 schema”。
- 条件启用的资源，引用其属性的输出须携带相同条件，避免条件不成立时引用不存在的资源。

## 通用 ROS 规范

- 模板结构、条件与函数语法、Outputs 结构：[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 参数元数据 `AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，不是资源属性；分组与取值规范见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
