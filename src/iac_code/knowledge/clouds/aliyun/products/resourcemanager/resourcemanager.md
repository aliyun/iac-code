# 阿里云资源管理（Resource Management）

阿里云资源管理是一系列企业 IT 治理产品和服务的集合，主要包括资源目录、资源组、标签、资源共享和资源中心：用资源目录在云上构建企业业务组织关系，用资源组和标签分层次管理云上资源，用资源共享在企业成员之间共享云上资源，用资源中心跨账号、跨产品、跨地域搜索资源。见[什么是资源管理](https://help.aliyun.com/zh/resource-management/product-overview/what-is-resource-management)与[资源管理产品指南](https://help.aliyun.com/zh/resource-management/)。

本入口面向 ROS 模板编写与离线核对，覆盖 `ALIYUN::ResourceManager::Role`（创建资源管理角色）与 `DATASOURCE::ResourceManager::ResourceGroup`（查询已有资源组）。资源是否存在、权限是否满足、模板能否部署，仍需云端验证。

## 核心选型

- 新建角色并随栈管理生命周期：用 `ALIYUN::ResourceManager::Role`。调用方须给出 `RoleName` 与 `AssumeRolePolicyDocument`；只是引用已有角色时，传入其标识即可，无需声明本资源。配置判断见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)。
- 复用已有资源组的名称、所属账号、状态、标签等信息：用 `DATASOURCE::ResourceManager::ResourceGroup` 只读查询。它不创建、不修改、不删除资源组；同栈新建资源组应选用创建类资源并核对官方定义。见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)。
- 两者没有固有依赖，可独立声明或组合使用。典型组合是新建角色并查询既有资源组，分别引用角色与资源组输出。
- 同一模板按环境参数选择性启用角色或资源组查询：条件不成立时资源不创建，下游引用要么同条件跳过、要么改为复用调用方传入的既有角色标识；配置与引用失败排查见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)。

## 关键约束与操作判断

- 只写必填属性和调用方明确要求的属性、参数与输出条目字段，不自行补写未要求的可选字段或元数据；明确指定的值即使等于服务默认值，也显式写入对应 ROS 属性。「必填、无默认值」以不设置 `Default` 落实，`Required` 不参与参数校验。参数与输出条目的字段取舍细则见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)的「依赖与配置判断」「调用方绑定与引用一致性」小节。
- 已有栈上修改角色属性前先判可否原地更新：`AssumeRolePolicyDocument`、`MaxSessionDuration` 允许更新，`RoleName`、`Description` 不允许更新；不允许更新的变更须先核实处置方式并评估重建对 `Arn`、`RoleId` 下游引用的影响再动手，见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)的「栈更新时的属性变更判断」小节。
- 调用方明确指定的逻辑 ID、参数名与输出名不可擅改；调用方点名的资源名即逻辑 ID，未单独指定的参数按该逻辑 ID 拼接属性原名命名，核对要点见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)的「调用方绑定与引用一致性」小节。
- 本入口与专题已核实并附官方来源的属性、必填集与返回值可直接采用，无需联网重复核实；未覆盖或存疑字段以官方资源定义为准，不得凭 RAM API/SDK 字段名推断 ROS 属性层级或输出。未覆盖字段先查专题链接的官方定义，或用 ROS `GetResourceType` 查询目标资源类型 schema。官方页面或 `GetResourceType` 元数据临时不可用（含网络、名称解析失败）时，稍候重试同一查询一次；仍失败则按临时失败报告，改用 `GetResourceType` 或离线官方资源定义核对，不据此认定 API 或资源类型不受支持，也不反复重试同一请求；仍无法确认的字段标注“未核实，需查询官方 schema”。
- 条件不成立时条件启用的资源不会被创建；其他资源与输出仍无条件经 `Fn::GetAtt` 引用其属性（如角色的 `Arn`、`RoleId`）会因引用不存在的资源而失败。引用方同条件跳过还是复用既有角色标识，逐项核对顺序与选型见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)的「排查被条件跳过的角色的下游引用」小节。
- 已有栈上把资源组查询目标从旧组切到新组只是只读查询的原地更新，不迁移资源、不改动新旧资源组；默认 `Never` 栈更新不刷新结果，下游需新组最新元数据时显式选 `Always`。三个属性均可原地更新，逐属性判断、输入绑定与刷新策略步骤见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)的「存量栈迁移」小节。

## 通用 ROS 规范

- 模板结构、条件与函数语法、Outputs 结构：[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 参数元数据 `AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，不是资源属性；分组与取值规范见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
