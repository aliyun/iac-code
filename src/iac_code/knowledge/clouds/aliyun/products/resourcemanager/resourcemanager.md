# 阿里云资源管理（Resource Management）

阿里云资源管理是企业 IT 治理产品集合：资源目录（多账号组织关系）、资源组与标签（分层管理资源）、资源共享（成员间共享）、资源中心（跨账号/产品/地域搜索）。见[什么是资源管理](https://help.aliyun.com/zh/resource-management/product-overview/what-is-resource-management)与[产品指南](https://help.aliyun.com/zh/resource-management/)。本入口面向 ROS 模板编写与离线核对；存在性、权限与可部署性仍需云端验证。

## 核心选型

- 栈内新建角色并随栈管理生命周期：`ALIYUN::ResourceManager::Role`，必填 `RoleName`、`AssumeRolePolicyDocument`，属性不含资源组字段；只引用已有角色时由调用方传入标识，不声明本资源。本类型即资源管理角色，不是 RAM 角色 `ALIYUN::RAM::Role`；两者属性与返回各按自身官方定义核对，无需跨产品比对。属性类型、参数命名、误绑与输出报错见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)。
- 只读复用已有资源组元数据（名称、所属账号、状态、标签）：`DATASOURCE::ResourceManager::ResourceGroup`，不创建/修改/删除资源组，目标组须已存在，改查询目标不等于迁移资源；同栈新建资源组另选创建类资源并核对官方定义。刷新策略与存量栈切换目标见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)「依赖与配置判断」「存量栈迁移」。
- 两者无固有依赖，可独立或组合声明；创建与只读查询的输入、输出不可互用（`Arn`、`RoleId` 只属角色）。

## 关键约束与排查

- 条件启用角色（或资源组查询）两步判断：① 跳过是否预期，非预期先修条件语义；② 预期则逐项决定同条件跳过，或复用调用方传入的既有角色标识，不留无条件引用。条件语义、全模板引用清单与标识语义核对见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)「条件链与语义核对」「下游引用处置」，仅条件部署场景读取。
- 角色 `RoleName`、`Description` 不允许更新；替换重建会换 `Arn`/`RoleId` 等输出，改前核实处置，见[更新资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/update-role.md)，仅已部署栈改属性时读取。

## 查阅顺序

已覆盖的判断直接采用，只读与当前选型或故障对应的专题。参数命名、类型、`NoEcho` 与输出约定在[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)已自足，纯新建角色无需再读更新、条件部署、资源组查询专题或通用参数规范。`AssociationProperty`/`AssociationPropertyMetadata` 仅在调用方要求时写入 `Parameters` 下对应参数定义，[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)的默认必加要求让位于调用方限定字段，取值映射再查该页。未覆盖或存疑字段查专题链接的官方定义或 ROS `GetResourceType`，不凭 RAM API/SDK 字段名推断，无法确认的标注“未核实，需查询官方 schema”；通用函数与输出结构再查[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
